"""Check the geometry, dated contacts and changing water at four Atlantic estuaries."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from html import unescape

from helike_event import PHASE, ROOT, encode
import numpy as np
import portugal_map as mapping
import wells_ages as ages
from source_archive import CACHE, read_index, validate

BASE = CACHE/"portugal"
INPUT = PHASE/"portugal-inputs.json"
GEO = PHASE/"portugal-places.geojson"
OUT = PHASE/"portugal-check.json"


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="portugal" or len(data["files"])!=106:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|json|tif|png|txt|xml|zip)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<3_600_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("portugal/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root and name!="dgt10.zip":
                validate(root/"portugal"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
        if "extractOf" in row:
            src = data["files"].get(row["extractOf"])
            if not src or src["url"]!=row["url"] or not re.fullmatch(r"[1-9][0-9]*(,[1-9][0-9]*)*",row["pdfPages"]):
                raise ValueError("Check extract provenance")
    if len(set(data["archiveReferences"]))!=3:
        raise ValueError("Check earlier corpus")
    for path in data["archiveReferences"]:
        spec = index[path]
        if root:
            validate(root/path,spec)
    return data


def section(meta):
    rows = meta["rows"]
    if [v[0] for v in rows]!=[174226,*range(174230,174244)] or meta["renderHeight"]!=2000:
        raise ValueError("Check sample universe or plot geometry")
    reversals = []
    for a,b in zip(rows,rows[1:]):
        if not a[1].startswith("So") or a[1][:4]!=b[1][:4]:
            continue
        if a[3][1]>b[3][0]:
            raise ValueError("Check core order")
        if min(span[0] for span in a[6])>max(span[1] for span in b[6]):
            reversals.append([a[0],b[0]])
    p = meta["fullPixelY"]
    if not p["zero"]<p["contact"]<p["woodTop"]<p["woodBottom"]<p["four"]:
        raise ValueError("Check profile order")
    def depth(z):
        return 4*(z-p["zero"])/(p["four"]-p["zero"])
    if abs(depth(p["two"])-2)>.02:
        raise ValueError("Check plot ruler")
    contact = depth(p["contact"])
    return {"graphicalM":{key:round(depth(p[key]),3) for key in ("contact","woodTop","woodBottom")},
            "gapToTopOfSampleM":round(rows[2][3][0]/100-contact,3),
            "contactShiftM":round(depth(p["contact"]+p["error"])-contact,3),
            "datedAbove":False,"disjointReversals":reversals}


def dating(meta,step):
    years,curves = ages.grids(step)
    results = {}
    for code,_,kind,_,bp,error,_ in meta["rows"]:
        if kind!="wood":
            continue
        if not (2200<=bp<=3000 and 0<error<100):
            raise ValueError("Check atmospheric inputs")
        result = {}
        for label in ("IntCal13","IntCal20"):
            w = ages.weights(curves[label],bp,error)
            result[label] = ages.examine(years,w)
        results[str(code)] = result
    return results


def arade(meta):
    (start,t),end = meta["p5"]
    test = meta["coarse"]
    offshore = meta["offshoreComparison"]
    depth,bp = meta["p2"]
    models = {}
    for name,(d,u) in {"uniform":end,"alternative":meta["alternative"]}.items():
        if not (start<test<d and t<offshore<u):
            raise ValueError("Cannot interpolate here")
        age = t+(test-start)*(u-t)/(d-start)
        predicted = start+(offshore-t)*(d-start)/(u-t)
        models[name] = {"ageBP":round(age,1),"differenceYr":round(age-offshore,1),
                        "expectedDepthCm":round(predicted,1)}
    return {"P5":models,"P2projectedCm":round(depth*offshore/bp,1),
            "withinAnalysedZone":depth*offshore/bp>=meta["testedTop"],
            "eventIdentified":False}


def checks():
    required = {"section.pdf":["174231","2290","1.75","depth","prodelta"],"claims.pdf":["1,75","navegável"],
                "timing.pdf":["IRPA-13237","7200","525 cm"],"settle.pdf":["abandono","zona industrial"],
                "rock.pdf":["ICEN-853","Rocha Branca"],"location.pdf":["40,1705675","8,7212672"],
                "later.pdf":["intertidal"],"estuary.pdf":["Abul 19","CM 02"],"moliao.pdf":["Idade do Ferro"],
                "fm97.html":["500005213"],"fm98.html":["500005408"],"fm06.html":["CEPAM500013062"],
                "a.html":["μακραῖς","πλεῖν"],"b.html":["Μαστίας","ἐμπορεύεσθαι"]}
    for name,anchors in required.items():
        path = BASE/name
        text = (subprocess.check_output(["pdftotext","-q","-layout",path,"-"],encoding="utf-8")
                if name.endswith(".pdf") else unescape(path.read_text()))
        if name.startswith("fm"):
            anchors.extend(["Accès réservé","Not for loan"])
        for anchor in anchors:
            if anchor not in " ".join(text.split()):
                raise ValueError(f"{name} missing {anchor}")
    return required


def build(root=None):
    data = packet(root)
    site = PHASE/"portugal-design.json"
    test = PHASE/"portugal-water-test.json"
    plan = json.loads(site.read_bytes())
    pts = plan["anchors"]
    flags = json.loads(test.read_bytes())
    if data["seaBoxes"]!=flags["extent"] or set(plan["terrain"]["windows"])!=set(data["optical"]):
        raise ValueError("Check extent and controls")
    files = data["files"]
    frames = {k:mapping.optical(BASE,k,pts[k],v,files) for k,v in data["optical"].items()}
    heights = {k:mapping.relief(BASE,k,pts[k],v) for k,v in plan["terrain"]["windows"].items()}
    coastal = {k:mapping.hydro(BASE,k,pts[k],v,files) for k,v in data["euro"].items()}
    for k,out in coastal.items():
        if out["sea"]["centre"]!=data["seeds"][k]:
            raise ValueError("Check seed registration")
    valid = mapping.searoutes(BASE,pts,data["seaBoxes"],data["seeds"])
    projection = mapping.transform(4326,3763)
    def xy(q):
        return np.array(projection.TransformPoint(*q)[:2])
    sado = json.loads((BASE/"sado.json").read_bytes())["spatial"]["geom"]["coordinates"][0][0]
    corner = [max(p[0] for p in sado),min(p[1] for p in sado)]
    if not (pts["abu"][0]>corner[0] and pts["abu"][1]<corner[1]):
        raise ValueError("Check IH extent")
    stations = {n:round(float(np.linalg.norm(xy(pts[n])-xy(pts["roc"])))) for n in ("p2","p5","p6")}
    ids = {f["id"]:f for f in json.loads(GEO.read_bytes())["features"]}
    for k,item in pts.items():
        if ids[k]["geometry"]["coordinates"]!=item:
            raise ValueError(f"Incorrect site reference {k}")
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"placesSha256":sha256(GEO.read_bytes()).hexdigest(),
            "designSha256":sha256(site.read_bytes()).hexdigest(),"flowSha256":sha256(test.read_bytes()).hexdigest(),
            "neck":mapping.neck(BASE,plan["terrain"]["windows"]["ola"],heights["ola"]),
            "sourceChecks":checks(),"profile":section(data["section"]),"arade":arade(data["arade"]),
            "coreOffsetsM":stations,"sadoToCornerM":round(float(np.linalg.norm(xy(pts["abu"])-xy(corner)))),
            "fine":dating(data["section"],.25),"coarse":dating(data["section"],1),
            "optical":frames,"relief":heights,"coastal":coastal,"routes":valid,
            "coevalBlockage":"unknown","independentTransmission":"not-established","identity":"not-supported"}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--restored",type=Path)
    args = parser.parse_args()
    output = encode(build(args.restored))+"\n"
    if args.check:
        if OUT.read_text()!=output:
            raise SystemExit("Portugal replay mismatch")
    else:
        OUT.write_text(output)
