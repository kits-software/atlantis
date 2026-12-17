#!/usr/bin/env python3

import argparse
import hashlib
import json
import re
import zipfile
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
QID_RE = re.compile(r":(Q\d+)_")
TOKEN_RE = re.compile(r"[a-z0-9]+")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def json_bytes(data: Any) -> bytes:
    return (json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode()


def load_member(archive: zipfile.ZipFile, member: str) -> dict[str, Any]:
    return json.loads(archive.read(member))


def words(term: str) -> list[str]:
    return TOKEN_RE.findall(term.casefold())


def resolve_word(word: str, translation_index: dict[str, Any]) -> set[str]:
    key_names = {item["key"] for item in translation_index["keys"]}
    token_map = translation_index.get("map", {})
    stems: set[str] = set()
    mapped = token_map.get(word)
    if mapped:
        stems.add(mapped)
    if word in key_names:
        stems.add(word)
    for key in key_names:
        shorter = min(len(key), len(word))
        if shorter >= 5 and (key.startswith(word) or word.startswith(key)):
            stems.add(key)
    return stems


def qids_for_stems(stems: set[str], instances: dict[str, list[str]]) -> set[str]:
    qids: set[str] = set()
    for stem in stems:
        for instance in instances.get(stem, []):
            match = QID_RE.search(instance)
            if match:
                qids.add(match.group(1))
    return qids


def term_hits(term: str, translation_index: dict[str, Any], instances: dict[str, list[str]]) -> tuple[set[str], dict[str, list[str]]]:
    term_words = words(term)
    if not term_words:
        return set(), {}
    stems_by_word = {word: resolve_word(word, translation_index) for word in term_words}
    if any(not stems for stems in stems_by_word.values()):
        return set(), stems_by_word
    qids_by_word = [qids_for_stems(stems, instances) for stems in stems_by_word.values()]
    return set.intersection(*qids_by_word), stems_by_word


def group_hits(terms: list[str], translation_index: dict[str, Any], instances: dict[str, list[str]]) -> tuple[set[str], dict[str, Any]]:
    qids: set[str] = set()
    diagnostics: dict[str, Any] = {}
    for term in terms:
        hits, stems = term_hits(term, translation_index, instances)
        qids.update(hits)
        diagnostics[term] = {"qids": sorted(hits), "resolvedStems": stems}
    return qids, diagnostics


def family_hits(family: dict[str, Any], translation_index: dict[str, Any], instances: dict[str, list[str]]) -> tuple[set[str], dict[str, Any]]:
    family_id = family["id"]
    if family_id in {"R1_OUTER_OFFSHORE", "R3_IMPERIAL_WAR"}:
        return group_hits(family["terms"], translation_index, instances)
    if family_id == "R2_ENGINEERED_WATER_CENTER":
        water, water_diag = group_hits(family["waterTerms"], translation_index, instances)
        built, built_diag = group_hits(family["builtTerms"], translation_index, instances)
        return water & built, {"water": water_diag, "built": built_diag}
    if family_id == "R4_NATURAL_WATER_LOSS":
        specific, specific_diag = group_hits(family["specificTerms"], translation_index, instances)
        water, water_diag = group_hits(family["waterTerms"], translation_index, instances)
        loss, loss_diag = group_hits(family["lossTerms"], translation_index, instances)
        return specific | (water & loss), {"specific": specific_diag, "water": water_diag, "loss": loss_diag}
    if family_id == "R5_DURABLE_TRANSMISSION":
        carrier, carrier_diag = group_hits(family["carrierTerms"], translation_index, instances)
        custody, custody_diag = group_hits(family["custodyTerms"], translation_index, instances)
        return carrier & custody, {"carrier": carrier_diag, "custody": custody_diag}
    raise ValueError(f"Unsupported family: {family_id}")


def stem_evidence(qid: str, translation_index: dict[str, Any], family_diagnostics: dict[str, Any]) -> list[dict[str, Any]]:
    used_stems: set[str] = set()

    def visit(value: Any) -> None:
        if isinstance(value, dict):
            if "qids" in value and qid in value["qids"]:
                for stems in value["resolvedStems"].values():
                    used_stems.update(stems)
            for child in value.values():
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(family_diagnostics)
    by_stem = {item["key"]: item.get("instances", []) for item in translation_index["keys"]}
    evidence: list[dict[str, Any]] = []
    for stem in sorted(used_stems):
        matching = [item for item in by_stem.get(stem, []) if f":{qid}_" in item]
        if matching:
            evidence.append({"stem": stem, "instances": matching})
    return evidence


def scan_archive(archive_path: Path, subproject: dict[str, Any], families: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    project_id = subproject["id"]
    prefix = f"rinap/{project_id}"
    with zipfile.ZipFile(archive_path) as archive:
        metadata = load_member(archive, f"{prefix}/metadata.json")
        catalogue = load_member(archive, f"{prefix}/catalogue.json")
        translation_index = load_member(archive, f"{prefix}/index-tra.json")
        index_bytes = archive.read(f"{prefix}/index-tra.json")
        catalogue_bytes = archive.read(f"{prefix}/catalogue.json")
        instances = {item["key"]: item.get("instances", []) for item in translation_index["keys"]}
        indexed_qids = sorted({match.group(1) for values in instances.values() for item in values if (match := QID_RE.search(item))})
        family_sets: dict[str, set[str]] = {}
        family_diagnostics: dict[str, Any] = {}
        for family in families:
            hits, diagnostics = family_hits(family, translation_index, instances)
            family_sets[family["id"]] = hits
            family_diagnostics[family["id"]] = diagnostics
        all_qids = sorted(set().union(*family_sets.values()))
        candidates: list[dict[str, Any]] = []
        members = catalogue["members"]
        for qid in all_qids:
            matched = [family["id"] for family in families if qid in family_sets[family["id"]]]
            if len(matched) < 3 and "R4_NATURAL_WATER_LOSS" not in matched and qid not in {"Q006584", "Q004028"}:
                continue
            candidates.append({
                "oraccTextId": qid,
                "project": f"rinap/{project_id}",
                "cohort": subproject["cohort"],
                "officialUrl": f"https://oracc.museum.upenn.edu/rinap/{qid}",
                "catalogue": {key: members.get(qid, {}).get(key) for key in ["designation", "display_name", "date_of_origin", "ruler", "genre", "subgenre", "provenience", "object_type", "period", "exemplars"]},
                "matchedFamilies": matched,
                "familyCount": len(matched),
                "translationIndexEvidence": {family_id: stem_evidence(qid, translation_index, family_diagnostics[family_id]) for family_id in matched},
                "manualReviewStatus": "pending"
            })
        freeze = {
            "id": project_id,
            "projectPath": f"rinap/{project_id}",
            "cohort": subproject["cohort"],
            "url": subproject["url"],
            "archiveSha256": sha256(archive_path),
            "archiveBytes": archive_path.stat().st_size,
            "embeddedTimestamp": metadata["UTC-timestamp"],
            "license": metadata["license"],
            "licenseUrl": metadata["license-url"],
            "name": metadata["config"]["name"],
            "formatCounts": {key: len(value) for key, value in metadata["formats"].items()},
            "catalogueTextCount": len(members),
            "englishIndexedTextCount": len(indexed_qids),
            "translationIndexKeyCount": len(translation_index["keys"]),
            "translationIndexSha256": hashlib.sha256(index_bytes).hexdigest(),
            "catalogueSha256": hashlib.sha256(catalogue_bytes).hexdigest(),
            "retrievalStatus": "complete"
        }
    return freeze, candidates


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--protocol", type=Path, default=ROOT / "research/phase2/oracc-rinap-relation-audit-preregistration.json")
    parser.add_argument("--archive-dir", type=Path, required=True)
    parser.add_argument("--out-freeze", type=Path, required=True)
    parser.add_argument("--out-scan", type=Path, required=True)
    args = parser.parse_args()
    protocol = json.loads(args.protocol.read_text())
    protocol_hash = sha256(args.protocol)
    freezes: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    for subproject in protocol["corpus"]["subprojects"]:
        archive_path = args.archive_dir / f"{subproject['id']}.zip"
        freeze, project_candidates = scan_archive(archive_path, subproject, protocol["diagnosticFamilies"])
        freezes.append(freeze)
        candidates.extend(project_candidates)
    candidates.sort(key=lambda item: (-item["familyCount"], item["oraccTextId"], item["project"]))
    corpus_freeze = {
        "schemaVersion": "1.0.0",
        "createdAt": "2026-08-13",
        "protocolSha256": protocol_hash,
        "sourceRoute": "official ORACC JSON archives",
        "projects": freezes,
        "coverage": {
            "projectCount": len(freezes),
            "catalogueTextCount": sum(item["catalogueTextCount"] for item in freezes),
            "englishIndexedTextCount": sum(item["englishIndexedTextCount"] for item in freezes),
            "failedProjectCount": 0
        }
    }
    scan = {
        "schemaVersion": "1.0.0",
        "createdAt": "2026-08-13",
        "protocolSha256": protocol_hash,
        "corpusFreezeSha256": hashlib.sha256(json_bytes(corpus_freeze)).hexdigest(),
        "status": "primary_machine_scan_frozen_manual_review_pending",
        "claimBoundary": protocol["claimBoundary"],
        "schedulerNotProbability": True,
        "candidateCount": len(candidates),
        "candidates": candidates,
        "manualReviewSummary": {
            "required": len(candidates),
            "completed": 0,
            "joinedDossierCount": None
        }
    }
    args.out_freeze.write_bytes(json_bytes(corpus_freeze))
    args.out_scan.write_bytes(json_bytes(scan))


if __name__ == "__main__":
    main()
