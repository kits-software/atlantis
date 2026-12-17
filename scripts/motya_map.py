"""Read Sentinel-2 scene classes and check duplicated map-grid positions."""
from math import hypot
import json

import numpy as np
from osgeo import osr, gdal

osr.UseExceptions()
gdal.UseExceptions()


def transform(src,dst):
    refs = []
    for epsg in (src,dst):
        ref = osr.SpatialReference()
        ref.ImportFromEPSG(epsg)
        ref.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        refs.append(ref)
    return osr.CoordinateTransformation(*refs)


def core_positions(rows):
    if len(rows)!=12 or len({r[0] for r in rows})!=12:
        raise ValueError("Check positions")
    result = {}
    for n,lat,m,lon,s,d,h in rows:
        if not (50<=lat<=54 and 26<=lon<=28 and 0<=m<100 and 0<=s<100 and min(d,h)>0):
            raise ValueError("Check decimal minutes, water depth and recovery")
        result["ST"+str(n)] = (12+(lon+s/100)/60,37+(lat+m/100)/60)
    return result


def read_window(path,box,step):
    x,y,a,b = box
    dataset = gdal.Open(str(path))
    ref = dataset.GetSpatialRef()
    if (ref.GetAuthorityCode(None)!="32632" or dataset.GetGeoTransform()!=(x,step,0,b,0,-step)
            or dataset.RasterCount!=(1 if step==20 else 3) or dataset.RasterXSize*step!=a-x
            or dataset.RasterYSize*step!=b-y or dataset.GetRasterBand(1).DataType!=gdal.GDT_Byte):
        raise ValueError("Mismatched Sentinel-2 grid")
    if step==20:
        values = dataset.ReadAsArray()
        if values.max()>11 or dataset.GetRasterBand(1).GetNoDataValue()!=0:
            raise ValueError("Check SCL classes")
        return values
    return None


def scenes(data,base,root=None):
    spec = data["satellite"]
    box = spec["bounds"]
    if spec["crs"]!=32632 or box!=[800500,4190880,808500,4202140]:
        raise ValueError("Check imagery footprint")
    f = transform(4326,32632)
    coords = core_positions(data["fossil"]["stations"])
    coords["motya"] = (12.4701,37.8698)
    out = {}
    for catalog,identifier,scl,rgb in spec["pairs"]:
        items = [r for r in json.loads((base/catalog).read_bytes())["features"] if r["id"]==identifier]
        if len(items)!=1 or identifier in out or items[0]["collection"]!="sentinel-2-l2a":
            raise ValueError("Check STAC item")
        props = items[0]["properties"]
        for name,file in (("scl",scl),("visual",rgb)):
            if items[0]["assets"][name]["href"]!=data["files"][file]["url"]:
                raise ValueError("Asset provenance mismatch")
        if root:
            read_window(root/"motya"/rgb,box,10)
        values = read_window(base/scl,box,20)
        counts = {}
        for label,(lon,lat) in coords.items():
            east,north,_ = f.TransformPoint(lon,lat)
            x,y = int((east-box[0])//20),int((box[3]-north)//20)
            if not (2<=x<values.shape[1]-2 and 2<=y<values.shape[0]-2):
                raise ValueError("Position outside full neighbourhood")
            local = values[y-2:y+3,x-2:x+3]
            counts[label] = [x,y,int(values[y,x]),int((local==6).sum())]
        control = counts.pop("motya")
        out[identifier] = {"when":props["datetime"],"cloudPercentTile":props["eo:cloud_cover"],
                           "waterCentres":sum(r[2]==6 for r in counts.values()),
                           "islandControl":control,
                           "columns":"zero-based col,row,SCL,water cells in 5x5","cores":counts}
    return out


def sebou(spec):
    if spec["epsg"]!=26191 or len(spec["xTicks"])!=9 or len(spec["yTicks"])!=6:
        raise ValueError("Check Merchich grid")
    a,b = np.polyfit(spec["xTicks"],np.arange(380000,461000,10000),1)
    c,d = np.polyfit(spec["yTicks"],np.arange(460000,409000,-10000),1)
    if not (66<a<68 and -68<c<-66):
        raise ValueError("Check axis orientation")
    records = {}
    for key,u,v,e,n in spec["stations"]:
        records[key] = {"gridReadM":[round(a*u+b),round(c*v+d)],"publishedM":[e,n],
                        "differenceM":round(hypot(a*u+b-e,c*v+d-n))}
    if records["PS3"]["publishedM"]!=records["PB1"]["publishedM"]:
        raise ValueError("Check published duplicate")
    tx,ty = spec["townPixel"]
    east,north = records["PS3"]["gridReadM"]
    dx,dy = east-(a*tx+b),north-(c*ty+d)
    separation = hypot(*(i-j for i,j in zip(records["BAN"]["publishedM"],spec["BANQS"])))
    return {"readings":records,"metresPerPixel":[round(float(a),4),round(float(c),4)],
            "PS3MinusTownMetres":[round(dx),round(dy)],"BANtoSouthernCoreM":round(separation),
            "fitScope":"Grid tick fit; map agreement is not a GPS survey."}
