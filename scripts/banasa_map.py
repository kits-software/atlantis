"""Compare registered Sentinel-2 samples and independently check Sentinel-1 footprint."""
import csv
import json

import numpy as np
from osgeo import gdal

from motya_map import transform

TIMES = ("dry", "wet", "last")
GRID = (759000, 20, 0, 3838000, 0, -20)
Y, X = np.indices((500,600))
E, N = 759010+20*X,3837990-20*Y


def points(design):
    if design["grid"]!={"epsg":32629, "extent":[759000,3828000,771000,3838000],"resolutionM":20}:
        raise ValueError("Check design")
    out = {}
    for key,xy in design["points"].items():
        src = 26191 if key=="BANCardoMerchich" else 4326
        e,n,_ = transform(src,32629).TransformPoint(*xy)
        if not (762100<e<767900 and 3831100<n<3834900):
            raise ValueError("Check point and reference system")
        out[key.replace("CardoMerchich","C")] = (e,n)
    return out


def catalog(base,design,files):
    targets = []
    for name,prefix,count in (("dry","202508",1),("jan","202602",2)):
        doc = json.loads((base/(name+".json")).read_bytes())
        if len(doc["features"])!=doc["numberMatched"]:
            raise ValueError("Incomplete scene list")
        rows = [r for r in doc["features"] if r["id"].startswith("S2C_29SQU_"+prefix)
                and r["properties"]["s2:nodata_pixel_percentage"]==0]
        targets.extend(sorted(rows,key=lambda r:r["properties"]["eo:cloud_cover"])[:count])
    targets.sort(key=lambda r:r["properties"]["datetime"])
    if [r["id"] for r in targets]!=design["targets"] or len(targets)!=3:
        raise ValueError("Scene selection drift")
    records = {}
    for n,item in zip(TIMES,targets):
        p = item["properties"]
        if (p["proj:epsg"]!=32629 or not p["earthsearch:boa_offset_applied"]
                or "_R137_" not in p["s2:product_uri"] or item["collection"]!="sentinel-2-l2a"):
            raise ValueError("Check reflectance convention, orbit and grid")
        for key,band in (("visual","tci"),("green","green"),("swir16","swir"),("scl","scl")):
            if item["assets"][key]["href"]!=files[n+"-"+band+".tif"]["url"]:
                raise ValueError("Unexpected band")
        records[n] = {"id":item["id"],"utc":p["datetime"],"tileCloudPct":p["eo:cloud_cover"]}
    return records


def band(path,name):
    ds = gdal.Open(str(path))
    fine = name in ("green","tci")
    dt = {"avg":gdal.GDT_Float32,"scl":gdal.GDT_Byte,"tci":gdal.GDT_Byte}.get(name,gdal.GDT_UInt16)
    if (ds.GetSpatialRef().GetAuthorityCode(None)!="32629"
            or ds.GetGeoTransform()!=((759000,10,0,3838000,0,-10) if fine else GRID)
            or (ds.RasterXSize,ds.RasterYSize)!=((1200,1000) if fine else (600,500))
            or ds.RasterCount!=(3 if name=="tci" else 1) or ds.GetRasterBand(1).DataType!=dt):
        raise ValueError("Check window alignment and band format")
    a = ds.ReadAsArray()
    if name=="scl" and a.max()>11:
        raise ValueError("Unknown scene class")
    if name in ("green","avg","swir") and not np.all(np.isfinite(a)&(a>0)):
        raise ValueError("Revisit reflectance nodata")
    return a


def read_scene(base,n,root=None):
    scl,green,swir = [band(base/f"{n}-{k}.tif",k) for k in ("scl","avg","swir")]
    if root:
        raw = band(root/"banasa"/f"{n}-green.tif","green")
        if not np.array_equal(raw.reshape(500,2,600,2).mean((1,3)),green):
            raise ValueError("Check 2x2 band aggregation")
        rgb = band(root/"banasa"/f"{n}-tci.tif","tci")
        if not np.array_equal(gdal.Open(str(base/(n+".png"))).ReadAsArray(),rgb[:,1::2,1::2]):
            raise ValueError("Check preview sampling")
    usable = np.isin(scl,[4,5,6])
    index = (green-swir)/(green+swir)
    return scl,usable,index


