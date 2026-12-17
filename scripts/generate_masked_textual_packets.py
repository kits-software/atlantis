from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import re
import secrets
import unicodedata
from pathlib import Path
from typing import Any

import freeze_textual_witnesses as witnesses


ROOT = Path(__file__).resolve().parents[1]
WITNESS_FREEZE = ROOT / "research/phase2/textual-witness-freeze.json"
PROTOCOL = ROOT / "research/phase2/textual-relation-protocol.json"
RESPONSE_CONTRACT = ROOT / "research/phase2/textual-coder-response-contract.json"
PUBLIC_OUT = ROOT / "research/phase2/textual-masked-packets.json"
SEAL_OUT = ROOT / "research/phase2/textual-masked-packet-seal.json"
REPORT_OUT = ROOT / "research/phase2/textual-masked-packets.md"
TOKEN_RE = re.compile(r"[^\W\d_]+(?:[ʼ’'][^\W\d_]+)?", re.UNICODE)
GREEK_BLOCKS = ((0x0370, 0x03FF), (0x1F00, 0x1FFF))
PASSES = ("relation", "coreference", "temporal_causal")
CODER_COHORTS = {
    "relation": "COHORT-R",
    "coreference": "COHORT-C",
    "temporal_causal": "COHORT-T",
}
DECOY_PREDICATES = (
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
)
FORBIDDEN_METADATA = (
    "urn:cts",
    "tlg00",
    ".xml",
    "perseus",
    "odyssey",
    "iliad",
    "herodotus",
    "thucydides",
    "aeschylus",
    "pindar",
    "phaeacia",
    "ecbatana",
    "atalante",
    "atlantis",
)
FORBIDDEN_GREEK_ROOTS = (
    "ατλαντ",
    "πλατων",
    "τιμαι",
    "κριτι",
    "σολων",
    "σωκρατ",
    "ποσειδ",
    "ζευ",
    "αιγυπτ",
    "αθην",
    "ηρακλε",
    "φαιηκ",
    "σχερι",
    "ναυσικα",
    "αλκινο",
    "αγβαταν",
    "δηιοκ",
    "περσ",
    "ξερξ",
    "σαλαμ",
    "αταλαντ",
    "οδυσ",
    "βαβυλων",
    "καμβυσ",
    "δαρει",
    "σκυθ",
    "ποτιδ",
    "σικελ",
    "θηβ",
    "δευκαλι",
    "μηλι",
)


def canonical_json(value: Any) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def digest_text(value: str) -> str:
    return digest_bytes(value.encode("utf-8"))


def file_digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def normalize_text(text: str) -> str:
    return unicodedata.normalize("NFC", " ".join(text.split()))


def canonical_letters(token: str) -> str:
    decomposed = unicodedata.normalize("NFD", token)
    return "".join(
        character.lower()
        for character in decomposed
        if unicodedata.category(character).startswith("L")
    )


def starts_upper(token: str) -> bool:
    letters = [
        character
        for character in unicodedata.normalize("NFD", token)
        if unicodedata.category(character).startswith("L")
    ]
    return bool(letters) and unicodedata.category(letters[0]) == "Lu"


def contains_greek(token: str) -> bool:
    return any(
        start <= ord(character) <= end
        for character in token
        for start, end in GREEK_BLOCKS
    )


def mask_text(text: str) -> tuple[str, list[dict[str, str]], dict[str, list[str]]]:
    mentions: list[dict[str, str]] = []
    mask_map: dict[str, list[str]] = {}
    mention_index = 0

    def replacement(match: re.Match[str]) -> str:
        nonlocal mention_index
        token = match.group(0)
        if not contains_greek(token) or not starts_upper(token):
            return token
        if token.upper() == token:
            return "⟦TURN_BOUNDARY⟧"
        mention_index += 1
        mention_id = f"M{mention_index:04d}"
        alias = f"L{mention_index:04d}"
        mentions.append({"localId": mention_id, "coarseType": "UNKNOWN"})
        mask_map[mention_id] = [token, alias]
        return f"⟦{mention_id};{alias}⟧"

    return TOKEN_RE.sub(replacement, text), mentions, mask_map


def predicate_ids(protocol: dict[str, Any]) -> list[str]:
    values = {
        requirement[1]
        for group in protocol["scoreBearingGroups"]
        for requirement in group["requirements"]
    }
    values.update(DECOY_PREDICATES)
    return sorted(values)


