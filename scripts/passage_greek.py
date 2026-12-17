"""Replay a targeted cross-edition test of Greek passage and loss language."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from xml.etree import ElementTree as ET

import sicily_sensitivity as panel
from sicily_screen import CACHE, PHASE, greek, read, target
from gades_evidence import strabo

INPUT = PHASE/"passage-inputs.json"
OUT = PHASE/"passage-greek.json"


def inspect(words, refs, params):
    by_loc = {loc: [] for loc in params}
    if len(words) != len(refs):
        raise ValueError("Text/location mismatch")
    for word, ref in zip(words, refs, strict=True):
        if ref in by_loc:
            by_loc[ref].append(word)
    result = {}
    for loc, expected in params.items():
        whole = " ".join(by_loc[loc])
        if not expected or any(not t or f" {t} " not in f" {whole} " for t in expected):
            raise ValueError(f"Check section {loc}: {expected}")
        result[loc] = hashlib.sha256(whole.encode()).hexdigest()
    return result


def search(words, refs, specs):
    if not words or len(words) != len(refs):
        raise ValueError("Invalid text")
    hits = []
    for key, phrase in specs.items():
        pat = phrase.split()
        if not pat or " ".join(pat) != phrase:
            raise ValueError("Empty or ill-spaced test")
        for i, tok in enumerate(words):
            if tok == pat[0] and words[i:i+len(pat)] == pat:
                hits.append([key, i, refs[i], refs[i+len(pat)-1]])
    return hits


def build():
    meta = json.loads(INPUT.read_text())
    if target.file_digest(panel.CONFIG) != panel.FROZEN:
        raise ValueError("Verify panel")
    groups, inventory = panel.first.inventory()
    groups["extension"], tree = panel.extra(groups, inventory["comparison"]["commit"],
                                             json.loads(panel.CONFIG.read_text()))
    report = {"inputSha256": target.file_digest(INPUT), "tree": inventory, "extraTree": tree,
              "fields": ["work", "probe", "startToken0", "from", "to"],
              "method": "Each Greek edition separately; sicily_screen.read strips notes, bibliography, accent and case. Within-work search may straddle speeches or locations. Atalante spelling control is stem-based in Thucydides only.",
              "panels": {}, "found": [], "sections": {}, "atalanteStem": []}
    seen = set()
    for group, paths in groups.items():
        n = 0
        for path in paths:
            nm = path.name.split(".perseus")[0]
            if nm in seen:
                raise ValueError("Repeated work")
            seen.add(nm)
            w, locs = read(ET.parse(path).find(".//tei:text", greek.TEI))
            n += len(w)
            report["found"].extend([[nm, *hit] for hit in search(w, locs, meta["probes"])])
            if nm in meta["greek"]:
                report["sections"][nm] = inspect(w, locs, meta["greek"][nm])
            if nm == "tlg0003.tlg001":
                report["atalanteStem"] = [[i, locs[i], word] for i, word in enumerate(w)
                                          if word.startswith("αταλαντ")]
        report["panels"][group] = [len(paths), n]
    if set(report["sections"]) != set(meta["greek"]) or len(seen) != 255:
        raise ValueError("Unreviewed witness set")
    # Later geographer checked separately: never add him to the earlier comparator inventory.
    revision = inventory["comparison"]["commit"]
    entry = strabo(revision)["grc2"]
    path = CACHE.parent/"gades"/entry["name"]
    words, refs = read(ET.parse(path).find(".//tei:text", greek.TEI))
    report["laterStrabo"] = inspect(words, refs, meta["strabo"])
    return report


if __name__ == "__main__":
    report = build()
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n")
    print(report["panels"], len(report["found"]))
