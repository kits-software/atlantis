"""Cross-check a historical survey against port lights, not against an ancient coast."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from urllib.parse import parse_qs, urlparse

import numpy as np
from osgeo import osr, gdal, ogr

from helike_event import encode
from kerne_routes import ROOT, PHASE
from source_archive import read_index, validate

BASE = ROOT/"sources/cache/open-data/bar"
INPUT = PHASE/"bar-inputs.json"
OUT = PHASE/"bar-check.json"
gdal.UseExceptions()
ogr.UseExceptions()
osr.UseExceptions()


def projector(src, dst):
    refs = [osr.SpatialReference(), osr.SpatialReference()]
    for ref, epsg in zip(refs, (src, dst), strict=True):
        ref.ImportFromEPSG(epsg)
        ref.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    op = osr.CoordinateTransformation(*refs)
    return lambda pt: np.array(op.TransformPoint(*pt)[:2])


xy, ll = projector(4326, 25829), projector(25829, 4326)


def read_inputs():
    meta = json.loads(INPUT.read_bytes())
    if (meta["caseId"] != "bar" or len(meta["files"]) != 40
            or meta["chart"]["size"] != [10240, 6907] or meta["levels"] != {"mean": -1, "mean_2022": -1, "mean_2018": 1}
            or meta["ortho25829"] != [732800, 4073650, 734800, 4075650]):
        raise ValueError("Check survey register")
    index = read_index()
    for name, info in meta["files"].items():
        if Path(name).name != name or not info["url"].startswith("https://"):
            raise ValueError("Invalid source")
        spec = info["bytes"], info["sha256"]
        if spec[0] > 1048576 and index.get("bar/"+name) != spec:
            raise ValueError("Archive status changed for "+name)
        if spec[0] <= 1048576 or (BASE/name).exists():
            validate(BASE/name, spec)
    return meta


def coord(pt):
    return [round(float(x), 8) for x in ll(pt)]


def transform(chart, control):
    c = xy(chart["references"]["chip"])
    b = xy(chart["references"][control])
    def pixel(p):
        return complex(p[0], -p[1])
    start = pixel(chart["lampDots"]["chip"])
    end = pixel(chart["lampDots"][control])
    ratio = complex(*(b-c))/(end-start)
    if not 1.48 < abs(ratio) < 1.53:
        raise ValueError("Check chart scale and anchors")
    def position(p):
        delta = (pixel(p)-start)*ratio
        return c + [delta.real, delta.imag]
    return position, float(abs(ratio))


def cross_sections(chart):
    pairs = [np.array([xy([-6-w/60, 36+n/60]) for n, w in row]) for row in chart["modernPairMinutes"]]
    mid = np.array([points.mean(axis=0) for points in pairs])
    if len(mid) != 5:
        raise ValueError("Check the five cross sections")
    direction = mid[-1]-mid[0]
    length = np.linalg.norm(direction)
    unit = direction/length
    normal = np.array([-unit[1], unit[0]])
    residual = (mid-mid[0])@normal
    if np.max(abs(residual)) > 4:
        raise ValueError("Check straight-line approximation")
    return mid, unit, normal, length, residual


def measure(chart):
    mid, unit, normal, length, residual = cross_sections(chart)
    cases = {}
    for control, withheld in [("bon", "jer"), ("jer", "bon")]:
        place, scale = transform(chart, control)
        miss = np.linalg.norm(place(chart["lampDots"][withheld])-xy(chart["references"][withheld]))
        rows = {}
        for label, marks in chart["oldGates"].items():
            old = place(np.mean(marks, axis=0))
            cross = (old-mid[0])@normal
            along = (old-mid[0])@unit
            if not 0 <= along <= length:
                raise ValueError("Would extrapolate the modern comparison")
            rows[label] = {"old": coord(old), "projection": coord(old-normal*cross),
                           "crossM": round(float(cross), 1), "alongM": round(float(along), 1)}
        cases[control] = {"metresPerPx": round(scale, 5), "omittedLamp": withheld,
                          "omittedMissM": round(float(miss), 1), "gates": rows}
    return {"modernMidpoints": [coord(p) for p in mid],
            "modernMaxResidualM": round(float(np.max(abs(residual))), 2), "alignments": cases}


def grids(meta):
    data = {}
    for layer, sign in meta["levels"].items():
        ds = gdal.Open(str(BASE/(layer+".tif")))
        trans = ds.GetGeoTransform()
        if (ds.GetSpatialRef().GetAuthorityCode(None) != "4326" or ds.RasterCount != 1
                or not np.allclose(trans, [-6.51979167, 1/960, 0, 36.85, 0, -1/960], rtol=0, atol=2e-7)):
            raise ValueError("Check bathymetric grid")
        vals = ds.ReadAsArray()*sign
        if vals.shape != (144, 221) or not np.isfinite(vals).all() or not 11 < vals[98, 38] < 16:
            raise ValueError("Check grid convention")
        data[layer] = (trans, vals)
    return data


def sample(data, pt):
    values = {}
    for layer, (trans, band) in data.items():
        i, j = map(int, gdal.ApplyGeoTransform(gdal.InvGeoTransform(trans), *pt))
        if not (0 < j < 143 and 0 < i < 220):
            raise ValueError("Insufficient grid coverage")
        if layer == "mean":
            cell = [i, j]
        elif cell != [i, j]:
            raise ValueError("Different cells across releases")
        values[layer] = [round(float(band[j, i]), 2), round(float(np.median(band[j-1:j+2, i-1:i+2])), 2)]
    return {"ij": cell, "positiveDownCentreAndMedian3": values}


def coverage(code, ij, meta):
    ids = []
    for field in ("src", "fine"):
        name = f"{code}-{field}.json"
        params = parse_qs(urlparse(meta["files"][name]["url"]).query)
        x, y, e, n = map(float, params["BBOX"][0].split(","))
        width, height, i, j = [int(params[k][0]) for k in ("WIDTH", "HEIGHT", "I", "J")]
        centre = x+(i+.5)*(e-x)/width, n-(j+.5)*(n-y)/height
        if not np.allclose(centre, [-6.519791666666663+(ij[0]+.5)/960, 36.85-(ij[1]+.5)/960],
                           rtol=0, atol=1e-8):
            raise ValueError("Point metadata does not match grid")
        response = json.loads((BASE/name).read_bytes())
        records = response["features"]
        if len(records) > 1 or any(r["properties"]["release"] != "2024" for r in records):
            raise ValueError("Review query result")
        ids.append(records[0]["properties"]["identifier"] if records else None)
    return ids


def build():
    meta = read_inputs()
    data = grids(meta)
    result = measure(meta["chart"])
    for alignment, details in result["alignments"].items():
        for label, item in details["gates"].items():
            for kind, prefix in [("old", "g"), ("projection", "s")]:
                value = sample(data, item[kind])
                if alignment == "bon":
                    value["coarseAndFineSource"] = coverage(prefix+label[1:], value["ij"], meta)
                item[kind+"Grid"] = value
    frame = meta["chart"]["sourcePixelFrame"]
    x, y, w, h = frame
    at, _ = transform(meta["chart"], "bon")
    result["chartWindow"] = [coord(at(p)) for p in [(x,y), (x+w,y), (x+w,y+h), (x,y+h)]]
    result["inputSha256"] = sha256(INPUT.read_bytes()).hexdigest()
    result["scope"] = "Digitized chart marks versus 2021 pairs, not channels in antiquity. Positive down models are not soundings or repeated acquisitions."
    return result


def raw_check(root, meta):
    for name, f in meta["files"].items():
        if f["bytes"] > 1048576:
            validate(root/name, (f["bytes"], f["sha256"]))
    def page(file, number):
        text = subprocess.check_output(["pdftotext", "-layout", "-f", str(number), "-l", str(number),
                                        str(root/file), "-"], text=True)
        return " ".join(text.split())
    lights = " ".join(page("lights.pdf", k) for k in (4, 5, 8))
    for n, w in [p for pair in meta["chart"]["modernPairMinutes"] for p in pair]+[[44.275, 26.531], [48.167, 20.162]]:
        if lights.count(f"36 {n:.3f}N 6 {w:.3f}W".replace(".", ",")) != 1:
            raise ValueError("Check published lamp or buoy")
    report = page("cruise.pdf", 9)
    if "palaeo-valley linked to the Guadalquivir" not in report or "GeoB19619" not in report:
        raise ValueError("Check cruise figure")
    table = page("cruise.pdf", 12)
    if (any(f"{k} Guadalquivir Mud depocentre" not in table for k in range(19512,19522))
            or any(f"{k} Guadiana " not in table for k in range(19522,19526))):
        raise ValueError("Check valley attribution")
    for station in meta["cores"]:
        if station["anchor"] not in page("cruise.pdf", 16):
            raise ValueError("Check station "+station["id"])
    geo = json.loads((root/"references.json").read_bytes())
    layer = [r for r in geo["features"] if r["properties"]["release"] == "2024"]
    if len(geo["features"]) != geo["numberMatched"] or len(layer) != 19:
        raise ValueError("Check polygon response")
    curves = [(f["properties"]["identifier"], ogr.CreateGeometryFromJson(json.dumps(f["geometry"]))) for f in layer]
    trans = grids(meta)["mean"][0]
    for gate in build()["alignments"]["bon"]["gates"].values():
        for key in ("oldGrid","projectionGrid"):
            rec = gate[key]
            i, j = rec["ij"]
            p = ogr.Geometry(ogr.wkbPoint)
            p.AddPoint_2D(*gdal.ApplyGeoTransform(trans, i+.5, j+.5))
            exact = [name for name, area in curves if area.Intersects(p)]
            if exact != [label for label in rec["coarseAndFineSource"][1:] if label is not None]:
                raise ValueError("Source polygon mismatch")
    print("Original files, positions, station groups and fine query polygons verified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--originals", type=Path, help="directory with the large bar source files")
    args = parser.parse_args()
    if args.originals:
        raw_check(args.originals, read_inputs())
    result = encode(build())+"\n"
    if args.check:
        if result != OUT.read_text():
            raise SystemExit("Check outer bar results")
    else:
        OUT.write_text(result)
