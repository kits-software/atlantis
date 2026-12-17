"""Evaluate the frozen visual nominations without re-ranking the readers' choices."""
from coast_frames import SRC, OUT, PLATES, CONFIG, sha
import json
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image

DESIGN=OUT/"junction-test.json"
BATCH=OUT/"picks.json"


def score(chip,x,y):
    # Compare corner blocks with the dark cross. Four flank pairs guard against a single edge.
    a=chip[y-2:y+3,x-2:x+3]
    if a.shape!=(5,5) or not np.isfinite(a).all():
        return None
    cross=(a[:,2].sum()+a[2].sum()-a[2,2])/9
    nw,ne,sw,se=[a[i:i+2,j:j+2].mean() for i in [0,3] for j in [0,3]]
    gap=float((nw+ne+sw+se)/4-cross)
    return [round(gap,2),bool(gap>5 and min(nw+ne,sw+se,nw+sw,ne+se)>2*cross)]


def trial(chip,x,y):
    candidates=[]
    for dx in range(-2,3):
        for dy in range(-2,3):
            s=score(chip,x+dx,y+dy)
            if s is not None:
                candidates.append([s[1],s[0],dx,dy])
    return {"at":score(chip,x,y),"best":max(candidates,default=None)}


def grid_test():
    plan=json.loads(DESIGN.read_text())
    if (sha(DESIGN)!="db33c3a88931e10fbfd06dda37107c1ce89f24757ea4fc2b19e5a1e3fbe11bdc"
        or sha(BATCH)!=plan["picksSha256"]):
        raise ValueError("Check prior predictions")
    checks={}
    for t in (1,2,3):
        rgb=np.asarray(Image.open(PLATES/f"C{t}.png"))
        a=rgb.mean(axis=2)
        a[np.all(rgb==121,axis=2)]=np.nan
        checks[f"C{t}"]={str(shift):[trial(a,x+shift,y) for x,y in plan["points"]]
                          for shift in (-12,0,12)}
    return checks


def convert(code, pts, crs="EPSG:4326"):
    w,_,_,n=CONFIG[code]["box"]
    text="".join(f"{w+10*x} {n-10*y}\n" for x,y in pts)
    output=subprocess.check_output(["gdaltransform","-s_srs",f"EPSG:{CONFIG[code]['epsg']}",
                                    "-t_srs",crs],input=text,text=True)
    locs=[list(map(float,row.split()[:2])) for row in output.splitlines()]
    if len(locs)!=len(pts) or not np.isfinite(locs).all():
        raise ValueError("Coordinate transform failed")
    return locs


def mesa():
    info=json.loads(subprocess.check_output(["gdalinfo","-json",str(SRC/"mesa.tif")]))
    if (info["geoTransform"]!=[215300,5,0,4077950,0,-5]
            or not info["coordinateSystem"]["wkt"].endswith('ID["EPSG",25830]]')):
        raise ValueError("Unexpected terrain")
    arr=np.array(Image.open(SRC/"mesa.tif"))
    if arr.shape!=(570,460) or arr.min() < -20:
        raise ValueError("Check terrain")
    # Broad west-east cuts at fixed intervals around reader B's reported centre.
    out={}
    for y in [187,197,207,217,227]:
        pts=[(x+.5,y+.5) for x in range(209,310)]
        grid=convert("B",pts,"EPSG:25830")
        out[y]=[int(arr[int((4077950-v)/5),int((u-215300)/5)]) for u,v in grid]
    return out


if __name__=="__main__":
    results={"junctions":grid_test(),"mesa":{"fromX":209,"rows":mesa()},
             "format":"at: mean corner minus cross, pass; best: pass, gap, dx, dy; three targets per shift",
             "sealedPicks":sha(BATCH),"sealedTest":sha(DESIGN)}
    (OUT/"checks.json").write_text(json.dumps(results,ensure_ascii=False)+"\n")
    for key,shifts in results["junctions"].items():
        print(key,shifts["0"],[sum(s["best"][0] for s in shifts[k]) for k in ("-12","12")])
    for y,r in results["mesa"]["rows"].items():
        print(y,r[::10])
