"""Blanca: replay local IGN extracts and two matched Sentinel windows. No network."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "research/blanca-imagery"
SRC = ROOT / "sources/cache/open-data/blanca17"
PARAM = json.loads((OUT / "inputs.json").read_text())
BANDS = ["red", "green", "blue", "nir"]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def grid(name, step, epsg):
    path = SRC / name
    meta = json.loads(subprocess.check_output(["gdalinfo", "-json", str(path)]))
    if (meta["geoTransform"] != [216000, step, 0, 4059000, 0, -step]
            or meta["size"] != [3000//step, 2400//step]
            or not meta["coordinateSystem"]["wkt"].endswith(f'ID["EPSG",{epsg}]]')):
        raise ValueError(f"Unregistered grid: {name}")
    return np.asarray(Image.open(path))


def prepare(skill):
    for name, info in PARAM["files"].items():
        if Path(name).name != name or sha(SRC / name) != info["sha256"]:
            raise ValueError(name)
        if name.endswith(".jpg") and Image.open(SRC / name).size != (1500, 1200):
            raise ValueError(f"Wrong image size: {name}")
    dem = grid("ground.tif", 5, 25830)
    if not (1 <= dem.min() <= dem.max() <= 130):
        raise ValueError("Check terrain range")
    dem.astype("<f4").tofile(SRC / "ground.f32")
    cube = {band: [] for band in [*BANDS, "valid"]}
    template = json.loads((skill/"assets/optical-cube-template.json").read_text())
    sources = []
    for row, season, short in zip(PARAM["s2"], ["spring", "autumn"], ["may", "aug"], strict=True):
        doc = json.loads((SRC / (season+".json")).read_text())
        v, = [v for v in doc["features"] if v["id"] == row["item"]]
        prop = v["properties"]
        if (prop["datetime"] != row["datetime"] or prop["s2:processing_baseline"] != "05.11"
                or "_R137_" not in prop["s2:product_uri"] or prop["platform"] != "sentinel-2c"):
            raise ValueError("Wrong satellite acquisition")
        mask = np.isin(grid(f"{short}-scl.tif", 20, 32630), [4, 5, 6]).repeat(2, 0).repeat(2, 1)
        locators = {}
        for band in BANDS:
            asset = v["assets"][band]
            spec, = asset["raster:bands"]
            if (spec["scale"], spec["offset"], spec["nodata"], asset["gsd"]) != (0.0001, -0.1, 0, 10):
                raise ValueError("Reflectance calibration differs")
            name = f"{short}-{band}.tif"
            if asset["href"] != PARAM["files"][name]["url"]:
                raise ValueError(name)
            a = grid(name, 10, 32630)
            mask &= (a != 0) & (a < 65535)
            cube[band].append(a)
            locators[band] = {"href": asset["href"]}
        cube["valid"].append(mask)
        sources.append(dict(accessBasis="public", accessedAt="2026-12-17T00:49:45Z",
                            acquiredAt=prop["datetime"], assets=locators, collection=v["collection"],
                            itemId=v["id"], itemUrl=row["link"], processingVersion="05.11",
                            license="Copernicus Sentinel Data Legal Notice; contains modified Copernicus Sentinel data 2025"))
    np.savez_compressed(SRC/"optical-cube.npz", **{k: np.stack(v) for k,v in cube.items()})
    template.update(bands=BANDS, bbox=PARAM["extent"], crs="EPSG:32630", arraySha256=sha(SRC/"optical-cube.npz"),
                    dates=[v["datetime"] for v in PARAM["s2"]], nativeGsdM={b: 10 for b in BANDS},
                    sourceAssets=sources, processingLevel="Sentinel-2 L2A surface reflectance",
                    reflectanceScale=0.0001, reflectanceOffset=-0.1, sensor="Sentinel-2C MSI Collection 1",
                    maskPolicy="Only SCL 4/5/6; exclude cloud, shadow, snow, saturated and no-data pixels.",
                    resampling="Native 10 m exact window each date. Nearest-neighbour 20 m SCL to 10 m.")
    (SRC/"optical-cube.json").write_text(json.dumps(template,indent=2)+"\n")
    return dem, cube


def measure(dem, cube):
    guides = {k:np.array(v,float) for k,v in PARAM["guides"].items()}
    x = np.arange(220,721,25)
    def row(k):
        return np.interp(x,*guides[k].T)
    y = row("modern")
    slope = np.gradient(y,x)
    def sample(data, offset, step, shift=0):
        s = offset / (2 * np.hypot(slope,1))
        return data[((y+s+shift/2)*2/step).astype(int), ((x-s*slope)*2/step).astype(int)]
    results = {}
    for k in ("map","earlier"):
        dy = 2*(row(k)-y)
        results[k] = {"northSouthDeltaM": np.round(dy,1).tolist(),
                      "medianAbsoluteM": {str(v):round(float(np.median(abs(dy+v))),1)
                                          for v in [-100,0,100]}}
    line = guides["modern"]
    results["digitizedLengthM"] = round(float(np.linalg.norm(np.diff(line,axis=0),axis=1).sum()*2))
    results["elevations"] = {str(d):sample(dem,d,5).tolist() for d in [-100,-50,0,50,100]}
    results["vegetation"] = {}
    for i, key in enumerate(("may","aug")):
        red = cube["red"][i]*.0001-.1
        nir = cube["nir"][i]*.0001-.1
        ndvi = np.divide(nir-red,nir+red,where=(nir+red)>.01,out=np.full_like(red,np.nan))
        ndvi[~cube["valid"][i]] = np.nan
        results["vegetation"][key] = {
            "valid": int(cube["valid"][i].sum()),
            "greenerThan50mSouthByGuideOffset": {
                str(d): int(np.sum(sample(ndvi,d,10)>sample(ndvi,d+50,10)))
                for d in (-20,-10,0,10,20)},
            "profiles": {str(d):sample(ndvi,d,10).round(3).tolist() for d in [-100,-50,0,50,100]}}
    results["x"] = x.tolist()
    results["inputsSha256"] = sha(OUT/"inputs.json")
    (OUT/"measures.json").write_text(json.dumps(results,indent=2,allow_nan=False)+"\n")
    print(results["digitizedLengthM"],results["map"]["medianAbsoluteM"],results["earlier"]["medianAbsoluteM"])


if __name__ == "__main__":
    measure(*prepare(Path(sys.argv[1])))
