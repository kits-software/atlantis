"""Audit incompatible core indices and the carbon pair without locating a site."""
from __future__ import annotations

import argparse
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from osgeo import gdal

from helike_event import PHASE, ROOT, encode
import hinojos_relief as transform
from source_archive import read_index, validate

BASE = ROOT/"sources/cache/open-data/prado"
INPUT = PHASE/"prado-inputs.json"
OUT = PHASE/"prado-check.json"


def sources():
    data = json.loads(INPUT.read_bytes())
    if data["caseId"] != "prado" or len(data["files"])!=10:
        raise ValueError("Check input packet")
    index = read_index()
    for name,row in data["files"].items():
        if Path(name).name != name or not row["url"].startswith("https://"):
            raise ValueError("Bad record")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576 and index.get("prado/"+name) != spec:
            raise ValueError("Check archive receipts for "+name)
        if spec[0] <= 1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
    raw = (BASE/"comparison.json").read_bytes()
    if sha256(raw).hexdigest()!=data["grids"]["controlSHA256"]:
        raise ValueError("Check internal comparison")
    return data,json.loads(raw)


def arrays(raw):
    a,b = np.array(raw["dms"]), np.array(raw["utm"])
    if (a.shape!=(7,4) or b.shape!=(8,3) or not np.isfinite(a).all() or not np.isfinite(b).all()
            or list(a[:,0])!=list(range(1,8)) or list(b[:,0])!=list(range(1,9))
            or not ((a[:,1:]>=0)&(a[:,1:]<60)).all()
            or not ((b[:,1:] > [100000,3900000]) & (b[:,1:] < [400000,4200000])).all()):
        raise ValueError("Check station labels and units")
    angles = [(-transform.dms((5,24,w)),transform.dms((36,m,n))) for _,m,n,w in a]
    # Explicit ED50 geographic step forces the existing verified IGN grid check.
    metric = np.array([transform.project(transform.project(pt,23030,4230),4230) for pt in b[:,1:]])
    return b[:,1:], metric, [np.array([transform.project(pt,src) for pt in angles]) for src in (4326,4230)]


def distances(a):
    return np.linalg.norm(a[:,None,:]-a[None,:,:],axis=2)


def best_disagreement(a,b):
    # A missing 8th position is allowed to be any row. Pair lengths survive translation and rotation.
    options = np.array(list(permutations(range(len(b)),len(a))))
    d = distances(b)
    diffs = d[options[:,:,None],options[:,None,:]] - distances(a)
    return len(options),float(np.abs(diffs).max(axis=(1,2)).min())


def fit(pts,obs):
    pts = np.array(pts)
    if pts.shape!=(6,2) or obs.shape!=(6,2) or not np.isfinite(pts).all():
        raise ValueError("Check six labelled symbols")
    v = pts[:,0]-1j*pts[:,1]
    w = obs[:,0]+1j*obs[:,1]
    def solve(keep):
        op = np.column_stack([v,np.ones(len(v))])
        a,b = np.linalg.lstsq(op[keep],w[keep],rcond=None)[0]
        return a,abs(w-a*v-b)
    a,miss = solve(slice(None))
    loo = [solve(np.arange(6)!=i)[1][i] for i in range(6)]
    return {"mPerPixel":round(float(abs(a)),4),"rotationDeg":round(float(np.angle(a,deg=True)),2),
            "fitErrorM":miss.round(1).tolist(),"withheldErrorM":np.round(loo,1).tolist()}


def survey(meta,raw):
    b,metric,(wgs,ed) = arrays(raw)
    result = {}
    for key,early in [("WGS84",wgs),("ED50",ed)]:
        n,delta = best_disagreement(early,metric)
        assert n==40320
        d = distances(early)
        result[key] = {"sameLabelsM":np.round(np.linalg.norm(early-metric[:7],axis=1),1).tolist(),
                       "distance12_23_17M":[round(float(d[i,j]),1) for i,j in [(0,1),(1,2),(0,6)]],
                       "diameterM":round(float(d.max()),1),"arrangements":n,
                       "bestMaximumPairErrorM":round(delta,1)}
    d = distances(b)
    result["thesisGrid"] = {"distance12_23_17M":[round(float(d[i,j]),1) for i,j in [(0,1),(1,2),(0,6)]],
                            "distance78M":round(float(d[6,7]),1),
                            "shortestSevenRowDiameterM":round(float(min(np.delete(np.delete(d,i,0),i,1).max()
                                                                      for i in range(8))),1)}
    result["plans"] = {name:{"later":fit(p,b[:6]),"earlier":fit(p,wgs[:6])}
                       for name,p in meta["planPixels"].items()}
    return result


def original_controls(root,meta,raw):
    index = read_index()
    def original(key):
        validate(root/key,index[key])
        return str(root/key)
    paper = original("samos/cartecore.pdf")
    first = original("prado/original.pdf")
    follow = original("prado/follow.pdf")
    page = subprocess.check_output(["pdftotext","-q","-layout","-f","11","-l","11",first,"-"],text=True)
    pattern = r"S-(\d)\s+36º\s+(\d+)’\s+([\d,]+)” N 5º 24[’\x60]\s*([\d,]+)” W"
    if [[float(v.replace(",",".")) for v in group] for group in re.findall(pattern,page)]!=raw["dms"]:
        raise ValueError("Check original angular labels")
    with TemporaryDirectory() as temp:
        for key,file,n,wh in [("fig9",follow,"13",(990,1400)),("fig3",paper,"9",(915,674))]:
            subprocess.run(["pdfimages","-png","-f",n,"-l",n,file,temp+"/"+key],check=True)
            a = gdal.Open(temp+"/"+key+"-000.png").ReadAsArray().astype(int)
            if a.shape!=(3,wh[1],wh[0]):
                raise ValueError("Check plan frame")
            for x,y in meta["planPixels"][key]:
                if key=="fig3":
                    if (a[:,y-2:y+3,x-2:x+3]<60).all(axis=0).sum()<16:
                        raise ValueError("Check station triangle")
                else:
                    red,green,blue = a[:,y-17:y+18,x-17:x+18]
                    if ((green-red>35)&(green-blue>35)).sum()<45:
                        raise ValueError("Check station crosshair")


def stratigraphy(meta):
    f = meta["figure5"]
    if not f["baseM"] < f["ue210TopM"] < f["ue209bTextM"] < f["ue203BottomM"] < f["ue203TopM"]:
        raise ValueError("Check S-2 elevations")
    head = f["collarsM"][1]
    return {"thesisMinusFigureHeadsM":np.round(np.subtract(f["thesisM"],f["collarsM"]),2).tolist(),
            "S2depthsBelow2015HeadM":{k:round(head-f[k],2) for k in
                ("ue203TopM","ue203BottomM","ue209bTextM","ue210TopM","baseM")},
            "deeperToUpperMarginsM":[round(f[k]-f["ue209bTextM"],2)
                                      for k in ("ue203BottomM","ue203TopM")],
            "deeperToMarshTopM":round(f["ue209bTextM"]-f["ue210TopM"],2),
            "reportedDirectAge":None}


def build(originals=None):
    data,raw = sources()
    if originals:
        original_controls(originals,data,raw)
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),
            "question":"Are the numbered arrays interchangeable? Do not use any output as a borehole locator.",
            "survey":survey(data,raw),"comparison":stratigraphy(data)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    p.add_argument("--originals",type=Path)
    args = p.parse_args()
    content = encode(build(args.originals))+"\n"
    if args.check:
        if OUT.read_text()!=content:
            raise SystemExit("Survey replay changed")
    else:
        OUT.write_text(content)