def deterministic_shuffle(values: list[str], seed: str, key: str) -> list[str]:
    return sorted(
        values,
        key=lambda value: digest_text(f"{seed}:{key}:{value}"),
    )


def keyed_digest(seed: str, domain: str) -> str:
    return hmac.new(bytes.fromhex(seed), domain.encode("utf-8"), hashlib.sha256).hexdigest()


def selector_order(record: dict[str, Any]) -> tuple[Any, ...]:
    selector = record["selector"]
    if selector["kind"] == "section-range":
        return (record["workId"], 0, *selector["start"], *selector["end"])
    return (
        record["workId"],
        1,
        selector.get("containerN") or 0,
        selector["start"],
        selector["end"],
    )


def load_unit_text(record: dict[str, Any], roots: dict[str, Any]) -> str:
    labels, text = witnesses.extract(roots[record["workId"]], record["selector"])
    if len(labels) != record["labelCount"]:
        raise ValueError(f"Label-count drift for {record['id']}")
    normalized = normalize_text(text)
    if digest_text(normalized) != record["normalizedTextSha256"]:
        raise ValueError(f"Text hash drift for {record['id']}")
    if record["workId"] not in {"persians", "seven"}:
        return normalized
    selector = record["selector"]
    root = roots[record["workId"]]
    parent = witnesses.select_container(
        root,
        selector.get("containerSubtype"),
        selector.get("containerN"),
    )
    selected = [
        node
        for label, node in witnesses.numeric_children(parent, selector["kind"])
        if selector["start"] <= label <= selector["end"]
    ]
    parents = {child: node for node in root.iter() for child in node}

    def speaker_ancestor(node: Any) -> Any:
        while node in parents:
            node = parents[node]
            if witnesses.local_name(node.tag) == "sp":
                return node
        return None

    events = []
    previous_speaker = object()
    for node in selected:
        speaker = speaker_ancestor(node)
        if speaker is not previous_speaker:
            events.append("⟦TURN_BOUNDARY⟧")
            previous_speaker = speaker
        events.append(witnesses.node_text(node))
    return normalize_text(" ".join(events))


def frozen_units(freeze: dict[str, Any]) -> list[dict[str, Any]]:
    result = []
    for key in ("namedComparanda", "purposiveControls", "seededRandomControls"):
        for record in freeze[key]:
            result.append({**record, "freezeCollection": key})
    return result


def coding_sources(
    units: list[dict[str, Any]],
    texts: dict[str, str],
) -> dict[str, list[dict[str, Any]]]:
    relation = [
        {
            "hiddenKey": f"unit:{record['id']}",
            "text": texts[record["id"]],
            "members": [record],
            "gapPolicy": "none",
        }
        for record in units
    ]
    by_bundle: dict[str, list[dict[str, Any]]] = {}
    for record in units:
        by_bundle.setdefault(record["witnessBundleId"], []).append(record)
    bundles = []
    for bundle_id, members in sorted(by_bundle.items()):
        members = sorted(members, key=selector_order)
        bundles.append(
            {
                "hiddenKey": f"bundle:{bundle_id}",
                "text": " ⟦PANEL_BOUNDARY;CONTINUITY_NOT_GUARANTEED⟧ ".join(
                    texts[member["id"]] for member in members
                ),
                "members": members,
                "gapPolicy": (
                    "Continuity is not guaranteed. Cross-panel coreference must "
                    "be coded from visible grammar or description, never from aliases."
                ),
            }
        )
    return {
        "relation": relation,
        "coreference": bundles,
        "temporal_causal": bundles,
    }


