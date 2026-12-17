"""Replay a present-day terrain screen. No historical or site classification."""
from __future__ import annotations

import argparse
from functools import lru_cache
import hashlib
from itertools import product
import json
import math
from pathlib import Path
import subprocess

import numpy as np
from osgeo import gdal, osr

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
CACHE = ROOT / "sources/cache/open-data/hinojos-csic"
PROTOCOL = PHASE / "hinojos-relief-protocol.json"
SEAL = "42a4583777170a6c8d687664df9b4505866ca6bd35cccc24f0e3269286239e49"
OUTPUT = PHASE / "hinojos-relief.json"
API = "https://api-coverages.idee.es/collections/EL.ElevationGridCoverage_25830_5_PB/coverage?f=COG&subset=x(197450:199950),y(4094200:4096700)"
WCS_HASH = "c32dc3f30b7a46144f2aee8cad001e34f5de4f58e7be1db19817c473f55bb464"
API_HASH = "65099ad90d978558f602c62c235872fcd435ba5b14fa8e6c39d435318288b900"
GRID_HASH = "61896f5d74bdc7c1d5850839ae743b08e19f9a627e8febb4ac93353ded835961"
DATUM = {"WGS84": 4326, "ED50": 4230}
gdal.UseExceptions()
osr.UseExceptions()


