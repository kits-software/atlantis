"""Reproduce the Western Horn comparison in the ancient, non-Greenwich grid."""
from __future__ import annotations

from hashlib import sha256
from itertools import product
import json
import math
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

from gades_evidence import CACHE as GADES, strabo
from helike_event import encode
from kerne_routes import CACHE as KERNE, PHASE
from kerne_text import REV, body, check, plain, section, sections

CONFIG = PHASE/"atlas-inputs.json"
OUT = PHASE/"atlas-grid.json"
CACHE = KERNE.parent/"atlas"
ISLANDS = ("M68", "M69", *[f"L{i}" for i in range(94, 102)])
INLAND = ("M44", "L26", "L27")
LAND = ("M9", "M24", "L2", "L22", "L23", "L24", "L25", "L29", "Gad", *INLAND)
FILES = {"mela.html", "horn.pdf", "ptolemy.html", "nobbe1843.pdf", "fortunes.pdf",
         "marin.pdf", "graciosa.pdf", "buena.pdf", "santana-si.pdf", "santana-si.xlsx",
         "santana-2024-main.pdf", "soares-2025.pdf", "mayhoff-alt.pdf"}


def pinned(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"{path.name}: source digest changed")
    return data


def decode_position(parts):
    if (len(parts) != 4 or any(type(v) is not int or v < 0 for v in parts)
            or parts[1] >= 60 or parts[3] >= 60 or parts[0] >= 30 or parts[2] >= 45):
        raise ValueError("Check ancient coordinates and minutes")
    return tuple(parts[i]+parts[i+1]/60 for i in (0, 2))


def verify_rows(rows, html):
    coords = {}
    for key, ref, anchor, *parts in rows:
        if key in coords or not anchor or not re.fullmatch(r"\d\.\d\.\d+", ref):
            raise ValueError(f"{key}: duplicate or unlocated")
        target = f"tlg0363.tlg014:{ref}'"
        if html.count(target) != 1:
            raise ValueError(f"{ref}: check text division")
        passage = " ".join(plain(html.split(target)[1].split("</p>")[0]).split())
        if passage.count(anchor) != 1:
            raise ValueError(f"{ref}: check {anchor}")
        after = passage.split(anchor)[1]
        match = re.match(r"\s*\.?\s*(\d+)°(?:(\d+)')?\s*\.\s*(\d+)°(?:(\d+)')?", after)
        if not match or [int(v or 0) for v in match.groups()] != parts:
            raise ValueError(f"{ref}: {anchor} coordinate disagreement: {after[:28]}")
        if key == "L95" and "Autolala . 8° . 23°50'" not in passage:
            raise ValueError("Check duplicated alias against printed Nobbe 274")
        coords[key] = decode_position(parts)
    if set(coords) != set(ISLANDS + LAND) or len(set(coords.values())) != len(coords):
        raise ValueError("Place set mismatch")
    return coords


def load():
    raw = CONFIG.read_bytes()
    meta = json.loads(raw)
    if set(meta["files"]) != FILES or meta["caseId"] != "atlas-notice":
        raise ValueError("Unexpected register")
    for f, source in meta["files"].items():
        pinned(CACHE/f, source["sha256"])
    coords = verify_rows(meta["positions"], (CACHE/"ptolemy.html").read_text())
    opts = meta["thresholds"]
    if (meta["marxGades"] != [5, 10, 36, 10] or meta["zeroLongitude"] != ["L96", "L98", "L99", "L101"]
            or opts["speeds"] != [500, 800, 896, 1000, 1300] or opts["days"] != [2, 5]
            or opts["nearFactor"] != [1, 2]):
        raise ValueError("Recheck edition or voyage assumptions")
    coords["GadMarx"] = decode_position(meta["marxGades"])
    return meta, coords, sha256(raw).hexdigest()


def arc(a, b):
    # Ptolemy's angular distances and Marx (2016) eqs. 1 and B1. Use
    # haversines for small arcs; there is no Earth ellipsoid conversion.
    x, y = map(math.radians, a)
    u, v = map(math.radians, b)
    h = math.sin((y-v)/2)**2 + math.cos(y)*math.cos(v)*math.sin((x-u)/2)**2
    assert 0 <= h <= 1
    return 1000*math.degrees(math.asin(math.sqrt(h)))


