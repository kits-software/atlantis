from __future__ import annotations

import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "sources/cache/perseus-canonical-greekLit"
JSON_OUT = ROOT / "research/phase2/textual-witness-freeze.json"
MD_OUT = ROOT / "research/phase2/textual-witness-freeze.md"
COMMIT = "91595f89e15b4d3000cd93efcf8990720c8be2b9"
SEED = "atlantis-relation-controls-v1-2026-08-13"
AUTHOR_GENRE_FALLBACKS = {"persians": "seven"}
NS = {"tei": "http://www.tei-c.org/ns/1.0"}
EXCLUDED_TAGS = {"note", "bibl", "fw"}
CHOICE_PRECEDENCE = ("corr", "reg", "expan", "orig", "sic", "abbr")


WORKS = {
    "odyssey": {
        "author": "Homer",
        "work": "Odyssey",
        "authorHoldoutId": "AF-HOMER",
        "urn": "urn:cts:greekLit:tlg0012.tlg002",
        "edition": "urn:cts:greekLit:tlg0012.tlg002.perseus-grc2",
        "path": "data/tlg0012/tlg002/tlg0012.tlg002.perseus-grc2.xml",
        "englishEdition": "urn:cts:greekLit:tlg0012.tlg002.perseus-eng3",
        "englishPath": "data/tlg0012/tlg002/tlg0012.tlg002.perseus-eng3.xml",
    },
    "iliad": {
        "author": "Homer",
        "work": "Iliad",
        "authorHoldoutId": "AF-HOMER",
        "urn": "urn:cts:greekLit:tlg0012.tlg001",
        "edition": "urn:cts:greekLit:tlg0012.tlg001.perseus-grc2",
        "path": "data/tlg0012/tlg001/tlg0012.tlg001.perseus-grc2.xml",
        "englishEdition": "urn:cts:greekLit:tlg0012.tlg001.perseus-eng3",
        "englishPath": "data/tlg0012/tlg001/tlg0012.tlg001.perseus-eng3.xml",
    },
    "herodotus": {
        "author": "Herodotus",
        "work": "Histories",
        "authorHoldoutId": "AF-HERODOTUS",
        "urn": "urn:cts:greekLit:tlg0016.tlg001",
        "edition": "urn:cts:greekLit:tlg0016.tlg001.perseus-grc2",
        "path": "data/tlg0016/tlg001/tlg0016.tlg001.perseus-grc2.xml",
        "englishEdition": "urn:cts:greekLit:tlg0016.tlg001.perseus-eng2",
        "englishPath": "data/tlg0016/tlg001/tlg0016.tlg001.perseus-eng2.xml",
    },
    "persians": {
        "author": "Aeschylus",
        "work": "Persians",
        "authorHoldoutId": "AF-AESCHYLUS",
        "urn": "urn:cts:greekLit:tlg0085.tlg002",
        "edition": "urn:cts:greekLit:tlg0085.tlg002.perseus-grc2",
        "path": "data/tlg0085/tlg002/tlg0085.tlg002.perseus-grc2.xml",
        "englishEdition": "urn:cts:greekLit:tlg0085.tlg002.perseus-eng2",
        "englishPath": "data/tlg0085/tlg002/tlg0085.tlg002.perseus-eng2.xml",
    },
    "seven": {
        "author": "Aeschylus",
        "work": "Seven Against Thebes",
        "authorHoldoutId": "AF-AESCHYLUS",
        "urn": "urn:cts:greekLit:tlg0085.tlg004",
        "edition": "urn:cts:greekLit:tlg0085.tlg004.perseus-grc2",
        "path": "data/tlg0085/tlg004/tlg0085.tlg004.perseus-grc2.xml",
        "englishEdition": "urn:cts:greekLit:tlg0085.tlg004.perseus-eng2",
        "englishPath": "data/tlg0085/tlg004/tlg0085.tlg004.perseus-eng2.xml",
    },
    "thucydides": {
        "author": "Thucydides",
        "work": "History of the Peloponnesian War",
        "authorHoldoutId": "AF-THUCYDIDES",
        "urn": "urn:cts:greekLit:tlg0003.tlg001",
        "edition": "urn:cts:greekLit:tlg0003.tlg001.perseus-grc2",
        "path": "data/tlg0003/tlg001/tlg0003.tlg001.perseus-grc2.xml",
        "englishEdition": "urn:cts:greekLit:tlg0003.tlg001.perseus-eng4",
        "englishPath": "data/tlg0003/tlg001/tlg0003.tlg001.perseus-eng4.xml",
    },
    "pindar_olympian": {
        "author": "Pindar",
        "work": "Olympian Odes",
        "authorHoldoutId": "AF-PINDAR",
        "urn": "urn:cts:greekLit:tlg0033.tlg001",
        "edition": "urn:cts:greekLit:tlg0033.tlg001.perseus-grc2",
        "path": "data/tlg0033/tlg001/tlg0033.tlg001.perseus-grc2.xml",
        "englishEdition": "urn:cts:greekLit:tlg0033.tlg001.perseus-eng2",
        "englishPath": "data/tlg0033/tlg001/tlg0033.tlg001.perseus-eng2.xml",
    },
}


