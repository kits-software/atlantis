"""Verify where the Helike witnesses say what, keeping editorial notes separate."""
from __future__ import annotations

from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from gades_evidence import strabo, CACHE as GADES
from helike_event import CONFIG, PHASE, encode
from sicily_screen import read

CACHE = GADES.parent / "helike"
OUT = PHASE / "helike-text.json"
REV = "91595f89e15b4d3000cd93efcf8990720c8be2b9"
REGION = {
    "1.6": ["εν αχαια σεισμον", "του κυματοσ εφοδον", "ευκλεουσ", "μεγασ αστηρ", "αστειου αρχοντοσ"],
    "2.1": ["εξω στηλων", "βραχεα μεν δια τον πηλον"],
    "2.8": ["εγενετο δε τουτο και περι αχαιαν"],
}
NAMES = {"ελικη", "ελικην", "ελικησ", "βουρα", "βουραν", "βουρασ", "βουρη", "βουρην", "βουρησ"}
GEO = ["αυτοσ ιδειν φησι τον τοπον", "τουσ πορθμεασ λεγειν", "ποσειδων χαλκεοσ",
       "τοισ δικτυευσιν", "ηρακλειδησ δε φησι", "το παθοσ νυκτωρ"]
FILES = {"met.xml", "metold.xml", "seneca.html", "strabo8.html", "diod15.html"}


def evidence(text, phrases):
    words = " " + " ".join(text.split()) + " "
    end = 0
    positions = []
    for phrase in phrases:
        i = words.find(" "+phrase+" ", end)
        if i < 0:
            raise ValueError(f"Check reading or order: {phrase}")
        positions.append(len(words[:i].split()))
        end = i + len(phrase) + 1
    return {"tokenCount": len(words.split()), "orderedOffsets0": positions,
            "sha256": sha256(words.strip().encode()).hexdigest()}


def meteorology(raw):
    words, refs = read(ET.fromstring(raw).find(".//{*}text"))
    records = {}
    for ref, clauses in REGION.items():
        subset = [w for w, loc in zip(words, refs, strict=True) if loc == ref]
        records[ref] = dict(evidence(" ".join(subset), clauses),
                            explicitForms=[w for w in subset if w in NAMES])
    return records


def check_html(raw, start, stop, phrases):
    text = raw.decode("utf-8")
    if text.count(start) != 1 or text.count(stop) != 1 or text.index(start) >= text.index(stop):
        raise ValueError(f"Missing, reversed or repeated anchor {start}/{stop}")
    section = text.split(start)[1].split(stop)[0]
    plain = unescape(re.sub(r"<[^>]*>", " ", section))
    return evidence(re.sub(r"[^\w]+", " ", plain.lower()), phrases)


def build():
    raw = CONFIG.read_bytes()
    meta = json.loads(raw)["files"]
    if set(meta) != FILES:
        raise ValueError("Check file set")
    data = {}
    for key, entry in meta.items():
        data[key] = (CACHE / key).read_bytes()
        if sha256(data[key]).hexdigest() != entry["sha256"]:
            raise ValueError(f"Reinspect {key} before using a new edition")
    item = strabo(REV)["grc2"]
    words, refs = read(ET.parse(GADES / item["name"]).find(".//{*}text"))
    block = [w for w, loc in zip(words, refs, strict=True) if loc == "8.7.2"]
    d, s = data["diod15.html"], data["seneca.html"]
    return {
        "inputSha256": sha256(raw).hexdigest(),
        "scope": "Ordered anchor checks, not an automatic test of transmission, authorship or literal truth.",
        "meteorology": {k: meteorology(data[k]) for k in ("met.xml", "metold.xml")},
        "explicitFormsTested": sorted(NAMES),
        "GreekAnchors": {**REGION, "Strabo 8.7.2": GEO},
        "Strabo": {"fileSha256": item["sha256"], "commit": REV, "8.7.2": evidence(" ".join(block), GEO),
                   "translation": check_html(data["strabo8.html"], 'NAME="7.2"', 'NAME="7.3"',
                      ["saw the place", "ferrymen", "fished with nets", "heracleides", "by night", "twelve stadia"])},
        "Diodorus": {
            "15.48": check_html(d, 'NAME="48"', 'NAME="49"',
                              ["asteius", "at night", "as day returned", "a wave", "helicê and bura"]),
            "15.49": check_html(d, 'NAME="49"', 'NAME="50"', ["poseidon", "bura", "sacrilege"]),
            "15.50": check_html(d, 'NAME="50"', 'NAME="51"', ["alcisthenes", "blazing torch"])},
        "Seneca": {
            "6.23.4": check_html(s, "[23,4]", "[24,1]", ["callisthenes", "helice burisque", "uel in illas mare"]),
            "6.32.8": check_html(s, "[32,8]", "[32,9]", ["helicen burinque", "supra oppida duo nauigatur"])},
    }


if __name__ == "__main__":
    OUT.write_text(encode(build())+"\n", encoding="utf-8")
