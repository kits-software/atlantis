from __future__ import annotations

import argparse
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CORPUS = ROOT / "sources" / "cache" / "perseus-canonical-greekLit"
DEFAULT_OUTPUT = ROOT / "research" / "phase2" / "background-corpus-scan.json"
TEI = {"tei": "http://www.tei-c.org/ns/1.0"}
EXCLUDED_TEXT_ELEMENTS = {"note", "bibl"}
AUTHORS = {
    "tlg0003": "Thucydides",
    "tlg0006": "Euripides",
    "tlg0010": "Isocrates",
    "tlg0011": "Sophocles",
    "tlg0012": "Homer",
    "tlg0016": "Herodotus",
    "tlg0020": "Hesiod",
    "tlg0033": "Pindar",
    "tlg0085": "Aeschylus",
}
AUTHOR_WORK_ALLOWLIST = {
    "tlg0010": {f"tlg{number:03d}" for number in range(1, 17)},
}
EDITION_ORDER = (
    "perseus-eng2",
    "perseus-eng3",
    "perseus-eng4",
    "perseus-eng6",
    "1st1K-eng1",
    "1st1K-eng2",
)
WINDOW_WORDS = 250
WINDOW_STRIDE = 125
JOIN_THRESHOLD = 3
MAX_REPORTED_WINDOWS = 10


def compile_condition(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern, re.IGNORECASE)


MODULES = {
    "maritime_polity": [
        compile_condition(
            r"\b(seas?|oceans?|oceanic|islands?|harbou?rs?|ships?|navies|navy|fleets?|maritime)\b"
        ),
        compile_condition(
            r"\b(king|queen|palace|city|empire|rule|wealth|gold|silver|bronze|coloni)\w*\b"
        ),
    ],
    "engineered_center": [
        compile_condition(
            r"\b(rings?|ringed|circles?|circled|circuit\w*|concentric|encircl\w*)\b"
        ),
        compile_condition(r"\b(wall|palace|city|capital|moat|canal)\w*\b"),
    ],
    "imperial_war": [
        compile_condition(
            r"\b(invad\w*|invasion\w*|attack\w*|conquer\w*|enslav\w*|subdu\w*|wars?|warred|warring)\b"
        ),
        compile_condition(r"\b(Hellas|Greece|Greeks?|Athens|Athenians?)\b"),
    ],
    "athens_saviour": [
        compile_condition(r"\b(Athens|Athenians?)\b"),
        compile_condition(r"\b(sav|preserv|freedom|free|deliver)\w*\b"),
    ],
    "water_catastrophe": [
        compile_condition(
            r"\b(seas?|oceans?|waters?|flood\w*|tides?|rivers?|waves?)\b"
        ),
        compile_condition(
            r"\b(earthquake|shak|withdraw|return|inundat|drown|submerg|swallow|washed|carried away)\w*\b"
        ),
    ],
    "erased_place": [
        compile_condition(
            r"\b(cities|city|lands?|walls?|forts?|fortress\w*|fortification\w*|islands?|towns?|settlements?)\b"
        ),
        compile_condition(
            r"\b(disappear|destroy|eras|submerg|swallow|carried away|washed away|swept away)\w*\b"
        ),
    ],
    "moral_judgment": [
        compile_condition(
            r"\b(hubris|arrog|impiet|wicked|injustice|declin|profan|punish|retribution)\w*\b"
        ),
        compile_condition(r"\b(god|Zeus|Poseidon|divine|heaven)\w*\b"),
    ],
    "western_geography": [
        compile_condition(
            r"\b(Pillars of Heracles|Tartess\w*|Gadeira|Atlantic|Atlas|Atlantes|Hesperides|outer Ocean)\b"
        )
    ],
    "egypt_archive": [
        compile_condition(r"\b(Egypt\w*|Sais|Solon|priests?)\b"),
        compile_condition(
            r"\b(records?|writings?|written|inscriptions?|pillars?|archives?|tablets?|stelae?)\b"
        ),
    ],
}

DIAGNOSTIC_JOINS = {
    "ring_center_and_west": {"engineered_center", "western_geography"},
    "ring_center_west_and_catastrophe": {
        "engineered_center",
        "western_geography",
        "water_catastrophe",
    },
    "ring_center_west_and_erasure": {
        "engineered_center",
        "western_geography",
        "erased_place",
    },
    "western_maritime_war_and_catastrophe": {
        "western_geography",
        "maritime_polity",
        "imperial_war",
        "water_catastrophe",
    },
    "athens_war_and_catastrophe": {
        "imperial_war",
        "athens_saviour",
        "water_catastrophe",
    },
    "egypt_west_and_ring_center": {
        "egypt_archive",
        "western_geography",
        "engineered_center",
    },
    "full_nine_module_bundle": set(MODULES),
}