def line_unit(
    unit_id: str,
    work: str,
    bundle: str,
    family: str,
    container: str | None,
    container_n: int | None,
    start: int,
    end: int,
    rationale: str,
) -> dict:
    return {
        "id": unit_id,
        "workId": work,
        "witnessBundleId": bundle,
        "originFamilyId": family,
        "selector": {
            "kind": "line-range",
            "containerSubtype": container,
            "containerN": container_n,
            "start": start,
            "end": end,
        },
        "rationale": rationale,
    }


def prose_unit(
    unit_id: str,
    work: str,
    bundle: str,
    family: str,
    start: tuple[int, int, int],
    end: tuple[int, int, int],
    rationale: str,
) -> dict:
    return {
        "id": unit_id,
        "workId": work,
        "witnessBundleId": bundle,
        "originFamilyId": family,
        "selector": {
            "kind": "section-range",
            "start": list(start),
            "end": list(end),
        },
        "rationale": rationale,
    }


NAMED = [
    line_unit("phaeacia-origin", "odyssey", "wb-phaeacia", "OF-TXT-HOMER-ODYSSEY", "book", 6, 1, 12, "Poseidon-linked ancestry and former broad-land settlement."),
    line_unit("phaeacia-city", "odyssey", "wb-phaeacia", "OF-TXT-HOMER-ODYSSEY", "book", 6, 255, 272, "City approach, harbour, assembly, ships, and palace directions."),
    line_unit("phaeacia-palace", "odyssey", "wb-phaeacia", "OF-TXT-HOMER-ODYSSEY", "book", 7, 81, 132, "Palace approach, built wealth, and royal household."),
    line_unit("phaeacia-ships", "odyssey", "wb-phaeacia", "OF-TXT-HOMER-ODYSSEY", "book", 8, 555, 570, "Distinctive self-guiding ships and destination knowledge."),
    line_unit("phaeacia-poseidon", "odyssey", "wb-phaeacia", "OF-TXT-HOMER-ODYSSEY", "book", 13, 125, 187, "Poseidon petrifies one ship; city enclosure remains a threatened or averted event."),
    prose_unit("ecbatana-circuits", "herodotus", "wb-ecbatana", "OF-TXT-HERODOTUS-HISTORIES", (1, 98, 1), (1, 99, 2), "Royal foundation, seven wall circuits, palace, treasury, and governance."),
    line_unit("aeschylus-force-catalogue", "persians", "wb-aeschylus-persian-war", "OF-TXT-AESCHYLUS-PERSIANS", None, None, 41, 115, "Imperial force and geographic catalogue."),
    line_unit("aeschylus-defeat-response", "persians", "wb-aeschylus-persian-war", "OF-TXT-AESCHYLUS-PERSIANS", None, None, 249, 285, "Reported destruction of the expedition and royal response."),
    line_unit("aeschylus-salamis", "persians", "wb-aeschylus-persian-war", "OF-TXT-AESCHYLUS-PERSIANS", None, None, 337, 477, "Naval asymmetry, Greek freedom cry, Athenian survival, and Persian defeat."),
    line_unit("aeschylus-hubris-warning", "persians", "wb-aeschylus-persian-war", "OF-TXT-AESCHYLUS-PERSIANS", None, None, 739, 831, "Divine warning, imperial overreach, and prospective further defeat."),
    prose_unit("herodotus-invasion-scale", "herodotus", "wb-herodotus-persian-war", "OF-TXT-HERODOTUS-HISTORIES", (7, 20, 1), (7, 21, 2), "Maximal imperial invasion and force assembly."),
    prose_unit("herodotus-athens-preserves-greece", "herodotus", "wb-herodotus-persian-war", "OF-TXT-HERODOTUS-HISTORIES", (7, 139, 1), (7, 139, 6), "Authorial counterfactual that Athenian resistance preserved Greece."),
    prose_unit("herodotus-divine-aftermath", "herodotus", "wb-herodotus-persian-war", "OF-TXT-HERODOTUS-HISTORIES", (8, 109, 1), (8, 109, 5), "Themistoclean restraint and attribution of Persian defeat to gods and heroes."),
    prose_unit("thucydides-atalante-status", "thucydides", "wb-thucydides-atalante-status", "OF-TXT-THUCYDIDES-HISTORY", (2, 32, 1), (2, 32, 1), "Atalante is explicitly an uninhabited island before Athenian fortification."),
    prose_unit("thucydides-inundation", "thucydides", "wb-thucydides-inundation", "OF-TXT-THUCYDIDES-HISTORY", (3, 89, 1), (3, 89, 5), "Earthquake, sea withdrawal and return, inhabited Orobiae damage, and Atalante fort loss."),
]


