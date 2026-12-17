from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import unicodedata
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
CONTRACT_PATH = ROOT / "research/phase2/textual-coder-response-contract.json"
PACKETS_PATH = ROOT / "research/phase2/textual-masked-packets.json"
ID_PATTERNS = {
    "packet": re.compile(r"P-[0-9a-f]{24}\Z"),
    "mention": re.compile(r"M[0-9]{4}\Z"),
    "relation": re.compile(r"R[0-9]{4}\Z"),
    "cluster": re.compile(r"C[0-9]{4}\Z"),
    "event": re.compile(r"E[0-9]{4}\Z"),
    "edge": re.compile(r"EEDGE[0-9]{4}\Z"),
}


class ResponseValidationError(ValueError):
    pass


def canonical_digest(value: Any) -> str:
    payload = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def fail(path: str, message: str) -> None:
    raise ResponseValidationError(f"{path}: {message}")


def require_exact_keys(value: Any, expected: set[str], path: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        fail(path, "must be an object")
    actual = set(value)
    if actual != expected:
        missing = sorted(expected - actual)
        extra = sorted(actual - expected)
        fail(path, f"key mismatch; missing={missing}, extra={extra}")
    return value


def require_string(value: Any, path: str, *, nonempty: bool = False) -> str:
    if not isinstance(value, str):
        fail(path, "must be a string")
    if nonempty and not value.strip():
        fail(path, "must not be empty")
    return value


def require_number(value: Any, path: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        fail(path, "must be a number")
    result = float(value)
    if not math.isfinite(result) or not 0 <= result <= 1:
        fail(path, "must be finite and within [0,1]")
    return result


def require_enum(value: Any, choices: list[Any], path: str) -> Any:
    if value not in choices:
        fail(path, f"must be one of {choices}")
    return value


def require_id(value: Any, kind: str, path: str) -> str:
    identifier = require_string(value, path)
    if not ID_PATTERNS[kind].fullmatch(identifier):
        fail(path, f"invalid {kind} ID")
    return identifier


def require_unique_ids(values: list[dict[str, Any]], field: str, path: str) -> set[str]:
    identifiers = [require_string(value.get(field), f"{path}[].{field}") for value in values]
    if len(identifiers) != len(set(identifiers)):
        fail(path, f"duplicate {field}")
    return set(identifiers)


def validate_span(value: Any, text: str, path: str) -> None:
    span = require_exact_keys(value, {"start", "end", "quote"}, path)
    start = span["start"]
    end = span["end"]
    if isinstance(start, bool) or not isinstance(start, int):
        fail(f"{path}.start", "must be an integer code-point offset")
    if isinstance(end, bool) or not isinstance(end, int):
        fail(f"{path}.end", "must be an integer code-point offset")
    if not 0 <= start < end <= len(text):
        fail(path, f"invalid half-open bounds for {len(text)} code points")
    quote = require_string(span["quote"], f"{path}.quote", nonempty=True)
    if unicodedata.normalize("NFC", quote) != quote:
        fail(f"{path}.quote", "must be Unicode NFC")
    if text[start:end] != quote:
        fail(path, "quote does not equal maskedText[start:end]")


def validate_spans(value: Any, text: str, path: str, *, minimum: int = 1) -> None:
    if not isinstance(value, list) or len(value) < minimum:
        fail(path, f"must be an array with at least {minimum} span(s)")
    for index, span in enumerate(value):
        validate_span(span, text, f"{path}[{index}]")


def validate_mentions(value: Any, allowed: set[str], path: str, *, minimum: int = 0) -> set[str]:
    if not isinstance(value, list) or len(value) < minimum:
        fail(path, f"must contain at least {minimum} mention ID(s)")
    mentions = [require_id(item, "mention", f"{path}[]") for item in value]
    if len(mentions) != len(set(mentions)):
        fail(path, "mention IDs must be unique")
    unknown = set(mentions) - allowed
    if unknown:
        fail(path, f"unknown packet mention IDs: {sorted(unknown)}")
    return set(mentions)


def validate_status(value: Any, contract: dict[str, Any], path: str) -> None:
    status = require_exact_keys(
        value,
        {"expression", "modality", "reportMode", "historicalTruth"},
        path,
    )
    schema = contract["passSchemas"]["relation"]["properties"]["annotations"]["items"]
    choices = schema["properties"]["status"]["properties"]
    for key in status:
        require_enum(status[key], choices[key]["enum"], f"{path}.{key}")


def validate_diagnostics(value: Any, contract: dict[str, Any], coding_pass: str) -> None:
    path = "recognitionDiagnostics"
    keys = {
        "priorExposure",
        "authorGuess",
        "workGuess",
        "exactUnitGuess",
        "roleGuess",
        "bundleGuess",
        "sourceGuessConfidence",
        "recognitionChannels",
    }
    diagnostics = require_exact_keys(value, keys, path)
    if not isinstance(diagnostics["priorExposure"], bool):
        fail(f"{path}.priorExposure", "must be boolean")
    properties = contract["passSchemas"][coding_pass]["properties"][path]["properties"]
    for key in ("authorGuess", "workGuess", "roleGuess"):
        require_enum(diagnostics[key], properties[key]["enum"], f"{path}.{key}")
    require_string(diagnostics["exactUnitGuess"], f"{path}.exactUnitGuess")
    require_string(diagnostics["bundleGuess"], f"{path}.bundleGuess")
    require_number(diagnostics["sourceGuessConfidence"], f"{path}.sourceGuessConfidence")
    channels = diagnostics["recognitionChannels"]
    if not isinstance(channels, list) or not channels:
        fail(f"{path}.recognitionChannels", "must be a non-empty array")
    if len(channels) != len(set(channels)):
        fail(f"{path}.recognitionChannels", "must not contain duplicates")
    allowed = properties["recognitionChannels"]["items"]["enum"]
    for channel in channels:
        require_enum(channel, allowed, f"{path}.recognitionChannels[]")
    if "none" in channels and len(channels) != 1:
        fail(f"{path}.recognitionChannels", "none cannot be combined with another channel")


def validate_argument(value: Any, packet: dict[str, Any], path: str) -> None:
    argument = require_exact_keys(value, {"mentionIds", "evidenceSpans"}, path)
    allowed = {entity["localId"] for entity in packet["entities"]}
    validate_mentions(argument["mentionIds"], allowed, f"{path}.mentionIds")
    validate_spans(argument["evidenceSpans"], packet["maskedText"], f"{path}.evidenceSpans")


def validate_relations(value: Any, packet: dict[str, Any], contract: dict[str, Any]) -> None:
    if not isinstance(value, list):
        fail("annotations", "must be an array")
    require_unique_ids(value, "relationId", "annotations")
    expected = {"relationId", "predicateId", "subject", "object", "status", "evidenceSpans"}
    for index, item in enumerate(value):
        path = f"annotations[{index}]"
        annotation = require_exact_keys(item, expected, path)
        require_id(annotation["relationId"], "relation", f"{path}.relationId")
        require_enum(
            annotation["predicateId"], packet["candidatePredicateIds"], f"{path}.predicateId"
        )
        validate_argument(annotation["subject"], packet, f"{path}.subject")
        validate_argument(annotation["object"], packet, f"{path}.object")
        validate_status(annotation["status"], contract, f"{path}.status")
        validate_spans(annotation["evidenceSpans"], packet["maskedText"], f"{path}.evidenceSpans")


def validate_coreference(value: Any, packet: dict[str, Any]) -> None:
    if not isinstance(value, list):
        fail("clusters", "must be an array")
    require_unique_ids(value, "clusterId", "clusters")
    allowed = {entity["localId"] for entity in packet["entities"]}
    assigned: set[str] = set()
    for index, item in enumerate(value):
        path = f"clusters[{index}]"
        cluster = require_exact_keys(item, {"clusterId", "mentionIds", "evidenceSpans"}, path)
        require_id(cluster["clusterId"], "cluster", f"{path}.clusterId")
        mentions = validate_mentions(cluster["mentionIds"], allowed, f"{path}.mentionIds", minimum=2)
        overlap = assigned & mentions
        if overlap:
            fail(f"{path}.mentionIds", f"mentions already assigned: {sorted(overlap)}")
        assigned.update(mentions)
        validate_spans(cluster["evidenceSpans"], packet["maskedText"], f"{path}.evidenceSpans")


def validate_temporal_causal(
    events_value: Any,
    edges_value: Any,
    packet: dict[str, Any],
    contract: dict[str, Any],
) -> None:
    if not isinstance(events_value, list) or not isinstance(edges_value, list):
        fail("events/edges", "must both be arrays")
    event_ids = require_unique_ids(events_value, "eventId", "events")
    require_unique_ids(edges_value, "edgeId", "edges")
    allowed_mentions = {entity["localId"] for entity in packet["entities"]}
    for index, item in enumerate(events_value):
        path = f"events[{index}]"
        event = require_exact_keys(item, {"eventId", "mentionIds", "evidenceSpans"}, path)
        require_id(event["eventId"], "event", f"{path}.eventId")
        validate_mentions(event["mentionIds"], allowed_mentions, f"{path}.mentionIds")
        validate_spans(event["evidenceSpans"], packet["maskedText"], f"{path}.evidenceSpans")
    temporal = contract["passSchemas"]["temporal_causal"]["properties"]["edges"]["items"]["properties"]
    temporal_labels = set(contract_source_enum(contract, "temporalRelation"))
    causal_labels = set(contract_source_enum(contract, "causalRelation"))
    expected = {"edgeId", "sourceEventId", "targetEventId", "relationClass", "label", "status", "evidenceSpans"}
    for index, item in enumerate(edges_value):
        path = f"edges[{index}]"
        edge = require_exact_keys(item, expected, path)
        require_id(edge["edgeId"], "edge", f"{path}.edgeId")
        source = require_id(edge["sourceEventId"], "event", f"{path}.sourceEventId")
        target = require_id(edge["targetEventId"], "event", f"{path}.targetEventId")
        if source not in event_ids or target not in event_ids:
            fail(path, "edge endpoints must reference submitted events")
        relation_class = require_enum(edge["relationClass"], temporal["relationClass"]["enum"], f"{path}.relationClass")
        allowed_labels = temporal_labels if relation_class == "temporal" else causal_labels
        if edge["label"] not in allowed_labels:
            fail(f"{path}.label", f"not valid for {relation_class} edges")
        validate_status(edge["status"], contract, f"{path}.status")
        validate_spans(edge["evidenceSpans"], packet["maskedText"], f"{path}.evidenceSpans")


def contract_source_enum(contract: dict[str, Any], key: str) -> list[str]:
    labels = contract["passSchemas"]["temporal_causal"]["properties"]["edges"]["items"]["properties"]["label"]["enum"]
    if key == "temporalRelation":
        return [value for value in labels if value in {"before", "after", "co_temporal", "intended_after", "none"}]
    return [value for value in labels if value in {"explicit_cause", "explicit_result", "proposed_pretext", "none"}]


def packet_index(packets: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        packet["packetId"]: packet
        for pass_packets in packets["passes"].values()
        for packet in pass_packets
    }


def validate_response(
    response: Any,
    contract: dict[str, Any],
    packets: dict[str, Any],
) -> dict[str, Any]:
    common = {
        "schemaVersion", "contractId", "ontologyHash", "packetId",
        "maskedTextSha256", "pass", "decision", "abstentionReason",
        "confidence", "languageArm", "recognitionDiagnostics",
    }
    if not isinstance(response, dict):
        fail("response", "must be an object")
    coding_pass = response.get("pass")
    payload_by_pass = {
        "relation": {"annotations"},
        "coreference": {"clusters"},
        "temporal_causal": {"events", "edges"},
    }
    if coding_pass not in payload_by_pass:
        fail("pass", "must identify one sealed pass")
    require_exact_keys(response, common | payload_by_pass[coding_pass], "response")
    require_enum(response["schemaVersion"], ["1.0.0"], "schemaVersion")
    require_enum(response["contractId"], [contract["contractId"]], "contractId")
    require_enum(response["ontologyHash"], [contract["inputs"]["ontologySha256"]], "ontologyHash")
    packet_id = require_id(response["packetId"], "packet", "packetId")
    packet = packet_index(packets).get(packet_id)
    if packet is None:
        fail("packetId", "not present in the sealed packet assembly")
    for key in ("pass", "ontologyHash", "maskedTextSha256"):
        if response[key] != packet[key]:
            fail(key, "does not match the sealed packet")
    if unicodedata.normalize("NFC", packet["maskedText"]) != packet["maskedText"]:
        fail("maskedText", "sealed packet violates NFC contract")
    require_enum(response["decision"], ["coded", "abstain"], "decision")
    require_number(response["confidence"], "confidence")
    require_enum(response["languageArm"], ["greek_only"], "languageArm")
    validate_diagnostics(response["recognitionDiagnostics"], contract, coding_pass)
    if coding_pass == "relation":
        validate_relations(response["annotations"], packet, contract)
        payload_empty = not response["annotations"]
    elif coding_pass == "coreference":
        validate_coreference(response["clusters"], packet)
        payload_empty = not response["clusters"]
    else:
        validate_temporal_causal(response["events"], response["edges"], packet, contract)
        payload_empty = not response["events"] and not response["edges"]
    reason = response["abstentionReason"]
    if response["decision"] == "abstain":
        require_string(reason, "abstentionReason", nonempty=True)
        if not payload_empty:
            fail("decision", "abstention requires an empty pass payload")
    elif reason is not None:
        fail("abstentionReason", "must be null when decision is coded")
    return {
        "status": "pass",
        "packetId": packet_id,
        "pass": coding_pass,
        "contractSha256": canonical_digest(contract),
        "claimBoundary": "Structural validation only; no archaeological or philological claim follows.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("response", type=Path)
    parser.add_argument("--contract", type=Path, default=CONTRACT_PATH)
    parser.add_argument("--packets", type=Path, default=PACKETS_PATH)
    args = parser.parse_args()
    contract = json.loads(args.contract.read_text(encoding="utf-8"))
    packets = json.loads(args.packets.read_text(encoding="utf-8"))
    response = json.loads(args.response.read_text(encoding="utf-8"))
    try:
        result = validate_response(response, contract, packets)
    except ResponseValidationError as error:
        result = {"status": "fail", "error": str(error)}
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        raise SystemExit(1) from error
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    main()
