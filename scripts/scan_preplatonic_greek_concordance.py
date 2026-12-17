from __future__ import annotations

import argparse
import json
import re
import subprocess
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from scan_preplatonic_corpus import (
    AUTHORS,
    AUTHOR_WORK_ALLOWLIST,
    DIAGNOSTIC_JOINS,
    TEI,
    translation_text,
)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CORPUS = ROOT / "sources" / "cache" / "perseus-canonical-greekLit"
DEFAULT_OUTPUT = (
    ROOT / "research" / "phase2" / "preplatonic-greek-concordance.json"
)
GREEK_EDITION_ORDER = ("perseus-grc2", "perseus-grc1", "perseus-grc3")
WINDOW_WORDS = 250
WINDOW_STRIDE = 125
JOIN_THRESHOLD = 3
MAX_REPORTED_WINDOWS = 10


def compile_condition(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern)


MODULES = {
    "maritime_polity": [
        compile_condition(
            r"\b(?:θαλασσ|θαλαττ|ποντ|ωκεαν|νησ|ναυ)\w*\b"
        ),
        compile_condition(
            r"\b(?:βασιλ|ανακτορ|πλουτ|χρυσ|αργυρ|χαλκ|πολις|πολιν|"
            r"πολεως|πολει|πολεις|πολεων|πολεσι|αστυ)\w*\b"
        ),
    ],
    "engineered_center": [
        compile_condition(
            r"\b(?:κυκλ(?!ω[πψ]|αδ)|περιβολ|περιτειχ|περιρρ|αμφιτειχ)\w*\b"
        ),
        compile_condition(
            r"\b(?:τειχ|ταφρ|διωρυχ|ανακτορ|πολις|πολιν|πολεως|"
            r"πολει|πολεις|πολεων|πολεσι|αστυ)\w*\b"
        ),
    ],
    "imperial_war": [
        compile_condition(
            r"\b(?:πολεμ|στρατευ|εισβα|επιτιθ|καταστρεφ|δουλ|χειροω)\w*\b"
        ),
        compile_condition(r"\b(?:αθηναι|αθηνησι|ελλαδ|ελλην)\w*\b"),
    ],
    "athens_saviour": [
        compile_condition(r"\b(?:αθηναι|αθηνησι)\w*\b"),
        compile_condition(r"\b(?:σωζ|σωτηρ|ελευθερ|ρυο)\w*\b"),
    ],
    "water_catastrophe": [
        compile_condition(
            r"\b(?:θαλασσ|θαλαττ|ποντ|ωκεαν|υδατ|ποταμ|κυμα)\w*\b"
        ),
        compile_condition(
            r"\b(?:σεισ|κατακλυσ|επικλυσ|καταποντιζ|βυθιζ|καταδυ|"
            r"αναχωρ|καταπι)\w*\b"
        ),
    ],
    "erased_place": [
        compile_condition(
            r"\b(?:νησ|γαι|χωρ|τειχ|πολις|πολιν|πολεως|πολει|πολεις|"
            r"πολεων|πολεσι|αστυ)\w*\b"
        ),
        compile_condition(
            r"\b(?:αφαν|καταποντιζ|βυθιζ|κατακλυζ|καταδυ|εξολ|"
            r"διαφθειρ)\w*\b"
        ),
    ],
    "moral_judgment": [
        compile_condition(r"\b(?:υβρ|αδικ|ασεβ|τιμωρ|κολαζ)\w*\b"),
        compile_condition(
            r"\b(?:θεο\w*|ζευσ|ζηνα|ζηνοσ|διοσ|διι|ποσειδ\w*)\b"
        ),
    ],
    "western_geography": [
        compile_condition(
            r"\b(?:ταρτησσ|γαδειρ|ατλαντ|ατλα|εσπεριδ|ωκεαν)\w*\b"
        )
    ],
    "egypt_archive": [
        compile_condition(r"\b(?:αιγυπτ|σαις|σολων|ιερε)\w*\b"),
        compile_condition(r"\b(?:γραμμ|γραφ|στηλ|αναγραφ|υπομνημ)\w*\b"),
    ],
}


def normalize_greek(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower())
    unaccented = "".join(
        character
        for character in decomposed
        if unicodedata.category(character) != "Mn"
    )
    return unicodedata.normalize("NFC", unaccented).replace("ς", "σ")


def corpus_commit(corpus: Path) -> str:
    result = subprocess.run(
        ["git", "-C", str(corpus), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def greek_files(corpus: Path) -> list[tuple[str, Path]]:
    chosen: list[tuple[str, Path]] = []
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
                if re.search(r"perseus-grc\d+\.xml$", path.name)
            ]
            if not candidates:
                continue
            candidates.sort(
                key=lambda path: next(
                    (
                        index
                        for index, label in enumerate(GREEK_EDITION_ORDER)
                        if label in path.name
                    ),
                    len(GREEK_EDITION_ORDER),
                )
            )
            chosen.append((author_id, candidates[0]))
    return chosen


def title_and_text(path: Path) -> tuple[str, str]:
    import xml.etree.ElementTree as ET

    root = ET.parse(path).getroot()
    title = root.findtext(
        ".//tei:teiHeader/tei:fileDesc/tei:titleStmt/tei:title", namespaces=TEI
    )
    text_node = root.find(".//tei:text", TEI)
    if text_node is None:
        return title or path.stem, ""
    return title or path.stem, normalize_greek(translation_text(text_node))


def windows(words: list[str]) -> list[tuple[int, str]]:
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
    files = greek_files(corpus)
    author_works: Counter[str] = Counter()
    author_words: Counter[str] = Counter()
    module_windows: Counter[str] = Counter()
    module_documents: dict[str, set[str]] = defaultdict(set)
    module_authors: dict[str, set[str]] = defaultdict(set)
    joint_windows: list[dict[str, object]] = []
    joint_score_distribution: Counter[int] = Counter()
    diagnostic_join_counts: Counter[str] = Counter()

    for author_id, path in files:
        author = AUTHORS[author_id]
        title, text = title_and_text(path)
        words = text.split()
        relative = str(path.relative_to(corpus))
        author_works[author] += 1
        author_words[author] += len(words)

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
                        "normalized_excerpt": compact_excerpt(chunk),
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
    return {
        "schema_version": "1.0.0",
        "generated_at": "2026-07-24",
        "claim_boundary": (
            "This accent-insensitive Greek stem concordance tests translation "
            "artifacts and locates review passages. It is not lemmatized "
            "semantic coding, an absence proof, or evidence of dependence."
        ),
        "corpus": {
            "repository": "https://github.com/PerseusDL/canonical-greekLit",
            "commit": corpus_commit(corpus),
            "selected_author_ids": AUTHORS,
            "work_allowlist": {
                author: sorted(works)
                for author, works in AUTHOR_WORK_ALLOWLIST.items()
            },
            "edition_preference": GREEK_EDITION_ORDER,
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
        "module_summary": {
            module: {
                "window_count": module_windows[module],
                "document_count": len(module_documents[module]),
                "author_count": len(module_authors[module]),
            }
            for module in MODULES
        },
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