PURPOSIVE = [
    prose_unit("control-minos", "thucydides", "wb-control-minos", "OF-TXT-THUCYDIDES-HISTORY", (1, 4, 1), (1, 4, 1), "Positive structural control for historiographic thalassocracy."),
    line_unit("control-aeolia", "odyssey", "wb-control-aeolia", "OF-TXT-HOMER-ODYSSEY", "book", 10, 1, 76, "Adjacent Homeric island-society control."),
    line_unit("control-cyclopes-geography", "odyssey", "wb-control-cyclopes", "OF-TXT-HOMER-ODYSSEY", "book", 9, 105, 149, "Homeric island-geography control."),
    line_unit("control-cyclopes-poseidon", "odyssey", "wb-control-cyclopes", "OF-TXT-HOMER-ODYSSEY", "book", 9, 500, 542, "Homeric Poseidon and punishment control."),
    prose_unit("control-babylon", "herodotus", "wb-control-babylon", "OF-TXT-HERODOTUS-HISTORIES", (1, 178, 1), (1, 187, 5), "Next extended Herodotean capital and hydraulic-work control."),
    prose_unit("control-cambyses-ethiopia", "herodotus", "wb-control-cambyses-ethiopia", "OF-TXT-HERODOTUS-HISTORIES", (3, 17, 1), (3, 25, 7), "Failed non-Greek royal expedition control."),
    prose_unit("control-darius-scythia-pursuit", "herodotus", "wb-control-darius-scythia", "OF-TXT-HERODOTUS-HISTORIES", (4, 126, 1), (4, 136, 4), "Imperial pursuit, resistance, and retreat control."),
    prose_unit("control-darius-scythia-retreat", "herodotus", "wb-control-darius-scythia", "OF-TXT-HERODOTUS-HISTORIES", (4, 142, 1), (4, 144, 3), "Terminal retreat fragment of the Scythian control."),
    prose_unit("control-potidaea", "herodotus", "wb-control-potidaea", "OF-TXT-HERODOTUS-HISTORIES", (8, 127, 1), (8, 129, 3), "Siege, sea withdrawal, violent return, and Poseidon attribution."),
    prose_unit("control-athens-plague", "thucydides", "wb-control-athens-plague", "OF-TXT-THUCYDIDES-HISTORY", (2, 47, 1), (2, 54, 5), "Earlier urban non-military catastrophe control."),
    prose_unit("control-sicily-scope", "thucydides", "wb-control-sicilian-finale", "OF-TXT-THUCYDIDES-HISTORY", (6, 1, 1), (6, 1, 2), "Sicilian expedition geography and scale."),
    prose_unit("control-sicily-motive", "thucydides", "wb-control-sicilian-finale", "OF-TXT-THUCYDIDES-HISTORY", (6, 6, 1), (6, 6, 3), "Imperial expedition motive and declared aims."),
    prose_unit("control-sicily-finale", "thucydides", "wb-control-sicilian-finale", "OF-TXT-THUCYDIDES-HISTORY", (7, 84, 1), (7, 87, 6), "Bounded Athenian naval-expedition catastrophe."),
    line_unit("control-seven-thebes", "seven", "wb-control-seven-thebes", "OF-TXT-AESCHYLUS-SEVEN", None, None, 422, 451, "Extant Aeschylean siege and hubris control."),
    line_unit("control-deucalion", "pindar_olympian", "wb-control-deucalion", "OF-TXT-PINDAR-OLYMPIAN", "poem", 9, 40, 55, "Early preserved Deucalion flood and foundation lyric, including the inundation statement."),
    line_unit("control-achaean-wall", "iliad", "wb-control-achaean-wall", "OF-TXT-HOMER-ILIAD", "book", 12, 1, 33, "Poseidon-linked fortification erasure and flood control."),
    prose_unit("control-melos-opening", "thucydides", "wb-control-melos", "OF-TXT-THUCYDIDES-HISTORY", (5, 84, 1), (5, 84, 3), "Island identity and Athenian encirclement."),
    prose_unit("control-melos-freedom", "thucydides", "wb-control-melos", "OF-TXT-THUCYDIDES-HISTORY", (5, 89, 1), (5, 97, 1), "Empire and freedom role-reversal control."),
    prose_unit("control-melos-destruction", "thucydides", "wb-control-melos", "OF-TXT-THUCYDIDES-HISTORY", (5, 112, 1), (5, 116, 4), "Terminal siege and civic destruction control."),
]


