"""Evaluate the frozen Tagus island screen. No assumption of ancient elevations."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import os

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT/"research/phase2"
BASE = ROOT/"sources/cache/open-data/tagus"
DESIGN = PHASE/"tagus-design.json"
OUT = PHASE/"tagus-check.json"
SIZES = (157.5,185,192.27)


def layers():
    code = """from tagus_masks import inputs
import sys
for layer in inputs():
    sys.stdout.buffer.write(layer.tobytes())"""
    raw = subprocess.check_output([os.environ.get("TAGUS_GDAL_PYTHON","/opt/homebrew/bin/python3"),"-B","-c",code],cwd=ROOT/"scripts")
    if len(raw)!=1800000*8:
        raise ValueError("Check terrain, occurrence and event grid payload")
    z = np.frombuffer(raw,"float32",count=1800000).reshape(1200,1500)
    others = np.frombuffer(raw,"uint8",offset=z.nbytes).reshape(4,1200,1500)
    return z,others[0],others[1:]


def rectangle(mask,step):
    # The hull of full square cells is the centre hull plus a half-step box.
    # Include the cardinal axis explicitly; it can be introduced by the cell edges.
    pts = np.column_stack(np.nonzero(mask & ~ndi.binary_erosion(mask)))
    hull = pts[ConvexHull(pts).vertices] if len(pts)>2 and np.linalg.matrix_rank(pts-pts[0])==2 else pts
    edges = hull-np.roll(hull,1,axis=0)
    angles = np.unique(np.r_[0,np.arctan2(edges[:,1],edges[:,0])%(.5*np.pi)])
    axes = np.stack((np.cos(angles),np.sin(angles)))
    extra = np.sum(abs(axes),axis=0)
    w = np.ptp(hull@axes,axis=0)+extra
    h = np.ptp(hull@np.stack((-axes[1],axes[0])),axis=0)+extra
    i = np.argmin(w*h)
    return max(w[i],h[i])*step,min(w[i],h[i])*step


def fits(a,b,loose):
    tol,ratio = (.25,.65) if loose else (.15,.8)
    return [s for s in SIZES if b/a>=ratio and abs(a/(30*s)-1)<=tol]


def analyze(dry,valid,seed,step,n):
    if dry.dtype!=bool or valid.dtype!=bool or n not in (4,8) or dry.shape!=valid.shape:
        raise ValueError("Check mask or neighbours")
    structure = ndi.generate_binary_structure(2,1 if n==4 else 2)
    labels,count = ndi.label(dry & valid,structure)
    counts = np.bincount(labels.ravel(),minlength=count+1)
    edge = set(np.unique(np.r_[labels[0],labels[-1],labels[:,0],labels[:,-1]]))
    missing = set(np.unique(labels[ndi.binary_dilation(~valid,structure)]))
    target = int(labels[seed])
    enough = set(np.flatnonzero(counts*step**2>=1e6).tolist())-{0}
    good = enough-edge-missing
    records = []
    slices = ndi.find_objects(labels)
    for k in sorted(good | ({target} if target else set())):
        cut = slices[k-1]
        a,b = rectangle(labels[cut]==k,step)
        eligible = k in good
        records.append({"target":k==target,"bounds":[[v.start,v.stop] for v in cut],
                        "areaKm2":round(float(counts[k])*step**2/1e6,5),
                        "sizeM":[round(a),round(b)],"fill":round(float(counts[k])*step**2/(a*b),3),
                        "edge":k in edge,"gap":k in missing,"eligible":eligible,
                        "strict":fits(a,b,False) if eligible else [],"wide":fits(a,b,True) if eligible else []})
    state = ("no-coverage" if not valid[seed] else "wet" if target==0 else
             "unbounded" if target in edge|missing else "bounded")
    return {"state":state,"patchCount":count,"large":len(enough),"boundedLarge":len(good),
            "records":records}


def perturbed(base,pixels):
    if pixels==0:
        return base
    morph = ndi.binary_erosion if pixels<0 else ndi.binary_dilation
    return morph(base,iterations=abs(pixels))


def build():
    if sha256(DESIGN.read_bytes()).hexdigest()!="b3cb11bca43f97521b71023753910e6abe385476d437a98cb6dc09f7b4f970d1":
        raise ValueError("Check prior design")
    z,occ,events = layers()
    trials = []
    design = json.loads(DESIGN.read_bytes())
    # Tapada transformed from the stored reference using EPSG:3763.
    seed = (596,750)
    for step in (10,50):
        heights = z if step==10 else np.median(z.reshape(240,5,300,5),axis=(1,3))
        valid = np.isfinite(heights)
        pin = tuple(int(k*10/step) for k in seed)
        for level in design["levels"]:
            for n in (4,8):
                # Complementary connectivity prevents two crossing diagonal routes.
                low = valid & (heights<=level)
                channels = low & (block_water(occ,step)>=80)
                connected = ndi.binary_propagation(channels,ndi.generate_binary_structure(2,2 if n==4 else 1),mask=low)
                for method,wet in (("plane",low),("linked",connected)):
                    trial = analyze(~wet,valid,pin,step,n)
                    trials.append(dict(step=step,level=level,adj=n,method=method,**trial))
    observed = []
    for i,mask in enumerate(events):
        for cutoff in (None,50,80):
            wet = (mask==1) if cutoff is None else ((mask==1)|(occ>=cutoff))
            for n in (4,8):
                rec = analyze(~wet,mask!=2,seed,10,n)
                observed.append(dict(product=i,water=cutoff,adj=n,**rec))
    sensitivity = []
    for pixels in (-2,-1,0,1,2):
        for threshold in (40,50,60,70,75,80):
            water = perturbed(events[1]==1,pixels) | (occ>=threshold)
            check = analyze(~water,events[1]!=2,seed,10,4)
            sensitivity.append(dict(shiftM=pixels*10,threshold=threshold,**check))
    return {"designSha256":sha256(DESIGN.read_bytes()).hexdigest(),
            "arraysSha256":[sha256(x.tobytes()).hexdigest() for x in [z,occ,*events]],
            "seed":seed,"seedZ":round(float(z[seed]),2),
            "maskCounts":[np.bincount(o.ravel(),minlength=3).tolist() for o in events],
            "onSite":[int(o[seed]) for o in events], "terrain":trials, "observed":observed,
            "exploratoryShift":sensitivity,
            "historicalIsland":"unknown","loss":"not-established","identity":"not-supported"}


def block_water(occ,step):
    return occ if step==10 else np.median(occ.reshape(240,5,300,5),axis=(1,3))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    record = build()
    output = "{\n"+",\n".join("  "+json.dumps(k)+": "+
        ("[\n"+",\n".join("    "+json.dumps(r,allow_nan=False) for r in v)+"\n  ]"
         if k in {"observed","terrain","exploratoryShift"} else json.dumps(v,allow_nan=False))
        for k,v in record.items())+"\n}\n"
    if args.check:
        if OUT.read_text()!=output:
            raise SystemExit("Tagus comparison mismatch")
    else:
        OUT.write_text(output)
