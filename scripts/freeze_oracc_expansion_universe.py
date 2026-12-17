#!/usr/bin/env python3

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FREEZE = ROOT / "research/phase2/oracc-expansion-universe-freeze.json"
BY_SA_RE = re.compile(r"Attribution Share-Alike|CC[- ]BY[- ]SA", re.IGNORECASE)
USER_AGENT = "atlantis-oracc-universe-verifier/1.0"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str, timeout: int) -> tuple[bytes, dict[str, str]]:
    with tempfile.TemporaryDirectory(prefix="oracc-freeze-") as temporary_directory:
        body_path = Path(temporary_directory) / "body"
        header_path = Path(temporary_directory) / "headers"
        subprocess.run(
            [
                "curl",
                "--fail",
                "--silent",
                "--show-error",
                "--location",
                "--max-time",
                str(timeout),
                "--user-agent",
                USER_AGENT,
                "--dump-header",
                str(header_path),
                "--output",
                str(body_path),
                url,
            ],
            check=True,
        )
        header_blocks = [block for block in re.split(rb"\r?\n\r?\n", header_path.read_bytes()) if block.strip()]
        headers: dict[str, str] = {}
        for line in header_blocks[-1].decode("iso-8859-1").splitlines()[1:]:
            if ":" in line:
                key, value = line.split(":", 1)
                headers[key.casefold()] = value.strip()
        return body_path.read_bytes(), headers


def load_member(archive: zipfile.ZipFile, path: str) -> dict[str, Any]:
    return json.loads(archive.read(path))


def expand_range(start: str, end: str) -> set[str]:
    if start[0] != end[0] or len(start) != len(end):
        raise ValueError(f"Incompatible ID range: {start}-{end}")
    width = len(start) - 1
    return {f"{start[0]}{value:0{width}d}" for value in range(int(start[1:]), int(end[1:]) + 1)}


def expand_group(group: dict[str, Any]) -> set[str]:
    ids = set(group.get("ids", []))
    for start, end in group.get("ranges", []):
        ids.update(expand_range(start, end))
    return ids


def compare(errors: list[str], label: str, expected: Any, observed: Any) -> None:
    if expected != observed:
        errors.append(f"{label}: expected {expected!r}, observed {observed!r}")


def format_ids(metadata: dict[str, Any], key: str) -> set[str]:
    return set(metadata.get("formats", {}).get(key, []))


def period(member: dict[str, Any]) -> str:
    return member.get("period") or "[unset]"


