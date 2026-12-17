"""Map the published Cardales B locator and measured data coverage, not controls."""
from __future__ import annotations

import argparse
import json
import math
from html import escape
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET

from osgeo import ogr

import cardales_flood as flood
import cardales_matched as matched
import hinojos_relief as relief
from hinojos_aerial import HANDOFF as PRIOR, SPEC as AERIAL, build_spatial_bundle

OUTPUT = relief.PHASE / "cardales-coverage.geojson"
DEST = relief.ROOT / "spatial/phase2/cardales-controls"
TITLE = "Cardales B — published locator and study coverage"
CONTEXT = ("locator-2011-WGS84", "wcs", "aerial-crop")
FEATURE_IDS = (*CONTEXT, "wcs-wide", "hydro-v1", "hydro-v2")
KML = {"k": "http://www.opengis.net/kml/2.2"}


def native_corners(gt, shape):
    height, width = shape
    return [relief.gdal.ApplyGeoTransform(gt, col, row) for col, row in
            ((0, height), (width, height), (width, 0), (0, 0))]


def footprint(key, name, gt, shape, epsg, credit, source, note):
    corners = native_corners(gt, shape)
    ring = [[round(value, 9) for value in relief.project(corner, epsg, 4326)] for corner in corners]
    return {"type": "Feature", "id": key, "properties": {
        "name": name,
        "featureRole": "image-footprint",
        "locationClass": "ordinary",
        "sensitivity": "public",
        "precision": "Four outer pixel-edge corners transformed to WGS84; not a valid-cell mask.",
        "fieldwork_authorized": False,
        "sourceCredit": credit,
        "sourceUrl": source["url"],
        "sourceFile": source["file"],
        "sourceSha256": source["sha256"],
        "sourceRecord": "research/phase2/cardales-inputs.json",
        "nativeEpsg": epsg,
        "nativeBoundsM": [*corners[0], *corners[2]],
        "shapeRowsCols": list(shape),
        "pixelSizeM": [gt[1], -gt[5]],
        "observation": f"{credit}. {note}",
    }, "geometry": {"type": "Polygon", "coordinates": [ring + ring[:1]]}}


def hydro_footprint(version, rows, bounds, credit):
    grids = {year: flood.load_hydro(row, bounds)[1] for year, row in sorted(rows.items())}
    year = min(grids)
    grid = grids[year]
    reference = native_corners(grid, flood.SHAPE)
    max_drift = max(math.dist(a, b) for gt in grids.values() for a, b in
                    zip(reference, native_corners(gt, flood.SHAPE), strict=True))
    # One v1 export has sub-millimetre header drift, not a different pixel window.
    tolerance = 0.0001 if version == 1 else 0.0
    if max_drift > tolerance:
        raise ValueError(f"Hidroperiodo v{version} covers more than one native window")
    note = (f"Returned WCS crop for {len(rows)} sampled seasons. Uses the {year}–{year+1} "
            "grid as reference. This outline shows raster coverage, not flooding, valid pixels, "
            "or the terrain sample classes. The two versions share Landsat inputs.")
    if version == 1:
        note += " All v1 corners agree within 0.1 mm in the native grid."
    feature = footprint(f"hydro-v{version}", f"LAST Hidroperiodo v{version} returned crop", grid,
                        flood.SHAPE, flood.EPSG[version], credit, rows[year], note)
    feature["properties"].update(referenceCycleStart=year, sampledCycleStarts=sorted(rows),
                                 maxCornerDriftM=round(max_drift, 9), cornerToleranceM=tolerance)
    return feature


def context_features(protocol, credit):
    prior = json.loads(PRIOR.read_text())["features"]
    selected = [f for f in prior if f["id"] in CONTEXT]
    features = {f["id"]: f for f in selected}
    if set(features) != set(CONTEXT) or len(selected) != len(CONTEXT):
        raise ValueError("Missing or duplicated context feature in original handoff")
    published = [round(value, 9) for value in relief.locators(protocol)["2011"]]
    if features[CONTEXT[0]]["geometry"] != {"type": "Point", "coordinates": published}:
        raise ValueError("Prior handoff no longer matches the frozen published locator")
    locator, wcs, aerial = [features[key]["properties"] for key in CONTEXT]
    locator.update(sourceCredit="2011 published position, page 4",
                   sourceUrl=protocol["source2011"].split("#", 1)[0],
                   observation="Published position interpreted as WGS84. It is not a surveyed feature or site boundary.")
    wcs.update(sourceCredit=credit, sourceUrl=protocol["source"],
               observation=f"{credit}. Original 3 km × 3 km terrain window, not a site extent.")
    photo = json.loads(AERIAL.read_text())
    aerial.update(sourceCredit=photo["attribution"], sourceUrl=photo["basis"],
                  observation=f"{photo['attribution']} 550 m figure crop, not a landform or survey boundary.")
    return [features[key] for key in CONTEXT]


