"""Audit the A4 section, nearby survey coverage and the historical well symbol."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
from itertools import groupby
import json
import math
import re
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from osgeo import gdal

from cartare_map import PHASE, ROOT, CACHE as CARTARE, terrain, EXT
from hinojos_relief import project, DATUM
from water_inventory import decode
from kerne_text import REV, strabo, section as greek_section, body, check, GADES, ET

CACHE = CARTARE.parent/"sill"
INP = PHASE/"sill-inputs.json"
OUT = PHASE/"sill-check.json"
SITES = ("A1", "A2", "A3", "A4")
POSITION = {"minutas": "1874-01-15", "catastrones": "MinMTN50H1033.zip",
            "MTN50": "1942", "AMS_1956-1957": "1956-1957", "PNOA2022": "2022"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs():
    data = decode(INP.read_bytes())
    if (data["caseId"] != "sill" or len(data["files"]) != 45 or data["shape"] != [1500, 1500]
            or data["frame25830"] != [202400, 4079950, 205400, 4082950]
            or data["pixelSizeMetres"] != 2 or data["queryWGS84"] != [-6.38, 36.78, -6.2, 36.93]
            or data["references"] != "cartare-map.json"):
        raise ValueError("Check study area and register")
    for folder, items in [(CACHE, data["files"]), (CARTARE, data["external"])]:
        for name, item in items.items():
            path = folder/name
            if (path.resolve().parent != folder or not item["url"].startswith("https://")
                    or digest(path) != item["sha256"]):
                raise ValueError("Check source: "+name)
    if ("Anyo = '1918'" not in (CACHE/"MTN50-south.txt").read_text()
            or "MinMTN50H1047.zip" not in (CACHE/"catastrones-south.txt").read_text()):
        raise ValueError("Check change of sheet at A4")
    for name, expected in POSITION.items():
        image = gdal.Open(str(CACHE/f"{name}.png"))
        if (image.RasterCount != 3 or (image.RasterXSize, image.RasterYSize) != (1500, 1500)
                or expected not in (CACHE/f"{name}.txt").read_text()
                or "BBOX=202400,4079950,205400,4082950" not in data["files"][name+".png"]["url"]):
            raise ValueError("Check WMS window: "+name)
    return data


def table(name, key="Id"):
    data = decode((CACHE/f"{name}.json").read_bytes())
    rows = data["features"]
    indexed = {f["attributes"][key]: f for f in rows}
    if not rows or len(indexed) != len(rows) or data.get("exceededTransferLimit") or None in indexed:
        raise ValueError("Check coverage "+name)
    return indexed


def count(name):
    value = decode((CACHE/f"{name}.json").read_bytes())["count"]
    if type(value) is not int or value < 0:
        raise ValueError("Check query count")
    return value


def point(row):
    pos = (row["geometry"]["x"], row["geometry"]["y"])
    if not -6.38 <= pos[0] <= -6.20 or not 36.78 <= pos[1] <= 36.93:
        raise ValueError("Outside query")
    return project(pos, 4326)


def catalogues(data):
    basic, other = table("points"), table("detailed")
    if (basic.keys() != other.keys() or not len(basic) == count("points-count") == count("other-count") == 61
            or any(not v["attributes"].items() <= other[k]["attributes"].items()
                   or v["geometry"] != other[k]["geometry"] for k, v in basic.items())):
        raise ValueError("The two display scales do not agree")
    for k, row in table("place").items():
        if point(row) != point(basic[k]) or row["attributes"]["Naturaleza"] != basic[k]["attributes"]["Naturaleza"]:
            raise ValueError("Well labels do not join")
    labels = table("place")
    if (labels["1143-7-0006"]["attributes"]["Usos_Agua"] != "Ganadería"
            or labels["1143-7-0006"]["attributes"]["TOPONIMIA"]
            or labels["1144-3-0020"]["attributes"]["Naturaleza"] != "Zanjas y Socavones"):
        raise ValueError("Unverified point semantics")
    found = {k: point(v) for k, v in basic.items()}
    depths = {k: v["attributes"]["PROF_m"] for k, v in basic.items()}
    counts = {k: count("count-"+k) for k in ("sig0", "sig3", "sig4", "sig5", "sig11", "iry")}
    for label, key in [("las", "sig0"), ("sev", "sig3"), ("profiles", "sig5")]:
        if counts[key] != len(table(label, "ID_KEY")):
            raise ValueError("Geophysical count mismatch")
    series = table("series", "NAME_SEV")
    sev = table("sev", "NAME_SEV")
    if (set(series) != {f"MS{n}" for n in range(1, 16)}
            or any(not row["attributes"].items() <= sev[k]["attributes"].items() for k, row in series.items())):
        raise ValueError("MS series mismatch")
    ms = {k: point(sev[k]) for k in series}
    refs = json.loads((PHASE/data["references"]).read_bytes())["references"]
    cores = {}
    z = terrain()
    for k in SITES:
        cases = {}
        for case, src in DATUM.items():
            pos = project(refs[k]["lonLat"], src)
            nearest = min(found, key=lambda a: math.dist(pos, found[a]))
            sound = min(ms, key=lambda a: math.dist(pos, ms[a]))
            col, row = int((pos[0]-EXT[0])/5), int((EXT[3]-pos[1])/5)
            if not (10 <= row < len(z)-10 and 10 <= col < z.shape[1]-10):
                raise ValueError("Incomplete terrain window")
            cases[case] = {"nearestWaterId": nearest, "offsetM": round(math.dist(pos, found[nearest]), 1),
                           "type": basic[nearest]["attributes"]["Naturaleza"], "reportedDepthM": depths[nearest],
                           "nearestMS": sound, "distanceMSM": round(math.dist(pos, ms[sound])),
                           "medianMDT05mAcross105m": float(np.median(z[row-10:row+11, col-10:col+11])),
                           "within500m": sum(math.dist(pos, p) <= 500 for p in found.values())}
        cores[k] = cases
    summary = {"distinctWaterIds": len(found), "identicalAcrossScales": True, "missingDepth": list(depths.values()).count(None),
               "depthsEqual10or14": sum(d in (10, 14) for d in depths.values()),
               "byType": dict(Counter(v["attributes"]["Naturaleza"] for v in basic.values())),
               "countsByService": counts, "msInventory": list(series), "cores": cores,
               "limit": "Not a census of construction logs. MS positions are map-derived. Distances are grid distances, not identity thresholds."}
    return summary, found


def symbol_checks(data, found):
    out = {}
    for key, (x, y) in data["mapSymbols"].items():
        if not (0 <= x < 1500 and 0 <= y < 1500):
            raise ValueError("Check symbol pixel")
        p = (202400+2*x+1, 4082950-2*y-1)
        dist = sorted((math.dist(p, q), k) for k, q in found.items())
        out[key] = {"point25830": p, "nearest": dist[0][1], "distanceM": round(dist[0][0], 1),
                    "secondNearestM": round(dist[1][0], 1)}
    return out


def runs(image, bounds):
    a, b = bounds
    strip = np.median(image[:, a:b, :], axis=1)
    def classify(y):
        r, g, blue = strip[y]
        if blue >= 245:
            return "paper"
        if r > 200 and blue < 210:
            return "yellow" if blue < 50 else "older"
        return "clay" if r < 170 else "grey"
    out = []
    for key, it in groupby(range(270, 745), classify):
        seq = list(it)
        if key != "paper" and len(seq) > 3:
            out.append((key, seq[0], seq[-1]+1))
    return out


def detail(top, bottom):
    full = np.concatenate((top, bottom))
    bar = np.median(full[175:825, 57:61, :], axis=(1, 2)) < 100
    starts = np.where(bar & ~np.roll(bar, 1))[0]+175
    if len(starts) != 7 or not np.all(np.abs(np.diff(starts)-92) <= 1):
        raise ValueError("Check detailed ruler")
    scale = (starts[-1]-starts[0])/24
    heights = {}
    for name, a, b in [("A1", 91, 146), ("A2", 707, 749)]:
        strip = np.median(full[175:865, a:b, :], axis=1)
        ochre = (strip[:, 0] > 200) & (strip[:, 2] < 160)
        base = np.flatnonzero(ochre)[-1]+175
        heights[name] = {"bottomRow": int(base), "lengthM": round(float((base+1-starts[0])/scale), 2)}
    return {"rulerStartRows": starts.tolist(), "detailLengths": heights}


def section(meta):
    if (meta["page"], meta["part"]) != (46, 1):
        raise ValueError("Check section source")
    text = " ".join(subprocess.check_output(["pdftotext", "-layout", str(CARTARE/"csic.pdf"), "-"],
                                            text=True).split())
    for k, depth in meta["reportedLengths"].items():
        if not re.search(rf"core {k}, to a depth of {depth} m", text, re.I):
            raise ValueError("Check reported length "+k)
    with TemporaryDirectory() as d:
        subprocess.run(["pdfimages", "-f", "46", "-l", "46", "-png",
                        str(CARTARE/"csic.pdf"), d+"/section"], check=True)
        rgb = gdal.Open(d+"/section-001.png").ReadAsArray().transpose(1, 2, 0)
        above = gdal.Open(d+"/section-000.png").ReadAsArray().transpose(1, 2, 0)
    if rgb.shape != (759, 1300, 3) or above.shape != rgb.shape:
        raise ValueError("Check PDF image")
    ticks = runs(rgb, meta["axisStrip"])
    if len(ticks) != 7 or any(not 31 <= b-a <= 34 for _, a, b in ticks):
        raise ValueError("Check black ruler bands")
    # The ruler's alternating stripes change every 2 m. The dashed zero
    # crosses just above the third transition. Carry both readings.
    scale = (ticks[-1][1]-ticks[0][1])/24
    expected = {"A1": ["yellow", "grey", "older"], "A2": ["yellow", "grey", "older"],
                "A3": ["clay", "older"], "A4": ["yellow", "clay", "grey", "older"]}
    out = {}
    for k, cols in meta["columns"].items():
        layers = runs(rgb, cols)
        if [row[0] for row in layers] != expected[k]:
            raise ValueError("Check drawn section "+k)
        top, base, bottom = layers[0][1], layers[-1][1], layers[-1][2]
        shown = meta["reportedLengths"][k]
        out[k] = {"bandsExclusive": layers, "reportedLengthM": shown, "graphicLengthM": round((bottom-top)/scale, 2),
                  "toOlderContactM": round((base-top)/scale, 2), "baseElevationByZeroM": round((378-base)/scale, 2),
                  "impliedTopIfEndsAtContact": shown+meta["reportedBasements"][k],
                  "graphicTopM": round((378-top)/scale, 2), "graphicBottomM": round((378-bottom)/scale, 2)}
    return {"upperPanel": detail(above, rgb), "rulerBands": ticks, "pxPerM": round(scale, 4), "zeroRow": 378, "logs": out,
            "limit": "Lengths from run boundaries in a schematic; neither ruler precision nor extra coloured substrate proves surveyed depth."}


def outlets():
    source = strabo(REV)["grc2"]
    raw = (GADES/source["name"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError("Check Greek edition")
    doc = ET.fromstring(raw)
    def read(c, s):
        return body(greek_section(doc, ("book", 3), ("chapter", c), ("section", s)))
    return {"edition": "Meineke 1877, Perseus Greek", "revision": REV, "sha256": source["sha256"],
            "3.1.9": check(read(1, 9), ["Ἄσταν", "Νάβρισσαν", "ἀναχύσεις", "αἱ ἐκβολαὶ τοῦ Βαίτιος διχῆ σχιζόμεναι",
                                       "ἀπολαμβανομένη νῆσος", "ἑκατόν", "Καιπίωνος", "βραχέα ποιεῖ",
                                       "ὁ τοῦ Βαίτιος ἀνάπλους", "ὁ Ἄνας ποταμός", "δίστομος καὶ οὗτος",
                                       "ὁ ἐξ αὐτῶν ἀνάπλους"]),
            "3.2.11": check(read(2, 11), ["Στησίχορον", "Ταρτησσοῦ ποταμοῦ", "ἐν κευθμῶνι πέτρας",
                                          "δυεῖν δὲ οὐσῶν ἐκβολῶν", "πόλιν ἐν τῷ μεταξὺ χώρῳ",
                                          "κατοικεῖσθαι πρότερον φασίν"]),
            "limit": "Order and scope control. The ascent from them follows the Anas, not the Baetis."}


def build():
    meta = inputs()
    coverage, found = catalogues(meta)
    return {"inputsSha256": digest(INP), "referencesSha256": digest(PHASE/meta["references"]),
            "credit": meta["credit"], "section": section(meta["plot"]),
            "strabo": outlets(),
            "coverage": coverage, "wellSymbols": symbol_checks(meta, found),
            "equivalentCutM": round(1100000/(138*10000), 3),
            "limit": "Equivalent cut if distributed across all nominal navazo hectares. Not an elevation correction."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    result = json.dumps(build(), ensure_ascii=False, indent=2, allow_nan=False)+"\n"
    if parser.parse_args().check:
        if result != OUT.read_text():
            raise SystemExit("Stale sill comparison")
    else:
        OUT.write_text(result)
