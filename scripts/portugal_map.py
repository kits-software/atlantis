"""Sample observed water and quantify modern high-ground connections, not ancient sea levels."""
import heapq
import json
import math
import re

import numpy as np
from osgeo import gdal

from motya_map import transform


def raster(path,epsg,box,step,count=1):
    x,y,a,b = box
    ds = gdal.Open(str(path))
    expected = (x,step,0,b,0,-step)
    if (ds.GetSpatialRef().GetAuthorityCode(None)!=str(epsg)
            or not np.allclose(ds.GetGeoTransform(),expected,atol=1e-10,rtol=0)
            or ds.RasterXSize!=round((a-x)/step) or ds.RasterYSize!=round((b-y)/step)
            or ds.RasterCount!=count):
        raise ValueError(f"Check raster dimensions, grid and projection: {path}")
    values = ds.ReadAsArray()
    if epsg==32629:
        if values.dtype!=np.uint8 or (count==1 and values.max()>11):
            raise ValueError("Check scene values")
    elif values.dtype!=np.float32:
        raise ValueError("Check elevation precision")
    elif epsg==3763:
        if ds.GetRasterBand(1).GetNoDataValue()!=-9999:
            raise ValueError("Check DGT nodata")
        values[values==-9999] = np.nan
    return values


def distances(shape,origin,step,xy):
    i,j = np.indices(shape)
    return np.hypot(origin[0]+(j+.5)*step-xy[0],origin[1]-(i+.5)*step-xy[1])


def optical(base,k,lonlat,box,files):
    catalog = ("roc" if k=="p5" else k)+"-stac.json"
    data = json.loads((base/catalog).read_bytes())
    hits = [r for r in data["features"] if re.fullmatch("S2C_29..._20250821_0_L2A",r["id"])]
    if not (len(data["features"])==data["numberMatched"] and len(hits)==1
            and "_R037_" in hits[0]["properties"]["s2:product_uri"]):
        raise ValueError("Scene selection changed")
    for band,suffix in (("visual","rgb"),("scl","scl")):
        if hits[0]["assets"][band]["href"]!=files[k+"-"+suffix+".tif"]["url"]:
            raise ValueError("Incorrect scene window")
    rgb = raster(base/(k+"-rgb.tif"),32629,box,10,3)
    preview = gdal.Open(str(base/(k+".png"))).ReadAsArray()
    if not np.array_equal(preview,rgb):
        raise ValueError("Check colour preview")
    scl = raster(base/(k+"-scl.tif"),32629,box,20)
    xy = transform(4326,32629).TransformPoint(*lonlat)
    d = distances(scl.shape,(box[0],box[3]),20,xy)
    wet = scl==6
    support = np.lib.stride_tricks.sliding_window_view(np.pad(wet,1),(3,3)).sum((2,3))
    def near(mask):
        if not mask.any():
            return None
        r,c = np.unravel_index(np.argmin(np.where(mask,d,np.inf)),mask.shape)
        return [round(float(d[r,c]),1),int(c),int(r),int(support[r,c])]
    return {"scene":hits[0]["id"],"utc":hits[0]["properties"]["datetime"],
            "counts0to11":np.bincount(scl.flatten(),minlength=12).tolist(),
            "within500m":np.bincount(scl[d<=500],minlength=12).tolist(),
            "nearest":near(wet),"supported":near(wet&(support>=6)),
            "imagePixel":[round((xy[0]-box[0])/10,2),round((box[3]-xy[1])/10,2)]}

