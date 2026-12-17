"""Spatial handoff of the source frame, test locations and observation controls."""
import argparse
import json
from kerne_plate import check_maps
from sill_check import CACHE, DATUM, PHASE, ROOT, digest, inputs, project, table

SRC = PHASE/"sill-controls.geojson"
DEST = ROOT/"spatial/phase2/sill"
PLATES = ROOT/"plates/sill"


def create():
    meta = inputs()
    checks = json.loads((PHASE/"sill-check.json").read_bytes())
    if checks["inputsSha256"] != digest(PHASE/"sill-inputs.json"):
        raise ValueError("Check input identity")
    features = []

    def add(key, label, coords, precision, source, image, obs, area=False):
        geometry = {"type": "Polygon", "coordinates": [coords]} if area else {
            "type": "Point", "coordinates": [round(q, 8) for q in coords]}
        props = {"name": label, "featureRole": "image-footprint" if area else "control",
                 "locationClass": "ordinary", "sensitivity": "public", "precision": precision,
                 "sourceRecord": source, "observation": obs, "fieldwork_authorized": False}
        if image:
            props.update({"imageSourceId": "sill-"+image, "imagePath": "plates/sill/"+image+".png",
                          "imageCaption": "© Instituto Geográfico Nacional de España · see paired image and annotations."})
        features.append({"id": key, "type": "Feature", "properties": props, "geometry": geometry})

    files = meta["files"]
    x, y, u, v = meta["frame25830"]
    corners = [list(map(lambda n: round(n, 8), project(p, 25830, 4326)))
               for p in [(x, y), (u, y), (u, v), (x, v), (x, y)]]
    add("frames", "All five WMS windows", corners, "3 km square in EPSG:25830; 2 m output pixels.",
        files["minutas.png"]["url"], "AMS_1956-1957", "Map and orthophoto display limits, not an ancient shore.", True)
    for k, item in checks["wellSymbols"].items():
        add(k, "Pozo de la Viuda · "+k, project(item["point25830"], 25830, 4326),
            "Hand-picked symbol centre, not well survey accuracy.", files[k+".png"]["url"], k,
            "Historical well symbol. Shared mapping lineage possible.")
    raw = json.loads((PHASE/"cartare-map.json").read_bytes())["references"]
    for k in ("A3", "A4"):
        for datum, src in DATUM.items():
            add(k+"-"+datum, k+" · "+datum+" scenario", project(raw[k]["lonLat"], src, 4326),
                "Printed DMS; datum unstated, A4 west inferred. Alternative interpretation only.",
                meta["external"]["csic.pdf"]["url"], "PNOA2022" if k == "A4" else None,
                "Geological reference, not a measured channel axis.")
    for kind, keys in [("points", ["1143-7-0006", "1144-3-0020", "1143-7-0002"]), ("sev", ["MS8", "MS10"])]:
        rows = table(kind, "Id" if kind == "points" else "NAME_SEV")
        for key in keys:
            f = rows[key]
            add(key, key+" · IGME record", [f["geometry"]["x"], f["geometry"]["y"]],
                "Geological survey index; no surveyed precision asserted.",
                files[kind+".json"]["url"], None, "Source: © NC Geological Survey of Spain (IGME). "+
                f["attributes"].get("Naturaleza", "1967 electrical sounding, not a drill core."))
    west, south, east, north = meta["queryWGS84"]
    add("index", "IGME coverage query", [[west,south], [east,south], [east,north], [west,north], [west,south]],
        "WGS84 search envelope only.", files["points.json"]["url"], None, "Search denominator, not a site.", True)
    features[-1]["properties"]["featureRole"] = "research-aoi"
    return {"type": "FeatureCollection", "features": features}


def check_images():
    for key in ("minutas", "MTN50", "catastrones", "AMS_1956-1957", "PNOA2022"):
        m = json.loads((PLATES/f"{key}.manifest.json").read_bytes())
        if (m["disclosure"] != "public" or digest(CACHE/f"{key}.png") != m["source"]["imageSha256"]
                or digest(PLATES/f"{key}.json") != m["annotations"]["sha256"]
                or digest(PLATES/f"{key}.png") != m["renderedOutput"]["sha256"]):
            raise ValueError(f"Check image lineage: {key}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--finish-handoff", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    src = create()
    check_images()
    if args.check or args.finish_handoff:
        if src != json.loads(SRC.read_bytes()):
            raise ValueError("Check spatial inputs")
        check_maps(src, args.finish_handoff, dest=DEST, points=12, areas=2)
    else:
        SRC.write_text(json.dumps(src, indent=2, ensure_ascii=False)+"\n")
