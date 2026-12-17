"""Reproduce the alternative size tests for the island of the informants, not Atlantis."""
from __future__ import annotations

from collections import Counter
from itertools import combinations
import hashlib
import json
import math
import re
import struct
import xml.etree.ElementTree as ET
import zipfile

import numpy as np

from atlas_grid import pinned
from gades_evidence import CACHE as GADES, strabo
from helike_event import encode
from kerne_routes import PHASE, ROOT, km
from kerne_text import REV, body, check, plain, section, sections

CACHE = GADES.parent/"marcellus"
INPUT = PHASE/"marcellus-inputs.json"
OUT = PHASE/"marcellus-sizes.json"
HEADER = struct.Struct(">11i")
FIELDS = ("span", "hull", "full", "high", "intermediate")
CITIES = {"524": 600, "753": 550, "815": 300}


def inputs():
    raw = INPUT.read_bytes()
    meta = json.loads(raw)
    if (meta["caseId"] != "marcellus" or meta["stadesM"] != [157.5, 177, 185, 210]
            or meta["controls"] != CITIES or len(set(meta["labels"].values())) != 44
            or set(meta["files"]) != {"gshhg.zip", "macaronesia.pdf", "canarias.html",
                                     "diehl-1903-vol1-p177.jpg", "diehl-1903-vol1-p181.jpg"}):
        raise ValueError("Check island test inputs")
    for f, source in meta["files"].items():
        pinned(CACHE/f, source["sha256"])
    return meta, hashlib.sha256(raw).hexdigest()


def near_islands(stream, boxes, ancestors=None):
    hits = {}
    seen = set()
    offset = 0
    while offset < len(stream):
        if len(stream)-offset < HEADER.size:
            raise ValueError("Incomplete header")
        i, n, flag, w, e, s, t, area, _, _, ancestor = HEADER.unpack_from(stream, offset)
        offset += HEADER.size
        end = offset+n*8
        if n < 1 or end > len(stream) or (flag >> 8) & 255 != 15 or i in seen:
            raise ValueError("Check polygon header")
        seen.add(i)
        key = str(i if ancestors is None else ancestor)
        if flag & 255 == 1:
            if ancestors is None:
                x, y = (w+e)/2e6, (s+t)/2e6
                x = x-360 if x > 180 else x
                regions = [k for k, (l, b, r, a) in boxes.items() if l <= x <= r and b <= y <= a]
                if len(regions) > 1:
                    raise ValueError("Overlapping search boxes")
                eligible = bool(regions) and area >= 10**(flag >> 26) or key in CITIES
            else:
                eligible = key in ancestors
            if eligible:
                if key in hits:
                    raise ValueError("Two features for the same ancestor")
                raw = struct.iter_unpack(">ii", stream[offset:end])
                pts = [(lon/1e6-(360 if lon > 180000000 else 0), lat/1e6) for lon, lat in raw]
                if (n < 4 or pts[0] != pts[-1] or len(set(pts)) < 3 or
                        not all(-33 < lon < 28 and 13 < lat < 42 for lon, lat in pts)):
                    raise ValueError(f"{key}: invalid island geometry")
                if ancestors is None:
                    hits[key] = (regions[0] if regions else "Aegean", pts)
                else:
                    hits[key] = pts
        offset = end
    return hits


def read_sets(meta):
    with zipfile.ZipFile(CACHE/"gshhg.zip") as z:
        full = near_islands(z.read("gshhs_f.b"), meta["regionBoxes"])
        if set(full) != set(meta["labels"]) or len(full) != 44:
            raise ValueError("Changed island set")
        levels = [near_islands(z.read(f"gshhs_{res}.b"), None, full) for res in ("h", "i")]
    if any(set(group) != set(full) for group in levels):
        raise ValueError("Missing or extra island, not a negative result")
    return full, *levels


def hull(ring):
    # Convex envelope in lon/lat; edge lengths below use the ellipsoid.
    def side(points):
        line = []
        for x, y in points:
            while len(line) > 1:
                a, b = line[-2]
                c, d = line[-1]
                if (c-a)*(y-b) > (d-b)*(x-a):
                    break
                line.pop()
            line.append((x, y))
        return line

    pts = sorted(set(ring))
    return side(pts)[:-1]+side(reversed(pts))


def far_pairs(ring):
    # The WGS84 principal radii lie within 1% of the mean Earth radius.
    # Any pair shorter than 97% of the longest spherical chord cannot win:
    # arc/chord increases with separation, and .97 * 1.01 < .99.
    pts = np.radians(np.array(ring[:-1]))
    lon, lat = pts.T
    vec = np.stack([np.cos(lon)*np.cos(lat), np.sin(lon)*np.cos(lat), np.sin(lat)], axis=1)
    chord2 = 2-2*(vec@vec.T)
    i, j = np.nonzero(np.triu(chord2 >= chord2.max()*.97**2, 1))
    return [(ring[a], ring[b]) for a, b in zip(i, j, strict=True)]