def digest_bytes(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def digest_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize(text: str) -> str:
    return " ".join(text.split())


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def node_text(node: ET.Element) -> str:
    pieces: list[str] = []

    def walk(current: ET.Element) -> None:
        if current.text:
            pieces.append(current.text)
        for child in current:
            child_name = local_name(child.tag)
            if child_name == "choice":
                alternatives = {
                    local_name(alternative.tag): alternative
                    for alternative in child
                }
                selected = next(
                    (
                        alternatives[name]
                        for name in CHOICE_PRECEDENCE
                        if name in alternatives
                    ),
                    None,
                )
                if selected is not None:
                    walk(selected)
            elif child_name in {"del", "surplus"}:
                pass
            elif child_name == "gap":
                pieces.append("⟦TEXTUAL_LACUNA⟧")
            elif child_name not in EXCLUDED_TAGS:
                walk(child)
            if child.tail:
                pieces.append(child.tail)

    walk(node)
    return normalize(" ".join(pieces))


def containers(root: ET.Element, subtype: str | None) -> list[ET.Element]:
    if subtype is None:
        return [root]
    return [
        node
        for node in root.findall(".//tei:div", NS)
        if (node.get("subtype") or "").lower() == subtype.lower()
    ]


def select_container(root: ET.Element, subtype: str | None, n: int | None) -> ET.Element:
    matches = [
        node for node in containers(root, subtype) if n is None or node.get("n") == str(n)
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected one {subtype} {n}, found {len(matches)}")
    return matches[0]


def numeric_children(parent: ET.Element, kind: str) -> list[tuple[int, ET.Element]]:
    nodes = parent.findall(".//tei:l", NS)
    values = []
    for node in nodes:
        label = str(node.get("n") or "")
        if label.isdigit():
            values.append((int(label), node))
    return values


def prose_sections(root: ET.Element) -> list[tuple[tuple[int, int, int], ET.Element]]:
    values = []
    for book in containers(root, "book"):
        book_n = str(book.get("n") or "")
        if not book_n.isdigit():
            continue
        for chapter in [
            node
            for node in book.findall("./tei:div", NS)
            if (node.get("subtype") or "").lower() == "chapter"
        ]:
            chapter_n = str(chapter.get("n") or "")
            if not chapter_n.isdigit():
                continue
            sections = [
                node
                for node in chapter.findall("./tei:div", NS)
                if (node.get("subtype") or "").lower() == "section"
            ]
            if not sections:
                values.append(((int(book_n), int(chapter_n), 1), chapter))
                continue
            for section in sections:
                section_n = str(section.get("n") or "")
                if section_n.isdigit():
                    values.append(
                        ((int(book_n), int(chapter_n), int(section_n)), section)
                    )
    return values


def extract(root: ET.Element, selector: dict) -> tuple[list[object], str]:
    if selector["kind"] == "section-range":
        start, end = tuple(selector["start"]), tuple(selector["end"])
        chosen = [
            (label, node)
            for label, node in prose_sections(root)
            if start <= label <= end
        ]
        labels: list[object] = [".".join(map(str, label)) for label, _ in chosen]
        if not chosen or chosen[0][0] != start or chosen[-1][0] != end:
            raise ValueError(f"Incomplete prose selector {selector}: {labels[:1]}..{labels[-1:]}")
        return labels, normalize(" ".join(node_text(node) for _, node in chosen))
    parent = select_container(
        root,
        selector.get("containerSubtype"),
        selector.get("containerN"),
    )
    start, end = selector["start"], selector["end"]
    chosen = [
        (label, node)
        for label, node in numeric_children(parent, selector["kind"])
        if start <= label <= end
    ]
    labels = [label for label, _ in chosen]
    expected = list(range(start, end + 1))
    if labels != expected:
        raise ValueError(f"Incomplete selector {selector}: got {labels[:3]}..{labels[-3:]}")
    text = normalize(" ".join(node_text(node) for _, node in chosen))
    return labels, text


def citation(selector: dict) -> str:
    if selector["kind"] == "section-range":
        start = ".".join(map(str, selector["start"]))
        end = ".".join(map(str, selector["end"]))
        return f"{start}-{end}"
    prefix = ""
    if selector.get("containerN") is not None:
        prefix = f"{selector['containerN']}."
    return f"{prefix}{selector['start']}-{selector['end']}"


def repository_commit() -> str:
    result = subprocess.run(
        ["git", "-C", str(CORPUS), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def load_roots() -> dict[str, ET.Element]:
    return {
        work_id: ET.parse(CORPUS / record["path"]).getroot()
        for work_id, record in WORKS.items()
    }


def unit_record(unit: dict, roots: dict[str, ET.Element], role: str) -> dict:
    work = WORKS[unit["workId"]]
    path = CORPUS / work["path"]
    labels, text = extract(roots[unit["workId"]], unit["selector"])
    return {
        **unit,
        "role": role,
        "citation": citation(unit["selector"]),
        "author": work["author"],
        "authorHoldoutId": work["authorHoldoutId"],
        "work": work["work"],
        "workUrn": work["urn"],
        "editionUrn": work["edition"],
        "sourcePath": work["path"],
        "sourceFileSha256": digest_bytes(path),
        "labelCount": len(labels),
        "firstLabel": labels[0],
        "lastLabel": labels[-1],
        "wordCount": len(text.split()),
        "normalizedTextSha256": digest_text(text),
        "selectedAfterTargetKnown": role != "seeded-random-control",
    }


def line_overlap(selector: dict, other: dict, buffer_size: int) -> bool:
    if other["kind"] != "line-range":
        return False
    if selector.get("containerN") != other.get("containerN"):
        return False
    return not (
        selector["end"] < other["start"] - buffer_size
        or selector["start"] > other["end"] + buffer_size
    )


def prose_overlap(selector: dict, other: dict, chapter_buffer: int) -> bool:
    if other["kind"] != "section-range":
        return False
    start, end = tuple(selector["start"]), tuple(selector["end"])
    other_start, other_end = tuple(other["start"]), tuple(other["end"])
    if start[0] != other_start[0]:
        return False
    return not (
        end[1] < other_start[1] - chapter_buffer
        or start[1] > other_end[1] + chapter_buffer
    )


def random_selector(
    paired: dict,
    roots: dict[str, ET.Element],
    exclusions: list[dict],
) -> dict:
    selector = paired["selector"]
    work_id = paired["workId"]
    root = roots[work_id]
    same_work = [unit for unit in exclusions if unit["workId"] == work_id]
    if selector["kind"] == "section-range":
        source_labels, _ = extract(root, selector)
        span = len(source_labels)
        sections = prose_sections(root)
        eligible_prose = []
        for index in range(0, len(sections) - span + 1):
            window = sections[index : index + span]
            if window[0][0][0] != window[-1][0][0]:
                continue
            candidate = {
                "kind": "section-range",
                "start": list(window[0][0]),
                "end": list(window[-1][0]),
            }
            if any(
                prose_overlap(
                    candidate,
                    unit["selector"],
                    0 if unit.get("randomControl") else 3,
                )
                for unit in same_work
            ):
                continue
            eligible_prose.append(candidate)
        if not eligible_prose:
            raise ValueError(f"No eligible random controls for {paired['id']}")
        key = digest_text(f"{SEED}:{paired['id']}")
        return eligible_prose[0 if int(key, 16) % 2 == 0 else -1]
    span = selector["end"] - selector["start"] + 1
    subtype = selector.get("containerSubtype")
    eligible: list[dict] = []
    for parent in containers(root, subtype):
        container_n = parent.get("n")
        if container_n is None or not container_n.isdigit():
            if subtype is not None:
                continue
            numeric_container = None
        else:
            numeric_container = int(container_n)
        values = numeric_children(parent, "line-range")
        labels = [label for label, _ in values]
        for index in range(0, len(labels) - span + 1):
            window = labels[index : index + span]
            if window != list(range(window[0], window[0] + span)):
                continue
            candidate = {
                "kind": selector["kind"],
                "containerSubtype": subtype,
                "containerN": numeric_container,
                "start": window[0],
                "end": window[-1],
            }
            if any(
                line_overlap(
                    candidate,
                    unit["selector"],
                    0 if unit.get("randomControl") else 30,
                )
                for unit in same_work
            ):
                continue
            eligible.append(candidate)
    if not eligible:
        raise ValueError(f"No eligible random controls for {paired['id']}")
    key = digest_text(f"{SEED}:{paired['id']}")
    return eligible[0 if int(key, 16) % 2 == 0 else -1]


def random_record(
    paired: dict,
    roots: dict[str, ET.Element],
    exclusions: list[dict],
) -> dict:
    random_work = paired["workId"]
    match_quality = "same-work-same-span"
    try:
        selector = random_selector(paired, roots, exclusions)
    except ValueError:
        random_work = AUTHOR_GENRE_FALLBACKS.get(paired["workId"], "")
        if not random_work:
            raise
        fallback = {**paired, "workId": random_work}
        selector = random_selector(fallback, roots, exclusions)
        match_quality = "same-author-same-genre-same-span-fallback"
    unit = {
        "id": f"random-for-{paired['id']}",
        "workId": random_work,
        "witnessBundleId": f"wb-random-{paired['witnessBundleId'].removeprefix('wb-')}",
        "originFamilyId": (
            paired["originFamilyId"]
            if random_work == paired["workId"]
            else "OF-TXT-AESCHYLUS-SEVEN"
        ),
        "selector": selector,
        "rationale": "Seeded same-span control selected without semantic scoring; match quality is explicit.",
        "pairedUnitId": paired["id"],
        "matchQuality": match_quality,
    }
    return unit_record(unit, roots, "seeded-random-control")


def build() -> dict:
    actual_commit = repository_commit()
    if actual_commit != COMMIT:
        raise ValueError(f"Corpus commit drift: expected {COMMIT}, got {actual_commit}")
    roots = load_roots()
    named = [unit_record(unit, roots, "named-comparandum") for unit in NAMED]
    purposive = [unit_record(unit, roots, "purposive-control") for unit in PURPOSIVE]
    exclusions = NAMED + PURPOSIVE
    random_controls = []
    random_exclusions = list(exclusions)
    ordered_named = sorted(
        NAMED,
        key=lambda unit: (-len(extract(roots[unit["workId"]], unit["selector"])[0]), unit["id"]),
    )
    for unit in ordered_named:
        record = random_record(unit, roots, random_exclusions)
        random_controls.append(record)
        random_exclusions.append(
            {
                "workId": record["workId"],
                "selector": record["selector"],
                "randomControl": True,
            }
        )
    named_order = {unit["id"]: index for index, unit in enumerate(NAMED)}
    random_controls.sort(key=lambda record: named_order[record["pairedUnitId"]])
    origin_families = sorted(
        {unit["originFamilyId"] for unit in named + purposive + random_controls}
    )
    edition_registry = []
    for work_id, work in WORKS.items():
        greek_path = CORPUS / work["path"]
        english_path = CORPUS / work["englishPath"]
        edition_registry.append(
            {
                "workId": work_id,
                "workUrn": work["urn"],
                "authorHoldoutId": work["authorHoldoutId"],
                "greekEditionUrn": work["edition"],
                "greekPath": work["path"],
                "greekFileSha256": digest_bytes(greek_path),
                "englishEditionUrn": work["englishEdition"],
                "englishPath": work["englishPath"],
                "englishFileSha256": digest_bytes(english_path),
            }
        )
    return {
        "schemaVersion": "1.0.0",
        "createdAt": "2026-08-13",
        "goalStatus": "active",
        "claimBoundary": (
            "This seal fixes textual inputs before relation coding. It does not "
            "establish borrowing, historical truth, or a geographic Atlantis."
        ),
        "source": {
            "repository": "https://github.com/PerseusDL/canonical-greekLit",
            "commit": COMMIT,
            "repositoryLicense": "CC BY-SA 4.0 per license.md",
            "languageAuthority": "Ancient Greek editions listed per witness",
        },
        "editionRegistry": edition_registry,
        "selection": {
            "namedComparanda": "exploratory and chosen after resemblance to Plato was known",
            "purposiveControls": "exploratory matched controls chosen after the target was known",
            "randomControls": "seeded and frozen before relation coding; same-work where feasible, with disclosed same-author genre fallback otherwise",
            "randomSeed": SEED,
            "randomAlgorithm": "SHA-256(seed:pairedUnitId) parity selects the first or last sorted eligible same-span window",
            "lineBuffer": 30,
            "chapterBuffer": 3,
            "fallbackRule": "If a same-work line window is impossible after exclusions, use an unscored same-author, same-genre work and disclose the fallback.",
        },
        "counts": {
            "namedFragments": len(named),
            "namedWitnessBundles": len({unit["witnessBundleId"] for unit in named}),
            "purposiveControlFragments": len(purposive),
            "seededRandomControls": len(random_controls),
            "seededRandomControlBundles": len(
                {unit["witnessBundleId"] for unit in random_controls}
            ),
            "originFamilies": len(origin_families),
        },
        "namedComparanda": named,
        "purposiveControls": purposive,
        "seededRandomControls": random_controls,
        "originFamilies": origin_families,
        "codingStatus": "witnesses_frozen_ready_for_packet_generation",
        "limits": [
            "Passage selection for named comparanda remains post-selected and exploratory.",
            "Passages from one author-work origin family do not become independent votes.",
            "Some purposive controls are much longer and are sensitivity controls, not primary null draws.",
            "Famous passages may remain recognizable after entity masking.",
            "English coding-aid files are frozen, but exact bilingual alignment remains part of the packet-seal gate.",
            "The seeded random sample calibrates this frozen corpus design, not all Greek literature.",
        ],
        "excludedFromThisFreeze": [
            "Helike: the event predates Plato, but detailed surviving literary narratives are later; geological evidence remains in the separate event lane.",
            "Stesichorus, Hellanicus, and Hanno: absent from this frozen local corpus or chronologically disputed; they remain external transmission leads, not silent negative controls.",
        ],
    }


def render_markdown(result: dict) -> str:
    lines = [
        "# Frozen textual witnesses and controls",
        "",
        "## Decision",
        "",
        "The candidate and control source units are now fixed before relation coding.",
        "This prevents later passage-boundary tuning, but it does not undo the earlier",
        "resemblance-based selection of the named comparanda. No relation codes have",
        "been assigned and Atlantis remains unidentified.",
        "",
        "## Source and selection",
        "",
        f"- PerseusDL commit: `{result['source']['commit']}`",
        f"- Repository licence: {result['source']['repositoryLicense']}",
        f"- Seeded-control key: `{result['selection']['randomSeed']}`",
        "- Greek is the language authority; every excerpt is bound to its TEI file and normalized-text SHA-256.",
        "- Named and purposive passages are exploratory/post-selected; only the random-window draw was frozen without semantic scoring.",
        "",
        "## Named comparanda",
        "",
        "| Unit | CTS range | Witness bundle | Origin family | Greek words |",
        "|---|---|---|---|---:|",
    ]
    for unit in result["namedComparanda"]:
        lines.append(
            f"| `{unit['id']}` | `{unit['workUrn']}:{unit['citation']}` | "
            f"`{unit['witnessBundleId']}` | `{unit['originFamilyId']}` | {unit['wordCount']} |"
        )
    lines.extend(
        [
            "",
            "## Purposive and seeded controls",
            "",
            "| Unit | Role | CTS range | Paired unit | Greek words |",
            "|---|---|---|---|---:|",
        ]
    )
    for unit in result["purposiveControls"] + result["seededRandomControls"]:
        lines.append(
            f"| `{unit['id']}` | {unit['role']} | `{unit['workUrn']}:{unit['citation']}` | "
            f"`{unit.get('pairedUnitId', 'n/a')}` | {unit['wordCount']} |"
        )
    lines.extend(
        [
            "",
            "## Epistemic boundary",
            "",
            "- Six named witness bundles collapse further to four author-work origin families; passage count is not corroboration count.",
            "- Aeschylus and Herodotus are separate Persian-war witnesses. Their passages are never merged into one source family.",
            "- Thucydides 2.32 establishes Atalante's prior uninhabited status; 3.89 separately records the earthquake and inundation sequence.",
            "- Helike, Stesichorus, Hellanicus, and Hanno are excluded for the reasons recorded in the machine-readable seal; exclusion is not evidence of absence.",
            "- The next gate is a sealed masking map, packet order, ontology, and scoring key. Coding before that seal would invalidate the confirmatory stage.",
            "",
            "**Goal status:** active. This freeze identifies no city or source complex.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    result = build()
    JSON_OUT.write_text(
        json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    MD_OUT.write_text(render_markdown(result), encoding="utf-8")
    print(JSON_OUT)
    print(MD_OUT)


if __name__ == "__main__":
    main()