def verify(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Changed input: {path.name}. Review separately before reuse.")


@lru_cache
def transform(src, dst):
    def crs(code):
        value = osr.SpatialReference()
        value.ImportFromEPSG(code)
        value.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        return value

    if 4230 in (src, dst):
        name = "es_ign_SPED2ETV2.tif"
        grid = next((Path(p) / name for p in osr.GetPROJSearchPaths() if (Path(p) / name).is_file()), None)
        if grid is None:
            raise ValueError("Spanish IGN ED50 grid required. No fallback datum transformation.")
        verify(grid, GRID_HASH)
    return osr.CoordinateTransformation(crs(src), crs(dst))


def project(point, src, dst=25830):
    result = transform(src, dst).TransformPoint(*point)[:2]
    if not all(map(math.isfinite, result)):
        raise ValueError("Invalid projected coordinate")
    return result


def dms(parts):
    degree, minute, second = parts
    if not (0 <= minute < 60 and 0 <= second < 60):
        raise ValueError("Invalid DMS fields")
    return degree + minute / 60 + second / 3600


def locators(cfg):
    points = {}
    for year, key in [("2004", "authorNominalDms2004"), ("2011", "authorLaterDms2011")]:
        points[year] = (-dms(cfg[key]["west"]), dms(cfg[key]["latitude"]))
    return points


def sensitivity_points(cfg, center):
    width = cfg["printedPlusMinusArcseconds"]
    dx, dy = width["longitude"], width["latitude"]
    for i, j in product(range(-dx, dx + 1), range(-dy, dy + 1)):
        yield (center[0] + i / 3600, center[1] + j / 3600)


class Surface:
    def __init__(self, a, gt):
        self.z = np.asarray(a, dtype=float)
        self.x0, self.step, sx, self.y0, sy, height = gt
        if self.z.ndim != 2 or sx or sy or self.step != 5 or height != -5:
            raise ValueError("Expected north-up 5 m elevation raster")

    def subset(self, center):
        # Include the entire rotated 165 x 120 m half-window, including off-grid
        # cells in the denominator so a clipped strip cannot look complete.
        cx, cy = center
        col = math.floor((cx - self.x0) / self.step)
        row = math.floor((self.y0 - cy) / self.step)
        delta = np.arange(-43, 44)
        rows, cols = row + delta, col + delta
        dx = self.x0 + (cols[None, :] + 0.5) * self.step - cx
        dy = self.y0 - (rows[:, None] + 0.5) * self.step - cy
        ny, nx = self.z.shape
        inside = ((0 <= rows) & (rows < ny))[:, None] & ((0 <= cols) & (cols < nx))[None, :]
        return dx, dy, np.where(inside, self.z[np.ix_(rows.clip(0, ny - 1), cols.clip(0, nx - 1))], np.nan)


def surface(name, expected_hash, crs, size, origin, dtype):
    path = CACHE / name
    verify(path, expected_hash)
    ds = gdal.Open(str(path))
    gt = ds.GetGeoTransform()
    if ds.RasterCount != 1 or ds.GetSpatialRef().GetAuthorityCode(None) != str(crs):
        raise ValueError("Coverage band count or CRS drift")
    band = ds.GetRasterBand(1)
    if band.GetScale() not in (None, 1) or band.GetOffset() not in (None, 0):
        raise ValueError("Unexpected vertical scaling")
    a = band.ReadAsArray()
    if a.shape != (size, size) or a.dtype != dtype or math.dist((gt[0], gt[3]), origin) > 0.001:
        raise ValueError("Unexpected grid placement, storage or dimensions")
    result = Surface(a, gt)
    if band.GetNoDataValue() is not None:
        result.z[result.z == band.GetNoDataValue()] = np.nan
    return result


def coverages(cfg):
    w = surface("mdt05.tif", WCS_HASH, 25830, 600, (197200, 4097000), "int16")
    a = surface("mdt05-api.tif", API_HASH, 3042, 501, (197449.39916, 4096700.070495), "float32")
    valid = np.isfinite(a.z)
    good = a.z[valid]
    # EPSG:3042 swaps authority axes. Both stored arrays run E across and N up.
    # This is a nearest-centre check, not resampling for the height statistic.
    i, j = round((w.y0 - a.y0) / 5), round((a.x0 - w.x0) / 5)
    matched = w.z[i:i+a.z.shape[0], j:j+a.z.shape[1]][valid]
    values, counts = np.unique(w.z, return_counts=True)
    quality = {
        "attribution": "IGN MDT05 first coverage, PNOA LiDAR, CC BY 4.0 scne.es",
        "catalogue": "https://www.idee.es/csw-codsi-idee/srv/api/records/spaignMDT05",
        "wcs": {"url": cfg["source"], "sha256": WCS_HASH, "epsg": 25830, "shape": list(w.z.shape),
                "origin": [w.x0, w.y0], "type": "Int16", "nodata": None,
                "histogram": {str(int(k)): int(v) for k, v in zip(values, counts, strict=True)}},
        "api": {"url": API, "sha256": API_HASH, "epsg": 3042, "shape": list(a.z.shape),
                "origin": [a.x0, a.y0], "type": "Float32", "nodata": -32767,
                "finite": int(valid.sum()), "masked": int((~valid).sum()),
                "fractional": int(np.count_nonzero(good != np.rint(good))),
                "exactlyOneOrTwo": int(np.count_nonzero((good == 1) | (good == 2))),
                "nearestWcsDistanceM": round(math.hypot(w.y0 - i*5 - a.y0, w.x0 + j*5 - a.x0), 4),
                "roundedEqualToNearestWcs": int(np.count_nonzero(np.rint(good) == matched))},
        "independentAcquisitionCount": 1,
        "interpretation": "Broad relief only. Whole-metre WCS and many exact integer plateaus in the API. "
                          "Agreement after rounding does not prove which processing produced the fractions. "
                          "Neither establishes local 30 cm vertical accuracy.",
    }
    return {"api": a, "wcs": w}, quality


def measure(window, angle, cfg):
    dx, dy, z = window
    rad = math.radians(angle)
    c, s = math.cos(rad), math.sin(rad)
    u, v = c*dx + s*dy, -s*dx + c*dy
    a, b = [m / 2 for m in cfg["claimDimensionsM"]]
    spec = cfg["measurement"]
    inset, gap, width = (spec[k] for k in ("innerInsetM", "outerGapM", "outerWidthM"))
    inside_u, inside_v = np.abs(u) <= a - inset, np.abs(v) <= b - inset
    masks = [inside_u & inside_v]
    for distance, bound, trim in [(u, a, inside_v), (-u, a, inside_v), (v, b, inside_u), (-v, b, inside_u)]:
        masks.append(trim & (distance >= bound + gap) & (distance < bound + gap + width))
    values = []
    for mask in masks:
        sample = z[mask]
        finite = sample[np.isfinite(sample)]
        if not len(finite) or len(finite) < len(sample) * spec["minimumFiniteFraction"]:
            return None
        values.append(finite)
    center = float(np.median(values[0]))
    sides = [center - float(np.median(q)) for q in values[1:]]
    return {"angle": angle, "interior": center, "sideContrasts": sides,
            "weakest": min(sides), "strongest": max(sides),
            "pooled": center - float(np.median(np.concatenate(values[1:]))),
            "n": list(map(len, values))}


def screen(surface, center, cfg):
    raw = surface.subset(center)
    tests = [r for angle in cfg["measurement"]["orientationDegreesFromGridEast"]
             if (r := measure(raw, angle, cfg)) is not None]
    if not tests:
        return None
    # Stable tie: earliest angle in the predeclared sequence.
    best = max(tests, key=lambda x: x["weakest"])
    return {**best, "validAngles": len(tests), "maxPooled": max(t["pooled"] for t in tests),
            "maxSingleSide": max(t["strongest"] for t in tests),
            "anglesAtThreshold": sum(t["weakest"] >= cfg["reportedRiseM"] for t in tests)}


def summarize(attempts, threshold):
    valid = [item for item in attempts if item is not None]
    if not valid:
        raise ValueError("No measured windows")
    return {"attempted": len(attempts), "usable": len(valid),
            "anglesMeasured": sum(item["validAngles"] for item in valid),
            "minAnglesPerUsable": min(item["validAngles"] for item in valid),
            "anyAngleAtThreshold": sum(item["weakest"] >= threshold for item in valid),
            "bestWeakest": max(item["weakest"] for item in valid),
            "bestPooled": max(item["maxPooled"] for item in valid)}


def compare(layer, datum, cfg):
    loc = locators(cfg)
    checks = {}
    cutoff = cfg["reportedRiseM"]
    for year, p in loc.items():
        x, y = project(p, datum)
        here = screen(layer, (x, y), cfg)
        if here is None:
            raise ValueError("No coverage at the author point")
        trials = [screen(layer, (x+i, y+j), cfg) for i, j in product(cfg["controls"]["offsetsM"], repeat=2) if i or j]
        pooled = summarize(trials, cutoff)
        pooled["atLeastFixedWeakest"] = sum(r is not None and r["weakest"] >= here["weakest"] for r in trials)
        checks[year] = {"xy": [round(x, 3), round(y, 3)], "screen": here, "controls": pooled}
    box = [screen(layer, project(p, datum), cfg) for p in sensitivity_points(cfg, loc["2004"])]
    checks["box"] = summarize(box, cutoff)
    return checks


def distance_to_polygon(p, polygon):
    # Four short projected edges approximate the sub-kilometre graticule box.
    signs, distances = [], []
    for (x, y), end in zip(polygon, polygon[1:] + polygon[:1], strict=True):
        dx, dy = end[0] - x, end[1] - y
        t = ((p[0] - x)*dx + (p[1] - y)*dy) / (dx*dx + dy*dy)
        t = min(1.0, max(0.0, t))
        distances.append(math.dist(p, (x + t*dx, y + t*dy)))
        signs.append(dx*(p[1] - y) - dy*(p[0] - x))
    return 0.0 if min(signs) >= 0 or max(signs) <= 0 else min(distances)


def box_corners(cfg):
    x, y = locators(cfg)["2004"]
    width = cfg["printedPlusMinusArcseconds"]
    dx, dy = width["longitude"]/3600, width["latitude"]/3600
    return [(x-dx, y-dy), (x+dx, y-dy), (x+dx, y+dy), (x-dx, y+dy)]


def second_outline(cores, loc):
    # Bearings are true geographic azimuths. A grid angle in zone 30 would
    # introduce meridian convergence, significant for a near-edge comparison.
    cases = []
    for (model, src), (core, code) in product(DATUM.items(), repeat=2):
        x, y = project(loc["2004"], src, 4326)
        s, t = project(cores["S2_2008"], code, 4326)
        cases.append((model, core, x, y, s, t))
    bearings = [202.5, 210, 225, 240, 247.5]
    query = "".join(f"{y} {x} {b} 500\n" for _, _, x, y, _, _ in cases for b in bearings)
    target_rows = subprocess.check_output(
        ["geod", "+ellps=WGS84", "-f", "%.10f"], input=query, text=True
    ).splitlines()
    targets = [row.split()[:2] for row in target_rows]
    trial_rows = [case for case in cases for _ in bearings]
    distances = subprocess.check_output(
        ["invgeod", "+ellps=WGS84", "-f", "%.9f"], text=True,
        input="".join(f"{lat} {lon} {t} {s}\n" for (lat, lon), (_, _, _, _, s, t)
                      in zip(targets, trial_rows, strict=True))
    ).splitlines()
    if len(distances) != len(trial_rows):
        raise ValueError("Incomplete geodesic batch")
    return {
        "basis": "Exploratory: 500 m from 2004 nominal only. Compass sector, not a measured bearing or uncertainty bound.",
        "bearingsTrueDegrees": bearings,
        "coreToAlternateCenterM": {
            f"{model}_claim_{core}_S2": [round(float(r.split()[2]), 1) for r in distances[5*i:5*(i+1)]]
            for i, (model, core, *_) in enumerate(cases)
        },
        "anyRotationEdgeRadiiM": [120, round(math.hypot(140, 120), 2)],
        "limit": "Only describes possible proximity under the assumed second footprint. Neither bearing nor rotation is known.",
    }


def geometry(cfg):
    loc = locators(cfg)
    s1 = json.loads((PHASE / "event-a-dates.json").read_text())["s1Extension"]["conditionalGeometry"]
    cores = {"S1_2008": s1["annualReportS1LonLat"], "S1_2018": s1["s1AsPrinted2018LonLat"],
             "S2_2008": [-dms([6, 23, 14]), dms([36, 57, 18])]}
    corners = box_corners(cfg)
    radius = math.hypot(*cfg["claimDimensionsM"]) / 2
    distance_rows = []
    positions = {}
    for model, src in DATUM.items():
        old, new = [project(p, src) for p in loc.values()]
        box = [project(p, src) for p in corners]
        positions[model] = {
            "authorSeparationM": round(math.dist(old, new), 2),
            "modelledBoxWidthHeightM": [round(math.dist(box[0], q), 2) for q in (box[1], box[3])],
            "updatedInsideBox": distance_to_polygon(new, box) < 0.1,
        }
        for core_model, code in DATUM.items():
            for core, raw in cores.items():
                pt = project(raw, code)
                distances = (math.dist(pt, old), math.dist(pt, new), distance_to_polygon(pt, box))
                distance_rows.append([model, core_model, core, *(round(x, 1) for x in distances),
                                      *(bool(x <= radius) for x in distances)])
    s1_distances = {f"{m1}_2008_{m2}_2018": round(math.dist(project(cores["S1_2008"], code1),
                     project(cores["S1_2018"], code2)), 1)
                    for m1, code1 in DATUM.items() for m2, code2 in DATUM.items()}
    return {"models": positions, "halfDiagonalM": round(radius, 2), "s1SeparationM": s1_distances,
            "secondOutline": second_outline(cores, loc),
            "distanceSchema": ["claimDatum", "coreDatum", "core", "mTo2004", "mTo2011", "mToBox",
                               "possibleAt2004", "possibleAt2011", "possibleAnywhereInBox"],
            "distances": distance_rows,
            "limit": "Euclidean projected metres using axis-normalized EPSG:25830. Half-diagonal permits any rotation. "
                     "True means geometric possibility only. Assumes fixed printed core coordinates. "
                     "The publication does not define the meaning or distribution of its plus/minus notation."}


def report():
    verify(PROTOCOL, SEAL)
    cfg = json.loads(PROTOCOL.read_text())
    layers, quality = coverages(cfg)
    anchor = project(locators(cfg)["2011"], 4230)
    if math.dist(anchor, (198473.830, 4095378.062)) > 0.03:
        raise ValueError("ED50 transformation does not match the grid-shift control")
    return {"date": cfg["asOf"], "protocolSha256": SEAL, "ed50GridSha256": GRID_HASH,
            "quality": quality, "geometry": geometry(cfg),
            "units": "Heights and contrasts in m, grid E/N in m. Angles counterclockwise from grid east. "
                     "Side order +long, -long, +short, -short. n: finite interior then four side-strip counts.",
            "tests": {name: {model: compare(layer, src, cfg) for model, src in DATUM.items()}
                      for name, layer in layers.items()},
            "boundary": "Both products share first-coverage terrain lineage. Threshold counts are numerical diagnostics, "
                        "not sub-metre validation. No archaeological identity or age is inferred."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    res = report()
    if args.check:
        if res != json.loads(OUTPUT.read_text()):
            raise ValueError("Stored result differs from replay")
    else:
        OUTPUT.write_text(json.dumps(res, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    for layer, models in res["tests"].items():
        for model, result in models.items():
            print(layer, model, [result[year]["screen"]["weakest"] for year in ("2004", "2011")], result["box"])