def inside(ring):
    # Mid-latitude scanline makes a reproducible land reference, not a site.
    ys = [t for _, t in ring]
    y = (min(ys)+max(ys))/2
    xs = sorted(x1+(x2-x1)*(y-y1)/(y2-y1) for (x1, y1), (x2, y2) in zip(ring, ring[1:])
                if min(y1, y2) <= y < max(y1, y2))
    west, east = max(zip(xs[::2], xs[1::2], strict=True), key=lambda p: p[1]-p[0])
    x, y = round((west+east)/2, 6), round(y, 6)
    if not west < x < east:
        raise ValueError("Land reference outside island")
    return [x, y]


def measure(meta):
    full, high, mid = read_sets(meta)
    result = {}
    tasks = []
    for key, (group, ring) in full.items():
        result[key] = {"name": meta["labels"][key], "region": group, "control": key in CITIES,
                       "landRef": inside(ring), "points": len(ring)}
        tasks.append((key, "span", far_pairs(ring)))
        for tag, poly in zip(FIELDS[1:], (hull(ring), ring, high[key], mid[key]), strict=True):
            tasks.append((key, tag, list(zip(poly, poly[1:]))))
    distances = iter(km([pair for _, _, pairs in tasks for pair in pairs]))
    for key, tag, pairs in tasks:
        vals = [next(distances) for _ in pairs]
        result[key][tag] = round(max(vals) if tag == "span" else math.fsum(vals), 4)
    if any(not (0 < item["span"]*1.999 <= item["hull"] <= item["full"]+.01) for item in result.values()):
        raise ValueError("Check polygon, hull or span")
    return result


def measurements(rows, units, government):
    cases = [v for v in rows.values() if not v["control"]]
    comparisons = {}
    for unit in units:
        # Only the informants' island has the reported scale. Kilometres for
        # 1,000 stades are numerically equal to metres per stade.
        for field in FIELDS:
            key = field+"@"+str(unit)
            rankings = sorted(cases, key=lambda x: abs(x[field]-unit))
            comparisons[key] = {"closest": rankings[0]["name"], "km": rankings[0][field],
                                "within10": sorted(v["name"] for v in cases if abs(v[field]-unit) <= unit*.10),
                                "within20": sorted(v["name"] for v in cases if abs(v[field]-unit) <= unit*.20)}
    controls = {}
    for key, n in CITIES.items():
        row = rows[key]
        controls[row["name"]] = {"stades": n,
            "metresImplied": {k: round(row[k]*1000/n, 2) for k in FIELDS},
            "reported185Km": n*.185}
    keys = [k for k in government if k in rows]
    if len(keys) != 11:
        raise ValueError("Check source crosswalk")
    return {"controls": controls, "tested": sorted(v["name"] for v in cases), "runs": comparisons,
            "canaries": {"tested": sorted(rows[k]["name"] for k in keys),
                         "governmentKm": {rows[k]["name"]: government[k] for k in keys},
                         "within10at185": {field: sorted(rows[k]["name"] for k in keys
                             if abs((government[k] if field == "survey" else rows[k][field])-185) <= 18.5)
                             for field in (*FIELDS, "survey")}}}


def island_table(html):
    cells = re.findall(r"<td\b[^>]*>(.*?)</td>", html, re.DOTALL | re.I)
    items = [" ".join(plain(c).split()) for c in cells]
    start = items.index("EL HIERRO")
    keys = ["760", "397", "642", "206", "246", "234", "368", "3115", "5418", "8798", "16742",
            "Este", "Oeste"]
    anchors = ["EL HIERRO", "LA PALMA", "LA GOMERA", "TENERIFE", "GRAN CANARIA", "FUERTEVENTURA",
               "LANZAROTE", "LA GRACIOSA", "ALEGRANZA", "ISLA DE LOBOS", "MONTAÑA CLARA",
               "ROQUE DEL ESTE", "ROQUE DEL OESTE"]
    if items[start-1] != "Km de Costa" or "1:5.000" not in html:
        raise ValueError("Check survey column and scale")
    result = {}
    for pos, (key, name) in enumerate(zip(keys, anchors, strict=True)):
        i = start+pos*3
        if not items[i].startswith(name) or not re.fullmatch(r"\d+,\d\d", items[i+2]):
            raise ValueError("Check survey labels or numbers")
        result[key] = float(items[i+2].replace(",", "."))
    return result


