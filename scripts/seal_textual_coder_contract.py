from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = ROOT / "research/phase2/textual-relation-protocol.json"
WITNESS_PATH = ROOT / "research/phase2/textual-witness-freeze.json"
CONTRACT_PATH = ROOT / "research/phase2/textual-coder-response-contract.json"
HANDBOOK_PATH = ROOT / "research/phase2/textual-coder-handbook.md"
CONTRACT_ID = "atlantis-textual-coder-response-1.0.0"
RECOGNITION_CHANNELS = [
    "lexicon",
    "content",
    "meter",
    "dialect",
    "length",
    "formatting",
    "prior_memory",
    "none",
]


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def exact_object(properties: dict[str, Any], required: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": required,
        "properties": properties,
    }


def array_of(items: dict[str, Any], minimum: int = 0, unique: bool = False) -> dict[str, Any]:
    value: dict[str, Any] = {"type": "array", "items": items, "minItems": minimum}
    if unique:
        value["uniqueItems"] = True
    return value


def evidence_span_schema() -> dict[str, Any]:
    return exact_object(
        {
            "start": {"type": "integer", "minimum": 0},
            "end": {"type": "integer", "minimum": 1},
            "quote": {"type": "string", "minLength": 1},
        },
        ["start", "end", "quote"],
    )


def status_schema(protocol: dict[str, Any]) -> dict[str, Any]:
    status = protocol["statusSchema"]
    return exact_object(
        {
            "expression": {"enum": status["expression"]},
            "modality": {"enum": status["modality"]},
            "reportMode": {"enum": status["reportMode"]},
            "historicalTruth": {"enum": status["historicalTruth"]},
        },
        ["expression", "modality", "reportMode", "historicalTruth"],
    )


def diagnostic_schema(author_count: int, work_count: int) -> dict[str, Any]:
    return exact_object(
        {
            "priorExposure": {"type": "boolean"},
            "authorGuess": {
                "enum": [
                    *(f"AUTHOR-{index:02d}" for index in range(1, author_count + 1)),
                    "other",
                    "unknown",
                ]
            },
            "workGuess": {
                "enum": [
                    *(f"WORK-{index:02d}" for index in range(1, work_count + 1)),
                    "other",
                    "unknown",
                ]
            },
            "exactUnitGuess": {"type": "string"},
            "roleGuess": {
                "enum": ["target", "named", "purposive", "random", "unknown"]
            },
            "bundleGuess": {"type": "string"},
            "sourceGuessConfidence": {"type": "number", "minimum": 0, "maximum": 1},
            "recognitionChannels": array_of(
                {"enum": RECOGNITION_CHANNELS}, minimum=1, unique=True
            ),
        },
        [
            "priorExposure",
            "authorGuess",
            "workGuess",
            "exactUnitGuess",
            "roleGuess",
            "bundleGuess",
            "sourceGuessConfidence",
            "recognitionChannels",
        ],
    )


def common_properties(
    protocol: dict[str, Any],
    authors: list[str],
    works: list[str],
    coding_pass: str,
) -> dict[str, Any]:
    return {
        "schemaVersion": {"const": "1.0.0"},
        "contractId": {"const": CONTRACT_ID},
        "ontologyHash": {"const": protocol["ontologySha256"]},
        "packetId": {"type": "string", "pattern": "^P-[0-9a-f]{24}$"},
        "maskedTextSha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
        "pass": {"const": coding_pass},
        "decision": {"enum": ["coded", "abstain"]},
        "abstentionReason": {"type": ["string", "null"]},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "languageArm": {"const": "greek_only"},
        "recognitionDiagnostics": diagnostic_schema(len(authors), len(works)),
    }


def relation_schema(
    protocol: dict[str, Any], authors: list[str], works: list[str], predicates: list[str]
) -> dict[str, Any]:
    argument = exact_object(
        {
            "mentionIds": array_of(
                {"type": "string", "pattern": "^M[0-9]{4}$"}, unique=True
            ),
            "evidenceSpans": array_of(evidence_span_schema(), minimum=1),
        },
        ["mentionIds", "evidenceSpans"],
    )
    annotation = exact_object(
        {
            "relationId": {"type": "string", "pattern": "^R[0-9]{4}$"},
            "predicateId": {"enum": predicates},
            "subject": argument,
            "object": argument,
            "status": status_schema(protocol),
            "evidenceSpans": array_of(evidence_span_schema(), minimum=1),
        },
        ["relationId", "predicateId", "subject", "object", "status", "evidenceSpans"],
    )
    properties = common_properties(protocol, authors, works, "relation")
    properties["annotations"] = array_of(annotation, unique=True)
    return response_schema("relation", properties, "annotations")


