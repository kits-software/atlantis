"""Exploratory route-language concordance. Do not infer independence from counts."""
from pathlib import Path
import tempfile
from unittest.mock import patch

import source_archive
import json
from xml.etree import ElementTree as ET

import sicily_sensitivity as panel
from sicily_screen import CACHE, PHASE, greek, read, target

PINS = {
    "kerne/scylax.xml": "c4ad2e89a4583397a7cf5c78c871cf4c29428866ed760af1a8c06e7f0c635efc",
    "kerne/hanno.xml": "7f6d230b1fd8d12f249528c8c07804a26f347365723cd37c15e01d190835c92e",
    "maeotis-meteorologica.xml": "0fdbe3bde804237e2621ba3918b75cab589ec41d11290da189dc180408b522f7",
}
URL = "https://raw.githubusercontent.com/OpenGreekAndLatin/First1KGreek/master/data/tlg0086/tlg026/tlg0086.tlg026.1st1K-grc1.xml"


def scan(work, words, locs):
    if not words or len(locs) != len(words):
        raise ValueError(f"No aligned tokens for {work}")
    rows = []
    for i, word in enumerate(words):
        if word not in {"ουκετι", "ουκεθ", "ουκετ"}:
            continue
        for j in range(max(0, i-8), min(len(words), i+9)):
            if words[j].startswith("πλωτ"):
                rows.append([work, locs[i], locs[j], i, j-i, words[j],
                             any(w.startswith("βραχ") for w in words[max(0, i-8):i+9])])
    return rows


def build():
    # Keep a lightweight, temporary overlay: only the four missing texts are fetched.
    selected = source_archive.choose(source_archive.read_index(), ["syracuse/data"])
    missing = {k: v for k, v in selected.items() if not (CACHE.parent/k).exists()}
    if not missing:
        return run(CACHE)
    with tempfile.TemporaryDirectory(prefix="route-words-") as tmp:
        stage = Path(tmp)
        source_archive.fetch(missing, stage)
        for src in (CACHE / "data").rglob("*.xml"):
            rel = src.relative_to(CACHE.parent)
            if str(rel) in missing:
                raise ValueError(f"Concurrent restore: {rel}")
            (stage/rel).parent.mkdir(exist_ok=True, parents=True)
            (stage/rel).symlink_to(src)
        with patch.object(panel.first, "CACHE", stage / "syracuse"):
            return run(stage / "syracuse")


def run(edition_root):
    if target.file_digest(panel.CONFIG) != panel.FROZEN:
        raise ValueError("Check Greek panel")
    groups, inventory = panel.first.inventory()
    groups["extension"], tree = panel.extra(groups, inventory["comparison"]["commit"],
                                             json.loads(panel.CONFIG.read_text()))
    old = json.loads((PHASE / "passage-greek.json").read_text())
    if (inventory, tree) != (old["tree"], old["extraTree"]):
        raise ValueError("Panel revision drift")
    if panel.first.CACHE != edition_root:
        raise ValueError("Check Greek source path")
    out = {"exploratory": True, "basePins": "passage-greek.json", "otherPins": PINS,
           "meteorologica": URL, "panel": {}, "targeted": {}, "fields": [
               "file", "negativeRef", "plwtRef", "token0", "offset", "form", "brachWithin8"],
           "panelHits": [], "targetedHits": [], "sky": {}}
    for group, paths in groups.items():
        total = 0
        for path in paths:
            words, locs = read(ET.parse(path).find(".//tei:text", greek.TEI))
            total += len(words)
            out["panelHits"].extend(scan(path.name, words, locs))
        out["panel"][group] = [len(paths), total]
    if out["panel"] != old["panels"]:
        raise ValueError("Token count drift")
    for rel, digest in PINS.items():
        path = CACHE.parent / rel
        if target.file_digest(path) != digest:
            raise ValueError(f"Check edition: {rel}")
        words, locs = read(ET.parse(path).find(".//tei:text", greek.TEI))
        out["targeted"][rel] = len(words)
        out["targetedHits"].extend(scan(rel, words, locs))
        if rel == "kerne/scylax.xml":
            for word in ("επεκεινα", "νυν", "προτερον", "ουκετι", "πριν"):
                out["sky"][word] = [[i, locs[i]] for i, t in enumerate(words) if t == word]
        if rel.startswith("maeotis"):
            text = " ".join(words)
            for s in ("ελαττω μεγεθει πλοια νυν εισπλειν", "ετοσ εξηκοστον",
                      "εξω στηλων βραχεα μεν δια τον πηλον"):
                if s not in text:
                    raise ValueError(f"Check Meteorologica: {s}")
    return out


if __name__ == "__main__":
    data = build()
    (PHASE / "route-words.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(data["panelHits"], data["targetedHits"], data["sky"])
