"""Test Tagus distance readings on modern connected water. No depth inferred."""
import argparse
from hashlib import sha256
import heapq
import json
from math import hypot, dist
import numpy as np
from osgeo import gdal
from motya_map import transform
from source_archive import CACHE
from helike_event import PHASE,encode

SOURCE = CACHE/"tagus"/"river.tif"
OUT = PHASE/"tagus-routes.json"
PLACES = {"tower":[-9.32269,38.67526],"cova":[-9.25672,38.66455],"santarem":[-8.6762,39.23376],"tapada":[-8.65651,39.23054],"almeirim":[-8.6261395,39.2083701],"lisbon":[-9.1337,38.71],"povoa":[-9.06424,38.85932]}
CORES = {"marsh":[531726,4345914],"pot1":[532125,4345496],"pot2":[532750,4344700],
         "sev":[530589,4347131],"rib":[522094,4335448],"bar":[514940,4321160],
         "val":[523321,4334600],"bank":[526420,4333197],"channel":[524799,4333804]}
METRES = [157.5,185,192.27]


def pathlength(mask,seed,goal,adj):
    if adj not in (4,8) or not mask[seed] or not mask[goal]:
        raise ValueError("Check endpoint selection")
    z = np.pad(mask,1).ravel()
    width = mask.shape[1]+2
    def at(pair):
        return (pair[0]+1)*width+pair[1]+1
    start,stop = at(seed),at(goal)
    cost = np.full(z.size,np.inf)
    cost[start] = 0
    heap = [(0.,start)]
    moves = [(a*width+b,50*hypot(a,b)) for a in range(-1,2) for b in range(-1,2)
             if (a or b) and (adj==8 or not a*b)]
    while heap:
        val,i = heapq.heappop(heap)
        if i==stop:
            return round(val/1000,3)
        if val>cost[i]:
            continue
        for offset,weight in moves:
            j = i+offset
            nxt = val+weight
            if z[j] and nxt<cost[j]:
                cost[j] = nxt
                heapq.heappush(heap,(nxt,j))
    return None

def build():
    f,g,ed = transform(4326,3763),transform(3763,4326),transform(23029,4326)
    points = dict(PLACES,**{k:ed.TransformPoint(*pt)[:2] for k,pt in CORES.items()})
    xy = {k:f.TransformPoint(*pt)[:2] for k,pt in points.items()}
    xy["sea"] = [(a+b)/2 for a,b in zip(xy["tower"],xy["cova"])]
    points["sea"] = g.TransformPoint(*xy["sea"])[:2]
    grid = gdal.Open(str(SOURCE))
    if (grid.GetGeoTransform()!=(-107000.,50.,0.,-35600.,0.,-50.) or
            grid.GetSpatialRef().GetAuthorityCode(None)!="3763" or grid.RasterCount!=1):
        raise ValueError("Check route grid")
    z = grid.ReadAsArray()
    if z.shape!=(1628,1460) or z.dtype!=np.uint8 or ((z>100)&(z!=255)).any():
        raise ValueError("Check route coverage")
    runs = []
    for threshold in (20,50,80):
        water = (z>=threshold)&(z<=100)
        rr,cc = np.nonzero(water)
        east = -107000+50*cc+25
        north = -35600-50*rr-25
        def nearest(key):
            x,y = xy[key]
            d = (east-x)**2+(north-y)**2
            i = d.argmin()
            return (int(rr[i]),int(cc[i])),round(float(d[i]**.5),1)
        for k in ("santarem","almeirim","povoa"):
            dest,gap = nearest(k)
            for origin in ("sea","lisbon"):
                start,first = nearest(origin)
                lengths = {str(n):pathlength(water,start,dest,n) for n in (4,8)}
                runs.append(dict(threshold=threshold,destination=k,fromPoint=origin,offsetsM=[first,gap],
                                 start=start,end=dest,km=lengths))
    return {"sourceSha256":sha256(SOURCE.read_bytes()).hexdigest(),"coords":points,
            "pttm06":xy,"ed50utm29":CORES,"mouthWidthM":round(dist(xy["tower"],xy["cova"])),
            "stades":{str(k):[round(k*s/1000,3) for s in METRES] for k in (20,30,150,500)},
            "fromTapadaM":{k:round(dist(xy["tapada"],v)) for k,v in xy.items()},
            "fromSeaM":{k:round(dist(xy["sea"],v)) for k,v in xy.items()},"routes":runs}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    output = encode(build())+"\n"
    if args.check:
        if OUT.read_text()!=output:
            raise SystemExit("River route mismatch")
    else:
        OUT.write_text(output)