def corpus_commit(corpus: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(corpus), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def english_files(corpus: Path) -> list[Path]:
    chosen: list[Path] = []
    for author_id in AUTHORS:
        author_dir = corpus / "data" / author_id
        if not author_dir.exists():
            continue
        for work_dir in sorted(path for path in author_dir.iterdir() if path.is_dir()):
            allowlist = AUTHOR_WORK_ALLOWLIST.get(author_id)
            if allowlist is not None and work_dir.name not in allowlist:
                continue
            candidates = [
                path
                for path in work_dir.glob("*.xml")
                if re.search(r"(?:perseus|1st1K)-eng\d+\.xml$", path.name)
            ]
            if not candidates:
                continue
            candidates.sort(
                key=lambda path: next(
                    (
                        index
                        for index, label in enumerate(EDITION_ORDER)
                        if label in path.name
                    ),
                    len(EDITION_ORDER),
                )
            )
            chosen.append(candidates[0])
    return chosen


def translation_text(node: ET.Element) -> str:
    parts: list[str] = []
    if node.text:
        parts.append(node.text)
    for child in node:
        local_name = child.tag.rsplit("}", 1)[-1]
        if local_name not in EXCLUDED_TEXT_ELEMENTS:
            parts.append(translation_text(child))
        if child.tail:
            parts.append(child.tail)
    return " ".join(" ".join(parts).split())


def metadata_and_text(path: Path) -> tuple[str, str, str]:
    tree = ET.parse(path)
    root = tree.getroot()
    title = root.findtext(
        ".//tei:teiHeader/tei:fileDesc/tei:titleStmt/tei:title", namespaces=TEI
    )
    author = root.findtext(
        ".//tei:teiHeader/tei:fileDesc/tei:titleStmt/tei:author", namespaces=TEI
    )
    text_node = root.find(".//tei:text", TEI)
    if text_node is None:
        return author or "unknown", title or path.stem, ""
    text = translation_text(text_node)
    return author or "unknown", title or path.stem, text


def windows(words: list[str]) -> list[tuple[int, str]]:
    if not words:
        return []
    result = []
    for start in range(0, len(words), WINDOW_STRIDE):
        chunk = words[start : start + WINDOW_WORDS]
        if len(chunk) < 50:
            break
        result.append((start, " ".join(chunk)))
    return result


def module_evidence(text: str) -> dict[str, list[str]]:
    evidence = {}
    for name, conditions in MODULES.items():
        matches = [condition.search(text) for condition in conditions]
        if all(matches):
            evidence[name] = [match.group(0) for match in matches if match]
    return evidence


def compact_excerpt(text: str, limit: int = 420) -> str:
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0] + "…"


def scan(corpus: Path) -> dict[str, object]:
    files = english_files(corpus)
    author_works: Counter[str] = Counter()
    author_words: Counter[str] = Counter()
    module_windows: Counter[str] = Counter()
    module_documents: dict[str, set[str]] = defaultdict(set)
    module_authors: dict[str, set[str]] = defaultdict(set)
    joint_windows: list[dict[str, object]] = []
    joint_score_distribution: Counter[int] = Counter()
    diagnostic_join_counts: Counter[str] = Counter()

    for path in files:
        author, title, text = metadata_and_text(path)
        words = text.split()
        author_works[author] += 1
        author_words[author] += len(words)
        relative = str(path.relative_to(corpus))

        for start, chunk in windows(words):
            evidence = module_evidence(chunk)
            matches = list(evidence)
            match_set = set(matches)
            for module in matches:
                module_windows[module] += 1
                module_documents[module].add(relative)
                module_authors[module].add(author)
            for name, required_modules in DIAGNOSTIC_JOINS.items():
                if required_modules <= match_set:
                    diagnostic_join_counts[name] += 1
            if len(matches) >= JOIN_THRESHOLD:
                joint_score_distribution[len(matches)] += 1
                joint_windows.append(
                    {
                        "author": author,
                        "title": title,
                        "source_file": relative,
                        "word_offset": start,
                        "modules": matches,
                        "lexical_evidence": evidence,
                        "excerpt": compact_excerpt(chunk),
                    }
                )
    joint_windows.sort(
        key=lambda record: (
            -len(record["modules"]),
            record["author"],
            record["title"],
            record["word_offset"],
        )
    )
    module_summary = {
        module: {
            "window_count": module_windows[module],
            "document_count": len(module_documents[module]),
            "author_count": len(module_authors[module]),
        }
        for module in MODULES
    }
    return {
        "schema_version": "1.0.0",
        "generated_at": "2026-07-24",
        "claim_boundary": (
            "A translation-keyword co-occurrence scan is a discovery aid and "
            "background control. It neither proves semantic dependence nor "
            "establishes absence from the Greek originals."
        ),
        "corpus": {
            "repository": "https://github.com/PerseusDL/canonical-greekLit",
            "commit": corpus_commit(corpus),
            "selected_author_ids": AUTHORS,
            "work_allowlist": {
                author: sorted(works)
                for author, works in AUTHOR_WORK_ALLOWLIST.items()
            },
            "edition_preference": EDITION_ORDER,
            "work_count": len(files),
            "word_count": sum(author_words.values()),
            "window_words": WINDOW_WORDS,
            "window_stride": WINDOW_STRIDE,
            "joint_threshold": JOIN_THRESHOLD,
        },
        "author_summary": {
            author: {
                "work_count": author_works[author],
                "word_count": author_words[author],
            }
            for author in sorted(author_works)
        },
        "modules": {
            name: [condition.pattern for condition in conditions]
            for name, conditions in MODULES.items()
        },
        "module_summary": module_summary,
        "joint_window_count": len(joint_windows),
        "joint_score_distribution": {
            str(score): count
            for score, count in sorted(joint_score_distribution.items())
        },
        "maximum_module_count": max(joint_score_distribution, default=0),
        "diagnostic_join_summary": {
            name: {
                "required_modules": sorted(required_modules),
                "window_count": diagnostic_join_counts[name],
            }
            for name, required_modules in DIAGNOSTIC_JOINS.items()
        },
        "reported_joint_windows": joint_windows[:MAX_REPORTED_WINDOWS],
        "reported_joint_window_limit": MAX_REPORTED_WINDOWS,
        "goal_status": "active",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = scan(args.corpus.resolve())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(args.output)


if __name__ == "__main__":
    main()
