from __future__ import annotations

from datetime import date
import hashlib
import json
import re
import stat
import unicodedata
from pathlib import Path
from urllib.parse import unquote

from validate_spartel_so175 import validate as validate_so175
from validate_casebook import validate_casebook
from validate_western_evidence import validate as validate_western


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "research" / "public-validation.json"
LOCAL_LINK = re.compile(r"\]\(([^)]+)\)")
TEXT_SUFFIXES = {".md", ".json", ".geojson", ".py"}

def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def canonical_json_digest(value: object) -> str:
    payload = json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def repository_files() -> list[Path]:
    roots = ["README.md", "research", "spatial", "plates", "scripts"]
    files: list[Path] = []
    for item in roots:
        path = ROOT / item
        if path.is_file():
            files.append(path)
            continue
        files.extend(
            candidate
            for candidate in path.rglob("*")
            if candidate.is_file() and "__pycache__" not in candidate.parts
        )
    return sorted(files)


def local_link_issues(markdown: Path) -> list[str]:
    issues = []
    content = markdown.read_text(encoding="utf-8")
    for raw_target in LOCAL_LINK.findall(content):
        target = raw_target.strip().strip("<>")
        if target.startswith(("http://", "https://", "mailto:", "#")):
            continue
        path_part = unquote(target.split("#", 1)[0])
        if path_part and not (markdown.parent / path_part).resolve().exists():
            relative = markdown.relative_to(ROOT)
            issues.append(f"{relative}: missing local link {target}")
    return issues


def forbidden_key_hits(value: object, forbidden: set[str]) -> list[str]:
    """Report hidden-label keys without inspecting or interpreting text values."""
    hits: list[str] = []

    def visit(item: object, path: str) -> None:
        if isinstance(item, dict):
            for key, child in item.items():
                if key in forbidden:
                    hits.append(f"{path}.{key}")
                visit(child, f"{path}.{key}")
        elif isinstance(item, list):
            for index, child in enumerate(item):
                visit(child, f"{path}[{index}]")

    visit(value, "$")
    return hits