def period_counts(ids: set[str], members: dict[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for text_id in ids:
        label = period(members[text_id])
        counts[label] = counts.get(label, 0) + 1
    return counts


def download_expansion(freeze: dict[str, Any], timeout: int, errors: list[str]) -> dict[str, Any]:
    index_bytes, _ = fetch(freeze["sourceRoutes"]["archiveIndex"], timeout)
    index_text = index_bytes.decode("utf-8", errors="replace")
    observed: dict[str, Any] = {}
    for item in freeze["archives"]:
        if f'href="/json/{item["zipName"]}"' not in index_text:
            errors.append(f'{item["id"]}: {item["zipName"]} is not listed in the official archive index')
        data, headers = fetch(item["url"], timeout)
        compare(errors, f'{item["id"]}.bytes', item["bytes"], len(data))
        compare(errors, f'{item["id"]}.sha256', item["sha256"], sha256(data))
        compare(errors, f'{item["id"]}.httpLastModified', item["httpLastModified"], headers.get("last-modified"))
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            prefix = item["projectPath"]
            metadata = load_member(archive, f"{prefix}/metadata.json")
            catalogue = load_member(archive, f"{prefix}/catalogue.json")
            corpus = load_member(archive, f"{prefix}/corpus.json")
        members = catalogue["members"]
        corpus_ids = set(corpus["members"])
        lemma_ids = format_ids(metadata, "lem")
        translation_ids = format_ids(metadata, "tr-en")
        counts = {
            "catalogue": len(members),
            "catalogueOnly": len(set(members) - corpus_ids),
            "corpus": len(corpus_ids),
            "atf": len(format_ids(metadata, "atf")),
            "lemma": len(lemma_ids),
            "trEn": len(translation_ids),
        }
        by_sa_count = sum(1 for member in members.values() if BY_SA_RE.search(member.get("credits", "")))
        compare(errors, f'{item["id"]}.internalUtcTimestamp', item["internalUtcTimestamp"], metadata.get("UTC-timestamp"))
        compare(errors, f'{item["id"]}.counts', item["counts"], counts)
        compare(errors, f'{item["id"]}.packageLicense', "This data is released under the CC0 license", metadata.get("license"))
        compare(errors, f'{item["id"]}.annotatedBySaCreditCount', item["rights"]["annotatedBySaCreditCount"], by_sa_count)
        observed[item["id"]] = {
            "members": members,
            "corpus": corpus_ids,
            "lemma": lemma_ids,
            "trEn": translation_ids,
            "counts": counts,
        }
    return observed


def validate_raw_totals(freeze: dict[str, Any], observed: dict[str, Any], errors: list[str]) -> None:
    totals = {key: 0 for key in ["catalogue", "catalogueOnly", "corpus", "atf", "lemma", "trEn"]}
    for item in observed.values():
        for key in totals:
            totals[key] += item["counts"][key]
    expected = dict(freeze["rawTotals"])
    compare(errors, "rawTotals.archiveCount", expected.pop("archiveCount"), len(observed))
    compare(errors, "rawTotals", expected, totals)


def download_rinap_references(freeze: dict[str, Any], timeout: int, errors: list[str]) -> dict[str, set[str]]:
    projects: dict[str, set[str]] = {}
    for item in freeze["lineageReferences"]["rinapArchives"]:
        data, _ = fetch(item["url"], timeout)
        compare(errors, f'{item["id"]}.referenceSha256', item["sha256"], sha256(data))
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            corpus = load_member(archive, f'{item["projectPath"]}/corpus.json')
        projects[item["id"]] = set(corpus["members"])
    return projects


def exclusion_sets(freeze: dict[str, Any]) -> dict[str, set[str]]:
    exact = set()
    for group in freeze["exclusions"]["rinapExactDuplicates"]["groups"]:
        exact.update(expand_group(group))
    same_authority = set(freeze["exclusions"]["sameAuthorityRinapLineage"]["ids"])
    cross = {item["id"] for item in freeze["exclusions"]["crossArchiveDuplicates"]}
    return {
        "rinapExactDuplicates": exact,
        "sameAuthorityRinapLineage": same_authority,
        "crossArchiveDuplicates": cross,
    }


def validate_lineage(
    freeze: dict[str, Any],
    observed: dict[str, Any],
    references: dict[str, set[str]],
    sets: dict[str, set[str]],
    errors: list[str],
) -> None:
    ribo6 = observed["ribo-babylon6"]
    expected_all = sets["rinapExactDuplicates"]
    observed_all = set()
    for group in freeze["exclusions"]["rinapExactDuplicates"]["groups"]:
        expected = expand_group(group)
        actual = ribo6["corpus"] & references[group["rinapProject"]]
        compare(errors, f'ribo6 overlap {group["rinapProject"]}', sorted(expected), sorted(actual))
        observed_all.update(actual)
    compare(errors, "ribo6 exact overlap count", freeze["exclusions"]["rinapExactDuplicates"]["count"], len(observed_all))
    compare(errors, "ribo6 exact overlap IDs", sorted(expected_all), sorted(observed_all))
    lemma_overlap = len(ribo6["lemma"] & observed_all)
    compare(errors, "ribo6 exact overlap lemma count", freeze["exclusions"]["rinapExactDuplicates"]["lemmaAndTranslationCount"], lemma_overlap)
    compare(errors, "ribo6 exact overlap translation count", freeze["exclusions"]["rinapExactDuplicates"]["lemmaAndTranslationCount"], len(ribo6["trEn"] & observed_all))
    missing_lemma = observed_all - ribo6["lemma"]
    compare(errors, "ribo6 exact overlap unlemmed ID", {freeze["exclusions"]["rinapExactDuplicates"]["unlemmatizedId"]}, missing_lemma)
    same = sets["sameAuthorityRinapLineage"]
    compare(errors, "ribo6 same-authority IDs present", sorted(same), sorted(same & ribo6["corpus"]))
    compare(errors, "ribo6 same-authority IDs do not duplicate RINAP2", [], sorted(same & references["rinap2"]))
    rulers = {ribo6["members"][text_id].get("ruler") for text_id in same}
    compare(errors, "ribo6 same-authority rulers", {"Sargon II"}, rulers)
    duplicate = freeze["exclusions"]["crossArchiveDuplicates"][0]
    text_id = duplicate["id"]
    for archive_id in duplicate["archives"]:
        if text_id not in observed[archive_id]["corpus"]:
            errors.append(f"{text_id}: missing from {archive_id} corpus")
        if text_id not in observed[archive_id]["lemma"]:
            errors.append(f"{text_id}: missing from {archive_id} lemma set")
    compare(errors, f"{text_id}.ePSD2Translation", False, text_id in observed["epsd2-literary"]["trEn"])


def select_layer_ids(
    block: dict[str, Any],
    layer: str,
    observed: dict[str, Any],
    sets: dict[str, set[str]],
) -> set[str]:
    ids = set().union(*(observed[archive_id][layer] for archive_id in block["archives"]))
    selection = block["selection"]
    kind = selection["kind"]
    if kind == "exact":
        ids &= set(selection["ids"])
    elif kind in {"prefix", "prefixPeriod"}:
        ids = {text_id for text_id in ids if text_id.startswith(selection["prefix"])}
    elif kind not in {"all", "excludeSets"}:
        raise ValueError(f"Unsupported selection kind: {kind}")
    if kind == "prefixPeriod":
        excluded = set(selection["excludedPeriods"])
        archive_id = block["archives"][0]
        members = observed[archive_id]["members"]
        ids = {text_id for text_id in ids if period(members[text_id]) not in excluded}
    for set_name in selection.get("excludeSets", []):
        ids -= sets[set_name]
    return ids


def validate_date_layers(freeze: dict[str, Any], observed: dict[str, Any], errors: list[str]) -> None:
    etcsri = observed["etcsri"]
    compare(errors, "dateLayers.etcsriCorpus", freeze["dateLayers"]["etcsriCorpus"], period_counts(etcsri["corpus"], etcsri["members"]))
    compare(errors, "dateLayers.etcsriTranslation", freeze["dateLayers"]["etcsriTranslation"], period_counts(etcsri["trEn"], etcsri["members"]))
    amarna = observed["aemw-amarna"]
    compare(errors, "dateLayers.aemwAmarnaCorpus", freeze["dateLayers"]["aemwAmarnaCorpus"], period_counts(amarna["corpus"], amarna["members"]))
    epsd = observed["epsd2-literary"]
    compare(errors, "dateLayers.epsd2Corpus", freeze["dateLayers"]["epsd2Corpus"], period_counts(epsd["corpus"], epsd["members"]))
    compare(errors, "dateLayers.epsd2Lemma", freeze["dateLayers"]["epsd2Lemma"], period_counts(epsd["lemma"], epsd["members"]))
    compare(errors, "dateLayers.epsd2Translation", freeze["dateLayers"]["epsd2Translation"], period_counts(epsd["trEn"], epsd["members"]))


def validate_blocks(freeze: dict[str, Any], observed: dict[str, Any], sets: dict[str, set[str]], errors: list[str]) -> None:
    computed: dict[str, dict[str, int]] = {}
    for block in freeze["lineageBlocks"]:
        coverage = {
            "corpus": len(select_layer_ids(block, "corpus", observed, sets)),
            "lemma": len(select_layer_ids(block, "lemma", observed, sets)),
            "trEn": len(select_layer_ids(block, "trEn", observed, sets)),
        }
        compare(errors, f'{block["id"]}.coverage', block["coverage"], coverage)
        computed[block["id"]] = coverage
    primary = freeze["preregisteredUniverses"]["compositionPrimary"]
    primary_totals = {layer: sum(computed[block_id][layer] for block_id in primary["blocks"]) for layer in ["corpus", "lemma", "trEn"]}
    compare(errors, "compositionPrimary totals", primary["mechanicalTotalsNotIndependentEvidenceCounts"], primary_totals)
    sensitivity = freeze["preregisteredUniverses"]["physicalWitnessSensitivity"]
    sensitivity_totals = dict(primary_totals)
    for layer in sensitivity_totals:
        sensitivity_totals[layer] -= computed[sensitivity["replaces"]][layer]
        sensitivity_totals[layer] += computed[sensitivity["with"]][layer]
    compare(errors, "physicalWitnessSensitivity totals", sensitivity["mechanicalTotalsNotIndependentEvidenceCounts"], sensitivity_totals)


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify the frozen ORACC expansion universe without reading text content.")
    parser.add_argument("--freeze", type=Path, default=DEFAULT_FREEZE)
    parser.add_argument("--timeout", type=int, default=180)
    parser.add_argument("--skip-rinap-lineage", action="store_true")
    args = parser.parse_args()
    freeze = json.loads(args.freeze.read_text())
    errors: list[str] = []
    compare(errors, "status", "corpus_universe_frozen_relation_search_not_started", freeze.get("status"))
    compare(errors, "relationSearchStarted", False, freeze.get("relationSearchStarted"))
    observed = download_expansion(freeze, args.timeout, errors)
    validate_raw_totals(freeze, observed, errors)
    sets = exclusion_sets(freeze)
    if args.skip_rinap_lineage:
        lineage_status = "skipped"
    else:
        references = download_rinap_references(freeze, args.timeout, errors)
        validate_lineage(freeze, observed, references, sets, errors)
        lineage_status = "verified"
    validate_date_layers(freeze, observed, errors)
    validate_blocks(freeze, observed, sets, errors)
    report = {
        "status": "pass" if not errors else "fail",
        "freeze": str(args.freeze),
        "archiveCount": len(observed),
        "lineageValidation": lineage_status,
        "relationContentRead": False,
        "errors": errors,
    }
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
    if errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
