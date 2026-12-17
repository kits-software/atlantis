"""Cross-check the published study window, two model panels and the four boreholes."""
from __future__ import annotations

import json
import math
import re
import subprocess

from osgeo import osr, gdal
import numpy as np

from cartare_dates import CACHE, PHASE, ROOT, inputs, pdf, encode
from kerne_routes import km
from kerne_text import check

OUT = PHASE/"cartare-map.json"
REF = ROOT/"spatial/atlantis-aoi-features.geojson"
EXT = (201500, 4078500, 209500, 4089500)
gdal.UseExceptions()
osr.UseExceptions()


def proj(a, b):
    systems = [osr.SpatialReference() for _ in range(2)]
    for s, i in zip(systems, (a, b), strict=True):
        s.ImportFromEPSG(i)
        s.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    op = osr.CoordinateTransformation(*systems)
    return lambda x, y: list(op.TransformPoint(x, y)[:2])


def terrain():
    ds = gdal.Open(str(CACHE/"context.tif"))
    if (ds.RasterCount != 1 or ds.GetSpatialRef().GetAuthorityCode(None) != "25830"
            or ds.GetGeoTransform() != (201500, 5, 0, 4089500, 0, -5)):
        raise ValueError("Check terrain frame")
    a = ds.ReadAsArray()
    if a.shape != (2200, 1600) or a.dtype != "int16" or a.min() != 0 or a.max() != 14:
        raise ValueError("Check terrain values")
    return a


def panels(meta):
    text = pdf("abril.pdf", 2, 2).replace("\x02", "°")
    result = {}
    for key, (d, lat, w, lon, u, v, r, s) in meta["model"].items():
        line, = [l for l in text.splitlines() if l.strip().startswith(key+" ")]
        if f"{d}° {lat:.2f}0 N" not in line or f"{w}° {lon:05.2f} W" not in line:
            raise ValueError("Table 1 mismatch: "+key)
        target = [-w-lon/60, d+lat/60]
        points = []
        for (x,y), (left,top,right,bottom) in zip([(u,v),(r,s)], meta["frames"], strict=True):
            west, south, east, north = meta["frameBounds"]
            pt = [west+(east-west)*(x-left)/(right-left), north-(north-south)*(y-top)/(bottom-top)]
            points.append([round(n, 6) for n in pt])
        errors = [max(abs(point[1]-(target[1]-shift)) for point in points) for shift in (0,1)]
        choice = errors.index(min(errors))
        if min(errors) > .01 or max(abs(point[0]-target[0]) for point in points) > .012:
            raise ValueError("Unresolved mismatch: "+key)
        result[key] = {"printed": target, "panelReadings": points, "subtractLatDegrees": choice,
                       "adjustedForComparison": [target[0], target[1]-choice],
                       "maxLatDiscrepancyDegrees": round(min(errors),6)}
    return result


def locators(meta):
    text = " ".join(pdf("csic.pdf", 9, 11).split())
    points = {}
    for key, (d, m, s, w, n, t) in meta["cores"].items():
        if not (0 <= m < 60 and 0 <= n < 60 and 0 <= s < 60 and 0 <= t < 60):
            raise ValueError("Check minutes or seconds")
        for value in (f"{d}º{m}´{s}´´N", f"{w}º{n}´{t}´´"):
            if text.count(value) != 1:
                raise ValueError("Check printed core: "+value)
        points[key] = [-w-n/60-t/3600, d+m/60+s/3600]
    return points


def build():
    meta, digest = inputs()
    area, = [f for f in json.loads(REF.read_bytes())["features"] if f["id"] == "aoi-tartessos-algaida"]
    box = area["geometry"]["coordinates"][0]
    (l,b),(r,b2),(r2,t),(l2,t2),end = box
    if not (l==l2 < r==r2 and b==b2 < t==t2 and end == box[0]):
        raise ValueError("Area is no longer an axis-aligned box")
    refs = panels(meta)
    pts = locators(meta)
    pts["T5"] = refs["T5"]["adjustedForComparison"]
    xy = proj(4326,25830)
    z = terrain()
    records = {}
    for k, point in pts.items():
        x,y = point
        east,north = xy(x,y)
        i,j = int((east-EXT[0])/5), int((EXT[3]-north)/5)
        if not (50 < i < 1549 and 50 < j < 2149):
            raise ValueError("Point too close to crop boundary")
        clip = [min(max(l,x),r), min(max(b,y),t)]
        edge, distance = km([(point,clip), (point,pts["T5"])])
        records[k] = {"lonLat": point, "utm30": [round(east,2), round(north,2)],
                      "inside": l<=x<=r and b<=y<=t, "outsideMetres": round(edge*1000),
                      "toT5Metres": round(distance*1000), "referenceZ": int(z[j,i]),
                      "medianZ105m": float(np.median(z[j-10:j+11,i-10:i+11]))}
    latin = pdf("frontiers-2024-appendix-ora-maritima.pdf", 5, 7)
    witness = check(latin, ["Cartare post insula est", "dictoque ab amni", "Gadir hic est",
                            "sed insulam", "Tartessus amnis", "Ligustino lacu", "tria ora", "ore bis gemino"])
    return {"inputSha256":digest, "area":box, "figure2":refs, "references":records,
            "terrain":"Modern IGN MDT05 5 m grid, integer metres only; not a core datum or a palaeoshore.",
            "latin":witness}


if __name__ == "__main__":
    OUT.write_text(encode(build())+"\n", encoding="utf-8")
