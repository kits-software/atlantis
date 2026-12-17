from __future__ import annotations

import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "sources/cache/perseus-plato-target"
OUTPUT = ROOT / "research/phase2/plato-target-freeze.json"
TEI = {"tei": "http://www.tei-c.org/ns/1.0"}
EXCLUDED = {"note", "bibl"}
COMMIT = "790c84289edbdbe289dd7b752bfea29f0af4299d"
WORKS = {
    "timaeus": {
        "workUrn": "urn:cts:greekLit:tlg0059.tlg031",
        "targetRange": ("20d", "26e"),
        "fragments": {
            "transmission_frame": ("20d", "23e"),
            "institutional_analogies_context": ("24a", "24d"),
            "war_geography_catastrophe": ("24e", "25d"),
            "adaptation_frame": ("25e", "26e"),
        },
        "anchors": {
            "b01-transmission": ("20d", "23e", "B01_TRANSMISSION", "required-conjunct"),
            "b01-recollection": ("25d", "26c", "B01_TRANSMISSION", "required-conjunct"),
            "b02-outer-geography": ("24e", "25a", "B02_OUTER_GEOGRAPHY", "primary"),
            "b03-imperial-assault": ("25a", "25b", "B03_IMPERIAL_ASSAULT", "primary"),
            "b04-athenian-outcome": ("25b", "25c", "B04_ATHENIAN_OUTCOME", "primary"),
            "b05-catastrophe": ("25c", "25d", "B05_CATASTROPHE", "primary"),
            "b06-submergence-result": ("25d", "25d", "B06_SUBMERGENCE_RESULT", "primary"),
            "context-24a-24d": ("24a", "24d", "CTX_INSTITUTIONAL_ANALOGIES", "context-zero-weight"),
        },
        "files": {
            "english": "data/tlg0059/tlg031/tlg0059.tlg031.perseus-eng2.xml",
            "greek": "data/tlg0059/tlg031/tlg0059.tlg031.perseus-grc2.xml",
        },
    },
    "critias": {
        "workUrn": "urn:cts:greekLit:tlg0059.tlg032",
        "targetRange": ("108e", "121c"),
        "fragments": {
            "athens_and_partition": ("108e", "113b"),
            "island_dynasty_and_rule": ("113c", "115b"),
            "capital_geometry_and_materials": ("115c", "117d"),
            "plain_infrastructure_and_forces": ("117e", "119b"),
            "law_governance_decline_deliberation": ("119c", "121c"),
        },
        "anchors": {
            "b01-family-record": ("113a", "113b", "B01_TRANSMISSION", "required-conjunct"),
            "b03-territorial-rule": ("114c", "114c", "B03_IMPERIAL_ASSAULT", "required-conjunct"),
            "b05-earthquake-sinking": ("108e", "109a", "B05_CATASTROPHE", "required-conjunct"),
            "b06-mud-barrier": ("108e", "109a", "B06_SUBMERGENCE_RESULT", "duplicate-zero-weight"),
            "b07-ring-origin": ("113c", "113e", "B07_RING_CAPITAL", "required-conjunct"),
            "b07-ring-engineering": ("115c", "116a", "B07_RING_CAPITAL", "required-conjunct"),
            "b08-naval-capacity": ("117d", "119b", "B08_NAVAL_CAPACITY", "primary"),
            "b09-engineered-plain": ("118a", "118e", "B09_ENGINEERED_PLAIN", "primary"),
            "b10-decline-deliberation": ("120e", "121c", "B10_DECLINE_DELIBERATION", "primary"),
        },
        "files": {
            "english": "data/tlg0059/tlg032/tlg0059.tlg032.perseus-eng2.xml",
            "greek": "data/tlg0059/tlg032/tlg0059.tlg032.perseus-grc2.xml",
        },
    },
}


def file_digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def normalized_digest(text: str) -> str:
    return hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest()


def stephanus_key(value: str) -> tuple[int, int]:
    match = re.fullmatch(r"(\d+)([a-e])", value)
    if not match:
        raise ValueError(f"Invalid Stephanus section: {value}")
    return int(match.group(1)), ord(match.group(2)) - ord("a")


