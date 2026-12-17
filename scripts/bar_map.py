"""Pair historical chart comparisons with exact image bounds and public control points."""
import argparse
import hashlib
import json

import numpy as np

from bar_check import PHASE, ROOT, INPUT, OUT, coord, xy, transform
from kerne_plate import check_maps

PLATE = ROOT/"plates/bar"
DEST = ROOT/"spatial/phase2/bar"
SRC = PHASE/"bar-controls.geojson"


def check_pixels(chart, computed, annotations):
    at, _ = transform(chart, "bon")
    origin = at((0, 0))
    jac = np.column_stack((at((1, 0))-origin, at((0, 1))-origin))
    def shown(pt):
        p = np.linalg.solve(jac, xy(pt)-origin)
        return (p-np.array(chart["sourcePixelFrame"][:2]))/2
    gate = computed["alignments"]["bon"]["gates"]
    expected = [[shown(item["old"]), shown(item["projection"])] for item in gate.values()]
    p, q = map(shown, computed["modernMidpoints"][::4])
    if not p[0] < 1374 < q[0]:
        raise ValueError("Check clipping edge")
    end = p+(q-p)*(1374-p[0])/(q[0]-p[0])
    expected.append([p, end])
    for annotation, pair in zip(annotations, expected, strict=True):
        if annotation["status"] != "derived" or np.max(np.abs(np.array(annotation["points"])-pair)) > .51:
            raise ValueError("Misaligned chart overlay")


def features():
    m = json.loads(INPUT.read_bytes())
    data = json.loads(OUT.read_bytes())
    if data["inputSha256"] != hashlib.sha256(INPUT.read_bytes()).hexdigest():
        raise ValueError("Re-run bar_check")
    chart, files = m["chart"], m["files"]
    check_pixels(chart, data, json.loads((PLATE/"window.json").read_bytes())["annotations"])
    rows = []
    def add(key, title, pt, source, precision, obs, photo=None, area=False):
        geom = ({"type": "Polygon", "coordinates": [pt+[pt[0]]]} if area else
                {"type": "Point", "coordinates": [round(float(x), 8) for x in pt]})
        props = {"name": title, "sensitivity": "public", "featureRole": "image-footprint" if area else "control",
                 "locationClass": "ordinary", "precision": precision, "observation": obs,
                 "sourceRecord": source, "fieldwork_authorized": False}
        if photo:
            props.update({"imageSourceId": "bar-"+photo, "imagePath": "plates/bar/"+photo+".png",
                          "imageCaption": "IGN source derivative, historical comparison only; not navigation data."})
        rows.append({"type": "Feature", "id": key, "properties": props, "geometry": geom})

    atlas, port = files["chart.html"]["url"], files["lights.pdf"]["url"]
    add("chart", "S1-35-N-28 · cropped comparison", data["chartWindow"], atlas,
        "Chipiona to Bonanza similarity fit; check residual 110 m.", "Frame of the chart derivative.", "window", True)
    x, y, u, v = m["ortho25829"]
    add("ortho", "Malandar · all three aerial frames", [coord(p) for p in [(x,y),(u,y),(u,v),(x,v)]],
        files["PNOA2022.png"]["url"], "ETRS89 / UTM 29N, 2 m display sampling.",
        "Same 2 km window in 1956–1957, 2004 and 2022.", "PNOA2022", True)
    west, east = -6.519791666666663, -6.2895833333333
    add("grid", "Bathymetric model window", [[west,36.7],[east,36.7],[east,36.85],[west,36.85]],
        files["mean.tif"]["url"], "WGS84, 221 by 144 cells.", "Model comparison only.", area=True)
    for k, point in chart["references"].items():
        add(k, "Registration anchor "+k, point, chart["secondaryLocator"] if k=="jer" else port,
            "Secondary locator" if k=="jer" else "Port 2021 position, WGS84 assumed.",
            "Reference only; old chart coordinates not treated as WGS84.")
    for key, gate in data["alignments"]["bon"]["gates"].items():
        add(key, key+" · former marker midpoint", gate["old"], atlas, "Approximate, order 100 m.",
            "Hand-picked symbols, not a sounding.", "window")
        add("P"+key[1], key+" · comparison normal", gate["projection"], port, "Perpendicular from approximate marker.",
            "Model projection, not a surveyed channel location.", "window")
    for row in m["cores"]:
        add(row["id"], row["id"], [row["lon"], row["lat"]], files["cruise.pdf"]["url"],
            "Printed station coordinates, WGS84 assumed.", "Offshore core, not a mapped breach.")
    return {"type": "FeatureCollection", "features": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--finish-handoff", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    src = features()
    if args.check or args.finish_handoff:
        if src != json.loads(SRC.read_bytes()):
            raise ValueError("Check spatial inputs")
        check_maps(src, args.finish_handoff, dest=DEST, points=15, areas=3)
    else:
        SRC.write_text(json.dumps(src, indent=2, ensure_ascii=False)+"\n")
