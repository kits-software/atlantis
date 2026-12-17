from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import generate_masked_textual_packets as packets


def file_digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def build(public_path: Path, seal_path: Path) -> dict[str, Any]:
    public = json.loads(public_path.read_text(encoding="utf-8"))
    seal = json.loads(seal_path.read_text(encoding="utf-8"))
    relation_public = {item["packetId"]: item for item in public["passes"]["relation"]}
    relation_hidden = {
        item["packetId"]: item for item in seal["packets"] if item["pass"] == "relation"
    }
    if relation_public.keys() != relation_hidden.keys() or len(relation_public) != 49:
        raise ValueError("The relation packet and hidden-seal inventories must match at 49 packets")

    freeze = json.loads(packets.WITNESS_FREEZE.read_text(encoding="utf-8"))
    roots = packets.witnesses.load_roots()
    units = packets.frozen_units(freeze)
    texts = {record["id"]: packets.load_unit_text(record, roots) for record in units}
    by_id = {record["id"]: record for record in units}
    reviews = []
    for packet_id in sorted(relation_public):
        hidden = relation_hidden[packet_id]
        unit_id = hidden["members"][0]["unitId"]
        if unit_id not in by_id:
            raise ValueError(f"Unknown frozen unit for {packet_id}")
        original = texts[unit_id]
        if packets.digest_text(original) != hidden["originalTextSha256"]:
            raise ValueError(f"Original-text hash drift for {packet_id}")
        masked_matches = [
            match
            for match in packets.TOKEN_RE.finditer(original)
            if packets.contains_greek(match.group(0))
            and packets.starts_upper(match.group(0))
            and match.group(0).upper() != match.group(0)
        ]
        if len(masked_matches) != len(hidden["maskMap"]):
            raise ValueError(f"Occurrence-span reconstruction drift for {packet_id}")
        occurrences = [
            {
                "mentionId": mention_id,
                "surface": values[0],
                "surfaceSha256": packets.digest_text(values[0]),
                "sourceSpan": {
                    "start": match.start(),
                    "end": match.end(),
                    "quote": match.group(0),
                },
            }
            for (mention_id, values), match in zip(
                hidden["maskMap"].items(), masked_matches, strict=True
            )
        ]
        reviews.append(
            {
                "packetId": packet_id,
                "originalText": original,
                "originalTextSha256": hidden["originalTextSha256"],
                "maskedText": relation_public[packet_id]["maskedText"],
                "maskedTextSha256": relation_public[packet_id]["maskedTextSha256"],
                "occurrences": occurrences,
                "automaticResidueDiagnostics": [
                    item
                    for item in public["automaticLeakageAudit"]["diagnostics"]
                    if item["packetId"] == packet_id
                ],
            }
        )
    return {
        "schemaVersion": "1.0.0",
        "createdAt": "2026-08-13",
        "status": "qualified_review_input_not_coder_delivery",
        "claimBoundary": (
            "This file supports occurrence-level philological instrument review. "
            "It omits source and role labels and cannot establish a historical hypothesis."
        ),
        "inputs": {
            "witnessFreezeSha256": file_digest(packets.WITNESS_FREEZE),
            "protocolSha256": file_digest(packets.PROTOCOL),
            "packetAssemblySha256": file_digest(public_path),
            "hiddenSealSha256": file_digest(seal_path),
        },
        "handling": {
            "reviewers": 2,
            "independentBeforeReconciliation": True,
            "reviewersMayLaterCode": False,
            "repositorySearchDuringReview": "forbidden",
            "omitted": [
                "author",
                "work",
                "citation",
                "role",
                "origin family",
                "bundle",
                "score key",
                "source path",
            ],
        },
        "packetCount": len(reviews),
        "packets": reviews,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--public",
        type=Path,
        default=ROOT / "research/phase2/textual-masked-packets.json",
    )
    parser.add_argument(
        "--seal",
        type=Path,
        default=ROOT / "research/phase2/textual-masked-packet-seal.json",
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    output = build(args.public, args.seal)
    args.out.write_text(
        json.dumps(output, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({"path": str(args.out), "packets": output["packetCount"]}))


if __name__ == "__main__":
    main()
