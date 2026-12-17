"""Audit Cádiz modern height proxies and stratigraphic limits, never ancient navigation."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from statistics import median
import xml.etree.ElementTree as ET

import numpy as np
from hinojos_relief import gdal, project
from hinojos_aerial import build_spatial_bundle

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
DESIGN = PHASE / "cadiz-design.json"
INPUT = PHASE / "cadiz-inputs.json"
OUTPUT = PHASE / "cadiz-check.json"
SITES = PHASE / "cadiz-locations.geojson"
HANDOFF = ROOT / "spatial/phase2/cadiz"
TITLE = "Cádiz — surface checks, not surveyed drill positions"
PLATES = ROOT / "plates/gades"
CACHE = ROOT / "sources/cache/open-data/gades"
PIN = "6a295b5394b6e9454ec18baa604a9a3a8ff31d5490eb3f9b51ea38bb4c38625e"
TERRAIN = "6fd29d46ec89843b8cfc1e3b255c7c82af633f4a6bf06f40693423a30b8f0052"
CRS = 25830
CREDIT = "IGN Base, PNOA MA, MDT05 · CC BY 4.0 scne.es"
BBOX = [203850, 4047470, 205350, 4048170]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path, obj):
    path.write_text(json.dumps(obj, indent=2, allow_nan=False, ensure_ascii=False)+"\n", encoding="utf-8")


def validate(rows):
    if not isinstance(rows, list) or [r[0] for r in rows] != list(range(601, 620)):
        raise ValueError("Check catalogue continuity, duplicates or omissions")
    kinds = {"open", "near?", "trace", "reported", "resistance?", "rock?", "hard", "beyond"}
    for i, site, pages, a, b, terminal, kind, contact, note in rows:
        if (not all(isinstance(s, str) and s.strip() for s in (site, pages, note))
                or (a is None) != (i == 612) or kind not in kinds or
                any(type(x) is not int or not 0 < x <= 1000 for x in (b, terminal, a if i != 612 else b))):
            raise ValueError(f"Bad depth record {i}")
        if (kind in ("reported", "hard", "trace")) != (contact is not None):
            raise ValueError("Terminal or assumed depth is not a measured floor")
        if contact is not None and (type(contact) is not int or not 0 < contact <= terminal):
            raise ValueError("Contact beyond log")
    contacts = {r[0]: (r[6], r[7]) for r in rows if r[7] is not None}
    if contacts != {606: ("trace", 620), 608: ("reported", 390), 610: ("reported", 300),
                    612: ("hard", 100), 614: ("hard", 130), 615: ("hard", 550)}:
        raise ValueError("New contact claim requires review")


def sources():
    plan, inputs = read(DESIGN), read(INPUT)
    if inputs["designSHA256"] != PIN or digest(DESIGN) != PIN or plan["extent25830"] != BBOX:
        raise ValueError("Position or rule drift")
    files = inputs["files"]
    if (files["cadiz5.tif"] != {"sha256": TERRAIN, "url": plan["sources"]["terrain"]}
            or len(files) != 25 or any(Path(n).name != n or not record["url"].startswith("https://")
                                       for n, record in files.items())):
        raise ValueError("Unexpected source set")
    for name, row in files.items():
        if digest(CACHE/name) != row["sha256"] or plan["sha256BeforeTerrain"].get(name, row["sha256"]) != row["sha256"]:
            raise ValueError(f"Reinspect original {name}")
    validate(inputs["rows"])
    design, plate = read(PLATES/"locators.json"), read(PLATES/"locators.manifest.json")
    marks = [(int(r["id"]), *r["points"][0]) for r in design["annotations"]]
    if (marks != [tuple(r[:3]) for r in plan["sites"]]
            or plate["annotations"]["sha256"] != digest(PLATES/"locators.json")
            or plate["source"]["imageSha256"] != files["cadiz.jpg"]["sha256"]
            or plate["renderedOutput"]["sha256"] != digest(PLATES/"locators.png")):
        raise ValueError("Check image registration")
    for path in ("cadiz.jpg", "cadizbase.png"):
        image = gdal.Open(str(CACHE/path))
        if [image.RasterXSize, image.RasterYSize] != plan["mapPixels"]:
            raise ValueError("Different context raster")
    return plan, inputs


def grid():
    ds = gdal.Open(str(CACHE/"cadiz5.tif"))
    if (ds.RasterCount != 1 or ds.GetSpatialRef().GetAuthorityCode(None) != str(CRS)
            or ds.GetGeoTransform() != (203850, 5, 0, 4048170, 0, -5)):
        raise ValueError("Wrong DEM reference frame")
    band = ds.GetRasterBand(1)
    z = ds.ReadAsArray()
    if (z.dtype != np.int16 or z.shape != (140, 300) or band.GetNoDataValue() is not None
            or not band.GetMaskBand().ReadAsArray().all() or band.GetScale() not in (1, None)
            or band.GetOffset() not in (0, None)):
        raise ValueError("Recheck vertical units, mask or resolution")
    return z


def xy(u, v):
    if not 0 <= u < 3000 or not 0 <= v < 1400:
        raise ValueError("Off the selected frame")
    return BBOX[0] + u/2, BBOX[3] - v/2


def wgs(x, y):
    return [round(n, 8) for n in project((x, y), CRS, 4326)]


def score(rows, exclude=()):
    kept = [v for k, v in rows.items() if k not in exclude]
    a, b = ([abs(v[key]) for v in kept] for key in ("AminusGridCm", "BminusGridCm"))
    wins = Counter("tie" if x == y else "A" if x < y else "B" for x, y in zip(a, b, strict=True))
    return {"n": len(kept), "maeCm": [round(sum(column)/len(kept), 2) for column in (a, b)],
            "closerABtie": [wins[x] for x in ("A", "B", "tie")]}


def offset_control(rows):
    results = {}
    for key in ("A", "B"):
        errors = [row[key+"minusGridCm"] for row in rows.values()]
        held = [diff-median(errors[:i]+errors[i+1:]) for i, diff in enumerate(errors)]
        results[key] = {"medianBiasCm": median(errors), "heldOutMaeCm": sum(map(abs, held))/len(held)}
    return results


def sample(plan, rows, z):
    samples, stats = {}, {}
    y, x = np.indices(z.shape)*5+2.5
    for radius in plan["radiiM"]:
        selected, seen = {}, np.zeros_like(z, dtype=bool)
        for i, u, v, name in plan["sites"]:
            _, _, _, a, b, *_ = rows[i-601]
            mask = np.hypot(x-u/2, y-v/2) <= radius
            values = z[mask]
            if not values.size or values.min() < 1 or values.max() > 25:
                raise ValueError("Unreviewed urban mask or implausible elevation")
            mid = int(np.median(values)*100)
            selected[i] = dict(medianCm=mid, minCm=100*int(values.min()), maxCm=100*int(values.max()),
                               cells=int(values.size), AminusGridCm=a-mid, BminusGridCm=b-mid)
            seen |= mask
        samples[str(radius)] = selected
        stats[str(radius)] = {"all": score(selected), "no616": score(selected, (616,)),
                              "noMarket": score(selected, (606, 615)),
                              "postHocLeaveOneOut": offset_control(selected),
                              "overlapExtraCells": sum(r["cells"] for r in selected.values())-int(seen.sum())}
    return samples, stats


def limits(inputs):
    rows = inputs["rows"]
    validate(rows)
    high = inputs["highWaterScenarioCm"]
    datum = inputs["modernTidalStaffMm"]
    if high != 217 or not datum["local"] < datum["alicante"] < datum["chart"] < datum["gauge"]:
        raise ValueError("Check sign and vertical reference")
    records, shifts = [], []
    for i, _, _, a, b, terminal, kind, contact, _ in rows:
        if a is not None:
            shifts.append(a-b)
        ends = [None if start is None else start-terminal for start in (a, b)]
        rock = [None if contact is None or start is None else start-contact for start in (a, b)]
        records.append([i, kind, *ends, *rock])
    heads = {}
    for i in (606, 615):
        rock = records[i-601][-2:]
        heads[i] = {str(w): [w-h for h in rock] for w in (-50, 0, high)}
    return {"columns": ["CAD", "status", "last A", "last B", "contact A", "contact B"],
            "unit": "nominal signed cm; last logged depth is not necessarily a rock contact",
            "rows": records, "paired": len(shifts), "AminusBCm": [min(shifts), median(shifts), max(shifts)],
            "hypotheticalWaterMinusContactCmAB": heads,
            "assumptions": "At each exact column only. No sediment, no ground change, common zero and a valid contact; CAD 606 is traces only. A negative sign puts this surface above water. Not inferred depths, route or tidal windows.",
            "modernMeanMinusAlicanteMm": datum["alicante"]-datum["local"],
            "modernMeanMinusChartMm": datum["chart"]-datum["local"],
            "transferToCAD": False, "contemporaryBottom": None, "continuousBarrier": None}


def build():
    plan, inputs = sources()
    samples, stats = sample(plan, inputs["rows"], grid())
    return {"designSha256": PIN, "inputSha256": digest(INPUT), "terrainSha256": TERRAIN,
            "gdal": gdal.VersionInfo("RELEASE_NAME"), "primaryRadiusM": plan["primaryM"],
            "scope": "Present whole-metre surface near labelled landmarks only; no spot surveys or independent site population.",
            "order": "Mean absolute errors A then B. Wins A, B, ties. Exclusion pairs fixed in design.",
            "summary": stats, "limits": limits(inputs), "samplesByRadiusM": samples}


def features(plan):
    result = []
    def add(key, name, role, geometry, precision, text):
        result.append({"type": "Feature", "id": key, "geometry": geometry, "properties": {
            "name": name, "featureRole": role, "locationClass": "ordinary", "sensitivity": "public",
            "precision": precision, "fieldwork_authorized": False, "sourceCredit": CREDIT,
            "observation": text, "sourceRecord": "research/phase2/cadiz-design.json",
            "imageSourceId": "cadiz-pnoa", "imagePath": "plates/gades/locators.png",
            "imageCaption": "Modern terrain comparison only. Not a surveyed drill or ancient shoreline."}})
    for i, u, v, name in plan["sites"]:
        add(f"ref-{i}", f"CAD {i} vicinity · {name}", "control", {"type": "Point", "coordinates": wgs(*xy(u, v))},
            "Analyst landmark proxy, 20 m primary comparison radius. Not drill coordinates.",
            f"Modern surface neighbourhood; context image pixel edge x={u}, y={v}.")
    x, y, right, top = BBOX
    ring = [wgs(*pt) for pt in ((x, y), (right, y), (right, top), (x, top), (x, y))]
    add("cadiz-frame", "Cádiz · comparison window", "image-footprint", {"type": "Polygon", "coordinates": [ring]},
        "Shared EPSG:25830 outer corners transformed to WGS84.",
        "PNOA and IGN Base rendered at 0.5 m per pixel; MDT05 at 5 m. No interpolation between drillings.")
    return {"type": "FeatureCollection", "features": result}


def check_map(source):
    delivered = read(HANDOFF/"map-handoff.geojson")
    manifest = read(HANDOFF/"map-handoff.manifest.json")
    places = ET.parse(HANDOFF/"map-handoff.kml").findall(".//{*}Placemark")
    if manifest["pointCount"] != 10 or manifest["areaCount"] != 1 or manifest["disclosure"] != "public":
        raise ValueError("Wrong handoff scope")
    for raw, item, summary, place in zip(source["features"], delivered["features"], manifest["features"], places, strict=True):
        geom = raw["geometry"]
        link = item["properties"]["googleMapsLink"]
        coords = [geom["coordinates"]] if geom["type"] == "Point" else geom["coordinates"][0]
        if (not raw["id"] == item["id"] == summary["featureId"] == place.get("id")
                or not geom == item["geometry"] == summary["geometry"]
                or not link.startswith("https://www.google.com/maps/") or summary["googleMapsLink"] != link
                or link.replace("&", "&amp;") not in place.findtext("{*}description", "")
                or item["properties"] != {**raw["properties"], "googleMapsLink": link}
                or [f"{lon:.8f},{lat:.8f},0" for lon, lat in coords] != place.findtext(".//{*}coordinates").split()):
            raise ValueError(f"Geometry or metadata mismatch: {raw['id']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--handoff-tool", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    out, source = build(), features(read(DESIGN))
    if args.check:
        if read(OUTPUT) != json.loads(json.dumps(out)) or read(SITES) != source:
            raise ValueError("Stale terrain or map comparison")
    else:
        if not args.handoff_tool or not args.handoff_tool.is_file():
            parser.error("Pass --handoff-tool pointing to create_spatial_handoff.py")
        dump(OUTPUT, out)
        dump(SITES, source)
        build_spatial_bundle(args.handoff_tool, source=SITES, dest=HANDOFF, title=TITLE)
    check_map(source)


if __name__ == "__main__":
    main()
