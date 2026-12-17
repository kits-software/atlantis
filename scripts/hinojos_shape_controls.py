"""Exploratory controls for specificity of the frozen Hinojos relief screen."""
from __future__ import annotations

import argparse
import json
import math
from itertools import product

import numpy as np
from hinojos_relief import PHASE, SEAL, PROTOCOL, Surface, coverages, locators, project, screen, verify

OUT = PHASE / "hinojos-shape-controls.json"


def connected(layer, center, cutoff, neighbors):
    if neighbors not in (4, 8):
        raise ValueError("Connectivity must be 4 or 8")
    keep = layer.z >= cutoff
    nr, nc = keep.shape
    x, y = center
    start = math.floor((layer.y0 - y)/5), math.floor((x - layer.x0)/5)
    if not (0 <= start[0] < nr and 0 <= start[1] < nc and keep[start]):
        raise ValueError("Seed outside or below stated level")
    steps = [(a, b) for a, b in product((-1, 0, 1), repeat=2) if (a or b) and (neighbors == 8 or not a*b)]
    cells, queue = {start}, [start]
    while queue:
        row, col = queue.pop()
        for dr, dc in steps:
            r, c = row + dr, col + dc
            if not (0 <= r < nr and 0 <= c < nc) or not np.isfinite(layer.z[r, c]):
                raise ValueError("Patch truncated by missing data or coverage edge")
            if keep[r, c] and (r, c) not in cells:
                cells.add((r, c))
                queue.append((r, c))
    return cells


def fit(layer, center, cutoff, cfg):
    four = connected(layer, center, cutoff, 4)
    eight = connected(layer, center, cutoff, 8)
    rows, cols = np.array(sorted(four)).T
    # Compare complete footprint masks, including unoccupied corners, without
    # fitting position or size to this realization of the terrain.
    x = layer.x0 + (np.arange(layer.z.shape[1]) + .5)*5 - center[0]
    y = layer.y0 - (np.arange(layer.z.shape[0]) + .5)*5 - center[1]
    near = (np.abs(y[:, None]) < 160) & (np.abs(x[None, :]) < 160)
    r, c = np.where(near)
    on_patch = np.zeros_like(near)
    on_patch[rows, cols] = True
    scores = {}
    for angle in cfg["measurement"]["orientationDegreesFromGridEast"]:
        s, t = math.sin(math.radians(angle)), math.cos(math.radians(angle))
        u = (x[c]*t + y[r]*s) / 115
        v = (y[r]*t - x[c]*s) / 70
        for model, shape in (("rectangle", np.maximum(np.abs(u), np.abs(v)) <= 1),
                             ("sameAxesEllipse", u**2 + v**2 <= 1),
                             ("sameAreaEllipse", u**2 + v**2 <= 4/math.pi)):
            intersection = int(np.sum(on_patch[r, c] & shape))
            iou = intersection / (len(four) + int(np.sum(shape)) - intersection)
            if model not in scores or iou > scores[model][0]:
                scores[model] = (iou, angle)
    return {"level": cutoff, "areaM2": 25*len(four), "sameCells8Connected": four == eight,
            "gridEastNorthSpanM": [int(5*(1+np.ptp(ax))) for ax in (cols, rows)],
            "bestIoUAndAngle": {k: [round(v[0], 4), v[1]] for k, v in scores.items()}}


def controls(cfg):
    y, x = np.ogrid[-247.5:250:5, -247.5:250:5]
    examples = {
        "flat": 1 + x*0 + y*0,
        "straightStep": 1 + (x > 0) + y*0,
        "openEndedRidge": 1 + (np.abs(y) < 70) + x*0,
        "smoothGaussian": 1 + np.exp(-.5*((x/74)**2 + (y/45)**2)),
        "ellipse": 1 + ((x/115)**2 + (y/70)**2 < 1),
        "rectangle": 1 + ((np.abs(x) <= 115) & (np.abs(y) <= 70)),
    }
    result = {}
    for name, z in examples.items():
        raster = Surface(z, (-250, 5, 0, 250, 0, -5))
        score = screen(raster, (0, 0), cfg)
        result[name] = [round(score["weakest"], 5), score["anglesAtThreshold"]]
    return result


def build():
    verify(PROTOCOL, SEAL)
    cfg = json.loads(PROTOCOL.read_text())
    layers, _ = coverages(cfg)
    center = project(locators(cfg)["2011"], 4326)
    return {
        "status": "Exploratory after viewing the data. Independent of neither the fixed locator test nor the imagery selection.",
        "seed": "2011 locator under WGS84, containing cell",
        "thresholds": "Display levels in the same MDT05 family, not field-verified heights. Include equality.",
        "method": "Four-neighbor region, repeated with eight. Grid east/north envelope is not a building size. "
                  "Intersection over union (IoU) of entire patch with fixed 230 x 140 m templates. Rotate only.",
        "api": [fit(layers["api"], center, v, cfg) for v in (1.1, 1.3, 1.5, 1.7, 1.9)],
        "wcs": fit(layers["wcs"], center, 1.5, cfg),
        "syntheticControls": controls(cfg),
        "controlSchema": ["largest weakest-side contrast in synthetic metres", "passing angles out of 18"],
        "limit": "Artificial noiseless fixtures check specificity only. A successful screen need not imply straight edges, "
                 "closure or construction. These are not empirical false-positive rates.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = build()
    if args.check:
        if result != json.loads(OUT.read_text()):
            raise ValueError("Shape sensitivity drift")
    else:
        OUT.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(OUT.name)
