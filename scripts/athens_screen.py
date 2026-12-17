"""Explore the rally/virtue/strength phrasing in two passages known in advance."""
from __future__ import annotations

import json
import re
from xml.etree import ElementTree as ET

from shoals_screen import minimal_spans
import sicily_screen as first
import sicily_sensitivity as more

CONFIG = first.PHASE / "athens-screen.json"
OUT = first.PHASE / "athens-hits.json"
DIGEST = "1f8b8131dda7c2f0d0b1f6edeb1f91d715bed5e3b4234988b3f32021dbdcceff"


def hits(pattern, words):
    return [(i, m.lastgroup, token) for i, token in enumerate(words) if (m := pattern.fullmatch(token))]


def counts(rows, widths):
    return [sum(r[3] - r[2] + 1 <= bound for r in rows) for bound in widths]


def run():
    if first.target.file_digest(CONFIG) != DIGEST or first.target.file_digest(more.CONFIG) != more.FROZEN:
        raise ValueError("Check Greek search definitions")
    cfg = json.loads(CONFIG.read_text())
    groups, inventory = first.inventory()
    groups["extension"], tree = more.extra(groups, inventory["comparison"]["commit"], json.loads(more.CONFIG.read_text()))
    old = json.loads(more.OUT.read_text())
    if tree != old["extensionTreeSha256"]:
        raise ValueError("Different extension texts")
    terms = cfg["families"]
    pattern = re.compile("|".join(f"(?P<{k}>{v})" for k, v in terms.items()))
    full = cfg["keys"][-1]
    queries = {"+".join(q): q for q in cfg["keys"]}
    queries.update({"minus:" + key: [k for k in full if k != key] for key in full})
    queries["two_adjectives_only"] = full
    results = {k: [] for k in queries}
    total = 0
    for group, files in groups.items():
        n = 0
        for path in files:
            words, refs = first.read(ET.parse(path).find(".//tei:text", first.greek.TEI))
            n += len(words)
            positions = hits(pattern, words)
            for name, keys in queries.items():
                sample = positions
                if name == "two_adjectives_only":
                    sample = [p for p in sample if p[1] != "manifest" or p[2] in {"διαφανησ", "εκφανησ"}]
                for a, b in minimal_spans(sample, keys, max(cfg["limits"])):
                    results[name].append([group, path.name, a, b, refs[a], refs[b],
                                          [w for i, k, w in sample if k in keys and a <= i <= b]])
        if n != old["panels"][group]["words"]:
            raise ValueError("Roster changed")
        total += n
    return {"configSha256": DIGEST, "rosterReportSha256": first.target.file_digest(more.OUT),
            "files": sum(len(panel) for panel in groups.values()), "words": total, "limits": cfg["limits"],
            "counts": {name: counts(rows, cfg["limits"]) for name, rows in results.items()},
            "rowConvention": "panel, file, first/last word inclusive (0-based), first/last ref, matched words",
            "pairsWithin25": [r for r in results["virtue+force"] if r[3] - r[2] < 25],
            "cityMatches": results["virtue+force+city"], "full": results["+".join(full)]}


if __name__ == "__main__":
    result = run()
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(result["counts"])
