"""Recover the plotted tide beside T5, not a local bathymetry or ship passage."""
from bisect import bisect_left
from collections import defaultdict
from hashlib import sha256
from itertools import groupby
import argparse
import json
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT/"research/phase2"
STORE = ROOT/"sources/cache/open-data"
INPUT = PHASE/"water-inputs.json"
OUT = PHASE/"water-tides.json"
SERIES = {(0, 0, 1): "2200BP", (1, 0, .502): "4000BP"}
COUNTS = {"2200BP": {"height": 98, "speed": 104}, "4000BP": {"height": 96, "speed": 101}}
X0, X1 = 150.508, 459.063
AXES = {"height": (229.174, 331.776, -1.5, 1.5), "speed": (98.456, 201.115, 0, 1)}
MINUTES = 10*24*60


def paths(page):
    color = ()
    matrix = [1, 0, 0, 1, 0, 0]
    grouped = defaultdict(list)
    for args, op in page.get_contents().operations:
        if op == b"cm":
            matrix = list(map(float, args))
        if op == b"RG":
            color = tuple(map(float, args))
        if color not in SERIES:
            continue
        if op in (b"m", b"l", b"c"):
            if matrix[:4] != [1, 0, 0, 1]:
                raise ValueError("Check plotting transform")
            if op == b"m":
                path = []
            path.append([(matrix[4]+float(x), matrix[5]+float(y))
                         for x, y in zip(args[::2], args[1::2], strict=True)])
        if op == b"S" and len(path) > 2:
            panel = "height" if path[0][0][1] > 220 else "speed"
            grouped[SERIES[color], panel].append(path)
    if {key: len(rows) for key, rows in grouped.items()} != {
            (k, panel): n for k, kinds in COUNTS.items() for panel, n in kinds.items()}:
        raise ValueError("Unexpected Figure 7 segments")
    return grouped


def nodes(parts, panel, sub):
    # The PDF paints successive segments right to left; points within each
    # segment go left to right with sub-pixel backtracking at some joins.
    pts = []
    for path in reversed(parts):
        if pts and max(abs(i-j) for i, j in zip(pts[-1], path[0][0])) > .007:
            raise ValueError("Discontinuous PDF strokes")
        for cmd in path:
            if len(cmd) == 1:
                pts.append(cmd[0])
            elif len(cmd) == 3:
                bez = [pts[-1], *cmd]
                for i in range(1, sub+1):
                    t = i/sub
                    weights = ((1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3)
                    pts.append(tuple(sum(k*p[j] for k, p in zip(weights, bez)) for j in (0, 1)))
            else:
                raise ValueError("Unexpected vector command")
    back = max(a[0]-b[0] for a, b in zip(pts, pts[1:]))
    if back > .12 or abs(pts[0][0]-X0) > .01 or abs(pts[-1][0]-X1) > .1:
        raise ValueError("Unexpected chart time base")
    lo, hi, low, high = AXES[panel]
    grouped = defaultdict(list)
    for x, y in pts:
        if not lo-.1 <= y <= hi+.1:
            raise ValueError("Trace outside frame")
        grouped[x].append(low+(high-low)*(y-lo)/(hi-lo))
    xs = sorted(grouped)
    ys = [sum(grouped[x])/len(grouped[x]) for x in xs]
    return xs, ys, round(max(0, back), 4)


def sample(xs, ys, step):
    values = []
    for minute in range(0, MINUTES, step):
        x = X0+(X1-X0)*(minute+step/2)/MINUTES
        j = bisect_left(xs, x)
        if j == 0 or j == len(xs):
            raise ValueError("Would extrapolate")
        values.append(ys[j-1]+(ys[j]-ys[j-1])*(x-xs[j-1])/(xs[j]-xs[j-1]))
    return values


def windows(level, threshold, step):
    # Do not stitch the two edges of the printed time interval together.
    runs = [sum(1 for _ in group)*step for wet, group in
            groupby(z >= threshold for z in level) if wet]
    return {"pct": round(100*sum(runs)/(len(level)*step), 2),
            "minutesLongest": max(runs, default=0), "runsAtLeastHour": sum(r >= 60 for r in runs)}

def scenario(level, drafts, sill, step):
    return {f"{d:.2f} m": windows(level, d-sill, step) for d in [0, *drafts]}


def compute():
    raw = INPUT.read_bytes()
    meta = json.loads(raw)
    drafts, depths = meta["draftsM"], meta["sillDepthsM"]
    if drafts != [.55, .60, 1.5] or depths != [-.5, 0, .25, .5, .75, 1, 1.5, 2]:
        raise ValueError("Check scenario grid")
    for folder, items in [(STORE, meta["external"]), (STORE/"water", meta["files"])]:
        for name, info in items.items():
            if sha256((folder/name).read_bytes()).hexdigest() != info["sha256"]:
                raise ValueError("Changed source: "+name)
    traces = paths(PdfReader(STORE/"cartare/abril.pdf").pages[7])
    result = {"inputSha256": sha256(raw).hexdigest(),
              "source": "Abril et al. 2013 p.4506 Fig.7, days 7–17. Arbitrary origin, M2 + S2.",
              "tested": [f"{d:.2f} m" for d in drafts], "fits": {}, "models": {},
              "rule": "Static sill depth + plotted elevation >= draft. 0.00 m is wetness only. Fits require a continuous 60 min in the plot. A screen, not proof of passage.",
              "limitations": "No measured sill, datum transfer, ancient vessel identification, route, currents threshold or sea-level interpolation. The models are not independent records."}
    for model in COUNTS:
        series, specs = {}, {}
        for panel in AXES:
            xs, ys, back = nodes(traces[model, panel], panel, 24)
            series[panel] = sample(xs, ys, 1)
            specs[panel] = {"strokes": len(traces[model, panel]), "maxBacktrackPt": back,
                            "sampleMin": round(min(series[panel]), 4), "sampleMax": round(max(series[panel]), 4)}
        level = series["height"]
        coarse = sample(*nodes(traces[model, "height"], "height", 8)[:2], 2)
        grid, delta, changes = {}, [], []
        for sill in depths:
            label = f"{sill:.2f}"
            row = scenario(level, drafts, sill, 1)
            other = scenario(coarse, drafts, sill, 2)
            for k, sample1 in row.items():
                delta.append(abs(sample1["pct"]-other[k]["pct"]))
                if bool(sample1["runsAtLeastHour"]) != bool(other[k]["runsAtLeastHour"]):
                    changes.append([label, k])
            grid[label] = row
            if sill >= 0:
                result["fits"][model+"-"+label] = [d for d in result["tested"] if row[d]["runsAtLeastHour"]]
        result["models"][model] = {
            "curves": specs, "sillM": grid,
            "minimumDepthMAtHighestSample": {f"{d:.2f} m": round(d-max(level), 3) for d in drafts},
            "halfMetreSillWithVerticalShiftM": {
                str(off): scenario(level, drafts, .5+off, 1)["1.50 m"] for off in (-.1, 0, .1)},
            "coarserSampling": {"maxDeltaPercentagePoints": round(max(delta), 2), "hourFitChanges": changes}}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    text = json.dumps(compute(), ensure_ascii=False, indent=2)+"\n"
    if args.check:
        if OUT.read_text() != text:
            raise ValueError("Rebuild water-tides.json")
    else:
        OUT.write_text(text)


if __name__ == "__main__":
    main()