def section_texts(path: Path) -> dict[str, str]:
    """Segment TEI text by Stephanus milestones while omitting editorial notes."""
    root = ET.parse(path).getroot()
    body = root.find(".//tei:body", TEI)
    if body is None:
        raise ValueError(f"Missing TEI body: {path}")
    chunks: dict[str, list[str]] = {}
    current: str | None = None

    def walk(node: ET.Element) -> None:
        nonlocal current
        if node.text and current:
            chunks.setdefault(current, []).append(node.text)
        for child in node:
            local = child.tag.rsplit("}", 1)[-1]
            if local in EXCLUDED:
                if child.tail and current:
                    chunks.setdefault(current, []).append(child.tail)
                continue
            if local == "milestone" and child.get("unit") == "section":
                label = str(child.get("n") or "")
                if re.fullmatch(r"\d+[a-e]", label):
                    current = label
                    chunks.setdefault(current, [])
            else:
                walk(child)
            if child.tail and current:
                chunks.setdefault(current, []).append(child.tail)

    walk(body)
    return {key: " ".join(" ".join(value).split()) for key, value in chunks.items()}


def extract_range(sections: dict[str, str], start: str, end: str) -> tuple[list[str], str]:
    """Extract an inclusive Stephanus range and reject missing internal sections."""
    labels = sorted(
        (label for label in sections if stephanus_key(start) <= stephanus_key(label) <= stephanus_key(end)),
        key=stephanus_key,
    )
    if not labels or labels[0] != start or labels[-1] != end:
        raise ValueError(f"Incomplete range {start}-{end}: {labels[:1]}..{labels[-1:]}")
    text = " ".join(sections[label] for label in labels)
    return labels, text


def repository_commit() -> str:
    result = subprocess.run(
        ["git", "-C", str(CORPUS), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def range_record(
    record_id: str,
    language: str,
    sections: dict[str, str],
    start: str,
    end: str,
    extra: dict | None = None,
) -> dict:
    labels, text = extract_range(sections, start, end)
    return {
        "id": f"{language}-{record_id}",
        "stephanusRange": f"{start}-{end}",
        "sectionLabels": labels,
        "wordCount": len(text.split()),
        "normalizedTextSha256": normalized_digest(text),
        **(extra or {}),
    }


def edition_record(
    work: str,
    language: str,
    relative: str,
    ranges: dict[str, tuple[str, str]],
    anchors: dict[str, tuple[str, str, str, str]],
) -> dict:
    """Bind one edition and each score-bearing fragment to immutable hashes."""
    path = CORPUS / relative
    sections = section_texts(path)
    fragments = []
    for fragment_id, (start, end) in ranges.items():
        fragments.append(
            range_record(f"{work}-{fragment_id}", language, sections, start, end)
        )
    relation_anchors = []
    for anchor_id, (start, end, group_id, score_role) in anchors.items():
        relation_anchors.append(
            range_record(
                f"{work}-{anchor_id}",
                language,
                sections,
                start,
                end,
                {"groupId": group_id, "scoreRole": score_role},
            )
        )
    return {
        "language": language,
        "path": relative,
        "bytes": path.stat().st_size,
        "fileSha256": file_digest(path),
        "fragments": fragments,
        "relationAnchors": relation_anchors,
    }


def build() -> dict:
    """Create the target seal only when the local sparse checkout matches the declared commit."""
    actual_commit = repository_commit()
    if actual_commit != COMMIT:
        raise ValueError(f"Corpus commit drift: expected {COMMIT}, got {actual_commit}")
    work_records = []
    for work, config in WORKS.items():
        start, end = config["targetRange"]
        records = []
        for language, relative in config["files"].items():
            records.append(
                edition_record(
                    work,
                    language,
                    relative,
                    config["fragments"],
                    config["anchors"],
                )
            )
        work_records.append(
            {
                "work": work,
                "workUrn": config["workUrn"],
                "targetRange": f"{start}-{end}",
                "editions": records,
            }
        )
    return {
        "schemaVersion": "1.0.0",
        "createdAt": "2026-08-13",
        "goalStatus": "active",
        "claimBoundary": (
            "This seal freezes Plato's target passages before relation coding. "
            "It does not validate the narrative as history or select a location."
        ),
        "source": {
            "repository": "https://github.com/PerseusDL/canonical-greekLit",
            "commit": COMMIT,
            "repositoryLicense": "CC BY-SA 4.0 per license.md",
            "sparseCheckout": ["data/tlg0059/tlg031", "data/tlg0059/tlg032"],
        },
        "editions": {
            "greek": "John Burnet, Platonis Opera IV, 1905, Perseus grc2 encoding",
            "english": "R. G. Bury, Plato in Twelve Volumes 9, 1929, Perseus eng2 encoding",
        },
        "works": work_records,
        "codingStatus": "target_frozen_ready_for_packet_generation",
        "limits": [
            "The English translation is a coding aid; Greek remains the language authority.",
            "A frozen target does not repair post-selection of candidate source families.",
            "Relation coders may recognize famous passages despite toponym masking.",
        ],
    }


def main() -> None:
    result = build()
    OUTPUT.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    print(OUTPUT)


if __name__ == "__main__":
    main()
