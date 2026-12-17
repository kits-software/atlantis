"""Explore navigation barriers without joining passages from separate works."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

import freeze_plato_target as target
import scan_preplatonic_greek_concordance as greek
from scan_preplatonic_corpus import translation_text

PHASE = Path(__file__).resolve().parents[1] / "research/phase2"
CONFIG = PHASE / "shoals-screen.json"
OUT = PHASE / "shoals-hits.json"
CORPUS = greek.DEFAULT_CORPUS
BASE = PHASE / "western-name-audit.json"


def compile_patterns(config):
    if (set(config["families"]) != {"west", "substrate", "loss", "passage"}
            or config["spans"] != [60, 125, 250]
            or config["groups"] != {"navigation": ["substrate", "passage"],
                                    "western": ["substrate", "passage", "west"],
                                    "aftereffect": ["substrate", "passage", "loss"],
                                    "all": ["substrate", "passage", "loss", "west"]}):
        raise ValueError("Check screen definition")
    return re.compile(r"\b(?:" + "|".join(f"(?P<{k}>{v})" for k, v in config["families"].items()) + r")\b")


def matches(pattern, normalized):
    return [(i, m.lastgroup, m[0]) for i, word in enumerate(normalized.split()) for m in pattern.finditer(word)]


def minimal_spans(hits, group, limit):
    # The latest matching occurrence of each group gives the shortest interval
    # ending here. Discard intervals containing an earlier, complete interval.
    recent = {}
    last_start = -1
    results = []
    for i, category, _ in hits:
        if category not in group:
            continue
        recent[category] = i
        if len(recent) < len(group):
            continue
        start = min(recent.values())
        if start > last_start and i - start + 1 <= limit:
            results.append((start, i))
            last_start = start
    return results


def catalog():
    frozen = json.loads(BASE.read_text())["nameScan"]
    files = greek.greek_files(CORPUS)
    names = [str(p.relative_to(CORPUS)) for _, p in files]
    if greek.corpus_commit(CORPUS) != frozen["commit"] or len(files) != frozen["workCount"]:
        raise ValueError("Wrong comparator inventory")
    tree = subprocess.check_output(["git", "-C", str(CORPUS), "ls-tree", "-r", frozen["commit"], "--", *names])
    if hashlib.sha256(tree).hexdigest() != frozen["inventorySha256"]:
        raise ValueError("Changed comparator paths")
    entries = {s.split("\t")[1]: s.split()[2] for s in tree.decode().splitlines()}
    for (_, path), name in zip(files, names, strict=True):
        content = path.read_bytes()
        if hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest() != entries[name]:
            raise ValueError(f"Unverified edition {name}")
    return files, frozen


def controls(pattern):
    rows = {}
    if target.repository_commit() != target.COMMIT:
        raise ValueError("Plato edition mismatch")
    frozen = json.loads(target.OUTPUT.read_text())
    for name, a, b in [("timaeus", "24e", "25d"), ("critias", "108e", "109a")]:
        path = target.CORPUS / target.WORKS[name]["files"]["greek"]
        sha = target.file_digest(path)
        if sha not in json.dumps(frozen):
            raise ValueError("Changed target source")
        _, text = target.extract_range(target.section_texts(path), a, b)
        hit = matches(pattern, greek.normalize_greek(text))
        if {h[1] for h in hit} != {"west", "loss", "substrate", "passage"}:
            raise ValueError(f"Positive control failed: {name}")
        rows[name] = {"range": [a, b], "sha256": sha, "matches": hit}
    return rows


def scan():
    config = json.loads(CONFIG.read_text())
    pattern = compile_patterns(config)
    files, baseline = catalog()
    groups = config["groups"]
    totals = Counter()
    token_count = 0
    records = []
    by_group = {group: {} for group in groups}
    for _, path in files:
        _, text = greek.title_and_text(path)
        token_count += len(text.split())
        hits = matches(pattern, text)
        totals.update(kind for _, kind, _ in hits)
        for group, keys in groups.items():
            spans = minimal_spans(hits, keys, max(config["spans"]))
            if not spans:
                continue
            by_group[group][path.name] = [sum(b - a + 1 <= lim for a, b in spans) for lim in config["spans"]]
            for a, b in spans:
                records.append([path.name, group, a, b, [x[2] for x in hits if a <= x[0] <= b]])
    if token_count != baseline["tokenCount"]:
        raise ValueError("Token count drift")
    return {"screenSha256": target.file_digest(CONFIG), "inventorySha256": baseline["inventorySha256"],
            "commit": baseline["commit"], "works": len(files), "tokens": token_count, "termHits": dict(totals),
            "positiveControls": controls(pattern), "thresholds": config["spans"],
            "counts": {g: [sum(r[i] for r in by_group[g].values()) for i in range(3)] for g in groups},
            "byWork": by_group, "fields": ["file", "group", "firstToken0", "lastToken0", "allMatchedForms"],
            "spans": records, "scope": "Minimal inclusive lexical spans, not independent episodes or probabilities."}


def main():
    report = scan()
    lines = []
    for k, v in report.items():
        if k == "spans":
            body = "[\n    " + ",\n    ".join(json.dumps(row, ensure_ascii=False) for row in v) + "\n  ]"
        else:
            body = json.dumps(v, ensure_ascii=False)
        lines.append(f'  "{k}": {body}')
    OUT.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8")
    print(report["counts"])


if __name__ == "__main__":
    main()
