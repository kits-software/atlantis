from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PHASE2 = ROOT / "research/phase2"
SCHEMA = PHASE2 / "qualified-akkadian-review-schema.json"
SOURCE = PHASE2 / "qualified-akkadian-source-packets.json"
TRANSLATION = PHASE2 / "qualified-akkadian-translation-packets.json"
LINEAGE = PHASE2 / "qualified-akkadian-lineage-cards.json"
CONTROL_KEY = PHASE2 / "qualified-akkadian-lineage-control-key.json"
AUDIT = PHASE2 / "oracc-rinap-relation-audit.json"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def digest_text(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def normalized(value: str) -> str:
    return unicodedata.normalize("NFC", " ".join(value.split()))


def parse_time(value: Any, path: str, issues: list[str]) -> datetime | None:
    if not isinstance(value, str):
        issues.append(f"{path}: expected date-time string")
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        issues.append(f"{path}: invalid date-time")
        return None


def validate_schema(
    value: Any,
    rule: dict[str, Any],
    root: dict[str, Any],
    path: str,
    issues: list[str],
) -> None:
    if "$ref" in rule:
        target = root
        for part in rule["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        validate_schema(value, target, root, path, issues)
        return
    if "oneOf" in rule:
        alternatives = []
        for child in rule["oneOf"]:
            child_issues: list[str] = []
            validate_schema(value, child, root, path, child_issues)
            alternatives.append(child_issues)
        passed = [candidate for candidate in alternatives if not candidate]
        if len(passed) != 1:
            issues.append(f"{path}: must match exactly one response-stage schema")
            if not passed:
                issues.extend(min(alternatives, key=len)[:8])
        return
    if "const" in rule and value != rule["const"]:
        issues.append(f"{path}: value does not match const")
    if "enum" in rule and value not in rule["enum"]:
        issues.append(f"{path}: value is outside enum")
    expected = rule.get("type")
    matches = {
        "object": isinstance(value, dict),
        "array": isinstance(value, list),
        "string": isinstance(value, str),
        "integer": isinstance(value, int) and not isinstance(value, bool),
        "boolean": isinstance(value, bool),
    }
    if expected and not matches.get(expected, False):
        issues.append(f"{path}: expected {expected}")
        return
    if isinstance(value, str):
        if len(value) < rule.get("minLength", 0):
            issues.append(f"{path}: shorter than minLength")
        if "pattern" in rule and re.fullmatch(rule["pattern"], value) is None:
            issues.append(f"{path}: does not match pattern")
        if rule.get("format") == "date-time":
            parse_time(value, path, issues)
    if isinstance(value, dict):
        for key in rule.get("required", []):
            if key not in value:
                issues.append(f"{path}: missing required field {key}")
        properties = rule.get("properties", {})
        if rule.get("additionalProperties") is False:
            for key in value.keys() - properties.keys():
                issues.append(f"{path}: unexpected field {key}")
        for key, child in properties.items():
            if key in value:
                validate_schema(value[key], child, root, f"{path}.{key}", issues)
    if isinstance(value, list):
        if len(value) < rule.get("minItems", 0):
            issues.append(f"{path}: fewer than minItems")
        if "maxItems" in rule and len(value) > rule["maxItems"]:
            issues.append(f"{path}: more than maxItems")
        if "items" in rule:
            for index, item in enumerate(value):
                validate_schema(item, rule["items"], root, f"{path}[{index}]", issues)


def validate_artifacts() -> list[str]:
    issues: list[str] = []
    source = load(SOURCE)
    translation = load(TRANSLATION)
    lineage = load(LINEAGE)
    key = load(CONTROL_KEY)
    audit = load(AUDIT)
    source_ids = [item.get("packetId") for item in source.get("packets", [])]
    translation_ids = [item.get("packetId") for item in translation.get("packets", [])]
    lineage_ids = [item.get("packetId") for item in lineage.get("cards", [])]
    expected_qids = {item["textId"] for item in audit["teiVerification"]}
    if len(source_ids) != 6 or len(set(source_ids)) != 6:
        issues.append("source packets: expected six unique packet IDs")
    if source_ids != sorted(source_ids):
        issues.append("source packets: deterministic opaque order drift")
    if set(source_ids) != set(translation_ids) or set(source_ids) != set(lineage_ids):
        issues.append("staged packet files: opaque inventory mismatch")
    if translation.get("inputs", {}).get("sourceOnlyPacketFileSha256") != digest(SOURCE):
        issues.append("translation packets: source-only hash chain mismatch")
    if lineage.get("inputs", {}).get("translationPacketFileSha256") != digest(TRANSLATION):
        issues.append("lineage cards: translation hash chain mismatch")
    if lineage.get("controlKeySha256Commitment") != digest(CONTROL_KEY):
        issues.append("lineage controls: hidden-key commitment mismatch")
    if {item.get("oraccTextId") for item in lineage.get("cards", [])} != expected_qids:
        issues.append("lineage cards: QID inventory drift")
    verified = {item["textId"]: item for item in audit["teiVerification"]}
    for card in lineage.get("cards", []):
        source_record = verified.get(card.get("oraccTextId"))
        if source_record is None or card.get("officialTeiSha256") != source_record["sha256"]:
            issues.append(f"lineage card {card.get('packetId')}: official TEI hash drift")

    forbidden_keys = {"publishedTranslationBlocks", "oraccTextId", "designation", "ruler", "officialTeiUrl"}
    for packet in source.get("packets", []):
        if forbidden_keys & packet.keys():
            issues.append(f"source packet {packet.get('packetId')}: later-stage field leaked")
        lines = packet.get("sourceLines", [])
        line_ids = [line.get("lineId") for line in lines]
        if len(line_ids) != len(set(line_ids)):
            issues.append(f"source packet {packet.get('packetId')}: duplicate line ID")
        expected_lines: list[str] = []
        for segment in packet.get("sourceSegments", []):
            expected_lines.extend(segment.get("lineIds", []))
        if expected_lines != line_ids:
            issues.append(f"source packet {packet.get('packetId')}: segment/line order mismatch")
        for line in lines:
            text = line.get("transliteration", "")
            tokens = [event.get("surface") for event in line.get("events", []) if event.get("kind") == "token"]
            if text != " ".join(tokens):
                issues.append(f"source packet {packet.get('packetId')} {line.get('lineId')}: event text drift")
            if unicodedata.normalize("NFC", text) != text or line.get("lineSha256") != digest_text(text):
                issues.append(f"source packet {packet.get('packetId')} {line.get('lineId')}: normalization/hash drift")
            for event in line.get("events", []):
                if str(event.get("sentenceUnitId", "")).startswith("Q"):
                    issues.append(f"source packet {packet.get('packetId')}: source sentence ID leaked")
    for packet in translation.get("packets", []):
        block_ids = []
        for block in packet.get("publishedTranslationBlocks", []):
            block_ids.append(block.get("blockId"))
            text = block.get("publishedEnglish", "")
            if unicodedata.normalize("NFC", text) != text or block.get("blockSha256") != digest_text(text):
                issues.append(f"translation packet {packet.get('packetId')}: normalization/hash drift")
        if len(block_ids) != len(set(block_ids)):
            issues.append(f"translation packet {packet.get('packetId')}: duplicate block ID")

    by_qid = {item["oraccTextId"]: item for item in lineage.get("cards", [])}
    q333 = next((item for item in source["packets"] if item["packetId"] == by_qid["Q003333"]["packetId"]), None)
    if q333 is None or not q333["sourceLines"][-1]["transliteration"].endswith("a-šab-šu₂ iq-bi"):
        issues.append("boundary fixture: Q003333 must end at ii 9a before ia-a-ti")
    q4028 = next(item for item in source["packets"] if item["packetId"] == by_qid["Q004028"]["packetId"])
    if [item["role"] for item in q4028["sourceSegments"]] != ["review_unit", "adjacent_unit", "adjacent_unit"]:
        issues.append("boundary fixture: Q004028 semantic units are not separated")
    if by_qid["Q003702"].get("citation") != "vi 10-41":
        issues.append("boundary fixture: Q003702 must end before vi 42")
    if by_qid["Q006555"].get("citation") != "vi 22-42":
        issues.append("boundary fixture: Q006555 must include the complete unit through vi 42")
    control_ids = [item.get("controlId") for item in lineage.get("controlPairs", [])]
    key_ids = [item.get("controlId") for item in key.get("controls", [])]
    if len(control_ids) != 2 or set(control_ids) != set(key_ids):
        issues.append("lineage controls: expected two committed opaque controls")
    return issues


def packet_maps() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    source = {item["packetId"]: item for item in load(SOURCE)["packets"]}
    translation = {item["packetId"]: item for item in load(TRANSLATION)["packets"]}
    lineage = {item["packetId"]: item for item in load(LINEAGE)["cards"]}
    return source, translation, lineage


def exact_inventory(values: list[Any], field: str, expected: set[str], path: str, issues: list[str]) -> None:
    supplied = [item.get(field) for item in values if isinstance(item, dict)]
    if len(supplied) != len(set(supplied)):
        issues.append(f"{path}: duplicate {field}")
    if set(supplied) != expected:
        issues.append(f"{path}: frozen inventory mismatch")


def validate_lock(record: dict[str, Any], own_hash: str, completed: Any, path: str, issues: list[str]) -> None:
    hashes = record.get("responseSha256s", [])
    if len(set(hashes)) != 2 or own_hash not in hashes:
        issues.append(f"{path}: must contain two distinct hashes including the reviewer's prior response")
    locked = parse_time(record.get("lockedAt"), f"{path}.lockedAt", issues)
    released = parse_time(record.get("nextFileReleasedAt"), f"{path}.nextFileReleasedAt", issues)
    finished = parse_time(completed, "$.completedAt", issues)
    if locked and released and finished and not (locked <= released <= finished):
        issues.append(f"{path}: lock, release, and completion timestamps are out of order")


def validate_review(review: dict[str, Any], prior_path: Path | None) -> list[str]:
    issues: list[str] = []
    schema = load(SCHEMA)
    validate_schema(review, schema, schema, "$", issues)
    source, translation, lineage = packet_maps()
    expected = set(source)
    stage = review.get("stage")
    if stage == "source_linguistic":
        if review.get("inputs", {}).get("sourceOnlyPacketFileSha256") != digest(SOURCE):
            issues.append("inputs.sourceOnlyPacketFileSha256: hash mismatch")
        reviews = review.get("packetReviews", [])
        exact_inventory(reviews, "packetId", expected, "packetReviews", issues)
        for index, item in enumerate(reviews):
            packet = source.get(item.get("packetId"))
            if packet is None:
                continue
            clauses = item.get("clauses", [])
            if item.get("decision") == "reviewed" and not clauses:
                issues.append(f"packetReviews[{index}]: reviewed packet needs at least one clause")
            if item.get("decision") == "reviewed" and item.get("abstentionReason"):
                issues.append(f"packetReviews[{index}]: reviewed packet cannot have abstention reason")
            if item.get("decision") == "abstain" and len(item.get("abstentionReason", "")) < 20:
                issues.append(f"packetReviews[{index}]: abstention needs a substantive reason")
            lines = {line["lineId"]: line["transliteration"] for line in packet["sourceLines"]}
            clause_ids = [clause.get("clauseId") for clause in clauses]
            if len(clause_ids) != len(set(clause_ids)):
                issues.append(f"packetReviews[{index}]: duplicate clause ID")
            for clause_index, clause in enumerate(clauses):
                line_ids = clause.get("evidenceLineIds", [])
                if any(line_id not in lines for line_id in line_ids):
                    issues.append(f"packetReviews[{index}].clauses[{clause_index}]: unknown line ID")
                    continue
                envelope = normalized(" ".join(lines[line_id] for line_id in line_ids))
                quote = clause.get("sourceQuote", "")
                if unicodedata.normalize("NFC", quote) != quote or normalized(quote) not in envelope:
                    issues.append(f"packetReviews[{index}].clauses[{clause_index}]: quote is not in evidence lines")
    elif stage in {"translation_comparison", "lineage"}:
        if prior_path is None:
            issues.append("a hash-locked prior response is required for this stage")
            return issues
        prior = load(prior_path)
        prior_hash = digest(prior_path)
        if prior.get("reviewerId") != review.get("reviewerId"):
            issues.append("reviewerId: does not match prior response")
        if stage == "translation_comparison":
            if prior.get("stage") != "source_linguistic":
                issues.append("prior response: translation comparison requires source-linguistic stage")
            inputs = review.get("inputs", {})
            if inputs.get("translationPacketFileSha256") != digest(TRANSLATION):
                issues.append("inputs.translationPacketFileSha256: hash mismatch")
            if inputs.get("ownSourceResponseSha256") != prior_hash:
                issues.append("inputs.ownSourceResponseSha256: prior response hash mismatch")
            exact_inventory(review.get("packetReviews", []), "packetId", expected, "packetReviews", issues)
            validate_lock(review.get("sourceLockRecord", {}), prior_hash, review.get("completedAt"), "sourceLockRecord", issues)
            for index, item in enumerate(review.get("packetReviews", [])):
                packet_id = item.get("packetId")
                line_ids = {line["lineId"] for line in source.get(packet_id, {}).get("sourceLines", [])}
                block_ids = {block["blockId"] for block in translation.get(packet_id, {}).get("publishedTranslationBlocks", [])}
                if item.get("revisesLockedSourceJudgment") and len(item.get("revisionExplanation", "")) < 20:
                    issues.append(f"packetReviews[{index}]: revision requires a substantive explanation")
                for diff_index, difference in enumerate(item.get("differences", [])):
                    if not set(difference.get("evidenceLineIds", [])) <= line_ids:
                        issues.append(f"packetReviews[{index}].differences[{diff_index}]: unknown source line")
                    if not set(difference.get("blockIds", [])) <= block_ids:
                        issues.append(f"packetReviews[{index}].differences[{diff_index}]: unknown translation block")
        else:
            if prior.get("stage") != "translation_comparison":
                issues.append("prior response: lineage stage requires translation-comparison stage")
            inputs = review.get("inputs", {})
            if inputs.get("lineageCardFileSha256") != digest(LINEAGE):
                issues.append("inputs.lineageCardFileSha256: hash mismatch")
            if inputs.get("ownTranslationResponseSha256") != prior_hash:
                issues.append("inputs.ownTranslationResponseSha256: prior response hash mismatch")
            exact_inventory(review.get("lineageReviews", []), "packetId", expected, "lineageReviews", issues)
            validate_lock(review.get("translationLockRecord", {}), prior_hash, review.get("completedAt"), "translationLockRecord", issues)
            ordered = sorted(expected)
            expected_pairs = {
                (a, b) for index, a in enumerate(ordered) for b in ordered[index + 1 :]
            }
            supplied_pairs = []
            for item in review.get("pairwiseReviews", []):
                supplied_pairs.append(tuple(sorted((item.get("packetIdA"), item.get("packetIdB")))))
            if len(supplied_pairs) != len(set(supplied_pairs)) or set(supplied_pairs) != expected_pairs:
                issues.append("pairwiseReviews: must contain each of the 15 unordered packet pairs exactly once")
            control_ids = {item["controlId"] for item in load(LINEAGE)["controlPairs"]}
            exact_inventory(review.get("controlReviews", []), "controlId", control_ids, "controlReviews", issues)
    else:
        issues.append("stage: unknown response stage")
    return issues


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path)
    parser.add_argument("--prior-response", type=Path)
    args = parser.parse_args()
    issues = validate_artifacts()
    if args.input:
        issues.extend(validate_review(load(args.input), args.prior_response))
    output = {"status": "pass" if not issues else "fail", "issues": issues}
    print(json.dumps(output, indent=2, ensure_ascii=False))
    raise SystemExit(0 if not issues else 1)


if __name__ == "__main__":
    main()
