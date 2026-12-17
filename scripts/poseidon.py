"""Replay a published route, a printed acoustic line and deployment controls."""
import argparse
from collections import Counter
import json
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import tempfile

import numpy as np
from osgeo import ogr, gdal

from bar_check import xy, coord, OUT as CHART, INPUT as BAR
from delta_evidence import BASE, inputs, INPUT
from helike_event import ROOT, PHASE, encode
from kerne_plate import check_maps
from source_archive import read_index, validate

OUT = PHASE/"delta-track.json"
SRC = PHASE/"delta-controls.geojson"
DEST = ROOT/"spatial/phase2/delta"


def nearest(p, line):
    a, d = line[:-1], np.diff(line, axis=0)
    den = (d*d).sum(axis=1)
    t = np.divide(((p-a)*d).sum(axis=1), den, where=den>0, out=np.zeros_like(den))
    feet = a + d*np.clip(t, 0, 1)[:, None]
    gaps = np.linalg.norm(feet-p, axis=1)
    i = int(gaps.argmin())
    return float(gaps[i]), feet[i], i


def geometry(vertices, area=False):
    g = ogr.Geometry(ogr.wkbLinearRing if area else ogr.wkbLineString)
    for x, y in vertices:
        g.AddPoint_2D(x, y)
    if area:
        g.CloseRings()
        poly = ogr.Geometry(ogr.wkbPolygon)
        poly.AddGeometry(g)
        if not poly.IsValid():
            raise ValueError("Check polygon")
        return poly
    return g


def separation(line, border):
    # The independent segment test catches interior crossings that vertex tests miss.
    route, area = geometry(line), geometry(border, True)
    if route.Intersects(area):
        return 0., None, None
    d, p, q = min(((*nearest(x, border)[:2], x) for x in line), key=lambda x:x[0])
    h, u, v = min(((*nearest(x, line)[:2], x) for x in border), key=lambda x:x[0])
    if h < d:
        d, q, p = h, u, v
    if abs(route.Distance(area)-d) > 1e-4:
        raise ValueError("Distance check failed")
    return d, q, p


def check_original(path, info):
    validate(path, read_index()["bar/cruise.pdf"])
    text = subprocess.check_output(["pdftotext","-q","-layout","-f","15","-l","17",str(path),"-"], text=True)
    pattern = r"GeoB195(\d\d-\d)\s+([A-Z]+).*?\s+(\d+)°\s*([\d.]+)´N\s+(\d+)°\s*([\d.]+)´W"
    if [[a,b,*map(float,rest)] for a,b,*rest in re.findall(pattern, text)] != info["stations"]:
        raise ValueError("Table 3, pp. 13–15 changed")
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["pdfimages","-png","-f","5","-l","5",str(path),tmp+"/fig"],check=True)
        a = gdal.Open(tmp+"/fig-000.png").ReadAsArray()
    data = info["figure"]
    if list(a.shape) != [3,792,1530] or data["size"] != [1530,792]:
        raise ValueError("Check Figure 1 dimensions")
    for x, y in data["stations"]:
        # The red transect overprints the centre of symbol 18.
        if ((a[2,y-3:y+4,x-3:x+4] > 80) & (a[1,y-3:y+4,x-3:x+4] < 60)).sum() < 15:
            raise ValueError("Check station symbol")
    for px, _ in data["horizontal"]:
        if a[:,75,px].max() > 40:
            raise ValueError("Check horizontal tick")
    for py, _ in data["vertical"]:
        if a[:,py,110].max() > 40:
            raise ValueError("Check vertical tick")
    # Local turn only. Higher cutoffs merge a graticule with the black trace.
    y,x = np.where((a[:,395:453,1100:1190] < 16).all(axis=0))
    if (x.max()+1100 != data["turn"][0] or y[x.argmax()]+395 != data["turn"][1]):
        raise ValueError("Re-inspect acoustic turn")