def path(coords, keys):
    return math.fsum(arc(coords[a], coords[b]) for a, b in zip(keys, keys[1:]))


def inland(loc, speed, days):
    results = {}
    for key in INLAND:
        rows = {}
        for ref, radius in (("fixed", "M24"), ("moving", key)):
            for mult in (1, 2):
                threshold = mult*arc(loc[radius], loc["L94"])
                band = mult*abs(round(loc[radius][1]*60)-round(loc["L94"][1]*60))
                contenders = [k for k in ISLANDS if k != "L94"]
                radial = [k for k in contenders if arc(loc[key], loc[k]) <= threshold]
                close_lat = [k for k in contenders if abs(round(loc[k][1]*60)-round(loc[key][1]*60)) <= band]
                reachable = {k for k in contenders if arc(loc[k], loc["L23"]) <= speed*days}
                rows[f"{ref}{mult}"] = {"radius": round(threshold, 2), "bandMinutes": band,
                                        "radialFit": sorted(reachable.intersection(radial)),
                                        "latitudeFit": sorted(reachable.intersection(close_lat))}
        results[key] = rows
    return results


def screen(meta, coords):
    choices = meta["thresholds"]
    readings = {"one": coords, "mixed": {**coords, **{k: (0, coords[k][1]) for k in meta["zeroLongitude"]}}}
    book = {}
    for typ, loc in readings.items():
        speed = choices["speeds"]
        matrix = {key: {k: round(arc(loc[key], loc[k]), 2) for k in ("M9", "M24", "L23", "L2")}
                  for key in ISLANDS}
        trials = []
        for atlas, mark, radius in product(("M24", "M9"), ("L23", "L2"), choices["nearFactor"]):
            cap = radius*arc(loc[atlas], loc["L94"])
            close = [k for k in ISLANDS if arc(loc[atlas], loc[k]) <= cap]
            rivals = [k for k in close if k != "L94"]
            assert "L94" in close
            nearest = min(rivals, key=lambda k: arc(loc[k], loc[mark]))
            shortest = arc(loc[nearest], loc[mark])
            gap = arc(loc[atlas], loc[mark]) - cap
            # Triangle inequality on the same sphere. Bounds are necessary only;
            # even a survivor may require a straight line crossing land.
            assert shortest+1e-8 >= gap
            tests = {}
            for days in choices["days"]:
                viable = {str(v): [k for k in rivals if arc(loc[k], loc[mark]) <= v*days] for v in speed}
                tests[str(days)] = {"minRequiredStadesPerDay": round(shortest/days, 2),
                                    "survivesBySpeed": viable}
            # Latitude strips are an alternative reading of "opposite", not
            # another translation of an island name. Work in integer minutes
            # to keep boundary parity with L94 exact.
            origin = round(60*loc[atlas][1])
            band = radius*abs(round(60*loc["L94"][1])-origin)
            strip = [k for k in ISLANDS if k != "L94" and abs(round(60*loc[k][1])-origin) <= band]
            alt = [k for k in strip if arc(loc[k], loc[mark]) <= max(speed)*max(choices["days"])]
            trials.append({"atlas": atlas, "endpoint": mark, "factor": radius, "radius": round(cap, 2),
                           "latitudeMinutes": band, "latitudeOthers": strip, "latitudeMaxFit": alt,
                           "triangleLowerBound": round(gap, 2), "nearOthers": rivals,
                           "nearestToEndpoint": nearest, "shortest": round(shortest, 2), "days": tests})
        # Geography-only and travel-only controls expose whether each filter
        # has any power to admit a place when run without the other.
        markers = {}
        for mark in ("L23", "L2"):
            markers[mark] = {str(days): {str(v): [k for k in ISLANDS
                              if k != "L94" and arc(loc[k], loc[mark]) <= v*days] for v in speed}
                             for days in choices["days"]}
        # Count parameter combinations, not independent surveys. An empty
        # intersection is inconsistent inputs, not evidence that no island existed.
        joint = {f"{t['atlas']}-{t['endpoint']}-x{t['factor']}": sorted({
            k for d in t["days"].values() for group in d["survivesBySpeed"].values() for k in group
        }) for t in trials}
        margins = {k: round(max(arc(loc["M24"], loc[k])-2*arc(loc["M24"], loc["L94"]),
                                arc(loc["L23"], loc[k])-6500), 2)
                   for k in ISLANDS if k != "L94"}
        book[typ] = {"islands": matrix, "trials": trials, "withoutAtlas": markers, "jointUnion": joint,
                     "inlandMaxCape": inland(loc, max(speed), max(choices["days"])),
                     "minimumAddedStadesOnBothRadiiGreaterAtlas": min(margins.values()),
                     "minimaxIsland": min(margins, key=margins.get)}
    return book


