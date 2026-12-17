"""Two modern context windows and a dimensioned ancient-coordinate comparison."""
from __future__ import annotations

import json
from hashlib import sha256
import subprocess
from xml.etree import ElementTree as ET

from kerne_plate import INK, SOFT, SEA, PAPER, RED, TEAL, SAND, node, label, line, check_maps
from kerne_routes import LAND, ROOT, PHASE

OUT = ROOT / "plates/river"
SPATIAL = ROOT / "spatial/phase2/river"
SOURCE = PHASE / "river-controls.geojson"


def context(sheet, left, top, rect, size, features, labels):
    a, b, c, d = rect
    xscale, yscale = size[0]/(c-a), size[1]/(d-b)

    def xy(x, y):
        if not (a-1e-8 <= x <= c+1e-8 and b-1e-8 <= y <= d+1e-8):
            raise ValueError("Check clipped bounds")
        return left+(x-a)*xscale, top+(d-y)*yscale

    node(sheet, "rect", x=left, y=top, width=size[0], height=size[1], fill=SEA)
    land = json.loads(subprocess.check_output(
        ["ogr2ogr", "-f", "GeoJSON", "/vsistdout/", f"/vsizip/{LAND}/ne_50m_land.shp",
         "-clipsrc", *map(str, rect)]))
    if not land.get("features"):
        raise ValueError("Missing land context")
    for item in land["features"]:
        g = item["geometry"]
        if g["type"] not in ("Polygon", "MultiPolygon"):
            raise ValueError("Unexpected coastline")
        for poly in [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]:
            node(sheet, "polygon", points=" ".join("%.2f,%.2f" % xy(*p) for p in poly[0]), fill=SAND)
    for k, (dx, dy) in labels.items():
        p = features[k]
        x, y = xy(*p["geometry"]["coordinates"])
        color = RED if k == "fakoSummit" else TEAL
        line(sheet, x, y, x+dx*.83, y+dy*.83, color)
        node(sheet, "circle", cx=x, cy=y, r=6, stroke=PAPER, stroke_width=2, fill=color)
        label(sheet, x+dx, y+dy+6, p["properties"]["name"], 19, INK, True, "start" if dx > 0 else "end")
    label(sheet, left+14, top+size[1]-14, f"{b:g}–{d:g}°N", 14)
    label(sheet, left+size[0]-14, top+size[1]-14,
          f"{min(abs(a),abs(c)):g}–{max(abs(a),abs(c)):g}°"+("W" if a < 0 else "E"), 14, INK, False, "end")


