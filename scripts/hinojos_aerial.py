"""Descriptive shape comparison on identical IGN orthophoto footprints."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import numpy as np
from hinojos_relief import CACHE, DATUM, PHASE, PROTOCOL, ROOT, SEAL, box_corners, gdal, locators, project, verify

SPEC = PHASE / "hinojos-aerial-sources.json"
OUT = PHASE / "hinojos-aerial-comparison.json"
HANDOFF = PHASE / "hinojos-claim-footprints.geojson"


def frames(spec):
    images = []
    for layer in spec["layers"]:
        path = CACHE / (layer["layer"] + ".png")
        verify(path, layer["sha256"])
        image = gdal.Open(str(path)).ReadAsArray()
        if image.shape != (3, 1200, 1200) or image.dtype != np.uint8 or np.ptp(image) < 10:
            raise ValueError(f"Unexpected or blank orthophoto: {path.name}")
        images.append(image.mean(axis=0))
    return np.stack(images)


def step_scores(images, center, spec):
    # A common orientation across dates prevents each season getting its own fit.
    left, top = [round(q) - 190 for q in center]
    crop = images[:, top:top+380, left:left+380]
    if crop.shape[1:] != (380, 380):
        raise ValueError("Incomplete optical crop")
    y, x = np.ogrid[:380, :380]
    dx = x + 0.5 + left - center[0]
    dy = center[1] - (y + 0.5 + top)
    scores = {}
    for angle in range(0, 180, spec["angleStep"]):
        c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
        u = np.abs(dx*c + dy*s) / 115
        v = np.abs(-dx*s + dy*c) / 70
        elliptical = np.hypot(u, v)
        shapes = {"rectangle": np.maximum(u, v), "ellipseSameAxes": elliptical,
                  "ellipseSameArea": elliptical / math.sqrt(4 / math.pi)}
        for w in spec["bandWidthsFraction"]:
            for name, distance in shapes.items():
                inside = (distance >= 1-w) & (distance < 1)
                outside = (distance >= 1) & (distance < 1+w)
                diffs = crop[:, inside].mean(axis=1) - crop[:, outside].mean(axis=1)
                value = float(np.abs(diffs).mean())
                item = scores.setdefault(str(w), {})
                if name not in item or value > item[name][0]:
                    item[name] = [value, angle, diffs.tolist()]
    return {w: {k: [round(v, 2), angle, [round(d, 2) for d in diffs]]
                for k, (v, angle, diffs) in rows.items()} for w, rows in scores.items()}


def polygon(bounds, src):
    x, y, xmax, ymax = bounds
    return [project(p, src, 4326) for p in [(x, y), (xmax, y), (xmax, ymax), (x, ymax)]]


def handoff(spec, protocol):
    features = []

    def add(key, title, role, points, precision, source):
        shape = "Point" if len(points) == 1 else "Polygon"
        coords = [[round(x, 9), round(y, 9)] for x, y in points]
        features.append({"type": "Feature", "id": key, "properties": {
            "name": title, "featureRole": role, "sensitivity": "public", "precision": precision,
            "imageSourceId": source, "imagePath": "plates/hinojos-locators.jpg",
            "imageCaption": "Figure shows orthophoto window only. Map markers represent hypotheses, not structures.",
            "fieldwork_authorized": False,
        }, "geometry": {"type": shape, "coordinates": coords[0] if shape == "Point" else [coords + coords[:1]]}})

    for model, src in DATUM.items():
        for year, pt in locators(protocol).items():
            add(f"locator-{year}-{model}", f"{year} claim under {model}", "image-point",
                [project(pt, src, 4326)], "Author DMS converted to WGS84 under a conditional datum. Not a surveyed monument.",
                "IGN-four-dates")
        add(f"box-{model}", f"2004 position range under {model}", "research-aoi",
            [project(p, src, 4326) for p in box_corners(protocol)],
            "Printed plus/minus notation as bounds. Neither footprint nor confidence interval.", "IGN-four-dates")
    add("aerial", "Four official orthophoto exports", "image-footprint",
        polygon(spec["footprintEPSG25830"], 25830), "1 m display, four grid corners", "IGN-four-dates")
    add("aerial-crop", "Plate crop at the two claim locators", "image-footprint",
        polygon((198325, 4095225, 198875, 4095775), 25830), "550 m square in grid metres", "IGN-four-dates")
    legacy = json.loads((PHASE / "hinojos-historical-imagery-persistence-test.json").read_text())
    second = legacy["claim"]["quadratic"]["analyst_locator_wgs84"]
    add("second-approximation", "Second outline: inferred southwest reference only", "control",
        [(second["longitude"], second["latitude"])],
        "Earlier spherical approximation from nominal 2004 point. Not a published coordinate or in the plate crop.",
        "IGN-four-dates")
    quality = json.loads((PHASE / "hinojos-relief.json").read_text())["quality"]
    for service in ("wcs", "api"):
        row = quality[service]
        west, north = row["origin"]
        h, w = row["shape"]
        add(service, f"IGN MDT05 {service.upper()} grid extent", "image-footprint",
            polygon((west, north-5*h, west+5*w, north), 25830),
            "Outer grid corners, includes any masked cells. Plate shows a subset only.", "IGN-MDT05")
    return {"type": "FeatureCollection", "features": features}


def build_spatial_bundle(tool, *, source=HANDOFF, dest=ROOT / "spatial/phase2/hinojos-relief",
                         title="Hinojos — published claim locators and data coverage"):
    subprocess.run([sys.executable, "-B", str(tool), "--features", str(source), "--title", title,
                    "--disclosure", "public", "--out-dir", str(dest), "--zoom", "15"],
                   check=True, stdout=subprocess.DEVNULL)
    # The generic tool drops the feature-level disclosure and precision fields
    # from its summary. Restore only after matching the source, GIS and summary.
    path = dest / "map-handoff.manifest.json"
    manifest = json.loads(path.read_text())
    features = json.loads((dest / "map-handoff.geojson").read_text())["features"]
    for src, gis, row in zip(json.loads(source.read_text())["features"], features,
                             manifest["features"], strict=True):
        if not (src["id"] == gis["id"] == row["featureId"]
                and src["geometry"] == gis["geometry"] == row["geometry"]
                and src["properties"]["sensitivity"] == gis["properties"]["sensitivity"] == "public"
                and gis["properties"]["googleMapsLink"] == row["googleMapsLink"]
                and gis["properties"]["fieldwork_authorized"] is False):
            raise ValueError("Check geometry, disclosure or map link before bundling")
        for key in ("precision", "sensitivity", "fieldwork_authorized"):
            row[key] = src["properties"][key]
        for key in ("sourceCredit", "observation"):
            if key in src["properties"]:
                row[key] = src["properties"][key]
    path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")


def build():
    verify(PROTOCOL, SEAL)
    protocol = json.loads(PROTOCOL.read_text())
    spec = json.loads(SPEC.read_text())
    if spec["footprintEPSG25830"] != [198000, 4094800, 199200, 4096000] or spec["pixelSizeM"] != 1:
        raise ValueError("Changed optical footprint")
    images = frames(spec)
    result = {"source": SPEC.name, "design": spec["design"],
              "order": [a["layer"] for a in spec["layers"]],
              "schema": ["mean abs step in 0–255 intensity", "grid angle", "signed interior minus exterior by year"],
              "limits": "Exploratory repeated edges, no archaeological classification or calibrated probability.",
              "placements": {}}
    for model, datum in DATUM.items():
        for year, point in locators(protocol).items():
            x, y = project(point, datum)
            px = (x - 198000, 4096000 - y)
            result["placements"][model + year] = {
                "pixel": [round(n, 2) for n in px],
                "offsetFromReaderMarkM": round(math.dist(px, spec["blindRead"]["approxPixelTopLeft"]), 1),
                "edgeComparison": step_scores(images, px, spec["design"]),
            }
    return result, handoff(spec, protocol)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--handoff-tool", type=Path)
    args = parser.parse_args()
    if args.check and args.handoff_tool:
        parser.error("--check cannot regenerate the handoff")
    for path, obj in zip((OUT, HANDOFF), build(), strict=True):
        if args.check:
            if json.loads(path.read_text()) != obj:
                raise ValueError("Changed optical evidence: " + path.name)
        else:
            path.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
        print(path.name)
    if args.handoff_tool:
        build_spatial_bundle(args.handoff_tool)
