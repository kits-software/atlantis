"""Independent contrasts on the Kerne itineraries; no reconstructed voyage."""
from __future__ import annotations

from hashlib import sha256
import itertools
import json
import math
from pathlib import Path
import subprocess
from urllib.parse import urlparse
import zipfile

from helike_event import encode

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
CONFIG = PHASE / "kerne-inputs.json"
LAND = ROOT / "sources/cache/natural-earth/ne_50m_land.zip"
CACHE = ROOT / "sources/cache/open-data/kerne"
OUTPUT = PHASE / "kerne-routes.json"
SITES = ("mogador", "herne", "arguin")
GATES = ("europa", "spartel")
RIVERS = ("lixus", "draa")
ALL = ("carthage", *GATES, *RIVERS, *SITES)
EXTENT = (-22, 18, 13, 40)


def config():
    raw = CONFIG.read_bytes()
    doc = json.loads(raw)
    if doc.get("pointFields") != ["label", "lat", "lon", "source", "precisionAndRole"]:
        raise ValueError("Check point columns")
    coords = points(doc.get("points"))
    ancient = doc["ancient"]
    if (ancient["stadeM"] != [177.6, 185]
            or ancient["herodotus"] != dict(day=700, night=600, lengthKyrauis=200)
            or ancient["skylax"] != dict(day=500, inside=[7, 7], outside=[2, 3, 7], total=12)
            or ancient["hanno"] != dict(southDays=[2, 12], eastDays=1, circuit=[5, 15], onwardDays=12,
                                        order=["thymiaterion", "soloeis", "lixus", "kerne"])
            or ancient["skylaxOrder"] != ["lixus", "thymiaterion", "soloeis", "kerne"]
            or ancient["pliny"] != dict(atlasHalf=[10, 10], islandDays=[5, 2], kerneOffshoreStades=8)):
        raise ValueError("Recheck itinerary parameters against the texts")
    return doc, coords, sha256(raw).hexdigest()


def points(table):
    if not isinstance(table, dict) or set(table) != set(ALL):
        raise ValueError("Incomplete comparison points")
    coords = {}
    for key, row in table.items():
        if not isinstance(row, list) or len(row) != 5:
            raise ValueError(f"{key}: bad record")
        label, lat, lon, source, role = row
        if (not all(type(v) in (float, int) and math.isfinite(v) for v in (lat, lon))
                or not (-22 < lon < 13 and 18 < lat < 40)
                or not all(isinstance(s, str) and s.strip() for s in (label, source, role))
                or urlparse(source).scheme != "https" or not urlparse(source).hostname):
            raise ValueError(f"{key}: invalid reference")
        coords[key] = (lon, lat)
    if len(set(coords.values())) != len(ALL):
        raise ValueError("Coincident reference points")
    return coords


def basemap(meta):
    if sha256(LAND.read_bytes()).hexdigest() != meta["sha256"]:
        raise ValueError("Check Natural Earth edition")
    with zipfile.ZipFile(LAND) as archive:
        if archive.read("ne_50m_land.VERSION.txt").decode().strip() != meta["version"]:
            raise ValueError("Wrong land version")
    obj = json.loads(subprocess.check_output(
        ["ogr2ogr", "-f", "GeoJSON", "/vsistdout/", f"/vsizip/{LAND}/ne_50m_land.shp",
         "-clipsrc", *map(str, EXTENT)]))
    rings = []
    for feat in obj["features"]:
        g = feat["geometry"]
        if g["type"] not in ("Polygon", "MultiPolygon"):
            raise ValueError("Wrong land geometry")
        polygons = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for polygon in polygons:
            ring = [tuple(p) for p in polygon[0]]
            if len(ring) < 4 or ring[0] != ring[-1] or not all(
                -22 <= x <= 13 and 18 <= y <= 40 for x, y in ring
            ):
                raise ValueError("Invalid clipped coast")
            rings.append(ring)
    africa, = [r for r in rings if min(y for _, y in r) == 18 and max(y for _, y in r) > 37]
    # Remove artificial clip edges. Order the real coast northward then eastward.
    shore = [p for p in africa if p[1] > 18 and p[0] < 13]
    if shore[0][1] > shore[-1][1]:
        shore.reverse()
    if not (len(shore) >= 240 and shore[0][1] < 19 and shore[-1][0] > 12):
        raise ValueError("Unexpected coastline sequence")
    return rings, shore


def km(pairs):
    raw = "".join(f"{y} {x} {b} {a}\n" for (x, y), (a, b) in pairs)
    out = subprocess.check_output(["invgeod", "+ellps=WGS84", "-f", "%.10f", "-F", "%.5f"],
                                  input=raw, text=True)
    lengths = [float(line.split()[2])/1000 for line in out.splitlines()]
    if len(lengths) != len(pairs) or not all(math.isfinite(x) and x >= 0 for x in lengths):
        raise ValueError("Invalid WGS84 geodesics")
    return lengths


