"""Sensitivity to author inventory, purpose cues, inflection and a rival Platonic construction."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from xml.etree import ElementTree as ET

import sicily_screen as first

CONFIG = first.PHASE / "sicily-sensitivity.json"
OUT = first.PHASE / "sicily-expanded.json"
FROZEN = "11fe6fa46050b394985b17564a9e97d8a5bb04507cd4483abb90efae41e941a5"


def extra(groups, commit, test):
    roster = {p.name.split(".perseus")[0] for paths in groups.values() for p in paths}
    names = ["data/" + n for n in test["expanded"]]
    tree = subprocess.check_output(["git", "-C", str(first.greek.DEFAULT_CORPUS), "ls-tree", "-r", commit, "--", *names])
    files = []
    for line in tree.decode().splitlines():
        bits, rel = line.split("\t")
        path = first.CACHE / rel
        if not re.search(r"\.perseus-grc[123]\.xml$", rel) or path.name.split(".perseus")[0] in roster:
            continue
        data = path.read_bytes()
        if hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest() != bits.split()[2]:
            raise ValueError(f"Changed edition: {path.name}")
        files.append(path)
    if len(files) != 155 or len({p.name.split(".perseus")[0] for p in files}) != len(files):
        raise ValueError("Check added files")
    return files, hashlib.sha256(tree).hexdigest()


def sensitivity(words, refs, test):
    rows = []
    for i, word in enumerate(words):
        if "σωφρονι" not in word:
            continue
        cues = [[words[j], i - j] for j in range(max(0, i - 12), i) if words[j] in test["purpose"]]
        narrow = "σωφρονισθ" in word
        context = words[max(0, i - 25):i + 26]
        ddl = [w for w in context if w in test["noun"]]
        become = [w for w in context if w.startswith(test["become"])]
        better = [w for w in context if w.startswith(tuple(test["comparatives"]))]
        rows.append([i, refs[i], word, cues, narrow, ddl, become, better])
    return rows


def run():
    if first.target.file_digest(CONFIG) != FROZEN or first.target.file_digest(first.CONFIG) != first.OLD:
        raise ValueError("Check screen versions")
    test = json.loads(CONFIG.read_text())
    cfg = json.loads(first.CONFIG.read_text())
    groups, inventory = first.inventory()
    groups["extension"], tree = extra(groups, inventory["comparison"]["commit"], test)
    output = {"settings": FROZEN, "extensionTreeSha256": tree,
              "baseResultSha256": first.target.file_digest(first.REPORT),
              "rowFormat": ["edition", "index0", "ref", "form", "cuesAndDistances", "narrowAnywhere",
                            "justiceWords", "becomeWords", "betterWords"], "panels": {}}
    for panel, paths in groups.items():
        total, previous, rows = 0, [], []
        for path in paths:
            node = ET.parse(path).find(".//tei:text", first.greek.TEI)
            words, refs = first.read(node)
            if not words:
                raise ValueError(f"No words {path.name}")
            total += len(words)
            previous += first.scan(words, refs, cfg)
            rows.extend([[path.name, *row] for row in sensitivity(words, refs, test)])
        output["panels"][panel] = {
            "files": len(paths), "words": total, "initialBroadWithPurpose": sum(r[4] is not None for r in previous),
            "initialNarrowWithPurpose": sum(r[3] and r[4] is not None for r in previous),
            "containsBroad": len(rows), "containsNarrow": sum(r[5] for r in rows),
            "broadCueHits": sum(bool(r[4]) for r in rows),
            "narrowCueHits": sum(bool(r[4]) and r[5] for r in rows),
            "review": [r for r in rows if r[4] or r[5]]}
    return output


if __name__ == "__main__":
    data = run()
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    for group, panel in data["panels"].items():
        print(group, {k: v for k, v in panel.items() if k != "review"})
