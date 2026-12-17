from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "research/phase2/qualified-greek-review-schema.json"
PACKETS = ROOT / "research/phase2/qualified-greek-review-packets.json"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_span(span: dict[str, Any], text: str, path: str, issues: list[str]) -> None:
    start = span.get("start")
    end = span.get("end")
    quote = span.get("quote")
    if not isinstance(start, int) or not isinstance(end, int) or not (0 <= start < end <= len(text)):
        issues.append(f"{path}: invalid code-point span")
    elif quote != text[start:end]:
        issues.append(f"{path}: quote does not equal originalText[start:end]")


def validate_schema(
    value: Any,
    rule: dict[str, Any],
    root: dict[str, Any],
    path: str,
    issues: list[str],
) -> None:
    """Evaluate the deliberately small JSON-Schema subset used by this contract."""
    if "$ref" in rule:
        target = root
        for part in rule["$ref"].removeprefix("#/").split("/"):
            target = target[part]
        validate_schema(value, target, root, path, issues)
        return
    if "const" in rule and value != rule["const"]:
        issues.append(f"{path}: value does not match const")
    if "enum" in rule and value not in rule["enum"]:
        issues.append(f"{path}: value is outside enum")
    expected_type = rule.get("type")
    type_matches = {
        "object": isinstance(value, dict),
        "array": isinstance(value, list),
        "string": isinstance(value, str),
        "integer": isinstance(value, int) and not isinstance(value, bool),
        "boolean": isinstance(value, bool),
    }
    if expected_type and not type_matches.get(expected_type, False):
        issues.append(f"{path}: expected {expected_type}")
        return
    if isinstance(value, str):
        if len(value) < rule.get("minLength", 0):
            issues.append(f"{path}: shorter than minLength")
        if "pattern" in rule and re.fullmatch(rule["pattern"], value) is None:
            issues.append(f"{path}: does not match pattern")
    if isinstance(value, int) and not isinstance(value, bool):
        if "minimum" in rule and value < rule["minimum"]:
            issues.append(f"{path}: below minimum")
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


def validate(review: dict[str, Any], packet_file: dict[str, Any], packet_path: Path) -> list[str]:
    """Validate structure and references without judging the philology."""

    schema = load(SCHEMA)
    issues: list[str] = []
    validate_schema(review, schema, schema, "$", issues)

    expected = {item["packetId"]: item for item in packet_file["packets"]}
    supplied = review.get("packetReviews", [])
    supplied_ids = [item.get("packetId") for item in supplied if isinstance(item, dict)]
    if len(supplied_ids) != len(set(supplied_ids)):
        issues.append("packetReviews: duplicate packetId")
    if set(supplied_ids) != set(expected):
        issues.append("packetReviews: inventory does not match the frozen 49-packet review file")
    if review.get("inputs", {}).get("reviewOccurrenceFileSha256") != digest(packet_path):
        issues.append("inputs.reviewOccurrenceFileSha256: does not match review packet file")

    for index, item in enumerate(supplied):
        if not isinstance(item, dict) or item.get("packetId") not in expected:
            continue
        packet = expected[item["packetId"]]
        text = packet["originalText"]
        if unicodedata.normalize("NFC", text) != text:
            issues.append(f"packetReviews[{index}]: original text is not NFC")
        for field in ("identitySpans", "residues"):
            for span_index, span in enumerate(item.get(field, [])):
                validate_span(span, text, f"packetReviews[{index}].{field}[{span_index}]", issues)
        expected_mentions = {entry["mentionId"] for entry in packet["occurrences"]}
        supplied_mentions = {entry.get("mentionId") for entry in item.get("occurrences", [])}
        if expected_mentions != supplied_mentions:
            issues.append(f"packetReviews[{index}].occurrences: mention inventory mismatch")
        for occurrence_index, occurrence in enumerate(item.get("occurrences", [])):
            expected_occurrence = next(
                (
                    entry
                    for entry in packet["occurrences"]
                    if entry["mentionId"] == occurrence.get("mentionId")
                ),
                None,
            )
            validate_span(
                occurrence.get("sourceSpan", {}),
                text,
                f"packetReviews[{index}].occurrences[{occurrence_index}].sourceSpan",
                issues,
            )
            if expected_occurrence and occurrence.get("sourceSpan") != expected_occurrence.get("sourceSpan"):
                issues.append(
                    f"packetReviews[{index}].occurrences[{occurrence_index}].sourceSpan: "
                    "does not match the frozen automatic occurrence"
                )
    return issues


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--packets", type=Path, default=PACKETS)
    args = parser.parse_args()
    review = load(args.input)
    packet_file = load(args.packets)
    issues = validate(review, packet_file, args.packets)
    output = {
        "status": "pass" if not issues else "fail",
        "issues": issues,
        "reviewSha256": digest(args.input),
        "packetFileSha256": digest(args.packets),
        "claimBoundary": "Validation proves contract compliance, not philological correctness or a historical hypothesis.",
    }
    print(json.dumps(output, ensure_ascii=False, indent=2))
    raise SystemExit(0 if not issues else 1)


if __name__ == "__main__":
    main()
