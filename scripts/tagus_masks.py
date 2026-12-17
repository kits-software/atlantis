"""Create small checked local masks for the three Tagus flood observations."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import zipfile

import numpy as np
from osgeo import gdal, ogr
from osgeo import osr
from source_archive import CACHE
from portugal_map import raster

BASE = CACHE/"tagus"
DESIGN = Path(__file__).resolve().parents[1]/"research/phase2/tagus-design.json"
BOX = json.loads(DESIGN.read_bytes())["window"]
X,Y,A,B = BOX
SHAPE = ((B-Y)//10,(A-X)//10)
osr.UseExceptions()
CRS = osr.SpatialReference()
CRS.ImportFromEPSG(3763)
gdal.UseExceptions()
ogr.UseExceptions()


def inputs():
    if SHAPE!=(1200,1500):
        raise ValueError("Check extent")
    tiles = []
    for j in (2,1,0):
        row = []
        for i in range(3):
            x,y = X+5000*i,Y+4000*j
            row.append(raster(CACHE/"portugal"/f"tag{j}{i}-dtm.tif",3763,[x,y,x+5000,y+4000],10))
        tiles.append(np.hstack(row))
    yield np.vstack(tiles)
    for i,name in enumerate(["occurrence","water0","water1","water2"]):
        ds = gdal.Open(str(BASE/(name+".tif")))
        if (ds.GetGeoTransform()!=(X,10,0,B,0,-10) or ds.GetSpatialRef().GetAuthorityCode(None)!="3763"
                or ds.RasterCount!=1 or (ds.RasterYSize,ds.RasterXSize)!=SHAPE):
            raise ValueError("Check mask geometry")
        layer = ds.ReadAsArray()
        if layer.dtype!=np.uint8 or layer.max()>(100 if not i else 2):
            raise ValueError("Check mask classes and coverage")
        yield layer


def burn(z, prefix, name, where):
    key = prefix+"_"+name+".shp"
    if key not in z.namelist():
        raise ValueError(key)
    ds = ogr.Open("/vsizip/"+str(z.filename)+"/"+key)
    layer = ds.GetLayer()
    if layer.GetSpatialRef().GetAuthorityCode(None)!="4326":
        raise ValueError("Check shapefile CRS")
    # Keep one acquisition only. Image id 1 is the reference, not the flood capture.
    if where:
        layer.SetAttributeFilter(where)
    count = layer.GetFeatureCount()
    dest = gdal.GetDriverByName("MEM").Create("",SHAPE[1],SHAPE[0],1,gdal.GDT_Byte)
    dest.SetGeoTransform((X,10,0,B,0,-10))
    dest.SetProjection(CRS.ExportToWkt())
    gdal.RasterizeLayer(dest,[1],layer,burn_values=[1])
    return dest.ReadAsArray().astype(bool),count


def classify(path,i):
    stub = ["PRODUCT","MONIT01","MONIT02"][i]
    prefix = "EMSR864_AOI03_DEL_"+stub
    suffix = "_v"+("2" if i==1 else "1")
    source = i+2
    with zipfile.ZipFile(path) as z:
        if len(set(z.namelist()))!=len(z.namelist()):
            raise ValueError("Repeated names")
        def mask(name,where=None):
            return burn(z,prefix,name+suffix,where)
        area,ac = mask("areaOfInterestA")
        photo,pc = mask("imageFootprintA",f"or_src_id = {source} AND obj_type = 'Image Footprint'")
        gap,gc = mask("imageFootprintA",f"or_src_id = {source} AND obj_type LIKE 'Not Analysed%'")
        flood,fc = mask("observedEventA",f"dmg_src_id = {source} AND notation = 'Flooded area'")
        if not (ac and pc and gc and fc and (area&photo).any()):
            raise ValueError(f"Check source counts {i} {ac} {pc} {gc} {fc}")
        keep = area&photo&~gap
        return np.where(keep,flood,2).astype("uint8"),[ac,pc,gc,fc]


def run(root,check):
    paths = json.loads((BASE/"rapid.json").read_bytes())["results"][0]["aois"]
    aoi = next(a for a in paths if a["number"]==3)
    records = {r["monitoringNumber"]:r for r in aoi["products"]}
    if aoi["name"]!="Salvaterra de Magos" or [i for i in sorted(records) if records[i]["downloadPath"]]!=[0,1,2]:
        raise ValueError("Check product membership")
    for i in range(3):
        path = root/f"ems{i}.zip"
        name = f"water{i}.tif"
        raster,counts = classify(path,i)
        dest = BASE/name
        if check:
            if not np.array_equal(gdal.Open(str(dest)).ReadAsArray(),raster):
                raise ValueError(name)
        else:
            if dest.exists():
                raise FileExistsError(name)
            out = gdal.GetDriverByName("GTiff").Create(str(dest),SHAPE[1],SHAPE[0],1,gdal.GDT_Byte,
                                                        options=["COMPRESS=DEFLATE"])
            out.SetGeoTransform((X,10,0,B,0,-10))
            out.SetProjection(CRS.ExportToWkt())
            out.GetRasterBand(1).SetNoDataValue(2)
            out.GetRasterBand(1).WriteArray(raster)
            out.Close()
        print(i,counts,np.bincount(raster.ravel(),minlength=3).tolist(),sha256(dest.read_bytes()).hexdigest())


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    run(args.root.resolve(),args.check)