def contrasts(coords, shore):
    # Long generalised segments can put the nearest original vertex >50 km
    # alongshore. Interpolate the existing segments; this adds no detail.
    edges = list(zip(shore, shore[1:]))
    shore = [(a+(c-a)*t/100, b+(d-b)*t/100) for (a, b), (c, d) in edges
             for t in range(100)] + [shore[-1]]
    pairs = list(itertools.permutations(ALL, 2))
    match = km([(coords[k], p) for k in ALL for p in shore])
    sections = {k: match[i*len(shore):(i+1)*len(shore)] for i, k in enumerate(ALL)}
    idx = {k: v.index(min(v)) for k, v in sections.items()}
    offsets = {k: sections[k][i] for k, i in idx.items()}
    if max(offsets.values()) > 30 or len(set(idx.values())) != len(ALL):
        raise ValueError("Check coastal reference registration")
    segments = km(list(zip(shore, shore[1:])))
    if max(segments) > 160:
        raise ValueError("Unexpected gap in coastal reference")
    path = list(itertools.accumulate(segments, initial=0))
    direct = km([(coords[a], coords[b]) for a, b in pairs])
    coast = [abs(path[idx[a]]-path[idx[b]]) for a, b in pairs]
    return ({"direct": dict(zip(pairs, direct, strict=True)), "shore": dict(zip(pairs, coast, strict=True))},
            {k: {"nearestVertexLonLat": [round(x, 6) for x in shore[idx[k]]],
                 "offsetKm": round(offsets[k], 2)} for k in ALL})


def ranking(dist, gate):
    reference = dist["carthage", gate]
    assert reference > 0
    return {"gate": gate, "insideKm": round(reference, 2),
            "records": [{"endpoint": k, "outsideKm": round(dist[gate, k], 2),
                         "outsideInsideRatio": round(dist[gate, k]/reference, 5),
                         "absoluteGapKm": round(abs(dist[gate, k]-reference), 2),
                         "kmPerOutsideDay": round(dist[gate, k]/12, 2)}
                        for k in sorted(SITES, key=lambda a: abs(dist[gate, a]-reference))]}


def itinerary(ancient):
    # Compare accounting conventions. The ancient calibration voyages themselves
    # are not observations on the transferability of speeds to the Atlantic.
    h, s, p = ancient["herodotus"], ancient["skylax"], ancient["pliny"]
    inside, outside = s["inside"], s["total"]
    assert sum(s["outside"]) == outside
    budgets = {}
    for key, day, night in [("Skylax", s["day"], s["day"]), ("Herodotus", h["day"], h["night"])]:
        iv = inside[0]*day + inside[1]*night
        ov = outside*day
        budgets[key] = {"insideStades": iv, "outsideStades": ov, "outsideInsideRatio": round(ov/iv, 5),
                        "insideKm": [round(iv*m/1000, 3) for m in ancient["stadeM"]],
                        "outsideKm": [round(ov*m/1000, 3) for m in ancient["stadeM"]]}
    horder = ancient["hanno"]["order"]
    sorder = ancient["skylaxOrder"]
    opposite = [[a, b] for a, b in itertools.combinations(horder, 2) if sorder.index(a) > sorder.index(b)]
    return {"accountingOnly": budgets, "orderInversions": opposite,
            "kyrauisMinimumCircuitStades": h["lengthKyrauis"]*2,
            "ratiosToKerneCircuits": [round(2*h["lengthKyrauis"]/i, 3) for i in ancient["hanno"]["circuit"]],
            "halfLegUnderSymmetricTimeOnly": {
                "countDaysOnly": p["atlasHalf"][0]/2,
                "countDayAndNightUnits": sum(p["atlasHalf"])/2,
                "textsForIslandDays": p["islandDays"]}}


def compare(dist, gate, budgets):
    rows = {}
    def add(key, reference):
        errors = sorted((abs(dist[gate, site]-reference), site) for site in SITES)
        rows[key] = {"referenceKm": round(reference, 2),
                     "nearest": sorted(k for error, k in errors if error == errors[0][0]),
                     "minGapKm": round(errors[0][0], 2),
                     "leadOverSecondKm": round(errors[1][0]-errors[0][0], 2)}
    add("equal", dist["carthage", gate])
    # Calibrate the day unit internally instead of transferring an absolute
    # speed. The inner leg expressly assumes very good sailing (§111).
    own = budgets["Skylax"]
    add("SkylaxRatio", dist["carthage", gate] * own["outsideStades"]/own["insideStades"])
    for scheme, data in budgets.items():
        for i, ref in enumerate(data["outsideKm"]):
            add(f"{scheme}{i+1}", ref)
    return rows


def build():
    meta, coords, pin = config()
    _, shore = basemap(meta["land"])
    distances, offsets = contrasts(coords, shore)
    rows, alternatives = [], {}
    itinerary_data = itinerary(meta["ancient"])
    for mode, dist in distances.items():
        for gate in GATES:
            rows.append(dict(mode=mode, **ranking(dist, gate)))
            alternatives[f"{mode}-{gate}"] = compare(dist, gate, itinerary_data["accountingOnly"])
    transfers = []
    for start, end in itertools.product(RIVERS, SITES):
        entry = {"from": start, "to": end,
                 "deltaLatitudeDeg": round(coords[end][1]-coords[start][1], 6)}
        for mode, dist in distances.items():
            value = dist[start, end]
            entry[mode] = {"km": round(value, 2),
                           "kmPerDayOver3And13": [round(value/n, 2) for n in (3, 13)]}
        transfers.append(entry)
    return {"inputSha256": pin, "sensitivity": "public", "geometry": "WGS84 direct vs arc along Natural Earth 1:50m "
            "mainland between nearest interpolated vertices (100 equal subdivisions per degree-space edge). "
            "No connectors. Neither is a sailing track.",
            "coastVertices": len(shore), "snap": offsets, **itinerary_data,
            "tested": list(SITES), "nearestDistanceOnly": alternatives,
            "equalVoyageDistanceStress": rows, "riverChange": transfers,
            "limits": "Exploratory; timings not necessarily distances. No winds, currents, stops, "
                      "piloting or ancient shoreline. A bay or segment can be unresolved at this scale."}


if __name__ == "__main__":
    OUTPUT.write_text(encode(build())+"\n", encoding="utf-8")