def exits(z,dist,start,diagonal,check_east=False):
    # Priority flood from high to low: first visit gives the best minimum
    # height en route. Extending to a neighbour cannot improve this value.
    h,w = z.shape
    src = int(start)
    a = z.ravel().tolist()
    reached = bytearray(z.size)
    reached[src] = 1
    fringe = [(-a[src],src,src)]
    steps = [-w,-1,1,w]
    if diagonal:
        steps.extend((-w-1,-w+1,w-1,w+1))
    records = {}
    remaining = [750,1250,1750]
    east = list(remaining) if check_east else []
    centre = w//2
    distance = dist.ravel().tolist()
    while fringe and (remaining or east):
        cost,i,sill = heapq.heappop(fringe)
        r,c = divmod(i,w)
        if remaining and distance[i]>=remaining[0]:
            records[str(remaining.pop(0))] = [round(-cost,2),sill%w,sill//w,c,r]
        if east and (c-centre+.5)*10>=east[0]:
            records["east"+str(east.pop(0))] = [round(-cost,2),sill%w,sill//w,c,r]
        if r==0 or c==0 or r==h-1 or c==w-1:
            continue
        for delta in steps:
            j = i+delta
            if reached[j]:
                continue
            reached[j] = 1
            if not math.isfinite(a[j]):
                continue
            if a[j]<-cost:
                heapq.heappush(fringe,(-a[j],j,j))
            else:
                heapq.heappush(fringe,(cost,j,sill))
    return records


def relief(base,k,lonlat,box):
    z = raster(base/(k+"-dtm.tif"),3763,box,10)
    xy = transform(4326,3763).TransformPoint(*lonlat)
    d = distances(z.shape,(box[0],box[3]),10,xy)
    if d.min()>8:
        raise ValueError("Check terrain point")
    runs,cache = {},{}
    for r in (50,100,150):
        inside = (d<=r)&np.isfinite(z)
        if not inside.any():
            raise ValueError("No terrain near pin")
        start = int(np.argmax(np.where(inside,z,-np.inf)))
        if start not in cache:
            cache[start] = {str(n):exits(z,d,start,n==8,k=="ola") for n in (4,8)}
        runs[str(r)] = {"top":[round(float(z.flat[start]),2),start%500,start//500],
                        "links":cache[start]}
    return {"unknown":int(np.isnan(z).sum()),"xy":[round(v,2) for v in xy[:2]],"runs":runs}

def hydro(base,k,lonlat,box,files):
    z = raster(base/(k+"-depth.tif"),4326,box,1/960)
    x,y,a,b = box
    lon,lat = lonlat
    i,j = np.indices(z.shape)
    d = 111195*np.hypot((x+(j+.5)/960-lon)*math.cos(math.radians(lat)),b-(i+.5)/960-lat)
    if not np.any(z<0):
        raise ValueError("Check coastal subset")
    row,col = np.unravel_index(np.argmin(np.where(z<0,d,np.inf)),z.shape)
    result = {}
    for test in ("neg","sea"):
        name = k+"-"+test+".json"
        doc = json.loads((base/name).read_bytes())
        url = files[name]["url"]
        if "&BBOX="+",".join(f"{n:g}" for n in box)+"&" not in url:
            raise ValueError("Incorrect GFI bounds")
        c,r = map(int,re.search(r"&I=(\d+)&J=(\d+)&",url).groups())
        if (test=="neg" and (c,r)!=(col,row)) or doc["numberReturned"]!=len(doc["features"]):
            raise ValueError("Check probe")
        result[test] = {"cell":[c,r],"centre":[round(x+(c+.5)/960,8),round(b-(r+.5)/960,8)],
                        "distanceM":round(float(d[r,c]),1),"gridM":round(float(z[r,c]),3),
                        "sources":[f["properties"]["identifier"] for f in doc["features"]]}
    return result

def ocean_component(mask,seed,neighbours):
    # Join contiguous row intervals instead of allocating one object per ocean pixel.
    if neighbours not in (4,8) or mask.ndim!=2 or mask.dtype!=bool:
        raise ValueError("Check connectivity")
    y,x = seed
    h,w = mask.shape
    if not (0<=x<w and 0<=y<h):
        raise ValueError("Off-grid seed")
    if not mask[y,x]:
        return None
    starts = np.nonzero(mask&~np.pad(mask[:,:-1],((0,0),(1,0))))
    ends = np.nonzero(mask&~np.pad(mask[:,1:],((0,0),(0,1))))
    assert np.array_equal(starts[0],ends[0])
    rows = [[] for _ in range(h)]
    for j,left,right in zip(starts[0].tolist(),starts[1].tolist(),ends[1].tolist()):
        rows[j].append((left,right))
    stack = [(y,x,x)]
    out = np.zeros_like(mask)
    extra = int(neighbours==8)
    while stack:
        j,a,b = stack.pop()
        for low,high in rows[j]:
            if low>b:
                break
            if high<a or out[j,low]:
                continue
            out[j,low:high+1] = True
            if j:
                stack.append((j-1,low-extra,high+extra))
            if j<h-1:
                stack.append((j+1,low-extra,high+extra))
    return out


def cell(xy,box):
    return int(round((box[3]-xy[1])*4000-.5)),int(round((xy[0]-box[0])*4000-.5))


def centres(indices,box):
    r,c = indices
    return np.column_stack((box[0]+(c+.5)/4000,box[3]-(r+.5)/4000))


def water_grid(path,box):
    ds = gdal.Open(str(path))
    x,y,a,b = box
    if (ds.GetSpatialRef().GetAuthorityCode(None)!="4326" or ds.RasterCount!=1
            or not np.allclose(ds.GetGeoTransform(),(x,.00025,0,b,0,-.00025),rtol=0,atol=1e-10)
            or (ds.RasterXSize,ds.RasterYSize)!=(round((a-x)*4000),round((b-y)*4000))):
        raise ValueError("Check JRC clip grid")
    z = ds.ReadAsArray()
    if z.dtype!=np.uint8 or ((z>100)&(z!=255)).any():
        raise ValueError("Unexpected occurrence range")
    return z

def nearest(mask,xy,box):
    if mask is None or not mask.any():
        return None
    r,c = np.nonzero(mask)
    pts = centres((r,c),box)
    # Rank by the local metric, then evaluate the final neighbourhood in TM06.
    t = transform(4326,3763)
    d = (pts[:,0]-xy[0])**2*math.cos(math.radians(xy[1]))**2+(pts[:,1]-xy[1])**2
    shortlist = np.where(d<=d.min()*1.04+1e-10)[0]
    projected = np.array(t.TransformPoints(pts[shortlist].tolist()))[:,:2]
    offsets = np.linalg.norm(projected-np.array(t.TransformPoint(*xy)[:2]),axis=1)
    best = int(offsets.argmin())
    ix = shortlist[best]
    return [round(float(offsets[best]),1),int(c[ix]),int(r[ix])]


def searoutes(base,points,boxes,seeds):
    result = {}
    for key,box in boxes.items():
        z = water_grid(base/(key+"-ocean.tif"),box)
        stations = [key] if key!="roc" else ["roc","p2","p5","p6","mol","sal"]
        out = {}
        for k in stations:
            src = k if k in seeds else key
            seed = cell(seeds[src],box)
            out[k] = {"seed":src,"occurrence":int(z[seed]),"runs":{}}
        for level in (20,50,80,95):
            mask = (z>=level)&(z<=100)
            any_water = {k:nearest(mask,points[k],box) for k in stations}
            for n in (4,8):
                search = {}
                for k in stations:
                    src = out[k]["seed"]
                    seed = cell(seeds[src],box)
                    if src not in search:
                        old = next((v for v in search.values() if v is not None and v[seed]),None)
                        search[src] = old if old is not None else ocean_component(mask,seed,n)
                    wet = search[src]
                    closest = nearest(wet,points[k],box)
                    out[k]["runs"][f"{level}/{n}"] = [any_water[k],closest,
                        [closest[0]<=r for r in (250,500,1000)] if closest else None]
        result[key] = {"nodata":int((z==255).sum()),"shape":list(z.shape),"stations":out}
    return result


def roads(path,box,xy,terrain):
    from xml.etree import ElementTree as ET
    tree = ET.parse(path)
    ref = transform(4326,3763)
    nodes = {a.get("id"):ref.TransformPoint(float(a.get("lon")),float(a.get("lat")))[:2] for a in tree.findall("node")}
    x,y,a,b = box
    r,c = np.indices(terrain.shape)
    height = (r+.5)*10
    east,north = x+(c+.5)*10,b-height
    road = np.full(terrain.shape,np.inf)
    first = {}
    groups = {"primary","primary_link","motorway","motorway_link","tertiary","tertiary_link"}
    for way in tree.findall("way"):
        tags = {t.get("k"):t.get("v") for t in way.findall("tag")}
        if tags.get("highway") not in groups:
            continue
        coords = [nodes[n.get("ref")] for n in way.findall("nd")]
        name = tags.get("ref",tags.get("name",tags["highway"]))
        for (u,v),(q,w) in zip(coords,coords[1:]):
            dx,dy = q-u,w-v
            if dx==dy==0:
                continue
            left,right = [max(0,int((k-x)/10)) for k in (min(u,q)-80,max(u,q)+90)]
            top,bottom = [max(0,int((b-k)/10)) for k in (max(v,w)+80,min(v,w)-90)]
            selection = np.s_[top:bottom,left:right]
            de,dn = east[selection]-u,north[selection]-v
            length2 = dx*dx+dy*dy
            t = np.clip((de*dx+dn*dy)/length2,0,1)
            dist = np.hypot(de-t*dx,dn-t*dy)
            road[selection] = np.minimum(road[selection],dist)
            t = max(0,min(((xy[0]-u)*dx+(xy[1]-v)*dy)/length2,1))
            d = math.dist((u+t*dx,v+t*dy),xy)
            if name not in first or first[name][0]>d:
                first[name] = [round(d,2),way.get("id")]
    return first,road

def neck(base,box,profile):
    z = raster(base/"ola-dtm.tif",3763,box,10)
    r = profile["runs"]["100"]
    c,i = r["links"]["4"]["east1250"][1:3]
    xy = box[0]+10*c+5,box[3]-10*i-5
    lines,road = roads(base/"roads.xml",box,xy,z)
    origin = r["top"][2]*500+r["top"][1]
    d = distances(z.shape,(box[0],box[3]),10,profile["xy"])
    shifts = {}
    for step in (10,20,30,40,50):
        q = np.where((road<=step)&(d<400),np.nan,z)
        if not np.isfinite(q.flat[origin]):
            raise ValueError("Reference itself masked")
        shifts[str(step)] = [exits(q,d,origin,n==8,True)["east1250"][:3] for n in (4,8)]
    return {"utmLabel":"ETRS89 / Portugal TM06","cell":list(xy),"nearbyRoads":lines,
            "maskRadius":400,"east1250Widths4and8":shifts}
