"""Modern reference map and directly comparable distance scales for Kerne."""
from hashlib import sha256
import argparse
import json
import subprocess
from xml.etree import ElementTree as ET

from kerne_routes import ALL, SITES, EXTENT, OUTPUT, PHASE, ROOT, basemap, config

PLATE = ROOT / "plates/kerne"
SPATIAL = PHASE / "kerne-locations.geojson"
PAPER, SEA, INK, SOFT = "#fbfaf6", "#dcebee", "#163844", "#3b5961"
SAND, TEAL, RED = "#e9dec6", "#006e70", "#ac4526"
SCALE = 23.8
X, Y = 42, 171
W = (EXTENT[2]-EXTENT[0])*SCALE
H = (EXTENT[3]-EXTENT[1])*SCALE/.87


def node(parent, tag, **props):
    return ET.SubElement(parent, tag, {k.replace("_", "-"): str(v) for k, v in props.items()})


def label(parent, x, y, msg, size=17, fill=INK, bold=False, anchor="start", **props):
    x = node(parent, "text", x=x, y=y, font_size=size, fill=fill,
             font_weight=700 if bold else 400, text_anchor=anchor, **props)
    x.text = msg


def xy(point):
    lon, lat = point
    return (X+(lon-EXTENT[0])*SCALE, Y+(EXTENT[3]-lat)*SCALE/.87)


def line(parent, x, y, x1, y1, color, width=1.5, **props):
    node(parent, "line", x1=x, y1=y, x2=x1, y2=y1, stroke=color, stroke_width=width, **props)


def plot(rings, points, meta, counts):
    sheet = ET.Element("svg", {"xmlns": "http://www.w3.org/2000/svg", "width": "1600",
                               "height": "1010", "font-family": "Helvetica Neue, Arial, sans-serif"})
    node(sheet, "title").text = "Three placements for Kerne and two different comparisons"
    node(sheet, "rect", x=0, y=0, width=1600, height=1010, fill=PAPER)
    label(sheet, 42, 46, "ATLANTIC AFRICA     /     TEXT  ×  GEOGRAPHY                                         12 DEC 2026",
          16, TEAL, True, letter_spacing=1.6)
    label(sheet, 40, 100, "Which island fits the sailing accounts?", 44, INK, True)
    label(sheet, 42, 137, "Three reference points for Kerne. Pliny names another island, Atlantis, but does not locate it precisely.", 22, SOFT)
    node(sheet, "rect", x=X, y=Y, width=W, height=H, fill=SEA)
    for r in rings:
        node(sheet, "polygon", points=" ".join("%.1f,%.1f" % xy(pt) for pt in r),
             fill=SAND, stroke="#998f78", stroke_width=1.1)
    for y in (20, 25, 30, 35):
        h = xy((0, y))[1]
        line(sheet, X, h, X+W, h, "#a2b3b0", 1, stroke_dasharray="4,7")
        label(sheet, X+W-8, h-7, f"{y}°N", 14, SOFT, False, "end")
    for x in (-20, -10, 0, 10):
        w = xy((x, 18))[0]
        line(sheet, w, Y, w, Y+H, "#a2b3b0", 1, stroke_dasharray="4,7")
        label(sheet, w, Y+H-9, f"{abs(x)}°"+("W" if x < 0 else "E" if x else ""), 14, SOFT, False, "middle")
    label(sheet, 119, 342, "ATLANTIC", 18, "#507888", True, letter_spacing=3)
    label(sheet, 561, 572, "AFRICA", 24, "#86754f", True, letter_spacing=5)
    label(sheet, 386, 211, "IBERIA", 15, "#86754f", True, letter_spacing=2)
    offsets = {"carthage": (-18, 30), "europa": (28, -34), "spartel": (-32, -19),
               "lixus": (36, 38), "draa": (38, 21), "mogador": (40, 16),
               "herne": (39, -7), "arguin": (39, -7)}
    for k in ALL:
        p = xy(points[k])
        a, b = offsets[k]
        color = TEAL if k in SITES else INK
        ux, uy = p[0]+a, p[1]+b
        line(sheet, *p, ux, uy, color)
        node(sheet, "circle", cx=p[0], cy=p[1], r=8 if k in SITES else 5.2, fill=color, stroke=PAPER, stroke_width=2)
        label(sheet, ux+(7 if a > 0 else -7), uy+6, "Arguin · bay proxy" if k == "arguin" else meta["points"][k][0],
              22 if k in SITES else 18, color, k in SITES, "start" if a > 0 else "end",
              stroke=PAPER, stroke_width=3, paint_order="stroke")
    label(sheet, X, 806, "Modern coast   /   North up   /   1:50 million Natural Earth land v4.1.0", 18, INK, True)
    label(sheet, X, 838, "Island points are references, not ancient outlines. The two lighthouse points", 17, SOFT)
    label(sheet, X, 864, "test the effect of moving the assumed boundary of the Strait. No route is drawn.", 17, SOFT)
    line(sheet, 905, 171, 905, 866, "#c3cac7")
    left = 942
    label(sheet, left, 198, "Distance from the Strait", 27, INK, True)
    label(sheet, left, 230, "Ranges across two gates and two ways of measuring.", 17, SOFT)
    label(sheet, left, 260, "Kilometres   •   WGS84 direct and modern coast", 16, SOFT)
    def xkm(value):
        return left + 610 * value/2500
    for i in range(0, 2501, 500):
        line(sheet, xkm(i), 306, xkm(i), 671, "#c9d2ce", 1)
        label(sheet, xkm(i), 294, str(i), 15, SOFT, False, "middle")
    dist = counts["equalVoyageDistanceStress"]
    def band(y, name, values, color):
        low, high = min(values), max(values)
        label(sheet, left, y, name, 19, color, True)
        label(sheet, 1550, y, f"{low:,.0f}–{high:,.0f} km", 18, INK, False, "end")
        line(sheet, xkm(low), y+19, xkm(high), y+19, color, 9, stroke_linecap="round")
    for i, site in enumerate(SITES):
        band(335+i*68, meta["points"][site][0],
             [p["outsideKm"] for d in dist for p in d["records"] if p["endpoint"] == site], TEAL)
    band(556, "Carthage to Strait  ·  Hanno comparison", [d["insideKm"] for d in dist], RED)
    band(632, "12 days  ·  Pseudo-Skylax convention", counts["accountingOnly"]["Skylax"]["outsideKm"], RED)
    label(sheet, left, 717, "Herné is 83–283 km farther in paired tests.", 23, INK, True)
    label(sheet, left, 755, "At 500 stadia per day Mogador is nearest, still at least", 19, SOFT)
    label(sheet, left, 783, "about 388 km short. Calibrating the daily distance", 19, SOFT)
    label(sheet, left, 811, "on the Carthage leg puts Herné nearest instead.", 19, SOFT)
    label(sheet, left, 857, "Neither comparison identifies a city or a sinking.", 18, RED, True)
    line(sheet, X, 895, 1550, 895, "#a9b5b4")
    label(sheet, X, 932, "Sources   /   Hanno §8; Pseudo-Skylax §§69, 111–112; Pliny, Natural History 6.199; gazetteer references in kerne-inputs.json.", 17, INK)
    label(sheet, X, 964, "Ranges are scenario extrema, not error bars. Modern coast lengths use mainland projections. The archaeological name of Mogador is unconfirmed.", 17, SOFT)
    ET.indent(sheet)
    return ET.tostring(sheet, encoding="unicode")+"\n"