def readings():
    source = strabo(REV)["grc2"]
    xml = ET.parse(GADES/source["name"])
    loci = {
        (14, 1, 15): ["περίπλους", "Σαμίων νήσου", "σταδίων ἑξακοσίων"],
        (14, 1, 19): ["Ἰκαρία", "τριακοσίων", "περίμετρον σταδίων"],
        (14, 2, 19): ["Κῴων", "τῆς δὲ νήσου τὸ μέγεθος", "πεντακοσίων σταδίων καὶ πεντήκοντα"],
        (15, 1, 15): ["Ταπροβάνης", "μέγεθος", "πεντακισχιλίων σταδίων", "οὐ διορίσας μῆκος οὐδὲ πλάτος"],
    }
    texts = {}
    for loc, words in loci.items():
        part = section(xml.getroot(), *zip(("book", "chapter", "section"), loc, strict=True))
        texts["Strabo "+".".join(map(str, loc))] = check(body(part), words)
    frozen = json.loads((PHASE/"plato-target-freeze.json").read_bytes())
    for book, names in zip(frozen["works"], ({"24e": ["Ἡρακλέους στήλας", "ἄλλας νήσους"],
                                            "25a": ["Ἀτλαντίδι νήσῳ", "πολλῶν δὲ ἄλλων νήσων"],
                                            "25d": ["δῦσα ἠφανίσθη", "πηλοῦ"]},
                                           {"113c": ["τὴν νῆσον Ποσειδῶν τὴν Ἀτλαντίδα"]}), strict=True):
        edition, = [e for e in book["editions"] if e["language"] == "greek"]
        data = pinned(ROOT/"sources/cache/perseus-plato-target"/edition["path"], edition["fileSha256"])
        node = ET.fromstring(data).find(".//{*}text")
        fragments = sections(node)
        for loc, words in names.items():
            texts[book["work"]+" "+loc] = check(fragments[loc], words)
    return texts


def placements(rows):
    # This tests extra assumptions, not a claim that the text supplies azimuths.
    # Reference locations are internal to the modern outlines. Scores are angles,
    # not probabilities. Leave all pairs visible, including failed shoulders.
    def bearing(p, q):
        lon, lat = map(math.radians, p)
        x, y = map(math.radians, q)
        return math.atan2(math.sin(x-lon)*math.cos(y),
                          math.cos(lat)*math.sin(y)-math.sin(lat)*math.cos(y)*math.cos(x-lon))

    result = {}
    groups = sorted({r["region"] for r in rows.values() if not r["control"]})
    for rg in groups:
        peers = [r for r in rows.values() if r["region"] == rg]
        for target in peers:
            point = target["landRef"]
            tests = []
            for u, v in combinations([r for r in peers if r is not target], 2):
                diff = bearing(point, u["landRef"])-bearing(point, v["landRef"])
                angle = math.degrees(math.acos(max(-1, min(1, math.cos(diff)))))
                tests.append([u["name"], v["name"], round(angle, 4), round(min(u["span"], v["span"]), 4)])
            result[target["name"]] = {"groupCount": len(peers), "pairs": tests}
    return result


def joint(rows, runs):
    positions = placements(rows)
    joint = {}
    for typ, row in runs.items():
        subset = {}
        for angle in (120, 150):
            for minimum in (0, 25, 40):
                for population in (3, 10):
                    selected = []
                    for name in row["within10"]:
                        p = positions[name]
                        if p["groupCount"] >= population and any(
                            deg >= angle and span >= minimum for _, _, deg, span in p["pairs"]
                        ):
                            selected.append(name)
                    subset[f"a{angle}-s{minimum}-n{population}"] = selected
        joint[typ] = subset
    return {"angle": "Spherical initial bearings from one internal reference per modern island; degrees.",
            "pairFields": ["first", "second", "angle", "smaller flank span in km"],
            "positions": {name: {"groupCount": p["groupCount"], "pairsExamined": len(p["pairs"]),
                                  "bestAtMinSpan": {str(limit): max(
                                      (q for q in p["pairs"] if q[3] >= limit),
                                      key=lambda q: q[2], default=None) for limit in (0, 25, 40)}}
                          for name, p in positions.items()}, "joint": joint}


def build():
    meta, digest = inputs()
    table = island_table((CACHE/"canarias.html").read_text())
    rows = measure(meta)
    test = measurements(rows, meta["stadesM"], table)
    return {"inputSha256": digest, "textAnchors": readings(), "units": "WGS84 km; landRef [longitude, latitude]",
            "counts": dict(Counter(v["region"] for v in rows.values())), "islands": rows,
            **test, **joint(rows, test["runs"])}


if __name__ == "__main__":
    OUT.write_text(encode(build())+"\n", encoding="utf-8")