def packet_record(
    source: dict[str, Any],
    coding_pass: str,
    seed: str,
    ontology_hash: str,
    predicate_order: list[str],
    response_contract: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    masked, entities, mask_map = mask_text(source["text"])
    packet_id = "P-" + keyed_digest(
        seed,
        f"packet:{coding_pass}:{source['hiddenKey']}",
    )[:24]
    public = {
        "schemaVersion": "1.0.0",
        "ontologyHash": ontology_hash,
        "packetId": packet_id,
        "maskedText": masked,
        "maskedTextSha256": digest_text(masked),
        "entities": entities,
        "candidatePredicateIds": predicate_order,
        "pass": coding_pass,
        "gapPolicy": source["gapPolicy"],
        "requiredOutput": {
            "contractId": response_contract["contractId"],
            "contractSha256": file_digest(RESPONSE_CONTRACT),
            "schemaId": response_contract["passSchemas"][coding_pass]["$id"],
            "payloadField": {
                "relation": "annotations",
                "coreference": "clusters",
                "temporal_causal": "events and edges",
            }[coding_pass],
            "spanConvention": "NFC Unicode code points, zero-based, half-open [start,end)",
            "recognitionDiagnostics": "mandatory after coding or abstention",
        },
    }
    hidden_members = []
    for member in source["members"]:
        hidden_members.append(
            {
                "unitId": member["id"],
                "role": member["role"],
                "freezeCollection": member["freezeCollection"],
                "workId": member["workId"],
                "witnessBundleId": member["witnessBundleId"],
                "originFamilyId": member["originFamilyId"],
                "authorHoldoutId": member["authorHoldoutId"],
                "citation": member["citation"],
                "sourcePath": member["sourcePath"],
                "sourceFileSha256": member["sourceFileSha256"],
                "normalizedTextSha256": member["normalizedTextSha256"],
            }
        )
    hidden = {
        "packetId": packet_id,
        "pass": coding_pass,
        "hiddenKey": source["hiddenKey"],
        "members": hidden_members,
        "originalTextSha256": digest_text(source["text"]),
        "maskMap": mask_map,
        "maskedTextSha256": public["maskedTextSha256"],
    }
    return public, hidden


def automatic_leakage_audit(packets: list[dict[str, Any]]) -> dict[str, Any]:
    findings = []
    for packet in packets:
        text = packet["maskedText"]
        lowered = text.lower()
        folded = canonical_letters(text).replace("ς", "σ")
        for forbidden in FORBIDDEN_METADATA:
            if forbidden in lowered:
                findings.append(
                    {
                        "packetId": packet["packetId"],
                        "class": "metadata-or-source-label",
                        "pattern": forbidden,
                    }
                )
        for root in FORBIDDEN_GREEK_ROOTS:
            if root in folded:
                findings.append(
                    {
                        "packetId": packet["packetId"],
                        "class": "greek-identity-root-diagnostic",
                        "pattern": root,
                    }
                )
        residual = sorted(
            {
                match.group(0)
                for match in TOKEN_RE.finditer(text)
                if contains_greek(match.group(0)) and starts_upper(match.group(0))
            }
        )
        if residual:
            findings.append(
                {
                    "packetId": packet["packetId"],
                    "class": "unmasked-capitalized-greek-token",
                    "count": len(residual),
                }
            )
    fatal = [
        finding
        for finding in findings
        if finding["class"] != "greek-identity-root-diagnostic"
    ]
    diagnostics = [
        finding
        for finding in findings
        if finding["class"] == "greek-identity-root-diagnostic"
    ]
    return {
        "status": "pass" if not fatal else "fail",
        "packetCount": len(packets),
        "findingCount": len(fatal),
        "findings": fatal,
        "diagnosticCount": len(diagnostics),
        "diagnostics": diagnostics,
        "limits": [
            "Automatic checks detect explicit metadata and capitalized Greek entity residues only.",
            "The mask map is an automatic seed, not the required two-reviewer manual span audit.",
            "Dialect, famous wording, plot sequence, passage length, and rare motifs may still reveal a source.",
            "A post-coding source guess and confidence remain mandatory leakage diagnostics.",
        ],
    }


def build(seed: str) -> tuple[dict[str, Any], dict[str, Any], str]:
    freeze = json.loads(WITNESS_FREEZE.read_text(encoding="utf-8"))
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    response_contract = json.loads(RESPONSE_CONTRACT.read_text(encoding="utf-8"))
    if freeze["codingStatus"] != "witnesses_frozen_ready_for_packet_generation":
        raise ValueError("Witness freeze is not ready for packet generation")
    if protocol["packetStatus"] != "protocol_sealed_ready_for_packet_generation":
        raise ValueError("Protocol is not ready for packet generation")
    if protocol["inputs"]["witnessFreezeSha256"] != file_digest(WITNESS_FREEZE):
        raise ValueError("Protocol is not bound to the current witness freeze")
    contract_inputs = response_contract["inputs"]
    if contract_inputs["protocolSha256"] != file_digest(PROTOCOL):
        raise ValueError("Response contract is not bound to the current protocol")
    if contract_inputs["witnessFreezeSha256"] != file_digest(WITNESS_FREEZE):
        raise ValueError("Response contract is not bound to the current witness freeze")
    if contract_inputs["ontologySha256"] != protocol["ontologySha256"]:
        raise ValueError("Response contract ontology does not match the protocol")
    roots = witnesses.load_roots()
    units = frozen_units(freeze)
    texts = {record["id"]: load_unit_text(record, roots) for record in units}
    sources_by_pass = coding_sources(units, texts)
    author_choices = sorted({record["authorHoldoutId"] for record in units})
    work_choices = sorted({record["workId"] for record in units})
    predicates = predicate_ids(protocol)
    packets_by_pass: dict[str, list[dict[str, Any]]] = {}
    hidden_packets = []
    for coding_pass in PASSES:
        pass_seed = keyed_digest(
            seed,
            f"coder:{CODER_COHORTS[coding_pass]}:pass:{coding_pass}",
        )
        predicate_order = deterministic_shuffle(
            predicates,
            pass_seed,
            "global-predicate-order",
        )
        pairs = [
            packet_record(
                source,
                coding_pass,
                pass_seed,
                protocol["ontologySha256"],
                predicate_order,
                response_contract,
            )
            for source in sources_by_pass[coding_pass]
        ]
        pairs.sort(
            key=lambda pair: keyed_digest(
                pass_seed,
                f"order:{pair[0]['packetId']}",
            )
        )
        packets_by_pass[coding_pass] = [public for public, _ in pairs]
        hidden_packets.extend(hidden for _, hidden in pairs)
    all_packets = [
        packet
        for coding_pass in PASSES
        for packet in packets_by_pass[coding_pass]
    ]
    audit = automatic_leakage_audit(all_packets)
    public = {
        "schemaVersion": "1.0.0",
        "createdAt": "2026-08-13",
        "goalStatus": "active",
        "claimBoundary": (
            "These packets reduce explicit metadata leakage. Canonical Greek remains "
            "source-searchable and may be recognized; masking does not prove independence."
        ),
        "inputs": {
            "witnessFreezeSha256": file_digest(WITNESS_FREEZE),
            "protocolSha256": file_digest(PROTOCOL),
            "responseContractSha256": file_digest(RESPONSE_CONTRACT),
            "ontologySha256": protocol["ontologySha256"],
            "orderSeedSha256": digest_text(seed),
            "passOrderCommitments": {
                coding_pass: digest_text(
                    keyed_digest(
                        seed,
                        f"coder:{CODER_COHORTS[coding_pass]}:pass:{coding_pass}",
                    )
                )
                for coding_pass in PASSES
            },
        },
        "packetCounts": {
            coding_pass: len(packets_by_pass[coding_pass])
            for coding_pass in PASSES
        },
        "passes": packets_by_pass,
        "automaticLeakageAudit": audit,
        "deliveryPolicy": {
            "coderCohorts": CODER_COHORTS,
            "crossPassReuse": "forbidden; each coder receives one pass only",
            "assemblyWarning": "this full file is not a direct coder delivery",
        },
        "intrinsicRecognizability": {
            "canonicalGreekSourceSearchable": True,
            "packetsRetainingAtLeastFiveSourceTokens": len(all_packets),
            "implication": "metadata-masked and recognition-monitored, never fully source-blind",
        },
        "textIndexContract": response_contract["textIndexContract"],
        "codingStatus": "metadata_masked_source_searchable_manual_review_pending",
    }
    seal = {
        "schemaVersion": "1.0.0",
        "createdAt": "2026-08-13",
        "handling": (
            "Do not provide this file or repository access to metadata-masked coders. "
            "It contains source roles, ranges, lineages, mask maps, and the packet-order seed."
        ),
        "orderSeed": seed,
        "orderSeedSha256": digest_text(seed),
        "publicPacketFile": str(PUBLIC_OUT.relative_to(ROOT)),
        "publicPacketSha256": digest_bytes(canonical_json(public)),
        "packets": sorted(hidden_packets, key=lambda packet: packet["packetId"]),
        "passOrderSeeds": {
            coding_pass: keyed_digest(
                seed,
                f"coder:{CODER_COHORTS[coding_pass]}:pass:{coding_pass}",
            )
            for coding_pass in PASSES
        },
        "recognitionChoiceMap": {
            "handling": "release only after a coder's pass-specific payload is irreversibly locked",
            "authors": {
                f"AUTHOR-{index:02d}": value
                for index, value in enumerate(author_choices, start=1)
            },
            "works": {
                f"WORK-{index:02d}": value
                for index, value in enumerate(work_choices, start=1)
            },
        },
        "sealStatus": "sealed_automatic_audit_only_manual_leakage_audit_pending",
    }
    report = render_report(public, seal)
    return public, seal, report


def render_report(public: dict[str, Any], seal: dict[str, Any]) -> str:
    audit = public["automaticLeakageAudit"]
    counts = public["packetCounts"]
    return f"""# Masked textual coding packets

## Decision

Greek candidate and control texts have been extracted from the frozen witness
units, explicit capitalized entities have been replaced with neutral local IDs,
and each coding pass has an independently randomized packet order. The hidden
source crosswalk and order seed are stored separately. Manual leakage review is
still required. Canonical Greek remains source-searchable, so coding is not yet
authorized and the design must never be described as fully source-blind.
The full JSON is an assembly artifact, not a coder delivery: relation,
coreference, and temporal-causal passes require disjoint coder cohorts.

## Counts and automatic audit

- Relation packets: {counts['relation']}
- Coreference packets: {counts['coreference']}
- Temporal-causal packets: {counts['temporal_causal']}
- Automatic audit: `{audit['status']}` with {audit['findingCount']} findings
- Greek-root diagnostics for manual review: {audit['diagnosticCount']}
- Order-seed SHA-256: `{public['inputs']['orderSeedSha256']}`
- Public-packet canonical SHA-256: `{seal['publicPacketSha256']}`

Relation packets contain one frozen witness unit. Coreference and temporal-
causal packets join only units already assigned to the same frozen witness
bundle, in source order, with an explicit neutral panel boundary. Continuity is
not assumed; aliases never establish identity across a boundary.

## Leakage boundary

The automatic audit checks for explicit metadata, source labels, and unmasked
capitalized Greek tokens. Root scanning also retains diagnostic matches for
manual judgment because mechanically masking substrings would erase unrelated
verbs and nouns. It cannot hide dialect, famous wording, plot order, rare
motifs, or passage length. Every coder must therefore record an author/work
guess and confidence after coding. Recognition is reported as leakage and never
treated as expertise or independent confirmation.
The common ontology also reveals that Atlantis-like relations are being tested;
it prevents packet-role leakage but cannot prevent target-story priming.

## Remaining gate

An auditor who will not serve as a metadata-masked coder must inspect the packets
and hidden mask map for over-masking, missed aliases, identity cues, broken
coreference, and packet-length leakage. Only after that review is recorded may
the packet status advance to coding-ready.

**Goal status:** active. These packets identify neither Atlantis nor its source
complex.
"""


def write_outputs(public: dict[str, Any], seal: dict[str, Any], report: str) -> None:
    PUBLIC_OUT.write_bytes(canonical_json(public) + b"\n")
    SEAL_OUT.write_bytes(canonical_json(seal) + b"\n")
    SEAL_OUT.chmod(0o600)
    REPORT_OUT.write_text(report, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--seed-hex",
        help="64 hexadecimal characters; omitted only for a first unsealed generation",
    )
    parser.add_argument(
        "--reuse-seal",
        action="store_true",
        help="reuse the seed already stored in the hidden seal",
    )
    args = parser.parse_args()
    if args.reuse_seal:
        if args.seed_hex:
            raise ValueError("Use either --reuse-seal or --seed-hex")
        seed = json.loads(SEAL_OUT.read_text(encoding="utf-8"))["orderSeed"]
    else:
        seed = args.seed_hex or secrets.token_hex(32)
    if not re.fullmatch(r"[0-9a-f]{64}", seed):
        raise ValueError("Seed must be 64 lowercase hexadecimal characters")
    public, seal, report = build(seed)
    write_outputs(public, seal, report)
    print(PUBLIC_OUT)
    print(SEAL_OUT)
    print(REPORT_OUT)


if __name__ == "__main__":
    main()