def main() -> None:
    issues: list[str] = []
    files = repository_files()
    json_files = [
        path for path in files if path.suffix.lower() in {".json", ".geojson"}
    ]
    for path in json_files:
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            issues.append(f"{path.relative_to(ROOT)}: invalid JSON: {error}")

    for path in files:
        if path.suffix.lower() in TEXT_SUFFIXES:
            line_count = len(path.read_text(encoding="utf-8").splitlines())
            if line_count > 700:
                issues.append(
                    f"{path.relative_to(ROOT)}: {line_count} lines exceeds 700"
                )

    for markdown in [path for path in files if path.suffix.lower() == ".md"]:
        issues.extend(local_link_issues(markdown))

    case = json.loads((ROOT / "research" / "case.json").read_text(encoding="utf-8"))
    issues.extend(validate_casebook(case))
    if case["goal"]["status"] != "active" or case["goal"]["completion"] is not False:
        issues.append("research/case.json: goal must remain active and incomplete")
    if case["status"] != "research-active":
        issues.append("research/case.json: case status must be research-active")

    epistemic_ledger = json.loads(
        (ROOT / "research" / "phase2" / "epistemic-ledger.json").read_text(
            encoding="utf-8"
        )
    )
    epistemic_audit = json.loads(
        (ROOT / "research" / "phase2" / "epistemic-audit.json").read_text(
            encoding="utf-8"
        )
    )
    if epistemic_audit.get("inputSha256") != canonical_json_digest(
        epistemic_ledger
    ):
        issues.append("epistemic audit: input hash does not match current ledger")
    if epistemic_audit.get("gate") != "pass":
        issues.append("epistemic audit: gate must pass")
    epistemic_summary = epistemic_audit.get("summary", {})
    if epistemic_summary.get("error") != 0 or epistemic_summary.get("warning") != 0:
        issues.append("epistemic audit: strict gate requires zero errors and warnings")
    if epistemic_ledger.get("completion", {}).get("asserted") is not False:
        issues.append("epistemic ledger: Atlantis completion must remain unasserted")
    issues.extend(validate_western(ROOT, epistemic_ledger, epistemic_audit))

    plato_target = json.loads(
        (ROOT / "research" / "phase2" / "plato-target-freeze.json").read_text(
            encoding="utf-8"
        )
    )
    if plato_target.get("source", {}).get("commit") != (
        "790c84289edbdbe289dd7b752bfea29f0af4299d"
    ):
        issues.append("Plato target: unexpected PerseusDL commit")
    if plato_target.get("codingStatus") != (
        "target_frozen_ready_for_packet_generation"
    ):
        issues.append("Plato target: unexpected textual-pipeline status")
    expected_ranges = {"timaeus": "20d-26e", "critias": "108e-121c"}
    plato_source_root = ROOT / "sources" / "cache" / "perseus-plato-target"
    for work in plato_target.get("works", []):
        if work.get("targetRange") != expected_ranges.get(work.get("work")):
            issues.append(f"Plato target: unexpected range for {work.get('work')}")
        for edition in work.get("editions", []):
            source_path = plato_source_root / edition.get("path", "")
            if not source_path.exists():
                issues.append(f"Plato target: missing local source {edition.get('path')}")
            elif digest(source_path) != edition.get("fileSha256"):
                issues.append(f"Plato target: source hash mismatch {edition.get('path')}")
    target_groups = {
        anchor.get("groupId")
        for work in plato_target.get("works", [])
        for edition in work.get("editions", [])
        if edition.get("language") == "greek"
        for anchor in edition.get("relationAnchors", [])
        if str(anchor.get("groupId", "")).startswith("B")
    }
    expected_target_groups = {f"B{index:02d}_{name}" for index, name in [
        (1, "TRANSMISSION"), (2, "OUTER_GEOGRAPHY"),
        (3, "IMPERIAL_ASSAULT"), (4, "ATHENIAN_OUTCOME"),
        (5, "CATASTROPHE"), (6, "SUBMERGENCE_RESULT"),
        (7, "RING_CAPITAL"), (8, "NAVAL_CAPACITY"),
        (9, "ENGINEERED_PLAIN"), (10, "DECLINE_DELIBERATION"),
    ]}
    if target_groups != expected_target_groups:
        issues.append("Plato target: incomplete or unexpected relation-anchor groups")

    witness_path = ROOT / "research" / "phase2" / "textual-witness-freeze.json"
    witness_freeze = json.loads(witness_path.read_text(encoding="utf-8"))
    if witness_freeze.get("source", {}).get("commit") != (
        "91595f89e15b4d3000cd93efcf8990720c8be2b9"
    ):
        issues.append("Textual witnesses: unexpected PerseusDL commit")
    if witness_freeze.get("codingStatus") != (
        "witnesses_frozen_ready_for_packet_generation"
    ):
        issues.append("Textual witnesses: unexpected coding status")
    expected_witness_counts = {
        "namedFragments": 15,
        "namedWitnessBundles": 6,
        "purposiveControlFragments": 19,
        "seededRandomControls": 15,
        "seededRandomControlBundles": 6,
        "originFamilies": 7,
    }
    if witness_freeze.get("counts") != expected_witness_counts:
        issues.append("Textual witnesses: count or origin-family drift")
    witness_source_root = ROOT / "sources" / "cache" / "perseus-canonical-greekLit"
    for edition in witness_freeze.get("editionRegistry", []):
        for path_key, hash_key in [
            ("greekPath", "greekFileSha256"),
            ("englishPath", "englishFileSha256"),
        ]:
            source_path = witness_source_root / edition.get(path_key, "")
            if not source_path.exists():
                issues.append(f"Textual witnesses: missing source {edition.get(path_key)}")
            elif digest(source_path) != edition.get(hash_key):
                issues.append(f"Textual witnesses: source hash mismatch {edition.get(path_key)}")
    named_families = {
        unit.get("originFamilyId")
        for unit in witness_freeze.get("namedComparanda", [])
    }
    if len(named_families) != 4:
        issues.append("Textual witnesses: named passages must collapse to four origin families")

    protocol_path = ROOT / "research" / "phase2" / "textual-relation-protocol.json"
    relation_protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
    inputs = relation_protocol.get("inputs", {})
    if inputs.get("platoTargetSha256") != digest(
        ROOT / inputs.get("platoTarget", "missing")
    ):
        issues.append("Textual protocol: Plato target hash mismatch")
    if inputs.get("witnessFreezeSha256") != digest(
        ROOT / inputs.get("witnessFreeze", "missing")
    ):
        issues.append("Textual protocol: witness-freeze hash mismatch")
    protocol_core = {
        key: relation_protocol.get(key)
        for key in [
            "statusSchema", "scoreBearingGroups", "hardNegatives",
            "joinChecks", "orderChecks",
        ]
    }
    if relation_protocol.get("ontologySha256") != canonical_json_digest(protocol_core):
        issues.append("Textual protocol: ontology hash mismatch")
    if relation_protocol.get("packetStatus") != (
        "protocol_sealed_ready_for_packet_generation"
    ):
        issues.append("Textual protocol: unexpected packet-generation status")

    response_contract_path = (
        ROOT / "research" / "phase2" / "textual-coder-response-contract.json"
    )
    response_contract = json.loads(response_contract_path.read_text(encoding="utf-8"))
    contract_inputs = response_contract.get("inputs", {})
    if contract_inputs.get("protocolSha256") != digest(protocol_path):
        issues.append("Textual response contract: protocol hash mismatch")
    if contract_inputs.get("witnessFreezeSha256") != digest(witness_path):
        issues.append("Textual response contract: witness-freeze hash mismatch")
    if contract_inputs.get("ontologySha256") != relation_protocol.get("ontologySha256"):
        issues.append("Textual response contract: ontology hash mismatch")
    if set(response_contract.get("passSchemas", {})) != {
        "relation", "coreference", "temporal_causal"
    }:
        issues.append("Textual response contract: pass schema inventory drift")
    index_contract = response_contract.get("textIndexContract", {})
    if index_contract != {
        "normalization": "Unicode NFC before hashing, display, and indexing",
        "unit": "Unicode code point",
        "base": 0,
        "interval": "half-open [start,end)",
        "target": "the packet maskedText string",
        "quoteRule": "quote must equal maskedText[start:end] exactly",
        "byteOffsetsForbidden": True,
        "graphemeOffsetsForbidden": True,
    }:
        issues.append("Textual response contract: span convention drift")

    packet_path = ROOT / "research" / "phase2" / "textual-masked-packets.json"
    packets = json.loads(packet_path.read_text(encoding="utf-8"))
    packet_inputs = packets.get("inputs", {})
    if packet_inputs.get("witnessFreezeSha256") != digest(witness_path):
        issues.append("Textual packets: witness-freeze hash mismatch")
    if packet_inputs.get("protocolSha256") != digest(protocol_path):
        issues.append("Textual packets: protocol hash mismatch")
    if packet_inputs.get("responseContractSha256") != digest(response_contract_path):
        issues.append("Textual packets: response-contract hash mismatch")
    if packet_inputs.get("ontologySha256") != relation_protocol.get("ontologySha256"):
        issues.append("Textual packets: ontology hash mismatch")
    if packets.get("packetCounts") != {
        "coreference": 25,
        "relation": 49,
        "temporal_causal": 25,
    }:
        issues.append("Textual packets: unexpected pass inventory")
    packet_audit = packets.get("automaticLeakageAudit", {})
    if packet_audit.get("status") != "pass" or packet_audit.get("findingCount") != 0:
        issues.append("Textual packets: automatic fatal-leakage gate must pass")
    if packets.get("codingStatus") != (
        "metadata_masked_source_searchable_manual_review_pending"
    ):
        issues.append("Textual packets: coding must remain blocked for manual review")
    recognizability = packets.get("intrinsicRecognizability", {})
    if recognizability.get("canonicalGreekSourceSearchable") is not True:
        issues.append("Textual packets: intrinsic source searchability must be disclosed")
    if recognizability.get("packetsRetainingAtLeastFiveSourceTokens") != 99:
        issues.append("Textual packets: recognizability inventory drift")
    delivery = packets.get("deliveryPolicy", {})
    cohorts = delivery.get("coderCohorts", {})
    if set(cohorts) != {"relation", "coreference", "temporal_causal"}:
        issues.append("Textual packets: incomplete disjoint-cohort policy")
    if len(set(cohorts.values())) != 3 or not str(
        delivery.get("crossPassReuse", "")
    ).startswith("forbidden"):
        issues.append("Textual packets: cross-pass coder reuse is not forbidden")
    for coding_pass, pass_packets in packets.get("passes", {}).items():
        predicate_orders = {
            tuple(packet.get("candidatePredicateIds", []))
            for packet in pass_packets
        }
        if len(predicate_orders) != 1:
            issues.append(f"Textual packets: predicate-order leak in {coding_pass}")
        for packet in pass_packets:
            expected_packet_keys = {
                "schemaVersion", "ontologyHash", "packetId", "maskedText",
                "maskedTextSha256", "entities", "candidatePredicateIds",
                "pass", "gapPolicy", "requiredOutput",
            }
            if set(packet) != expected_packet_keys:
                issues.append(f"Textual packets: schema drift in {packet.get('packetId')}")
            packet_id = str(packet.get("packetId", ""))
            if not re.fullmatch(r"P-[0-9a-f]{24}", packet_id):
                issues.append(f"Textual packets: non-opaque packet ID {packet_id}")
            masked_text = str(packet.get("maskedText", ""))
            if unicodedata.normalize("NFC", masked_text) != masked_text:
                issues.append(f"Textual packets: masked text is not NFC {packet_id}")
            if hashlib.sha256(masked_text.encode("utf-8")).hexdigest() != packet.get(
                "maskedTextSha256"
            ):
                issues.append(f"Textual packets: visible-text hash mismatch {packet_id}")
            if packet.get("pass") != coding_pass:
                issues.append(f"Textual packets: pass mismatch {packet_id}")
            required_output = packet.get("requiredOutput", {})
            if required_output.get("contractSha256") != digest(response_contract_path):
                issues.append(f"Textual packets: response contract drift {packet_id}")
            schema_id = response_contract.get("passSchemas", {}).get(
                coding_pass, {}
            ).get("$id")
            if required_output.get("schemaId") != schema_id:
                issues.append(f"Textual packets: response schema drift {packet_id}")
            forbidden_visible = re.compile(
                r"(?i)(urn:cts|tlg\d{4}|perseus|\.xml\b|OF-TXT-|"
                r"witnessBundleId|originFamilyId|authorHoldoutId|sourcePath|"
                r"selectedAfterTargetKnown|\bB(?:0[1-9]|10)_[A-Z_]+)"
            )
            if forbidden_visible.search(masked_text):
                issues.append(f"Textual packets: hidden source field leaked in {packet_id}")
            mention_ids = [
                entity.get("localId") for entity in packet.get("entities", [])
            ]
            if len(mention_ids) != len(set(mention_ids)):
                issues.append(f"Textual packets: pre-solved coreference in {packet.get('packetId')}")
            if any(
                set(entity) != {"localId", "coarseType"}
                or entity.get("coarseType") != "UNKNOWN"
                for entity in packet.get("entities", [])
            ):
                issues.append(f"Textual packets: score-bearing entity type in {packet_id}")
            visible_pairs = re.findall(r"⟦(M\d{4});(L\d{4})⟧", masked_text)
            visible_mentions = [mention for mention, _ in visible_pairs]
            visible_aliases = [alias for _, alias in visible_pairs]
            if sorted(visible_mentions) != sorted(mention_ids):
                issues.append(f"Textual packets: mention inventory mismatch {packet_id}")
            if len(visible_aliases) != len(set(visible_aliases)):
                issues.append(f"Textual packets: automatic alias pre-solves coreference {packet_id}")

    all_public_packets = [
        packet
        for pass_packets in packets.get("passes", {}).values()
        for packet in pass_packets
    ]
    public_packet_ids = [packet.get("packetId") for packet in all_public_packets]
    if len(public_packet_ids) != len(set(public_packet_ids)):
        issues.append("Textual packets: duplicate opaque packet IDs")

    seal_path = ROOT / "research" / "phase2" / "textual-masked-packet-seal.json"
    seal = json.loads(seal_path.read_text(encoding="utf-8"))
    if stat.S_IMODE(seal_path.stat().st_mode) != 0o600:
        issues.append("Textual packet seal: permissions must be owner read/write only")
    if seal.get("publicPacketSha256") != canonical_json_digest(packets):
        issues.append("Textual packet seal: public packet hash mismatch")
    order_seed = str(seal.get("orderSeed", ""))
    order_seed_hash = hashlib.sha256(order_seed.encode("utf-8")).hexdigest()
    if order_seed_hash != packet_inputs.get("orderSeedSha256"):
        issues.append("Textual packet seal: master order-seed commitment mismatch")
    for coding_pass, pass_seed in seal.get("passOrderSeeds", {}).items():
        commitment = hashlib.sha256(str(pass_seed).encode("utf-8")).hexdigest()
        if commitment != packet_inputs.get("passOrderCommitments", {}).get(coding_pass):
            issues.append(f"Textual packet seal: pass-order commitment mismatch {coding_pass}")
    hidden_packets = seal.get("packets", [])
    hidden_ids = [packet.get("packetId") for packet in hidden_packets]
    if set(hidden_ids) != set(public_packet_ids) or len(hidden_ids) != len(public_packet_ids):
        issues.append("Textual packet seal: hidden/public inventory mismatch")
    public_by_id = {packet["packetId"]: packet for packet in all_public_packets}
    roles_by_pass: dict[str, list[str]] = {}
    for hidden in hidden_packets:
        public = public_by_id.get(hidden.get("packetId"), {})
        if hidden.get("maskedTextSha256") != public.get("maskedTextSha256"):
            issues.append(f"Textual packet seal: content mismatch {hidden.get('packetId')}")
        roles_by_pass.setdefault(str(hidden.get("pass")), []).extend(
            str(member.get("role")) for member in hidden.get("members", [])
        )
        if any(
            role not in {"named-comparandum", "purposive-control", "seeded-random-control"}
            for role in roles_by_pass[str(hidden.get("pass"))]
        ):
            issues.append(f"Textual packet seal: invalid role {hidden.get('packetId')}")
        if set(hidden.get("maskMap", {})) != {
            entity.get("localId") for entity in public.get("entities", [])
        }:
            issues.append(f"Textual packet seal: mask-map mismatch {hidden.get('packetId')}")
    relation_roles = roles_by_pass.get("relation", [])
    if relation_roles.count("named-comparandum") != 15:
        issues.append("Textual packet seal: named relation inventory drift")
    if relation_roles.count("seeded-random-control") != 15:
        issues.append("Textual packet seal: random relation inventory drift")
    if relation_roles.count("purposive-control") != 19:
        issues.append("Textual packet seal: purposive relation inventory drift")

    review = json.loads(
        (ROOT / "research" / "phase2" / "textual-packet-instrument-review.json").read_text(
            encoding="utf-8"
        )
    )
    review_inputs = review.get("inputs", {})
    review_bindings = {
        "generatorSha256": digest(ROOT / "scripts" / "generate_masked_textual_packets.py"),
        "protocolSha256": digest(protocol_path),
        "responseContractSha256": digest(response_contract_path),
        "responseValidatorSha256": digest(
            ROOT / "scripts" / "validate_textual_coder_output.py"
        ),
        "publicPacketsSha256": digest(packet_path),
        "hiddenSealSha256": digest(seal_path),
    }
    if review_inputs != review_bindings:
        issues.append("Textual packet review: input hash binding mismatch")
    if review.get("decision") != "fail-coding-ready":
        issues.append("Textual packet review: coding-ready gate must remain failed")
    if review.get("independentReview") is not False:
        issues.append("Textual packet review: same-model review cannot claim independence")
    blocking_ids = {
        finding.get("id") for finding in review.get("blockingFindings", [])
    }
    if not {
        "P0-MANUAL-SPAN-MAP", "P0-LEXEME-MORPHOLOGY",
        "P0-SOURCE-RETRIEVABILITY",
        "P1-RESIDUE-LEDGER", "P1-DELIVERY-SEALS",
        "P1-LENGTH-SENSITIVITY",
    }.issubset(blocking_ids):
        issues.append("Textual packet review: a required epistemic blocker is missing")
    if {"P0-OUTPUT-SCHEMA", "P1-SPAN-CONVENTION"} & blocking_ids:
        issues.append("Textual packet review: repaired technical blockers remain open")

    rinap_root = ROOT / "research" / "phase2"
    rinap_prereg_path = rinap_root / "oracc-rinap-relation-audit-preregistration.json"
    rinap_prereg = json.loads(rinap_prereg_path.read_text(encoding="utf-8"))
    rinap_seal = json.loads(
        (rinap_root / "oracc-rinap-relation-audit-preregistration-seal.json").read_text(encoding="utf-8")
    )
    for sealed in rinap_seal.get("files", []):
        sealed_path = ROOT / sealed.get("path", "missing")
        if not sealed_path.exists() or digest(sealed_path) != sealed.get("sha256"):
            issues.append(f"RINAP preregistration: sealed file drift {sealed.get('path')}")
    rinap_freeze_path = rinap_root / "oracc-rinap-corpus-freeze.json"
    rinap_freeze = json.loads(rinap_freeze_path.read_text(encoding="utf-8"))
    if rinap_freeze.get("protocolSha256") != digest(rinap_prereg_path):
        issues.append("RINAP corpus freeze: protocol hash mismatch")
    if rinap_freeze.get("coverage") != {
        "catalogueTextCount": 1037,
        "englishIndexedTextCount": 989,
        "failedProjectCount": 0,
        "projectCount": 5,
    }:
        issues.append("RINAP corpus freeze: denominator drift")
    rinap_scan_path = rinap_root / "oracc-rinap-relation-scan.json"
    rinap_scan = json.loads(rinap_scan_path.read_text(encoding="utf-8"))
    if rinap_scan.get("protocolSha256") != digest(rinap_prereg_path):
        issues.append("RINAP scan: protocol hash mismatch")
    if rinap_scan.get("corpusFreezeSha256") != digest(rinap_freeze_path):
        issues.append("RINAP scan: corpus-freeze hash mismatch")
    if rinap_scan.get("status") != "primary_machine_scan_frozen_manual_review_pending":
        issues.append("RINAP scan: stage-local status drift")
    rinap_packets_path = rinap_root / "oracc-rinap-review-packets.json"
    rinap_review_packets = json.loads(rinap_packets_path.read_text(encoding="utf-8"))
    if rinap_review_packets.get("scanSha256") != digest(rinap_scan_path):
        issues.append("RINAP review packets: scan hash mismatch")
    if rinap_review_packets.get("packetCount") != 168 or rinap_review_packets.get("failureCount") != 0:
        issues.append("RINAP review packets: coverage drift")
    rinap_result = json.loads(
        (rinap_root / "oracc-rinap-relation-audit.json").read_text(encoding="utf-8")
    )
    expected_rinap_inputs = {
        "preregistration": {"path": str(rinap_prereg_path.relative_to(ROOT)), "sha256": digest(rinap_prereg_path)},
        "preregistrationSeal": "research/phase2/oracc-rinap-relation-audit-preregistration-seal.json",
        "corpusFreeze": {"path": str(rinap_freeze_path.relative_to(ROOT)), "sha256": digest(rinap_freeze_path)},
        "machineScan": {"path": str(rinap_scan_path.relative_to(ROOT)), "sha256": digest(rinap_scan_path)},
        "reviewPackets": rinap_result.get("inputs", {}).get("reviewPackets"),
    }
    expected_rinap_inputs["reviewPackets"] = {
        **expected_rinap_inputs["reviewPackets"],
        "path": str(rinap_packets_path.relative_to(ROOT)),
        "sha256": digest(rinap_packets_path),
    }
    if rinap_result.get("inputs") != expected_rinap_inputs:
        issues.append("RINAP final audit: input hash chain mismatch")
    rinap_review = rinap_result.get("translationTypedJoinReview", {})
    if rinap_review.get("status") != "complete_for_31_five_family_unions_and_named_comparators_translation_only":
        issues.append("RINAP final audit: translation-review status drift")
    if rinap_review.get("sourceLanguageReview") != "absent":
        issues.append("RINAP final audit: source-language absence must remain explicit")
    if rinap_review.get("fiveFamilyDocumentUnionCount") != 31 or rinap_review.get("strictJoinedDossierCount") != 0:
        issues.append("RINAP final audit: typed-join result drift")
    rinap_claim = next(
        (item for item in epistemic_audit.get("claimResults", []) if item.get("claimId") == "claim-rinap-frozen-scan-lacks-strict-dossier"),
        {},
    )
    if rinap_claim.get("silenceDiagnostics", {}).get("denominator", {}).get("accounted") is not True:
        issues.append("RINAP epistemic claim: denominator is not fully accounted")
    if rinap_claim.get("silenceDiagnostics", {}).get("controls", {}).get("passed") is not True:
        issues.append("RINAP epistemic claim: recovery controls did not pass")

    greek_review_path = rinap_root / "qualified-greek-review-packets.json"
    greek_review_packets = json.loads(greek_review_path.read_text(encoding="utf-8"))
    if greek_review_packets.get("status") != "qualified_review_input_not_coder_delivery":
        issues.append("Qualified Greek review: reviewer-only status drift")
    if greek_review_packets.get("packetCount") != 49:
        issues.append("Qualified Greek review: packet inventory drift")
    expected_greek_inputs = {
        "witnessFreezeSha256": digest(witness_path),
        "protocolSha256": digest(protocol_path),
        "packetAssemblySha256": digest(packet_path),
        "hiddenSealSha256": digest(seal_path),
    }
    if greek_review_packets.get("inputs") != expected_greek_inputs:
        issues.append("Qualified Greek review: input hash binding mismatch")
    hidden_review_keys = {
        "sourceId", "source", "author", "work", "citation", "role", "selector",
        "target", "group", "sourceTextId", "sourceUnitId", "corpus",
    }
    if forbidden_key_hits(greek_review_packets, hidden_review_keys):
        issues.append("Qualified Greek review: hidden source or score key leaked")
    review_packet_ids: list[str] = []
    occurrence_count = 0
    residue_diagnostic_count = 0
    for review_packet in greek_review_packets.get("packets", []):
        review_packet_ids.append(str(review_packet.get("packetId")))
        original = str(review_packet.get("originalText", ""))
        if unicodedata.normalize("NFC", original) != original:
            issues.append(f"Qualified Greek review: non-NFC original {review_packet.get('packetId')}")
        if hashlib.sha256(original.encode("utf-8")).hexdigest() != review_packet.get("originalTextSha256"):
            issues.append(f"Qualified Greek review: original hash mismatch {review_packet.get('packetId')}")
        mention_ids: list[str] = []
        for occurrence in review_packet.get("occurrences", []):
            occurrence_count += 1
            mention_ids.append(str(occurrence.get("mentionId")))
            span = occurrence.get("sourceSpan", {})
            start, end = span.get("start"), span.get("end")
            if not isinstance(start, int) or not isinstance(end, int) or not (0 <= start < end <= len(original)):
                issues.append(f"Qualified Greek review: invalid source span {review_packet.get('packetId')}")
            elif span.get("quote") != original[start:end] or occurrence.get("surface") != original[start:end]:
                issues.append(f"Qualified Greek review: source quote mismatch {review_packet.get('packetId')}")
        if len(mention_ids) != len(set(mention_ids)):
            issues.append(f"Qualified Greek review: duplicate mention ID {review_packet.get('packetId')}")
        residue_diagnostic_count += len(review_packet.get("automaticResidueDiagnostics", []))
    if len(review_packet_ids) != len(set(review_packet_ids)) or occurrence_count != 1035:
        issues.append("Qualified Greek review: packet or occurrence inventory drift")
    if residue_diagnostic_count != 17:
        issues.append("Qualified Greek review: atomic residue-diagnostic inventory drift")

    ew0107 = json.loads((rinap_root / "spartel-ew0107-raw-aoi-audit.json").read_text(encoding="utf-8"))
    ew_result = ew0107.get("aoiResult", {})
    ew_summit = ew0107.get("publishedSummitResult", {})
    ew_validation = ew0107.get("validation", {})
    summit_path = rinap_root / "spartel-published-summit-geometry.json"
    summit_geometry = json.loads(summit_path.read_text(encoding="utf-8"))
    noaa_inventory = json.loads((rinap_root / "spartel-noaa-survey-inventory.json").read_text(encoding="utf-8"))
    if ew0107.get("status") != "supported_partial_transect_raw_vertical_datum_unresolved":
        issues.append("EW0107 audit: status drift")
    if ew_result.get("surveyPingsWithPositiveBeamCentersInside") != 355 or ew_result.get("aoiCenterIsPublishedSummitProxy") is not False:
        issues.append("EW0107 audit: AOI coverage or geometry-identity drift")
    if ew0107.get("inputs", {}).get("publishedSummitGeometry", {}).get("sha256") != digest(summit_path):
        issues.append("EW0107 audit: published-summit geometry hash drift")
    if summit_geometry.get("result", {}).get("priorResearchAoiCenterIsSummitProxy") is not False:
        issues.append("Spartel summit geometry: AOI centre promoted to summit")
    if ew_summit.get("surveyBeamCentersInsideRobustCoverageEnvelope") != 0 or ew_summit.get("summitEnvelopeSampled") is not False:
        issues.append("EW0107 audit: published-summit coverage decision drift")
    if ew_summit.get("distanceFromNearestBeamToRobustEnvelopeM", 0) <= 0:
        issues.append("EW0107 audit: nearest beam no longer clears summit envelope")
    if noaa_inventory.get("surveyInventory", [{}])[0].get("surveyId") != "EW0107" or noaa_inventory.get("controls", {}).get("passed") is not True:
        issues.append("NOAA Spartel inventory: denominator or control drift")
    if ew_validation.get("meanKeelSoundVelocityDraftTideRecordCount") != 0 or ew_validation.get(
        "soundVelocityProfileRecordCount"
    ) != 0:
        issues.append("EW0107 audit: unresolved vertical-processing gate drift")
    issues.extend(validate_so175(ROOT, digest))
    access_refresh = json.loads((rinap_root / "lawful-public-access-refresh-2026-08-23.json").read_text(encoding="utf-8"))
    decisions = access_refresh.get("decisions", {})
    if decisions.get("exactSpartelSummitResolved") is not False or decisions.get(
        "atlantisEstablished"
    ) is not False:
        issues.append("Public-access refresh: unsupported promotion")
    akkadian_source = json.loads((rinap_root / "qualified-akkadian-source-packets.json").read_text(encoding="utf-8"))
    if akkadian_source.get("status") != "qualified_review_input_not_reviewed" or akkadian_source.get(
        "packetCount"
    ) != 6:
        issues.append("Qualified Akkadian review: prepared-input status drift")

    expansion = json.loads(
        (rinap_root / "oracc-expansion-universe-freeze.json").read_text(encoding="utf-8")
    )
    if expansion.get("status") != "corpus_universe_frozen_relation_search_not_started":
        issues.append("ORACC expansion freeze: status drift")
    if expansion.get("relationSearchStarted") is not False:
        issues.append("ORACC expansion freeze: relation search must remain unstarted")
    if expansion.get("rawTotals") != {
        "archiveCount": 10, "catalogue": 3860, "catalogueOnly": 666,
        "corpus": 3194, "atf": 3194, "lemma": 3159, "trEn": 2234,
    }:
        issues.append("ORACC expansion freeze: raw denominator drift")
    primary_expansion = expansion.get("preregisteredUniverses", {}).get("compositionPrimary", {})
    if len(primary_expansion.get("blocks", [])) != 7 or primary_expansion.get(
        "mechanicalTotalsNotIndependentEvidenceCounts"
    ) != {"corpus": 2468, "lemma": 2447, "trEn": 2052}:
        issues.append("ORACC expansion freeze: primary lineage-block universe drift")
    sensitivity_expansion = expansion.get("preregisteredUniverses", {}).get("physicalWitnessSensitivity", {})
    if sensitivity_expansion.get("mechanicalTotalsNotIndependentEvidenceCounts") != {
        "corpus": 2696, "lemma": 2666, "trEn": 2136,
    }:
        issues.append("ORACC expansion freeze: witness-sensitivity universe drift")
    if expansion.get("validation", {}).get("lastResult") != "pass":
        issues.append("ORACC expansion freeze: last metadata-only validation did not pass")

    frontier = json.loads(
        (ROOT / "spatial" / "phase2" / "frontier-aoi-controls.geojson").read_text(
            encoding="utf-8"
        )
    )
    feature_ids = [feature["id"] for feature in frontier["features"]]
    if len(feature_ids) != len(set(feature_ids)):
        issues.append("phase-two GeoJSON: duplicate feature IDs")
    for feature in frontier["features"]:
        properties = feature["properties"]
        if properties.get("fieldwork_authorized") is not False:
            issues.append(f"{feature['id']}: fieldwork authorization must be false")
        if not properties.get("source"):
            issues.append(f"{feature['id']}: missing source")
        if not properties.get("googleMapsLink", "").startswith(
            "https://www.google.com/maps/@"
        ):
            issues.append(f"{feature['id']}: missing clickable Google Maps link")

    manifest_path = ROOT / "research" / "phase2" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest["goalStatus"] != "active" or manifest["goalComplete"] is not False:
        issues.append("phase-two manifest: goal must remain active and incomplete")
    for artifact in manifest["artifacts"]:
        path = ROOT / artifact["path"]
        if not path.exists():
            issues.append(f"phase-two manifest: missing {artifact['path']}")
        elif digest(path) != artifact["sha256"]:
            issues.append(f"phase-two manifest: hash mismatch {artifact['path']}")

    result = {
        "schemaVersion": "3.0",
        "validatedAt": date.today().isoformat(),
        "artifactCount": len(files),
        "jsonArtifactCount": len(json_files),
        "phase2FeatureCount": len(frontier["features"]),
        "goalStatus": case["goal"]["status"],
        "goalComplete": case["goal"]["completion"],
        "spatialEvidencePolicy": (
            "Declared coordinates, map links, points, and AOIs are intentional "
            "public research evidence. Every phase-two feature exposes a clickable "
            "Google Maps link and explicitly denies fieldwork authorization."
        ),
        "claimBoundary": (
            "Validation checks syntax, links, hashes, line limits, public spatial "
            "metadata, active-goal state, and a hash-bound strict epistemic gate. "
            "It does not prove Atlantis."
        ),
        "status": "pass" if not issues else "fail",
        "issues": issues,
    }
    OUTPUT.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(OUTPUT)
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
