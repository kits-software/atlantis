"""Compare ordered features in Ptolemy's printed grid, not a modern projection."""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
import re
import xml.etree.ElementTree as ET

from atlas_grid import CACHE as ATLAS, KERNE, PHASE, decode_position, pinned
from helike_event import encode
from kerne_routes import km
from kerne_text import check, plain, section, sections, tokens

CACHE = ATLAS.parent / "river"
OUT = PHASE / "river-grid.json"
BOOK8 = "274a6714bcd937d8254c53c8df7c8278d7891d7a9480be374435a0fd38124b59"
MULLER = "c97de701fa077bf4a6584bef4a06f1b76549aa5b44a7ba813ab725ceb62d2805"
COAST = {
    "4.1.2": "CRRRBRTRMRH", "4.1.3": "RRMHRCTCTR", "4.1.4": "RRM",
    "4.6.5": "RRTRCR", "4.6.6": "TRCRTRHTCC", "4.6.7": "RHCRCRP",
}
KINDS = {"R": "mouth", "C": "promontory", "B": "bay", "M": "mountain",
         "T": "settlement", "H": "harbour", "P": "population"}
PAIR = ("L8", "L20")
PATTERN = re.compile(r"(\d+)°(?:(\d+)')?\s*\.\s*(\d+)°(?:(\d+)')?")


def passage(html, key):
    tag = f"tlg0363.tlg014:{key}'"
    if html.count(tag) != 1:
        raise ValueError(f"{key}: expected one section")
    return " ".join(plain(html.split(tag)[1].split("</p>")[0]).split()).split(key, 1)[1]


def extract(html):
    rows = []
    counts = Counter()
    for key, kinds in COAST.items():
        text = passage(html, key)
        matches = list(PATTERN.finditer(text))
        start = 0
        for match, kind in zip(matches, kinds, strict=True):
            group = "M" if key.startswith("4.1.") else "L"
            name = text[start:match.start()].strip(" .")
            start = match.end()
            name = name.rsplit(",", 1)[-1].strip()
            if (not name or (kind == "R") != ("mouth" in name)
                    or (kind == "C") != ("promontory" in name or name.startswith("Cape "))):
                raise ValueError(f"Check coastal feature {name}")
            pos = [int(x or 0) for x in match.groups()]
            decode_position(pos)
            counts[group] += 1
            rows.append({"id": f"{group}{counts[group]}", "ref": key, "feature": name, "kind": kind,
                         "x": pos[0]*60+pos[1], "y": pos[2]*60+pos[3]})
        if text[start:].strip(" ."):
            raise ValueError("Unparsed entry")
    return rows


def offsets(a, b, field):
    return [v[field]-u[field] for u, v in zip(a, b, strict=True)]


def compare(rows, allow_crossing=True):
    windows = [rows[i:i+3] for i in range(len(rows)-2)]
    if not allow_crossing:
        windows = [w for w in windows if w[0]["id"][0] == w[-1]["id"][0]]
    triples = [w for w in windows if "".join(x["kind"] for x in w) == "RCR"]
    ids = {w[0]["id"]: w for w in windows}
    a, b = [ids[k] for k in PAIR]
    if a not in triples or b not in triples or any(
        not row["feature"].startswith(s) for row, s in zip(
            a+b, ["Nuios", "Salventia", "Massa ", "Nias", "Hesperou", "Masitholos"], strict=True)):
        raise ValueError("Check proposed doublet positions")
    pairs = []
    for left, right in combinations(windows, 2):
        if any(x in right for x in left):
            continue
        x, y = [offsets(left, right, dim) for dim in ("x", "y")]
        pairs.append({"starts": [left[0]["id"], right[0]["id"]], "dx": x, "dy": y,
                      "spreadX": max(x)-min(x), "spreadY": max(y)-min(y),
                      "twoRCR": left in triples and right in triples})
    target, = [p for p in pairs if tuple(p["starts"]) == PAIR]
    # The window and statistic were selected after reading the doublet proposal.
    # Report every tie and closer fit, never a p-value.
    same = [p for p in pairs if p["spreadX"] == 0]
    comparable = {"/".join(p["starts"]): p for p in pairs if p["twoRCR"]}
    tolerances = [(0, 30), (30, 30), (30, 50)]
    fits = {f"x{x}y{y}": [k for k, p in comparable.items()
                           if p["spreadX"] <= x and p["spreadY"] <= y] for x, y in tolerances}
    return {"rcrStarts": [w[0]["id"] for w in triples], "windows": len(windows),
            "nonOverlappingPairs": len(pairs),
            "tested": list(comparable), "fits": fits,
            "rcrComparisons": [p for p in pairs if p["twoRCR"]], "namedPair": target,
            "constantLongitudeShift": same,
            "noWorseBoth": [p["starts"] for p in pairs if p["spreadX"] <= target["spreadX"]
                            and p["spreadY"] <= target["spreadY"]],
            "exactTranslations": [p["starts"] for p in same if not p["spreadY"]],
            "latitudeRescaling": {
                "numerator": b[0]["y"]-b[2]["y"], "denominator": a[0]["y"]-a[2]["y"],
                "middleResidualMinutes": round(b[1]["y"]-b[0]["y"]-(a[1]["y"]-a[0]["y"]) *
                                              (b[0]["y"]-b[2]["y"])/(a[0]["y"]-a[2]["y"]), 3)}}


