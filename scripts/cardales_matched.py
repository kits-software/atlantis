"""Audit one known published mark against raised, area-matched terrain objects."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
import math
from pathlib import Path

import numpy as np
from osgeo import ogr
from hinojos_relief import (CACHE, PHASE, PROTOCOL, SEAL, coverages, gdal,
                            locators, project, screen, surface, verify)

DESIGN = PHASE / "cardales-controls-protocol.json"
SEAL2 = "edc8e147e42719722c809e1d1b2f5550832779b90fc8839f99063cf811146255"
SOURCES = PHASE / "cardales-inputs.json"
OUTPUT = PHASE / "cardales-matched.json"
ogr.UseExceptions()


def inputs():
    verify(DESIGN, SEAL2)
    verify(PROTOCOL, SEAL)
    source = json.loads(SOURCES.read_text())
    if source["protocolSha256"] != SEAL2 or source["terrain"]["file"] != "mdt05-wide.tif":
        raise ValueError("Check input record and protocol")
    plan = json.loads(DESIGN.read_text())
    terrain = surface("mdt05-wide.tif", source["terrain"]["sha256"], 25830,
                      1800, (194100, 4100000), "int16")
    if not np.isfinite(terrain.z).all() or terrain.z.min() < 0 or terrain.z.max() > 100:
        raise ValueError("Unexpected terrain values; inspect masks and units")
    cfg = json.loads(PROTOCOL.read_text())
    local = coverages(cfg)[0]["wcs"]
    if not np.array_equal(terrain.z[600:1200, 620:1220], local.z):
        raise ValueError("Original and wider surfaces disagree on the overlap")
    return plan, source, cfg, terrain


def archive_layer(source, basename, epsg):
    meta = source["marsh"]
    path = CACHE / "topodonana.zip"
    verify(path, meta["sha256"])
    ziproot = "/vsizip/" + str(path)
    name, = [f for f in gdal.ReadDirRecursive(ziproot) if Path(f).name == basename]
    ds = ogr.Open(ziproot + "/" + name)
    layer = ds.GetLayer()
    if layer.GetSpatialRef().GetAuthorityCode(None) != str(epsg):
        raise ValueError(f"{basename}: unexpected geometry CRS")
    return ds


def marsh_mask(source):
    archive = archive_layer(source, "hidroperiodos2017marisma_25829.shp", 25829)
    layer = archive.GetLayer()
    # Use the outer observed coverage of all classes, never a particular
    # flood value for selection. The published guide and the DBF disagree.
    bounds, valid = [], True
    for feature in layer:
        bounds.append([feature[key] for key in ("ID", "ELEV_MIN", "ELEV_MAX")])
        valid &= bool(feature.GetGeometryRef().IsValid())
    if sorted(bounds) != [[i, i*60, i*60+60] for i in range(7)] or not valid:
        raise ValueError("Marsh class or geometry changed")
    layer.ResetReading()
    terrain = gdal.Open(str(CACHE / "mdt05-wide.tif"))
    mem = gdal.GetDriverByName("MEM").Create("", 1800, 1800, 1, gdal.GDT_Byte)
    mem.SetGeoTransform(terrain.GetGeoTransform())
    mem.SetProjection(terrain.GetProjection())
    mem.GetRasterBand(1).Fill(0)
    if gdal.RasterizeLayer(mem, [1], layer, burn_values=[1]) != 0:
        raise ValueError("Failed to transform the marsh mask")
    return mem.ReadAsArray().astype(bool)


def groups(mask, connectivity):
    """Union adjacent runs, so memory scales with run count rather than cell count."""
    if connectivity not in (4, 8) or mask.ndim != 2 or mask.dtype != bool:
        raise ValueError("Expected 2D boolean mask and 4 or 8 neighbours")
    parent, spans, previous = [], [], []

    def root(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    pad = int(connectivity == 8)
    for row, values in enumerate(mask):
        edges = np.flatnonzero(np.diff(values, prepend=False, append=False))
        current = []
        first = 0
        for start, end in edges.reshape(-1, 2).tolist():
            n = len(parent)
            spans.append((row, start, end))
            parent.append(n)
            current.append(n)
            while first < len(previous) and spans[previous[first]][2] <= start - pad:
                first += 1
            for k in range(first, len(previous)):
                other = previous[k]
                if spans[other][1] >= end + pad:
                    break
                a, b = root(n), root(other)
                parent[max(a, b)] = min(a, b)
        previous = current
    result = defaultdict(list)
    for k, span in enumerate(spans):
        result[root(k)].append(span)
    assert sum(e-s for _, s, e in spans) == int(mask.sum())
    return result.values()


def object_fit(rows, cols, dx, dy, cfg):
    # The entire component remains in the union even if its tail extends
    # beyond the template window. Both ellipses and the rectangle rotate.
    y0, x0 = float(rows.mean()), float(cols.mean())
    off = np.arange(-32, 33)
    gr = int(y0) + off[:, None]
    gc = int(x0) + off[None, :]
    cx, cy = (gc - x0)*5, (y0 - gr)*5
    def masks(x, y, angle):
        c, s = math.cos(angle), math.sin(angle)
        u = (x*c + y*s) / 115
        v = (y*c - x*s) / 70
        return [np.maximum(abs(u), abs(v)) <= 1, u*u + v*v <= 1, u*u + v*v <= 4/math.pi]
    best = [0.0] * 3
    for degrees in cfg["measurement"]["orientationDegreesFromGridEast"]:
        angle = math.radians(degrees)
        for i, (whole, on_patch) in enumerate(zip(masks(cx, cy, angle), masks(dx, dy, angle), strict=True)):
            overlap = int(on_patch.sum())
            score = overlap / (len(rows) + int(whole.sum()) - overlap)
            best[i] = max(score, best[i])
    return best


def classify(terrain, mask, cfg, band, connectivity):
    z = terrain.z
    x, y = project(locators(cfg)["2011"], 4326)
    row0, col0 = math.floor((terrain.y0-y)/5), math.floor((x-terrain.x0)/5)
    buckets = Counter()
    observations = []
    for spans in groups(z >= 2, connectivity):
        n = sum(b-a for _, a, b in spans)
        buckets["allComponents"] += 1
        if any(r in (0, z.shape[0]-1) or a == 0 or b == z.shape[1] for r, a, b in spans):
            buckets["edgeCensored"] += 1
            continue
        if not band[0] / 2 <= n*25 <= band[1] * 2:
            buckets["outsideWiderSizeBand"] += 1
            continue
        rows = np.repeat([r for r, _, _ in spans], [b-a for _, a, b in spans])
        cols = np.concatenate([np.arange(a, b) for _, a, b in spans])
        target = bool(((rows == row0) & (cols == col0)).any())
        centroid = (terrain.x0 + (float(cols.mean()) + .5)*5, terrain.y0 - (float(rows.mean()) + .5)*5)
        score = screen(terrain, centroid, cfg)
        if score is None or score["validAngles"] != 18:
            buckets["incompleteRotationCoverage"] += 1
            continue
        fit = object_fit(rows, cols, (cols-cols.mean())*5, (rows.mean()-rows)*5, cfg)
        inside = ((rows >= 600) & (rows < 1200) & (cols >= 620) & (cols < 1220))
        observations.append({
            "target": target, "areaM2": n*25, "marsh": bool(10*mask[rows, cols].sum() >= 9*n),
            "primarySize": band[0] <= n*25 <= band[1],
            "entirelyExternal": not bool(inside.any()),
            "inHigh": bool(z[int(rows.mean()+.5), int(cols.mean()+.5)] >= 2),
            "passes": score["anglesAtThreshold"], "fit": fit, "shiftM": round(math.dist((x,y), centroid), 1),
        })
    buckets["retainedWiderSize"] = len(observations)
    assert sum(v for k, v in buckets.items() if k != "allComponents") == buckets["allComponents"]
    target, = [a for a in observations if a["target"]]
    if not (target["primarySize"] and target["marsh"] and target["areaM2"] == 16850):
        raise ValueError("Published high was not reproduced in the wider marsh coverage")
    return dict(buckets), observations, target


def summarize(ctrl, target):
    return {"n": len(ctrl), "anyPass": sum(r["passes"] > 0 for r in ctrl),
            "anglesAtLeastB": sum(r["passes"] >= target["passes"] for r in ctrl),
            "bestAngleCount": max((r["passes"] for r in ctrl), default=None),
            "centroidOffHigh": sum(not r["inHigh"] for r in ctrl),
            "rectangleIoUAtLeastB": sum(r["fit"][0] >= target["fit"][0] for r in ctrl),
            "ellipseBeatsRectangle": sum(r["fit"][1] > r["fit"][0] for r in ctrl),
            "equalAreaEllipseBeatsRectangle": sum(r["fit"][2] > r["fit"][0] for r in ctrl)}


def run(cfg, plan, layer, mask, connectivity):
    buckets, obs, target = classify(layer, mask, cfg, plan["controls"]["sizeM2"], connectivity)
    controls = [a for a in obs if not a["target"]]
    result = {"selection": buckets, "B": {k: v for k, v in target.items() if k != "fit"},
              "BmaxIoU": [round(x, 5) for x in target["fit"]]}
    for key, select in (("primary", True), ("wider", False)):
        sized = [a for a in controls if not select or a["primarySize"]]
        matched = [a for a in sized if a["marsh"]]
        result[key] = {"allLand": summarize(sized, target), "marsh": summarize(matched, target),
                       "marshExternal": summarize([r for r in matched if r["entirelyExternal"]], target),
                       "passHistogram": dict(sorted(Counter(str(a["passes"]) for a in matched).items())),
                       "marshRows": sorted([[a["areaM2"], int(a["entirelyExternal"]), a["passes"],
                                            *[round(v, 5) for v in a["fit"]]] for a in matched])}
    return result


def build():
    plan, src, cfg, wide = inputs()
    mask = marsh_mask(src)
    b = project(locators(cfg)["2011"], 4326)
    direct = screen(wide, b, cfg)
    if direct["anglesAtThreshold"] != 10:
        raise ValueError("Original whole-metre screen failed to reproduce")
    return {"date": plan["asOf"], "protocolSha256": SEAL2, "inputManifest": SOURCES.name,
            "terrainSha256": src["terrain"]["sha256"], "marshSha256": src["marsh"]["sha256"],
            "terrainAreaKm2": wide.z.size * 25/1e6, "highCells": int((wide.z >= 2).sum()),
            "marshCells": int(mask.sum()), "overlapUnequalCells": 0, "sourceLocatorAngles": direct["anglesAtThreshold"],
            "mask": "Rasterize all seven 2017 marsh classes to 5 m centre inclusion, without using class value. "
                    "This approximates the published 30 m outline; labels and buildings withheld.",
            "unit": "Detached high, control counts exclude B. External means no cell inside the original WCS. "
                    "Marsh rows sorted without point identifiers. Neighbouring objects may share a parent landform.",
            "schema": ["areaM2", "entirelyExternal", "anglesAtThreshold", "rectangleIoU", "sameAxesEllipseIoU", "equalAreaEllipseIoU"],
            "sensitivity": {str(n): run(cfg, plan, wide, mask, n) for n in (4, 8)},
            "limit": "Whole metres quantize the reference surface. Controls are not verified natural objects, sites, "
                     "independent trials or a calibration corpus. Screening cannot establish construction, age or origin."}


def encode(obj):
    # One row per anonymous comparison object.
    text = json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False)
    for result in obj["sensitivity"].values():
        for key in ("primary", "wider"):
            rows = result[key]["marshRows"]
            if not rows:
                continue
            before = json.dumps(rows, indent=2).replace("\n", "\n        ")
            after = "[\n" + ",\n".join("          " + json.dumps(row) for row in rows) + "\n        ]"
            text = text.replace(before, after)
    assert json.loads(text) == obj
    return text + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = build()
    if args.check:
        if result != json.loads(OUTPUT.read_text()):
            raise ValueError("Stored comparison differs from replay")
    else:
        OUTPUT.write_text(encode(result))
    for k, v in result["sensitivity"].items():
        print(k, v["selection"], v["B"], v["primary"]["marsh"], v["wider"]["marsh"])
