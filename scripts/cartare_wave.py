"""Trace reported water elevations in Abril et al. Figure 4, not solver cells."""
import hashlib
import math
import json
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT/"research/phase2"
PDF = ROOT/"sources/cache/open-data/cartare/abril.pdf"
OUT = PHASE/"cartare-wave.json"


def bezier(points):
    a,b,c,d = [p[1] for p in points]
    u,v,w = -a+3*b-3*c+d, 2*(a-2*b+c), b-a
    disc = v*v-4*u*w
    if abs(u) < 1e-12:
        roots = [-w/v] if abs(v)>1e-12 else []
    else:
        roots = [(-v+s*math.sqrt(disc))/(2*u) for s in (-1,1)] if disc >= 0 else []
    for t in sorted(r for r in roots if 0 < r < 1):
        coeff = ((1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3)
        yield tuple(sum(k*p[j] for k,p in zip(coeff,points,strict=True)) for j in (0,1))
    yield points[-1]


def extract(page):
    # The lower panel is in PDF points. Inspect only colored paths and long
    # polylines, excluding the legend, frame and ticks. Reject rotated paths.
    colors = {(0,0,0): "2200BP", (0,1,0): "4000BP"}
    traces = {key: [] for key in colors.values()}
    for a,op in page.get_contents().operations:
        if op == b"cm":
            matrix = list(map(float,a))
        if op == b"RG":
            rgb = tuple(map(float,a))
        if op == b"m":
            path = []
        if op == b"c":
            cp = [(matrix[4]+float(a[j]),matrix[5]+float(a[j+1])) for j in (0,2,4)]
            path.extend(bezier([path[-1], *cp]))
        if op in (b"m", b"l"):
            path.append((matrix[4]+float(a[0]),matrix[5]+float(a[1])))
        if op == b"S" and rgb in colors and len(path) >= 5 and max(p[0] for p in path)-min(p[0] for p in path)>3:
            ys = [q[1] for q in path]
            if min(ys)>440 and max(ys)<517:
                if matrix[:4] != [1,0,0,1]:
                    raise ValueError(f"Check plotting transform: {matrix}")
                traces[colors[rgb]].extend(path)
    return traces


def build():
    sha = hashlib.sha256(PDF.read_bytes()).hexdigest()
    if sha != json.loads((PHASE/"cartare-inputs.json").read_bytes())["files"]["abril.pdf"]["sha256"]:
        raise ValueError("Check source figure")
    traces = extract(PdfReader(PDF).pages[5])
    records = {}
    for label, pts in traces.items():
        if not (len(pts)>1100 and max(p[0] for p in pts)>457):
            raise ValueError("Check curve coverage")
        high = max(pts, key=lambda p:p[1])
        low = min(pts, key=lambda p:p[1])
        def measure(p):
            x,y = p
            return {"pdfPt": [round(x,3), round(y,3)], "minute": round(300*(x-149.495)/308.313,1),
                    "elevationM": round((y-444.007)*1.5/69.534-.5,3)}
        records[label] = {"peak": measure(high), "trough": measure(low),
                          "riseFromInitialLineM": round((high[1]-468.45)*1.5/69.534,3)}
    return {"pdfSha256":sha, "figure":"4, lower panel, T5 black and green, printed page 4504",
            "xTicks":[[149.495,0],[457.808,300]],"yTicks":[[444.007,-.5],[513.541,1]],
            "zeroNote":"Flat start near y=468.45 pt plots about 0.027 m above the axis zero.",
            "scope":"Plotted paths including cubic y extrema; not measured water, inundation depth or raw model output.",
            "traces":records}


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(),ensure_ascii=False,indent=2)+"\n", encoding="utf-8")