def build():
    plan, inputs, protocol, wide = matched.inputs()
    spec = plan["inputs"]
    if spec["originalDesign"] != relief.SEAL:
        raise ValueError("Cardales plan does not bind the original locator and terrain design")
    sources = flood.manifest_sources(inputs["hydro"], spec["hydroCyclesStart"], spec["hydroTargetWindow32629"])

    terrain = inputs["terrain"]
    features = context_features(protocol, terrain["credit"])
    # The terrain loader has checked the actual GDAL transform for a 5 m north-up grid.
    gt = (wide.x0, wide.step, 0, wide.y0, 0, -wide.step)
    regional = footprint("wcs-wide", "IGN MDT05 wider terrain window (81 km²)", gt, wide.z.shape,
                         25830, terrain["credit"], terrain,
                         "Returned 9 km × 9 km terrain grid from the same first-coverage product as the original window. "
                         "Anonymous landform controls are not mapped.")
    if any(abs(a - b) > 0.001 for a, b in zip(regional["properties"]["nativeBoundsM"],
                                             spec["terrainBbox25830"], strict=True)):
        raise ValueError("Wider terrain footprint differs from the frozen window")
    features.append(regional)
    for version in (1, 2):
        years = {y: row for (v, y), row in sources.items() if v == version}
        features.append(hydro_footprint(version, years, spec["hydroTargetWindow32629"], inputs["hydroFamily"]["provider"]))
    validate_features(features)
    return {"type": "FeatureCollection", "features": features}


def validate_features(features):
    if tuple(f["id"] for f in features) != FEATURE_IDS:
        raise ValueError("Handoff must contain only the published locator and five coverage polygons")
    shapes = []
    for index, feature in enumerate(features):
        p, geometry = feature["properties"], feature["geometry"]
        if (p["sensitivity"] != "public" or p["fieldwork_authorized"] is not False
                or not p["precision"] or not p["sourceCredit"]):
            raise ValueError(f"Missing disclosure, precision or source credit: {feature['id']}")
        image = p.get("imagePath")
        if image and not (relief.ROOT / image).is_file():
            raise ValueError(f"Missing documented source figure: {feature['id']}")
        if index == 0:
            if geometry["type"] != "Point" or p["featureRole"] != "image-point":
                raise ValueError("Published reference must remain a point, not a site footprint")
        else:
            ring, = geometry["coordinates"]
            if geometry["type"] != "Polygon" or p["featureRole"] != "image-footprint" or len(ring) != 5 or ring[0] != ring[-1]:
                raise ValueError(f"Expected a closed four-corner raster footprint: {feature['id']}")
        shape = ogr.CreateGeometryFromJson(json.dumps(geometry, allow_nan=False))
        if shape is None or shape.IsEmpty() or not shape.IsValid():
            raise ValueError(f"Invalid map geometry: {feature['id']}")
        shapes.append(shape)

    point, original, _, wide, _, _ = shapes
    if not all(s.Contains(point) for s in shapes[1:]) or not wide.Contains(original):
        raise ValueError("Published locator or original terrain footprint is outside its expected coverage")


def validate_bundle(features, dest):
    geo = json.loads((dest / "map-handoff.geojson").read_text())
    manifest = json.loads((dest / "map-handoff.manifest.json").read_text())
    kml = ET.parse(dest / "map-handoff.kml").findall("k:Document/k:Placemark", KML)
    if (geo["disclosure"] != "public" or manifest["disclosure"] != "public"
            or manifest["title"] != TITLE or manifest["pointCount"] != 1 or manifest["areaCount"] != 5
            or manifest["featureCount"] != len(FEATURE_IDS)
            or manifest["googleMapsLinks"] != [f["properties"]["googleMapsLink"] for f in geo["features"]]):
        raise ValueError("Map handoff contains the wrong disclosure or feature types")
    for raw, got, row, place in zip(features, geo["features"], manifest["features"], kml, strict=True):
        link = got["properties"]["googleMapsLink"]
        parsed = urlsplit(link)
        props = raw["properties"]
        summary_fields = ("name", "featureRole", "sensitivity", "precision", "fieldwork_authorized", "sourceCredit", "observation")
        description = place.findtext("k:description", "", KML)
        if (raw["id"] != got["id"] or raw["id"] != row["featureId"] or raw["id"] != place.get("id")
                or raw["geometry"] != got["geometry"] or raw["geometry"] != row["geometry"]
                or {**props, "googleMapsLink": link} != got["properties"]
                or any(row[k] != props[k] for k in summary_fields)
                or parsed.scheme != "https" or parsed.hostname != "www.google.com" or not parsed.path.startswith("/maps/")
                or row["googleMapsLink"] != link or f'href="{escape(link)}">Open in Google Maps</a>' not in description):
            raise ValueError(f"Map formats disagree on geometry, attribution or disclosure: {raw['id']}")
        coords = place.findtext(".//k:coordinates", "", KML)
        expected = [raw["geometry"]["coordinates"]] if raw["geometry"]["type"] == "Point" else raw["geometry"]["coordinates"][0]
        encoded = [f"{lon:.8f},{lat:.8f},0" for lon, lat in expected]
        if coords.split() != encoded:
            raise ValueError(f"KML does not preserve the mapped coordinates: {raw['id']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="compare current data and handoff without writing")
    action.add_argument("--handoff-tool", type=Path, help="write outputs with create_spatial_handoff.py")
    args = parser.parse_args()
    result = build()
    if args.check:
        if result != json.loads(OUTPUT.read_text()):
            raise ValueError("Stored coverage differs from verified source grids")
    else:
        OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
        build_spatial_bundle(args.handoff_tool, source=OUTPUT, dest=DEST, title=TITLE)
    validate_bundle(result["features"], DEST)
    print(f"Verified {len(FEATURE_IDS)} handoff features: one published locator and five coverage polygons.")


if __name__ == "__main__":
    main()