def replay(info):
    route = json.loads((BASE/"track.json").read_bytes())
    vertices = np.asarray(route["geometry"]["coordinates"])
    if (route["geometry"]["type"] != "LineString" or route["properties"]["leg_label"] != "POS482"
            or vertices.shape != (394,2) or not np.isfinite(vertices).all()
            or not np.all(([-16,27] < vertices) & (vertices < [0,39]))):
        raise ValueError("Check published track")
    line = np.array(list(map(xy, vertices)))
    chart = json.loads(CHART.read_bytes())
    border = np.array(list(map(xy, chart["chartWindow"]+[chart["chartWindow"][0]])))
    d, q, p = separation(line, border)
    if d == 0:
        raise ValueError("Review crossing")
    inds = np.where(np.linalg.norm(line-q, axis=1)<.01)[0]
    if len(inds) != 1:
        raise ValueError("Not a single nearest vertex")
    fig = info["figure"]
    def fit(axis):
        a,b = np.array(fig[axis]).T
        return np.poly1d(np.polyfit(a,b,1))
    east,north = fit("horizontal"), fit("vertical")
    def project(p):
        return np.array([east(p[0]),north(p[1])])
    turn = project(fig["turn"])
    nd = nearest(turn,border)[0]
    rows = info["stations"]
    if (len(rows)!=109 or len(set(r[0] for r in rows))!=109
            or set(int(r[0][:2]) for r in rows) != set(range(1,41))):
        raise ValueError("Check cast counts")
    stations = {key:xy([-(w+wm/60),n+nm/60]) for key,gear,n,nm,w,wm in rows}
    gaps = {k:round(nearest(x,line)[0],1) for k,x in stations.items()}
    coastal = {k:v for k,v in gaps.items() if 12<=int(k[:2])<=21}
    check = {f"{i}-3": round(float(np.linalg.norm(project(pt)-stations[f"{i}-3"])),1)
             for i,pt in enumerate(fig["stations"],12)}
    k = min(stations,key=lambda k:nearest(stations[k],border)[0])
    result = {"sensitivity":"public", "fieldwork_authorized":False,
              "sourceSha256": [sha256(f.read_bytes()).hexdigest() for f in (INPUT,CHART,BASE/"track.json")],
              "originalSha256": read_index()["bar/cruise.pdf"][1],
              "geometry": "ETRS89 / UTM 29N; straight chords, no swath or gaps modelled. Rounded m are calculation precision.",
              "vertices":len(line),"nearestIndex0":int(inds[0]),"toWindowM":round(d,1),
              "toModernMidlineM":round(geometry(line).Distance(geometry(list(map(xy,chart["modernMidpoints"])))),1),
              "closestTrack":coord(q),"closestWindow":coord(p),
              "figure":{"turnToWindowM":round(nd,1),"turnToRouteM":round(nearest(turn,line)[0],1),
                        "turnToClosestTrackVertexM":round(float(np.linalg.norm(turn-q)),1),
                        "metresPerPixel":[round(float(east[1]),2),round(float(north[1]),2)],
                        "symbolToTableM":check},
              "casts":{"byGear":dict(Counter(row[1] for row in rows)),"within500m":sum(v<=500 for v in gaps.values()),
                       "nearestWindow":k,"nearestWindowM":round(nearest(stations[k],border)[0],1),
                       "withinGuadalquivir":len(coastal),"worstGuadalquivirM":max(coastal.values()),
                       "over500m":{k:v for k,v in gaps.items() if v>500},"allToRouteM":gaps},
              "recordingAtBar":"unknown"}
    return result, stations[k]


def features(result, cast, info):
    cruise = json.loads(BAR.read_bytes())["files"]["cruise.pdf"]["url"]
    chart = json.loads(BAR.read_bytes())["files"]["chart.html"]["url"]
    rows = []
    def add(key, name, pt, obs, precision, source):
        rows.append({"type":"Feature","id":key,"geometry":{"type":"Point","coordinates":pt},
                     "properties":{"name":name,"featureRole":"control","locationClass":"ordinary",
                                   "sensitivity":"public","sourceRecord":source,"observation":obs,
                                   "precision":precision,"fieldwork_authorized":False}})
    add("route","POS482 · closest published fix",result["closestTrack"],"Navigation only, not a ping.",
        "Simplified route, no time stamp.",info["files"]["track.json"]["url"])
    add("corner","Chart frame · southwest",result["closestWindow"],"Corner of the analysis crop.",
        "Historical fit, roughly 110 m withheld residual; not a bar position.",chart)
    suffix = result["casts"]["nearestWindow"]
    add("cast","GeoB195"+suffix,coord(cast),"Nearest listed deployment to frame, not a shore contact.",
        "Table 3, 0.001 arcminute, assumed WGS84.",cruise)
    return {"type":"FeatureCollection","features":rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--finish-handoff", action="store_true")
    args = parser.parse_args()
    info = inputs()
    if args.original:
        check_original(args.original, info)
    result, cast = replay(info)
    src = features(result,cast,info)
    content = encode(result)+"\n"
    if args.check or args.finish_handoff:
        if OUT.read_text() != content or json.loads(SRC.read_bytes()) != src:
            raise SystemExit("Check navigation or control points")
        check_maps(src, args.finish_handoff, dest=DEST, points=3, areas=0)
    else:
        OUT.write_text(content)
        SRC.write_text(json.dumps(src, indent=2, ensure_ascii=False)+"\n")