def draw(data, points, hydro):
    features = {p["id"]: p for p in points["features"]}
    dist = "distanceToOpenNigerBasinKm"
    models = hydro["levels"]
    if set(models) != {"06", "08"} or not all(
        not m["fakoSummit"]["inOpenNigerBasin"] and not m["mountainEnvelope"]["intersectsOpenNigerBasin"]
        and all(m[k]["inOpenNigerBasin"] for k in ("menchum", "garoua", "lokoja", "marxRepresentative"))
        and all(m[k][dist] == models["06"][k][dist] for k in ("fakoSummit", "mountainEnvelope"))
        for m in models.values()
    ):
        raise ValueError("Check drainage interpretation")
    if len(features) != 8 or sha256(LAND.read_bytes()).hexdigest() != json.loads(
            (PHASE/"kerne-inputs.json").read_bytes())["land"]["sha256"]:
        raise ValueError("Unexpected land or point inputs")
    sheet = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg", "width": "1480",
                               "height": "930", "font-family": "Helvetica Neue, Arial, sans-serif"})
    node(sheet, "title").text = "Three sequences in the ancient grid and two modern geographic controls"
    node(sheet, "rect", width=1480, height=930, fill=PAPER)
    label(sheet, 48, 48, "WESTERN AFRICA     /     GEOGRAPHY  4.1  +  4.6", 17, TEAL, True, letter_spacing=1)
    label(sheet, 48, 99, "Can the rivers locate the Western Horn?", 42, INK, True)
    line(sheet, 48, 125, 1432, 125, INK)
    label(sheet, 48, 167, "01   Ancient grid  ·  river, cape, river", 25, INK, True)
    label(sheet, 48, 201, "Each sequence starts at zero. Same scale, in arcminutes. North is up.", 18, SOFT)
    triples = data["comparison"]["rcrStarts"]
    if triples != ["L4", "L8", "L20"]:
        raise ValueError("Unexpected catalogue")
    tags = [["Chusarios", "Gannaria", "Ophiodes"], ["Nuios", "Salventia", "Massa"],
            ["Nias", "Western Horn", "Masitholos"]]
    for j, (key, names) in enumerate(zip(triples, tags, strict=True)):
        start = next(i for i, p in enumerate(data["rows"]) if p["id"] == key)
        rows = data["rows"][start:start+3]
        x, y = 172+206*j, 281
        label(sheet, x-16, 242, ["Control", "Proposed A", "Proposed B"][j], 17,
              [SOFT, TEAL, RED][j], True, "middle")
        color = [SOFT, TEAL, RED][j]
        loc = [(x+(p["x"]-rows[0]["x"])*1.62, y+(rows[0]["y"]-p["y"])*1.62) for p in rows]
        line(sheet, x, y, x, y+230, "#bec9c6", 1.4, stroke_dasharray="4 5")
        for q, u in zip(loc, loc[1:]):
            line(sheet, *q, *u, color, 3.5)
        for k, ((a, b), tag) in enumerate(zip(loc, names, strict=True)):
            node(sheet, "circle", cx=a, cy=b, r=6, fill=color)
            label(sheet, a-(18 if k == 1 else 0), b+(-14 if k == 0 else 25), tag, 16,
                  INK, True, "middle", stroke=PAPER, stroke_width=3, paint_order="stroke")
    label(sheet, 48, 576, "A → B shift", 20, INK, True)
    for i, (a, b) in enumerate(zip(data["comparison"]["namedPair"]["dx"],
                                    data["comparison"]["namedPair"]["dy"], strict=True)):
        x = 263+153*i
        label(sheet, x, 574, ["First river", "Cape", "Last river"][i], 17, SOFT, False, "middle")
        label(sheet, x, 608, f"+{a}′   {b}′".replace("-", "−"), 19, TEAL, True, "middle")
    label(sheet, 48, 607, "East, north", 17, SOFT)
    line(sheet, 48, 639, 665, 639, SOFT)
    label(sheet, 48, 681, "The eastward shift matches exactly.", 23, INK, True)
    label(sheet, 48, 720, "Southward shifts vary by 30′. Allow that much variation", 19)
    label(sheet, 48, 750, "on both axes and the control also matches A.", 19)
    label(sheet, 48, 797, "The grid alone cannot establish a duplicated coast.", 19, RED, True)
    line(sheet, 715, 152, 715, 815, "#c8d2cd")
    label(sheet, 755, 167, "02   Modern references  ·  separate scales", 25, INK, True)
    label(sheet, 755, 201, "North up. No ancient shoreline, route or watershed is drawn.", 18, SOFT)
    context(sheet, 755, 232, (-11.9, 28, -8.45, 30.6), (286, 286),
            features, {"massa": (28, 12), "noun": (37, -2), "draa": (33, 3)})
    context(sheet, 1060, 232, (5, 3.1, 15, 10.8), (370, 286), features,
            {"fakoSummit": (20, 1), "garoua": (-20, 0), "menchum": (-23, 16),
             "marxRepresentative": (20, -23), "lokoja": (20, -14)})
    label(sheet, 755, 561, "Morocco   /   order", 21, INK, True)
    label(sheet, 755, 598, "Massa lies north of Noun.", 18)
    label(sheet, 755, 625, "Both proposed ancient pairs", 18)
    label(sheet, 755, 652, "put Noun first going south.", 18)
    label(sheet, 755, 695, "Massa to Noun", 17, SOFT)
    label(sheet, 755, 733, f'{data["modern"]["straightKm"][0]:.0f} km', 30, TEAL, True)
    label(sheet, 755, 760, "Straight line, not river length", 16, SOFT)
    label(sheet, 1060, 561, "Niger–Benue   /   drainage", 21, INK, True)
    label(sheet, 1060, 598, "The plateau reference and Menchum", 18)
    label(sheet, 1060, 625, "drain to this system. Fako does not.", 18)
    label(sheet, 1060, 695, "Fako to modelled basin edge", 17, SOFT)
    label(sheet, 1060, 733, f'{models["06"]["fakoSummit"][dist]:.0f} km', 30, RED, True)
    radius = models["06"]["mountainEnvelope"][dist]
    label(sheet, 1060, 760, f"{radius:.0f} km from the mountain rectangle", 16, SOFT)
    line(sheet, 48, 839, 1432, 839, INK)
    label(sheet, 48, 873, "Grid: ToposText, §§4.6.5–7. Modern land: Natural Earth 1:50m. Plateau: Marx (2016), Table 3, item 29. Fako: Smithsonian GVP 224010.", 16, SOFT)
    label(sheet, 48, 902, "Distances: WGS84 and HydroBASINS v1c, levels 06 and 08, one lineage. © WWF 2006–2022, under license. Full notice and references in river-hydro-inputs.json.", 16, SOFT)
    return ET.tostring(sheet, encoding="utf-8")


if __name__ == "__main__":
    src = json.loads(SOURCE.read_bytes())
    check_maps(src, restore=True, dest=SPATIAL, points=8, areas=0)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/"comparison.svg").write_bytes(draw(json.loads((PHASE/"river-grid.json").read_bytes()), src,
                                            json.loads((PHASE/"river-hydro.json").read_bytes())))
    subprocess.run(["rsvg-convert", str(OUT/"comparison.svg"), "-o", str(OUT/"comparison.png")], check=True)