def reproduce(meta, coords):
    controls = []
    for a, b, reported in meta["verifyControls"]:
        computed = arc(coords[a], coords[b])
        if round(computed) != reported:
            raise ValueError(f"{a}/{b}: expected {reported}, obtained {computed}")
        controls.append([a, b, reported, round(computed, 3)])
    if len(controls) != 4:
        raise ValueError("Check all four island controls")
    variants = []
    for mid in ([], ["L24"], ["L25"], ["L24", "L25"]):
        keys = ["L23", *mid, "L29"]
        length = path(coords, keys)
        variants.append({"sequence": keys, "stades": round(length, 3), "timeAt1000": round(length/1000, 4),
                         "requiredFor4": round(length/4, 2), "requiredFor10": round(length/10, 2)})
    if round(variants[-1]["stades"]) != 4032:
        raise ValueError("Check Western Horn reproduction")
    return {"controls": controls, "gadesAlternative": round(arc(coords["Gad"], coords["L95"]), 3),
            "chariotVariants": variants}


def passages():
    registry = json.loads((PHASE/"kerne-inputs.json").read_bytes())["files"]
    def tei(name):
        return ET.fromstring(pinned(KERNE/name, registry[name]["sha256"])).find(".//{*}text")
    book = tei("mayhoff.xml")
    f = sections(section(book, ("book", 6)))
    h = tei("hanno.xml")
    s = strabo(REV)["grc2"]
    st = section(ET.parse(GADES / s["name"]), ("book", 17), ("chapter", 3), ("section", 2))
    m = plain((CACHE/"mela.html").read_text())
    return {
        "Pliny5.10": check(sections(section(book, ("book", 5)))["10"],
                           ["Theon Ochema", "Hesperu", "dierum ac noctium decem", "in medio eo spatio"]),
        "Pliny6.197": check(f["197"], ["Theon Ochema", "quadridui", "Hesperu Ceras"]),
        "Pliny6.199": check(f["199"], ["Cernen", "alia insula", "Atlantis appellata", "ab ea V", "Hesperu Ceras"]),
        "Pliny6.201": check(f["201"], ["incerta", "praenavigatione Atlantis", "Autololum", "Iuba"]),
        "Hanno14": check(body(section(h, ("paragraph", 14))), ["ημερας πεντε", "μεγαν κολπον", "Εσπερου Κερας"]),
        "Hanno15": check(body(section(h, ("paragraph", 15))), ["παρημειβομεθα", "διαπυρον"]),
        "Hanno16": check(body(section(h, ("paragraph", 16))), ["απεπλευσαμεν", "τετταρας", "θεων οχημα"]),
        "Strabo17.3.2": check(body(st), ["Ατλαντα", "Δυριν", "Κωτεις"]),
        "Mela": check(m, ["Hoc Hanno", "Theon", "Gorgades", "Hesperu ceras", "mari Atlantico",
                           "Hesperidas", "mons est Atlas", "Contra Fortunatae"]),
    }


def build():
    meta, coords, pin = load()
    return {"inputSha256": pin, "grid": "Ancient angular coordinates, not modern geography. Stades throughout.",
            "scope": "A finite stress test within two coastal island lists and the Fortunate Isles. "
                     "L94 is the comparison anchor, not available as the other island. No sailing routes inferred.",
            "passages": passages(), "reproduction": reproduce(meta, coords), "positions": coords,
            "screen": screen(meta, coords), "tested": [k for k in ISLANDS if k != "L94"]}


if __name__ == "__main__":
    OUT.write_text(encode(build())+"\n", encoding="utf-8")
