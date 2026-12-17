"""Narrow follow-up to the navigation screen. Resolve all spans back to the Greek source."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from scan_preplatonic_corpus import EXCLUDED_TEXT_ELEMENTS
from shoals_screen import PHASE, OUT, catalog, greek, minimal_spans, target

CONFIG = PHASE / "disappearance-screen.json"
REPORT = PHASE / "disappearance-hits.json"


def tokenize(element):
    """Keep the original whitespace token numbering, including zero-word punctuation."""
    tokens, addresses = [], []

    def add(text, current):
        if text:
            parts = greek.normalize_greek(text).split()
            tokens.extend(parts)
            addresses.extend([".".join(current)] * len(parts))

    def visit(node, ref):
        tag = node.tag.split("}")[-1]
        if node.get("n") and (tag == "l" or node.get("subtype") in ("book", "chapter", "section", "poem", "ode")):
            ref = [*ref, node.get("n")]
        add(node.text, ref)
        for child in node:
            if child.tag.split("}")[-1] not in EXCLUDED_TEXT_ELEMENTS:
                visit(child, ref)
            add(child.tail, ref)

    visit(element, [])
    return tokens, addresses


def formulas(tokens, config):
    keys = config["terms"]
    if set(keys) != {"island", "vanish", "katasea", "sea"} or config["thresholds"] != [12, 25, 60, 125, 250]:
        raise ValueError("Check disappearance-screen definitions")
    patterns = {key: re.compile(value) for key, value in keys.items()}
    terms = [(i, f) for i, t in enumerate(tokens) for f in re.findall("[α-ω]+", t)]
    hits, ends = [], {}
    for i, (n, term) in enumerate(terms):
        for key, rx in patterns.items():
            if key == "katasea":
                if term != "κατα":
                    continue
                seq = " ".join(x[1] for x in terms[i:i+3])
                if rx.fullmatch(seq):
                    hits.append((n, key, seq))
                    ends[n] = terms[i+2][0]
            elif rx.fullmatch(term):
                hits.append((n, key, term))
    rows = []
    for key in ("katasea", "sea"):
        for group in ([key, "vanish"], [key, "vanish", "island"]):
            for a, b in minimal_spans(hits, group, max(config["thresholds"])):
                selected = [h for h in hits if a <= h[0] <= b and h[1] in group]
                end = max(ends.get(h[0], h[0]) if h[1] == "katasea" else h[0] for h in selected)
                if end - a + 1 <= max(config["thresholds"]):
                    rows.append(["+".join(group), a, end, [h[2] for h in selected]])
    return hits, rows


def summary(rows, limits):
    return {f"{kind}+vanish{extra}": [
        sum(r[1] == f"{kind}+vanish{extra}" and r[3] - r[2] + 1 <= bound for r in rows)
        for bound in limits] for kind in ("katasea", "sea") for extra in ("", "+island")}


def scan():
    config = json.loads(CONFIG.read_text())
    reference = json.loads(OUT.read_text())
    files, baseline = catalog()
    if reference["inventorySha256"] != baseline["inventorySha256"]:
        raise ValueError("Screen inventory mismatch")
    rows, locators, totals, n = [], [], Counter(), 0
    phrase_refs = []
    for _, path in files:
        node = ET.parse(path).getroot().find(".//tei:text", greek.TEI)
        tokens, refs = tokenize(node)
        if tokens != greek.title_and_text(path)[1].split():
            raise ValueError(f"Different token boundaries: {path.name}")
        n += len(tokens)
        hits, spans = formulas(tokens, config)
        totals.update(kind for _, kind, _ in hits)
        # Audit phrase-only cases: even a close parallel can use a different verb.
        for offset, kind, phrase in hits:
            if kind == "katasea":
                phrase_refs.append([path.name, offset, refs[offset], phrase])
        for group, a, b, forms in spans:
            rows.append([path.name, group, a, b, refs[a], refs[b], forms])
        for file, group, a, b, _ in reference["spans"]:
            if file == path.name:
                locators.append([file, group, a, b, refs[a], refs[b]])
    if n != baseline["tokenCount"] or len(locators) != len(reference["spans"]):
        raise ValueError("Inventory or anchors incomplete")
    controls = {}
    for name, a, b in [("timaeus", "24e", "25d"), ("critias", "108e", "109a")]:
        path = target.CORPUS / target.WORKS[name]["files"]["greek"]
        if target.file_digest(path) != reference["positiveControls"][name]["sha256"]:
            raise ValueError("Target changed")
        _, text = target.extract_range(target.section_texts(path), a, b)
        controls[name] = formulas(greek.normalize_greek(text).split(), config)[1]
    return {"screenSha256": target.file_digest(CONFIG), "navigationSha256": target.file_digest(OUT),
            "inventorySha256": baseline["inventorySha256"], "works": len(files), "tokens": n,
            "thresholds": config["thresholds"], "termHits": dict(totals), "counts": summary(rows, config["thresholds"]),
            "controls": controls, "fields": ["file", "group", "firstToken0", "lastToken0", "startRef", "endRef",
                                           "matchedForms (disappearance only)"],
            "phraseOnlyReview": phrase_refs,
            "disappearance": rows, "navigationLocators": locators,
            "limits": "TEI book, chapter, section or line labels; no implication of narrative unity or date."}


def main():
    report = scan()
    fields = []
    for key, value in report.items():
        if key in {"disappearance", "navigationLocators"}:
            body = "[\n    " + ",\n    ".join(json.dumps(row, ensure_ascii=False) for row in value) + "\n  ]"
        else:
            body = json.dumps(value, ensure_ascii=False)
        fields.append(f'  "{key}": {body}')
    REPORT.write_text("{\n" + ",\n".join(fields) + "\n}\n", encoding="utf-8")
    print(report["counts"])


if __name__ == "__main__":
    main()
