"""Replay the frozen Cardales B flood comparison at native WCS resolution."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
import re
from urllib.parse import parse_qs, urlsplit

import numpy as np
from osgeo import gdal

import hinojos_relief as relief
from hinojos_shape_controls import connected

PROTOCOL = relief.PHASE / "cardales-controls-protocol.json"
PROTOCOL_SHA = "edc8e147e42719722c809e1d1b2f5550832779b90fc8839f99063cf811146255"
INPUTS = relief.PHASE / "cardales-inputs.json"
OUT = relief.PHASE / "cardales-flood.json"
EPSG = {2: 32629, 1: 25829}
LAST_START = {1: 2020, 2: 2025}
SHAPE = (41, 41)
NODATA = -32768
SHIFTS = {"center": (0, 0), "east": (0.5, 0), "west": (-0.5, 0),
          "north": (0, 0.5), "south": (0, -0.5)}
MINIMUM = {"interior": 8, "exterior": 40}
RADIUS = 200
SIGNS = ("positive", "tie", "negative")


def manifest_sources(records, starts, bounds):
    expected = {(v, year) for v in EPSG for year in starts if year <= LAST_START[v]}
    if not isinstance(records, list):
        raise ValueError("Hydro source manifest must list coverages")
    x0, y0, x1, y1 = bounds
    indexed = {}
    for row in records:
        if not isinstance(row, dict) or not {"version", "start", "file", "url", "sha256"} <= row.keys():
            raise ValueError("Missing hydro source fields")
        v, year = row["version"], row["start"]
        if type(v) is not int or type(year) is not int or (v, year) not in expected or (v, year) in indexed:
            raise ValueError(f"Unexpected or duplicate hydro source: {v!r}, {year!r}")
        if row["file"] != f"hydro-v{v}-{year}.tif" or not isinstance(row["sha256"], str) or not re.fullmatch(
            r"[a-f0-9]{64}", row["sha256"]
        ):
            raise ValueError(f"Invalid hydro filename or hash: v{v}, {year}")
        if not isinstance(row["url"], str):
            raise ValueError(f"Invalid hydro URL: v{v}, {year}")
        url = urlsplit(row["url"])
        query = parse_qs(url.query)
        if (url.scheme, url.netloc, url.path) != (
            "https", "geoserver.icts-donana.es", f"/geoserver/hidroperiodov{v}/wcs"
        ) or query != {
            "service": ["WCS"], "version": ["2.0.1"], "request": ["GetCoverage"],
            "coverageId": [f"hidroperiodov{v}__hidroperiodo_{year}_{year + 1}"],
            "subset": [f"E({x0},{x1})", f"N({y0},{y1})"], "format": ["image/tiff"],
        }:
            raise ValueError(f"Unexpected WCS coverage request: v{v}, {year}")
        indexed[v, year] = row
    if expected != indexed.keys():
        raise ValueError(f"Missing planned hydro sources: {sorted(expected - indexed.keys())}")
    return indexed


def validate_grid(gt, version, shape, bounds):
    if gt is None or not all(map(math.isfinite, gt)) or shape != SHAPE:
        raise ValueError("Hydro coverage must be a finite 41 x 41 grid")
    west, width, sx, north, sy, height = gt
    if sx or sy:
        raise ValueError("Hydro coverage must be north-up")
    spacing_tolerance = 0.02 if version == 1 else 1e-8
    if not all(math.isclose(step, 30, abs_tol=spacing_tolerance, rel_tol=0) for step in (width, -height)):
        raise ValueError("Unexpected hydro pixel spacing")
    # v1 snaps to its own grid rather than the v2 request edges.
    actual = (west, north + height*shape[0], west + width*shape[1], north)
    edge_tolerance = 15 if version == 1 else 1e-6
    if any(abs(a - b) > edge_tolerance for a, b in zip(actual, bounds, strict=True)):
        raise ValueError("Hydro coverage lies outside the planned window")


def masked_hydro(raw, mask):
    valid = (mask != 0) & np.isfinite(raw) & (raw != NODATA) & (raw >= 0) & (raw <= 366)
    return np.where(valid, raw, np.nan)


def load_hydro(row, bounds):
    path = relief.CACHE / row["file"]
    relief.verify(path, row["sha256"])
    ds = gdal.OpenEx(str(path), allowed_drivers=["GTiff"], sibling_files=[path.name])
    srs = ds.GetSpatialRef()
    if ds.RasterCount != 1 or srs is None or srs.GetAuthorityCode(None) != str(EPSG[row["version"]]):
        raise ValueError(f"Unexpected hydro band count or CRS: {path.name}")
    gt = ds.GetGeoTransform(can_return_null=True)
    validate_grid(gt, row["version"], (ds.RasterYSize, ds.RasterXSize), bounds)
    band = ds.GetRasterBand(1)
    if (band.DataType != gdal.GDT_Int16 or band.GetNoDataValue() != NODATA
            or band.GetScale() not in (None, 1) or band.GetOffset() not in (None, 0)):
        raise ValueError(f"Unexpected hydro band encoding: {path.name}")
    return masked_hydro(band.ReadAsArray(), band.GetMaskBand().ReadAsArray()), gt


def terrain_labels(surface, center, patch):
    high = np.zeros(surface.z.shape, dtype=bool)
    rows, cols = np.array(sorted(patch)).T
    high[rows, cols] = True
    x = surface.x0 + (np.arange(surface.z.shape[1]) + 0.5)*surface.step
    y = surface.y0 - (np.arange(surface.z.shape[0]) + 0.5)*surface.step
    disk = (x[None, :] - center[0])**2 + (y[:, None] - center[1])**2 <= RADIUS**2
    if not np.all(np.isfinite(surface.z[disk | high])):
        raise ValueError("Missing terrain within the fixed comparison area")
    exterior = disk & (surface.z == 1) & ~high
    return np.where(high, 1, np.where(exterior, 2, 0))


def assign_cells(surface, labels, gt, shape, to_terrain):
    # The hydro array is never shifted or interpolated. Only the terrain
    # lookup changes, so each comparison uses at most one value per native pixel.
    west, width, _, north, _, height = gt
    cols, rows = np.meshgrid(np.arange(shape[1]), np.arange(shape[0]))
    x, y = west + (cols.ravel() + 0.5)*width, north + (rows.ravel() + 0.5)*height
    assignments = {}
    for name, (east, up) in SHIFTS.items():
        native = np.column_stack((x + east*width, y - up*height))
        xy = np.asarray(to_terrain.TransformPoints(native))[:, :2]
        if not np.all(np.isfinite(xy)):
            raise ValueError("Invalid projected hydro pixel centres")
        col = np.floor((xy[:, 0] - surface.x0)/surface.step).astype(int)
        row = np.floor((surface.y0 - xy[:, 1])/surface.step).astype(int)
        if np.any((col < 0) | (col >= labels.shape[1]) | (row < 0) | (row >= labels.shape[0])):
            raise ValueError("Projected hydro comparison window exceeds the fixed terrain")
        assignments[name] = labels[row, col].reshape(shape)
    return assignments


def distribution(values):
    if not len(values):
        return {key: None for key in ("min", "q10", "median", "q90", "max")}
    tails = np.quantile(values, [0, 0.1, 0.5, 0.9, 1], method="linear")
    return dict(zip(("min", "q10", "median", "q90", "max"), (round(float(x), 6) for x in tails), strict=True))


def sign(value):
    return None if value is None else "positive" if value > 0 else "negative" if value < 0 else "tie"


def measure(values, groups):
    assert values.shape == groups.shape
    failures = []
    sides = {}
    for label, (side, minimum) in enumerate(MINIMUM.items(), start=1):
        mask = groups == label
        expected = int(mask.sum())
        sample = values[mask & np.isfinite(values)]
        observed = len(sample)
        sides[side] = {"expected": expected, "observed": observed, "zero": int(np.count_nonzero(sample == 0)),
                       **distribution(sample)}
        if observed < minimum:
            failures.append(f"{side}FewerThan{minimum}")
        if not expected or 5*observed < 4*expected:
            failures.append(f"{side}Below80Percent")
    delta = None if failures else sides["exterior"]["median"] - sides["interior"]["median"]
    return {**sides, "eligible": not failures, "failures": failures, "exteriorMinusInterior": delta,
            "sign": sign(delta)}


def summarize(deltas):
    usable = [v for v in deltas if v is not None]
    counts = Counter(map(sign, usable))
    return {"attempted": len(deltas), "eligible": len(usable), "ineligible": len(deltas) - len(usable),
            "signCounts": {key: counts[key] for key in SIGNS}, **distribution(usable)}


def same_season(cycles):
    by_version = {v: {r["start"]: r for r in cycles if r["version"] == v} for v in EPSG}
    pairs = []
    for year in sorted(by_version[1].keys() & by_version[2].keys()):
        a, b = by_version[1][year]["byShift"], by_version[2][year]["byShift"]
        comparisons = {}
        for shift in SHIFTS:
            v1, v2 = a[shift]["exteriorMinusInterior"], b[shift]["exteriorMinusInterior"]
            delta = None if v1 is None or v2 is None else v2 - v1
            comparisons[shift] = {"v1": v1, "v2": v2, "v1Sign": sign(v1), "v2Sign": sign(v2),
                                  "v2MinusV1": delta, "changeSign": sign(delta),
                                  "sameSign": None if delta is None else sign(v1) == sign(v2)}
        pairs.append({"start": year, "byShift": comparisons})
    return pairs


def build():
    relief.verify(PROTOCOL, PROTOCOL_SHA)
    spec = json.loads(PROTOCOL.read_text())
    assert spec["inputs"]["originalDesign"] == relief.SEAL
    starts = spec["inputs"]["hydroCyclesStart"]
    bounds = spec["inputs"]["hydroTargetWindow32629"]
    input_bytes = INPUTS.read_bytes()
    inputs = json.loads(input_bytes)
    if inputs.get("protocolSha256") != PROTOCOL_SHA:
        raise ValueError("Hydro input list does not bind the frozen protocol")
    sources = manifest_sources(inputs["hydro"], starts, bounds)

    relief.verify(relief.PROTOCOL, relief.SEAL)
    prior = json.loads(relief.PROTOCOL.read_text())
    surfaces, quality = relief.coverages(prior)
    wcs = surfaces["wcs"]
    center = relief.project(relief.locators(prior)["2011"], 4326)
    patch = connected(wcs, center, 1.5, 4)
    labels = terrain_labels(wcs, center, patch)

    cycles = []
    assignments = {}
    grids = {v: set() for v in EPSG}
    for (version, year), source in sorted(sources.items(), key=lambda entry: (-entry[0][0], entry[0][1])):
        values, gt = load_hydro(source, bounds)
        key = (version, gt)
        if key not in assignments:
            assignments[key] = assign_cells(wcs, labels, gt, SHAPE, relief.transform(EPSG[version], 25830))
        grids[version].add((round(gt[1], 6), round(-gt[5], 6)))
        reads = {shift: measure(values, groups) for shift, groups in assignments[key].items()}
        deltas = [r["exteriorMinusInterior"] for r in reads.values()]
        cycles.append({"version": version, "start": year, "end": year + 1, "input": source["file"],
                       "byShift": reads, "acrossShifts": summarize(deltas)})

    pairs = same_season(cycles)
    series = {}
    for version in EPSG:
        found = [r for r in cycles if r["version"] == version]
        series[f"v{version}"] = {
            "nativeEpsg": EPSG[version],
            "pixelSizeM": list(map(list, sorted(grids[version]))),
            "cyclesUnavailableInVersion": [year for year in starts if year > LAST_START[version]],
            "byShift": {shift: summarize([r["byShift"][shift]["exteriorMinusInterior"] for r in found])
                        for shift in SHIFTS},
        }
    pair_summary = {}
    for shift in SHIFTS:
        rows = [r["byShift"][shift] for r in pairs]
        pair_summary[shift] = {"v2MinusV1": summarize([r["v2MinusV1"] for r in rows]),
                               "sameSign": sum(r["sameSign"] is True for r in rows),
                               "differentSign": sum(r["sameSign"] is False for r in rows)}

    return {
        "protocol": {"file": PROTOCOL.name, "sha256": PROTOCOL_SHA},
        "sourceManifest": {"file": INPUTS.name, "sha256": hashlib.sha256(input_bytes).hexdigest()},
        "terrain": {"method": "Original 5 m MDT05 WCS; 2011 B locator under WGS84.",
                    "wcsSha256": quality["wcs"]["sha256"], "bComponentCells": len(patch),
                    "bComponentAreaM2": int(len(patch)*wcs.step**2),
                    "interior": "Seeded 4-connected component at elevation >= 1.5 m.",
                    "exterior": "5 m cells at exactly 1 m elevation within 200 m of the published B locator, "
                                "excluding the high component. Radius uses MDT cell centres."},
        "method": {
            "unit": "Nominal hydroperiod days (September–August). WCS declares an inconsistent radiance unit.",
            "pixelShape": list(SHAPE),
            "assignment": "Project native flood pixel centres to EPSG:25830 and look up the nearest MDT cell. "
                          "Exact grid-edge ties go east or south. Shifts affect only the terrain lookup, "
                          "along native east/north axes before projection; no interpolation of flood values.",
            "shiftFractionsEastNorth": {k: list(v) for k, v in SHIFTS.items()},
            "validity": "Exclude GDAL-masked, -32768, nonfinite, and values outside 0–366. Keep zeros.",
            "eligibility": {"minimumObserved": MINIMUM, "minimumObservedFractionOfExpected": 0.8},
            "tails": "Min, linear 10th and 90th percentiles, median and max of valid pixels; partial samples "
                     "can show tails but have no eligible contrast. Across shifts and cycles, tails describe contrasts.",
            "contrast": "Exterior median minus interior median. Positive means lower mapped inundation on B.",
            "paired": "Compare same-season contrasts from each version’s own grid, v2 minus v1. "
                      "Keep exact ties and ineligible contrasts separate.",
            "limits": "Descriptive comparison only; neighbouring pixels, shifts, cycles and both versions "
                      "are not treated as independent. The versions share Landsat inputs. Published v2 rules "
                      "use slope and DTM filters as well as vegetation rules; local processing lineage is "
                      "not independently verified. These modeled durations cannot date or diagnose construction.",
        },
        "series": series,
        "pairSummary": pair_summary,
        "cycles": cycles,
        "sameSeason": pairs,
    }


def encode(result):
    # Keep recurring records compact while keeping summaries easy to inspect.
    fields = []
    for key, value in result.items():
        if key in ("cycles", "sameSeason"):
            rows = ",\n".join("    " + json.dumps(row, ensure_ascii=False, allow_nan=False) for row in value)
            payload = f"[\n{rows}\n  ]" if rows else "[]"
        else:
            payload = json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False).replace("\n", "\n  ")
        fields.append(f"  {json.dumps(key)}: {payload}")
    return "{\n" + ",\n".join(fields) + "\n}\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Replay and reject any checked-in output drift.")
    args = parser.parse_args()
    encoded = encode(build())
    if args.check:
        if encoded != OUT.read_text():
            raise ValueError("Cardales flood comparison drift")
    else:
        OUT.write_text(encoded)
    print(OUT.name)


if __name__ == "__main__":
    main()
