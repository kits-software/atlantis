"""Five independent image windows. Verify native geometry before rendering anonymous chips."""
from pathlib import Path
import json
import hashlib
import subprocess
import sys
import shutil
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/blind-coasts"
SRC = ROOT / "sources/cache/open-data/blind-coasts"
PLATES = ROOT / "plates/blind-coasts"
CONFIG = json.loads((OUT/"windows.json").read_text())
BANDS = ["red","green","blue","nir"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(key, band, asset, region):
    path = SRC / f"{key}-{band}.tif"
    g = json.loads(subprocess.check_output(["gdalinfo","-json",str(path)]))
    step = 20 if band == "scl" else 10
    w,s,e,n = region["box"]
    if (g["size"] != [(e-w)//step,(n-s)//step] or g["geoTransform"] != [w,step,0,n,0,-step]
            or not g["coordinateSystem"]["wkt"].endswith(f'ID["EPSG",{region["epsg"]}]]')
            or asset["gsd"] != step):
        raise ValueError(f"{path.name}: unexpected spatial metadata")
    if band != "scl":
        (spec,) = asset["raster:bands"]
        if (spec["scale"],spec["offset"],spec["nodata"]) != (.0001,-.1,0):
            raise ValueError("Check calibration")
    return np.asarray(Image.open(path))


def frame(key):
    region = CONFIG[key[0]]
    archive = key.endswith("3")
    item = (json.loads((OUT/"archive.json").read_text())[key[0]] if archive
            else region["dates"][int(key[1])-1])
    baseline = "05.00" if archive else "05.11"
    path = SRC / (key+".json")
    v, = [v for v in json.loads(path.read_text())["features"] if v["id"] == item["item"]]
    if (v["properties"]["datetime"] != item["at"] or v["links"][0]["href"] != item["url"]
        or v["properties"]["s2:processing_baseline"] != baseline or v["properties"]["storage:requester_pays"]):
        raise ValueError(f"Item mismatch: {key}")
    urls = {k:{"href":v["assets"][k]["href"]} for k in BANDS}
    mask = read(key,"scl",v["assets"]["scl"],region)
    valid = np.isin(mask,[4,5,6]).repeat(2,0).repeat(2,1)
    arrays = {}
    for band in BANDS:
        a = read(key,band,v["assets"][band],region)
        valid &= (a!=0) & (a!=65535)
        arrays[band] = a
    arrays["valid"] = valid
    rgb = np.stack([arrays[k] for k in BANDS[:3]],axis=2)*.0001-.1
    rendered = np.rint(255*np.clip(rgb/.39,0,1)**.69).astype(np.uint8)
    rendered[~valid] = [121,121,121]
    target = PLATES / (key+".png")
    Image.fromarray(rendered).save(target)
    rec = dict(itemId=v["id"], itemUrl=item["url"], assets=urls, collection=v["collection"],
               accessBasis="public", accessedAt="2026-12-17T11:21:30Z", acquiredAt=item["at"],
               processingVersion=baseline,license="Copernicus Sentinel Data Legal Notice; contains modified Copernicus Sentinel data "+item["at"][:4])
    report = {"scene":rec,"classification":v["assets"]["scl"]["href"],"valid":int(valid.sum()),
              "size":int(valid.size),"catalogue":sha(path),"png":sha(target),
              "windows":{k:sha(SRC/f"{key}-{k}.tif") for k in [*BANDS,"scl"]}}
    print(key,report["valid"],"/",report["size"],report["png"][:8])
    return arrays,report


def chip(key,folder):
    _,report = frame(key)
    target = folder / (key[0]+".png")
    if target.exists():
        raise FileExistsError(target)
    shutil.copyfile(PLATES/(key+".png"),target)
    if sha(target) != report["png"]:
        raise ValueError("Chip copy mismatch")

def build(code, skill):
    region = CONFIG[code]
    groups = [frame(code+str(i)) for i in [1,2]]
    folder = SRC/code
    folder.mkdir(exist_ok=True)
    records = [rec for _, rec in groups]
    expected = json.loads((OUT/"picks.json").read_text())["firstSha256"][code]
    if records[0]["png"] != expected:
        raise ValueError(f"{code}: discovery image changed")
    cube = {band:np.stack([v[band] for v,_ in groups]) for band in [*BANDS,"valid"]}
    np.savez_compressed(folder/"optical-cube.npz",**cube)
    manifest = json.loads((skill/"assets/optical-cube-template.json").read_text())
    manifest.update(bands=BANDS, bbox=region["box"], crs=f"EPSG:{region['epsg']}",
                    dates=[v["at"] for v in region["dates"]], nativeGsdM={b:10 for b in BANDS},
                    arraySha256=sha(folder/"optical-cube.npz"), sourceAssets=[r["scene"] for r in records],
                    processingLevel="Sentinel-2 L2A surface reflectance", reflectanceScale=.0001,
                    reflectanceOffset=-.1,sensor="Sentinel-2 MSI C1",
                    maskPolicy="SCL 4/5/6; exclude cloud, shadow, snow, saturated and no-data pixels.",
                    resampling="Native 10 m window. Nearest-neighbour replication of 20 m SCL masks.")
    (folder/"optical-cube.json").write_text(json.dumps(manifest,indent=2)+"\n")
    (OUT/f"{code}-sources.json").write_text(json.dumps({"frames":records},indent=2)+"\n")


if __name__ == "__main__":
    for key in CONFIG:
        build(key, Path(sys.argv[1]))
