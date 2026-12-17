"""Reproduce the masked image panel, random control draw and per-reader permutations."""
from pathlib import Path
from unittest.mock import patch
import hashlib
import json
import shutil
import sys
import coast_frames as old

ROOT=old.ROOT
DIR=ROOT/"research/reader-agreement"
ART=ROOT/"plates/reader-agreement"
CACHE=ROOT/"sources/cache/open-data/reader-agreement"
CODES="ABCDEFGHIJ"
READERS="12345"
SITES={**old.CONFIG,**json.loads((DIR/"controls.json").read_text())}
sha=old.sha


def design():
    prereg=json.loads((DIR/"design.json").read_text())
    draw=json.loads((DIR/"draw.json").read_text())
    if sha(DIR/"design.json") != draw["designHash"]:
        raise ValueError("Design changed")
    def key(s):
        return hashlib.sha256((draw["seed"]+":"+str(s)).encode()).hexdigest()
    order=sorted(range(len(prereg["pool"])),key=key)
    if order!=draw["ranked"] or [prereg["pool"][i] for i in order[:5]]!=list(draw["sites"].values()):
        raise ValueError("Draw mismatch")
    return {r:sorted(CODES,key=lambda code:key("view:"+r+":"+code)) for r in READERS}


def frames(code,skill):
    with patch.multiple(old,OUT=DIR,PLATES=ART,CONFIG=SITES,SRC=CACHE):
        groups=[old.frame(code+str(i)) for i in [1,2]]
    folder=CACHE/code
    folder.mkdir(exist_ok=True)
    records=[v for _,v in groups]
    if min(v["valid"]/v["size"] for v in records)<.85:
        raise ValueError("Insufficient valid area; use next pair")
    import numpy as np
    cube={name:np.stack([v[name] for v,_ in groups]) for name in [*old.BANDS,"valid"]}
    np.savez_compressed(folder/"optical-cube.npz",**cube)
    manifest=json.loads((skill/"assets/optical-cube-template.json").read_text())
    for r in records:
        r["scene"]["accessedAt"]="2026-12-17T11:49:00Z"
    manifest.update(bands=old.BANDS,bbox=SITES[code]["box"],crs=f"EPSG:{SITES[code]['epsg']}",
                    dates=[v["at"] for v in SITES[code]["dates"]],nativeGsdM={k:10 for k in old.BANDS},
                    arraySha256=sha(folder/"optical-cube.npz"),sourceAssets=[r["scene"] for r in records],
                    processingLevel="Sentinel-2 L2A surface reflectance",reflectanceScale=.0001,
                    reflectanceOffset=-.1,sensor="Sentinel-2 MSI C1",
                    maskPolicy="SCL 4/5/6; exclude cloud, shadow, snow, saturated and no-data pixels.",
                    resampling="Native 10 m window. Nearest-neighbour replication of 20 m SCL masks.")
    (folder/"optical-cube.json").write_text(json.dumps(manifest,indent=2)+"\n")
    (DIR/f"{code}-sources.json").write_text(json.dumps({"frames":records},indent=2)+"\n")


def imagepath(code,n=1):
    return (old.PLATES if code in "ABCDE" else ART)/f"{code}{n}.png"


def distribute(tmp):
    assignments=design()
    if not tmp.is_dir() or any(tmp.iterdir()):
        raise ValueError("Use a new empty directory")
    pins={}
    for code in CODES:
        path=imagepath(code)
        meta=old.OUT if code in "ABCDE" else DIR
        pins[code]=sha(path)
        if pins[code]!=json.loads((meta/f"{code}-sources.json").read_text())["frames"][0]["png"]:
            raise ValueError(f"{code}: inconsistent source")
    for r,seq in assignments.items():
        dest=tmp/r
        dest.mkdir()
        for i,k in enumerate(seq,1):
            # Byte copies, not resaved screenshots. No origin labels or location in filenames.
            target=dest/f"{i:02d}.png"
            shutil.copyfile(imagepath(k),target)
            if sha(target)!=pins[k]:
                raise ValueError("Copy differs")
    if len(set(map(tuple,assignments.values())))!=len(READERS):
        raise ValueError("Duplicate presentation orders")
    return {"firstSha256":pins,"orders":assignments,"design":sha(DIR/"design.json")}


if __name__=="__main__":
    for key in CODES[5:]:
        frames(key,Path(sys.argv[1]))
    key=distribute(Path(sys.argv[2]))
    dest=DIR/"key.json"
    if dest.exists() and key!=json.loads(dest.read_text()):
        raise ValueError("Review immutable key before reusing")
    if not dest.exists():
        dest.write_text(json.dumps(key,indent=2)+"\n")
    print(key["orders"])