def coreference_schema(
    protocol: dict[str, Any], authors: list[str], works: list[str]
) -> dict[str, Any]:
    cluster = exact_object(
        {
            "clusterId": {"type": "string", "pattern": "^C[0-9]{4}$"},
            "mentionIds": array_of(
                {"type": "string", "pattern": "^M[0-9]{4}$"},
                minimum=2,
                unique=True,
            ),
            "evidenceSpans": array_of(evidence_span_schema(), minimum=1),
        },
        ["clusterId", "mentionIds", "evidenceSpans"],
    )
    properties = common_properties(protocol, authors, works, "coreference")
    properties["clusters"] = array_of(cluster, unique=True)
    return response_schema("coreference", properties, "clusters")


def temporal_causal_schema(
    protocol: dict[str, Any], authors: list[str], works: list[str]
) -> dict[str, Any]:
    event = exact_object(
        {
            "eventId": {"type": "string", "pattern": "^E[0-9]{4}$"},
            "mentionIds": array_of(
                {"type": "string", "pattern": "^M[0-9]{4}$"}, unique=True
            ),
            "evidenceSpans": array_of(evidence_span_schema(), minimum=1),
        },
        ["eventId", "mentionIds", "evidenceSpans"],
    )
    status = protocol["statusSchema"]
    edge = exact_object(
        {
            "edgeId": {"type": "string", "pattern": "^EEDGE[0-9]{4}$"},
            "sourceEventId": {"type": "string", "pattern": "^E[0-9]{4}$"},
            "targetEventId": {"type": "string", "pattern": "^E[0-9]{4}$"},
            "relationClass": {"enum": ["temporal", "causal"]},
            "label": {"enum": sorted(set(status["temporalRelation"] + status["causalRelation"]))},
            "status": status_schema(protocol),
            "evidenceSpans": array_of(evidence_span_schema(), minimum=1),
        },
        [
            "edgeId",
            "sourceEventId",
            "targetEventId",
            "relationClass",
            "label",
            "status",
            "evidenceSpans",
        ],
    )
    properties = common_properties(protocol, authors, works, "temporal_causal")
    properties["events"] = array_of(event, unique=True)
    properties["edges"] = array_of(edge, unique=True)
    return response_schema("temporal_causal", properties, "events", "edges")


def response_schema(coding_pass: str, properties: dict[str, Any], *payload: str) -> dict[str, Any]:
    required = [
        "schemaVersion",
        "contractId",
        "ontologyHash",
        "packetId",
        "maskedTextSha256",
        "pass",
        "decision",
        "abstentionReason",
        "confidence",
        "languageArm",
        "recognitionDiagnostics",
        *payload,
    ]
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": f"urn:{CONTRACT_ID}:{coding_pass}",
        "title": f"{coding_pass} coder response",
        **exact_object(properties, required),
    }