def features(meta):
    rows = []
    for key in ALL:
        name, lat, lon, source, role = meta["points"][key]
        rows.append((key, name, "Point", [lon, lat], source, role))
    w, s, e, n = EXTENT
    rows.append(("map", "Regional map context", "Polygon", [[[w, s], [e, s], [e, n], [w, n], [w, s]]],
                 meta["land"]["url"], "Modern generalized land. Map extent, not island or site coverage."))
    features = []
    for key, name, shape, coords, source, role in rows:
        properties = {"name": name, "featureRole": "image-footprint" if shape == "Polygon" else "control",
                      "locationClass": "ordinary", "sensitivity": "public", "precision": role,
                      "observation": "Published island hypothesis" if key in SITES else "Reference for distance test",
                      "sourceRecord": source, "fieldwork_authorized": False, "imageSourceId": "kerne-comparison",
                      "imagePath": "plates/kerne/comparison.png", "imageCaption": "Modern context; not a sailing track."}
        features.append({"id": key, "type": "Feature", "properties": properties,
                         "geometry": {"type": shape, "coordinates": coords}})
    return {"type": "FeatureCollection", "features": features}


def check_maps(source, restore=False, *, dest=ROOT/"spatial/phase2/kerne", points=8, areas=1):
    index = dest / "map-handoff.manifest.json"
    summary = json.loads(index.read_bytes())
    output = json.loads((dest / "map-handoff.geojson").read_bytes())
    placemarks = ET.parse(dest / "map-handoff.kml").findall(".//{*}Placemark")
    if (summary["disclosure"] != "public" or summary["pointCount"] != points or summary["areaCount"] != areas
            or len(source["features"]) != points+areas):
        raise ValueError("Check spatial coverage")
    for raw, item, row, place in zip(source["features"], output["features"], summary["features"], placemarks, strict=True):
        geom, props = raw["geometry"], raw["properties"]
        coords = [geom["coordinates"]] if geom["type"] == "Point" else geom["coordinates"][0]
        link = item["properties"]["googleMapsLink"]
        if (not raw["id"] == item["id"] == row["featureId"] == place.get("id")
                or not geom == item["geometry"] == row["geometry"]
                or not link.startswith("https://www.google.com/maps/") or row["googleMapsLink"] != link
                or link.replace("&", "&amp;") not in place.findtext("{*}description", "")
                or item["properties"] != dict(props, googleMapsLink=link)
                or [f"{x:.8f},{y:.8f},0" for x, y in coords] != place.findtext(".//{*}coordinates").split()):
            raise ValueError(f"Spatial mismatch for {raw['id']}")
        for field in ("sensitivity", "precision", "fieldwork_authorized", "observation", "sourceRecord"):
            if restore:
                row.setdefault(field, props[field])
            if row[field] != props[field]:
                raise ValueError(f"Wrong manifest {field}")
    if restore:
        index.write_text(json.dumps(summary, indent=2, ensure_ascii=False, sort_keys=True)+"\n", encoding="utf-8")


def build():
    meta, coords, pin = config()
    data = json.loads(OUTPUT.read_bytes())
    if data["inputSha256"] != pin:
        raise ValueError("Stale comparison data")
    PLATE.mkdir(exist_ok=True, parents=True)
    (PLATE/"comparison.svg").write_text(plot(basemap(meta["land"])[0], coords, meta, data), encoding="utf-8")
    subprocess.run(["rsvg-convert", "comparison.svg", "-o", "comparison.png"], cwd=PLATE, check=True)
    SPATIAL.write_text(json.dumps(features(meta), ensure_ascii=False, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--finish-handoff", action="store_true")
    if parser.parse_args().finish_handoff:
        check_maps(features(config()[0]), restore=True)
    else:
        build()