def caption(html):
    text = " ".join(plain(html).split())
    start, stop = "16.3 Τῶν μὲν οὖν κατὰ τὴν ἐντὸς Λιβύην", "Τῆς δὲ ὑπὸ Αἴγυπτον Αἰθιοπίας"
    if text.count(start) != 1 or text.count(stop) != 1 or text.index(start) >= text.index(stop):
        raise ValueError("Book VIII.16: check caption limits")
    city = text.split(start)[1].split(stop)[0]
    anchors = ["διασημοτέρων πόλεων", "Αὐτολάλαι", "Ἰάρζειθα", "Θαμουδόκανα", "Γείρα", "Γαράμη"]
    names = ["Νία", "Νίας", "Νίου", "Νίαν", "Μασίθολος", "Μασσίθολος", "Μασιθόλου", "Μασσιθόλου"]
    words = tokens(city)
    return dict(check(city, anchors), exactForms=names, hits=[n for n in names if tokens(n)[0] in words],
                riverWord=[w for w in words if w.startswith("ποταμ")],
                scope="Only the Interior Libya city paragraph. The caption is not a river list.")


def build():
    meta, prev = [json.loads((PHASE/f"{k}-inputs.json").read_bytes()) for k in ("atlas", "kerne")]
    grid = meta["files"]["ptolemy.html"]
    latin = prev["files"]["mayhoff.xml"]
    text = pinned(ATLAS/"ptolemy.html", grid["sha256"]).decode()
    doc = ET.fromstring(pinned(KERNE/"mayhoff.xml", latin["sha256"])).find(".//{*}text")
    pinned(CACHE/"muller-1901.pdf", MULLER)
    rows = extract(text)
    locs = json.loads((PHASE/"river-controls.geojson").read_bytes())["features"]
    coords = {p["id"]: p["geometry"]["coordinates"] for p in locs}
    ordered = [coords[key] for key in ("massa", "noun", "draa")]
    if not all(-13 < x < -8 and 28 < y < 31 for x, y in ordered):
        raise ValueError("Check Moroccan reference coordinates or longitude convention")
    return {"units": "Ancient grid minutes, not modern geography. M and L number coastal rows separately.",
            "inputs": {"topos": grid, "pliny": latin,
                       "book8": {"url": "https://ancientlibrary.net/claudius-ptolemaeus-geography-books-48/8/",
                                 "sha256": BOOK8},
                       "muller": {"url": "https://archive.org/download/bub_gb_ivlfAAAAMAAJ/bub_gb_ivlfAAAAMAAJ.pdf",
                                  "sha256": MULLER, "mode": "Manual edition/apparatus comparison only."}},
            "kinds": KINDS, "rows": rows, "comparison": compare(rows),
            "noCrossChapterWindows": compare(rows, allow_crossing=False),
            "caption": caption(pinned(CACHE/"ar-book8.html", BOOK8).decode()),
            "pliny5_9": check(sections(section(doc, ("book", 5)))["9"], ["Masatos", "flumen Masathat", "flumen Darat"]),
            "headwaters": [check(passage(text, "4.6.8"), ["Mandron", "Massa river", "those between",
                                                         "Russadion", "Stacheir river", "Klonia"]),
                           check(passage(text, "4.6.9"), ["Theon Ochema", "Massitholus", "Kapha", "Darados"])],
            "modern": {"northToSouth": sorted(("noun", "massa", "draa"), key=lambda k: -coords[k][1]),
                       "legs": ["Massa to Noun", "Noun to Drâa"],
                       "straightKm": [round(x, 2) for x in km(list(zip(ordered, ordered[1:])))]}}


if __name__ == "__main__":
    OUT.write_text(encode(build())+"\n", encoding="utf-8")