def build_contract() -> dict[str, Any]:
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    freeze = json.loads(WITNESS_PATH.read_text(encoding="utf-8"))
    authors = sorted(
        {record["authorHoldoutId"] for key in ("namedComparanda", "purposiveControls", "seededRandomControls") for record in freeze[key]}
    )
    works = sorted(
        {record["workId"] for key in ("namedComparanda", "purposiveControls", "seededRandomControls") for record in freeze[key]}
    )
    predicates = sorted(
        {
            requirement[1]
            for group in protocol["scoreBearingGroups"]
            for requirement in group["requirements"]
        }
        | {
            "acquires-land-by-strife",
            "contains-seven-walls",
            "decides-punishment",
            "executes-punishment",
            "has-content",
            "has-generic-wealth",
            "historically-identical-to",
            "is-named-after",
            "is-west-of",
            "physically-transmits-document-to",
            "possesses-naval-empire",
            "survives-catastrophe",
        }
    )
    return {
        "schemaVersion": "1.0.0",
        "createdAt": "2026-08-13",
        "contractId": CONTRACT_ID,
        "goalStatus": "active",
        "claimBoundary": (
            "This contract makes coder responses mechanically testable. It is not "
            "Greek adjudication, independent coding, or evidence for Atlantis."
        ),
        "inputs": {
            "protocolSha256": digest(PROTOCOL_PATH),
            "witnessFreezeSha256": digest(WITNESS_PATH),
            "ontologySha256": protocol["ontologySha256"],
        },
        "textIndexContract": {
            "normalization": "Unicode NFC before hashing, display, and indexing",
            "unit": "Unicode code point",
            "base": 0,
            "interval": "half-open [start,end)",
            "target": "the packet maskedText string",
            "quoteRule": "quote must equal maskedText[start:end] exactly",
            "byteOffsetsForbidden": True,
            "graphemeOffsetsForbidden": True,
        },
        "recognitionStagePolicy": {
            "sequence": "lock pass-specific coding payload before showing recognition choices",
            "choiceLabels": "opaque AUTHOR-nn and WORK-nn identifiers in the public contract",
            "choiceMap": "hidden until coding payload is irreversibly locked; bind it in a future delivery seal",
            "editingAfterRecognitionStage": "forbidden",
        },
        "passSchemas": {
            "relation": relation_schema(protocol, authors, works, predicates),
            "coreference": coreference_schema(protocol, authors, works),
            "temporal_causal": temporal_causal_schema(protocol, authors, works),
        },
        "crossFieldValidation": [
            "Packet ID, pass, ontology hash, and masked-text hash must match one sealed packet.",
            "Every mention ID must occur in that packet's visible mention inventory.",
            "Every evidence quote must equal its NFC masked-text code-point slice.",
            "Coreference mentions may occur in at most one submitted cluster.",
            "Temporal/causal edge endpoints must name submitted events and labels must match their relation class.",
            "Abstention requires a reason and an empty pass-specific payload.",
            "Recognition diagnostics remain mandatory after coding or abstention.",
        ],
        "codingStatus": "output_contract_sealed_delivery_blocked_for_manual_greek_review",
    }


def render_handbook(contract: dict[str, Any]) -> str:
    contract_bytes = (
        json.dumps(contract, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + "\n"
    ).encode("utf-8")
    contract_hash = hashlib.sha256(contract_bytes).hexdigest()
    return f"""# Neutral textual coder handbook

## Status

This handbook defines how a future coder records a response. It does not
authorize coding or delivery. The Greek identity-span, lexeme, morphology, and
residue reviews remain incomplete.

Contract ID: `{contract['contractId']}`  
Contract-file SHA-256: `{contract_hash}`

## Text and evidence spans

The visible `maskedText` is Unicode NFC. Count Unicode code points from zero.
Every span is half-open: `start` is included and `end` is excluded. The `quote`
must be exactly equal to `maskedText[start:end]`. Do not use UTF-8 byte offsets,
screen columns, or grapheme-cluster counts.

## Three separate passes

- Relation responses record a sealed predicate, subject and object mentions or
  spans, relation status, and direct evidence spans.
- Coreference responses record clusters of at least two visible mention IDs.
  An alias never establishes identity, and one mention cannot enter two clusters.
- Temporal-causal responses first record evidence-bound events, then edges
  between those event IDs. Temporal and causal labels are not interchangeable.

Use only visible grammar and wording. A panel boundary gives no continuity and
no missing-distance information. `historicalTruth` stays `unassessed`; the task
codes what the passage expresses, not whether it happened.

## Abstention and recognition

Use `decision: abstain` only when no responsible decision is possible, give a
non-empty reason, and leave the pass payload empty. Recognition and prior-
exposure diagnostics are mandatory after every packet, including abstentions.
The coding payload must first be locked. Only then may the interface reveal the
choice map behind opaque `AUTHOR-nn` and `WORK-nn` labels and collect the
recognition fields; the coder cannot revise the locked annotations afterward.
Canonical Greek remains source-searchable, so source recognition is measured
as leakage and never treated as corroboration.

## Claim boundary

A valid response proves only that the JSON obeys the sealed recording contract.
Even a later positive coded result could support a conditional structured
textual resemblance; it could not establish borrowing, historicity, geography,
or the discovery of Atlantis.

**Delivery status:** blocked pending qualified, independent Greek review.
"""


def main() -> None:
    contract = build_contract()
    CONTRACT_PATH.write_text(
        json.dumps(contract, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    HANDBOOK_PATH.write_text(render_handbook(contract), encoding="utf-8")
    print(CONTRACT_PATH)
    print(HANDBOOK_PATH)


if __name__ == "__main__":
    main()