def control(city,dry):
    d2 = (E-city[0])**2+(N-city[1])**2
    count = np.lib.stride_tricks.sliding_window_view(np.pad(dry==6,1),(3,3)).sum((2,3))
    best = count[d2<=1500**2].max()
    if best<5:
        raise ValueError("No substantial positive control")
    i = np.argmin(np.where((count==best)&(d2<=1500**2),d2,np.inf))
    return (int(E.flat[i]),int(N.flat[i])),int(best)


def regions(sites):
    yield "frame",np.ones(E.shape,dtype=bool)
    for k,(e,n) in sites.items():
        d2 = (E-e)**2+(N-n)**2
        if k=="city":
            yield "ring",(d2>=1000**2)&(d2<=3000**2)
        for radius in (100,250,500):
            yield f"{k}-{radius}",d2<=radius**2


def stats(mask,scene):
    scl,usable,index = scene
    classes = np.bincount(scl[mask],minlength=12).tolist()
    valid = mask&usable
    values = index[valid]
    return [int(mask.sum()),int(valid.sum()),classes[6],
            *[int((values>t).sum()) for t in (-.1,0,.2)],
            int(((scl[valid]==6)&(values>0)).sum()),classes]


def changes(mask,dry,later):
    both = mask&dry[1]&later[1]
    result = [int(both.sum())]
    for a,b in ((dry[0]==6,later[0]==6),(dry[2]>0,later[2]>0)):
        result.extend(int((both&c).sum()) for c in (a,b,b&~a,a&~b))
    return result


def radar(base):
    with (base/"zone.csv").open(newline="") as stream:
        tiles = list(csv.DictReader(stream))
    data = gdal.Open(str(base/"field.tif"))
    if (len(tiles)!=887 or data.GetSpatialRef().GetAuthorityCode(None)!="4326"
            or (data.RasterXSize,data.RasterYSize)!=(8907,4461) or data.RasterCount!=1):
        raise ValueError("Check Zone 4")
    # Keep the entire footprint edge. Zero is also a valid class, not a nodata flag.
    x,y,a,b = 759000,3828000,771000,3838000
    target = gdal.Warp("",data,format="MEM",dstSRS="EPSG:32629",outputBounds=(x,y,a,b),
                       width=600,height=500,resampleAlg="near",dstNodata=255)
    mask = target.ReadAsArray()
    if not set(np.unique(mask))=={0,1,255}:
        raise ValueError("Check mask encoding")
    return mask,{"northEdge":data.GetGeoTransform()[3],"csvPeriods":sorted({t["acquisition_date"] for t in tiles}),
                 "docPeriod":"2 – 4 February 2026","patches":len(tiles)}


def analyze(base,design,files,root=None):
    records = catalog(base,design,files)
    scenes = {n:read_scene(base,n,root) for n in TIMES}
    sites = points(design)
    sites["control"],dense = control(sites["city"],scenes["dry"][0])
    mask,info = radar(base)
    ref = transform(32629,4326)
    marks = {}
    for k,(e,n) in sites.items():
        col,row = int((e-GRID[0])//20),int((GRID[3]-n)//20)
        marks[k] = {"xy":[round(v,8) for v in ref.TransformPoint(e,n)[:2]],"pixel":[col,row],
                    "scl":[int(s[0][row,col]) for s in scenes.values()],"sar":int(mask[row,col])}
    domains = dict(regions(sites))
    for k,item in records.items():
        item["cells"] = {name:stats(m,scenes[k]) for name,m in domains.items()}
        if k!="dry":
            item["comparison"] = {name:changes(m,scenes["dry"],scenes[k]) for name,m in domains.items()}
    info["columns"] = "covered, water class, outside; nearest centre on the optical grid"
    info["cells"] = {k:[int((m&(mask==v)).sum()) for v in [0,1,255]] for k,m in domains.items()}
    for counts in info["cells"].values():
        counts[0] += counts[1]
    return {"controlWaterOf9":dense,"references":marks,"radar":info,
            "columns":"total, visible, SCL6, MNDWI > -0.1 / 0 / 0.2, both water at 0, histogram SCL 0–11",
            "comparisonColumns":"common visible; SCL dry/later/gained/lost; MNDWI > 0 dry/later/gained/lost",
            "scenes":records}
