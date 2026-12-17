"""Single-edition exploratory concordance: correctives, not proofs of dependence."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET

from shoals_screen import PHASE, target, catalog, greek

ROOT = PHASE.parents[1]
CACHE = ROOT / "sources/cache/open-data/syracuse"
CONFIG = PHASE / "sicily-screen.json"
REPORT = PHASE / "sicily-hits.json"
OLD = "67a1f949a74048bf7c0ea3065f3859666a95bccc18fd81ab79f1ee8d372535b9"


def inventory():
    works, frozen = catalog()
    groups = {"comparison": [p for _, p in works], "platonic": [], "additional": []}
    trees = {}
    for folder, commit, names, name in [
        (target.CORPUS, target.COMMIT, ["data/tlg0059"], "platonic"),
        (greek.DEFAULT_CORPUS, frozen["commit"], ["data/tlg0032/tlg001", "data/tlg0540/tlg033"], "additional")]:
        tree = subprocess.check_output(["git", "-C", str(folder), "ls-tree", "-r", commit, "--", *names])
        trees[name] = {"commit": commit, "treeSha256": hashlib.sha256(tree).hexdigest()}
        for entry in tree.decode().splitlines():
            fields, rel = entry.split("\t")
            if not re.search(r"\.perseus-grc[12]\.xml$", rel):
                continue
            path = folder / rel if rel.startswith("data/tlg0032") else CACHE / rel
            data = path.read_bytes()
            if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != fields.split()[2]:
                raise ValueError(f"Unverified text: {rel}")
            groups[name].append(path)
    ids = {p.name.split(".perseus")[0] for paths in groups.values() for p in paths}
    if len(ids) != 100 or [len(g) for g in groups.values()] != [62, 36, 2]:
        raise ValueError("Check Greek editions")
    trees["comparison"] = {"commit": frozen["commit"], "treeSha256": frozen["inventorySha256"]}
    return groups, trees


def read(node):
    words, refs = [], []
    section = None

    def add(text, current):
        if text:
            tokens = re.findall(r"[α-ω]+", greek.normalize_greek(text))
            words.extend(tokens)
            refs.extend([section or ".".join(current) or "?"] * len(tokens))

    def visit(elem, loc):
        nonlocal section
        tag = elem.tag.rsplit("}", 1)[-1]
        if tag in {"note", "bibl"}:
            return
        if tag == "milestone" and elem.get("unit") == "section" and re.fullmatch(r"\d+[a-e]", elem.get("n", "")):
            section = elem.get("n")
        if elem.get("n") and (tag == "l" or elem.get("subtype") in {"book", "chapter", "section", "poem", "ode"}):
            loc = [*loc, elem.get("n")]
        add(elem.text, loc)
        for child in elem:
            visit(child, loc)
            add(child.tail, loc)

    visit(node, [])
    return words, refs


def scan(words, refs, params):
    rows = []
    last = -100
    for i, word in enumerate(words):
        if word == params["purpose"]:
            last = i
        if word.startswith(params["broadStem"]):
            distance = i - last if i - last <= max(params["maxDistances"]) else None
            narrow = word.startswith(params["passiveStem"])
            rows.append([i, refs[i], word, narrow, distance, refs[last] if distance else None])
    return rows


def run():
    if target.file_digest(CONFIG) != OLD:
        raise ValueError("The exploratory screen has changed")
    cfg = json.loads(CONFIG.read_text())
    groups, trees = inventory()
    out = {"parametersSha256": OLD, "inventory": trees, "tokenUnit": "maximal normalized alpha-to-omega sequence",
           "resultFields": ["file", "wordIndex0", "reference", "form", "narrow", "purposeDistance", "purposeRef"],
           "panels": {}}
    for panel, paths in groups.items():
        total, hits, counts = 0, [], {}
        for path in paths:
            node = ET.parse(path).find(".//tei:text", greek.TEI)
            words, refs = read(node)
            if not words:
                raise ValueError(f"No Greek text: {path.name}")
            counts[path.name] = len(words)
            total += len(words)
            hits += [[path.name] + row for row in scan(words, refs, cfg)]
        values = {label: [sum(1 for row in hits if (not narrow or row[4]) and row[5] and row[5] <= width)
                          for width in cfg["maxDistances"]] for label, narrow in [("narrow", True), ("broad", False)]}
        out["panels"][panel] = dict(works=len(paths), tokens=total, allBroad=len(hits),
                                    allNarrow=sum(h[4] for h in hits), widths=values, words=counts,
                                    results=[row for row in hits if row[4] or row[5]])
    return out


if __name__ == "__main__":
    data = run()
    REPORT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    for key, block in data["panels"].items():
        print(key, block["tokens"], block["allNarrow"], block["allBroad"], block["widths"])
