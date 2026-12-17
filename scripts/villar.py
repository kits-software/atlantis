"""Test the Cerro del Villar crosswalk, core dates and Sa Caleta discovery draw."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import math
import unicodedata

import atlas_offsets as o
from helike_event import PHASE, ROOT, encode
from source_archive import CACHE, read_index, validate

BASE = CACHE/"villar"
INPUT = PHASE/"villar-inputs.json"
GEO = PHASE/"villar-places.geojson"
OUT = PHASE/"villar-check.json"


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="villar" or len(data["files"])!=25:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|xls|jpg|kml)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<100_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("villar/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root:
                validate(root/"villar"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
    if root:
        for name in ("campaign","villar","spal"):
            path = "water/"+name+".pdf"
            validate(root/path,index[path])
        figure = subprocess.check_output(["pdfimages","-list","-f","17","-l","17",root/"water/villar.pdf"],
                                         encoding="utf-8").splitlines()[2].split()
        if figure[2:5]!=["image","827","896"]:
            raise ValueError("Check Fig. 8.9 native pixels")
    return data


def pdf(path,page=None):
    which = ["-f",str(page),"-l",str(page)] if page else []
    content = subprocess.check_output(["pdftotext","-q","-layout",*which,path,"-"],encoding="utf-8")
    return " ".join(unicodedata.normalize("NFKC",content).split())



def anchors():
    checks = [
        ("cores",1,["12.651","54.882","12.128","54.436"]),
        ("cores",3,["glass (1 cm)", "0.55 and 0.54","1.02–0.65 and 0.58–0.53","unit E1","3.28–3.22"]),
        ("cores",4,["231,710","3735 ± 15","4075–4150","231,711","5470 ± 15","6274–6301"]),
        ("cores",5,["AAA085","AAA081"]),
        ("poster",1,["Unit Ez","Unit Ey","MAL-CV-2"]),
        ("house",2,["más de dos metros","depósitos marinos","círculos concéntricos"]),
        ("anchor",1,["arenisca local","10 cm","ancla fragmentada"]),
        ("shells",1,["11.UE22","11.UE38","Glycimeris insubrica"]),
        ("sector",2,["Sector 13","Corte 5","redefinido como fluvial"]),
        ("witness",1,["Sector 13","destruction horizon","recurrent flooding"]),
        ("drills",1,["11 perforaciones","PVC","foraminíferos"]),
        ("strata",3,["nivel VIII","Beta-639089","Beta-639090"]),
        ("strata",4,["VIIa/VIIb","2490±30","2480±30","770-475"]),
        ("sos",1,["7674","Estrato V del corte 5","36.9096","-4.0599"]),
        ("site",1,["Fichas: 82","720 - 680","211","7674","700 625"]),
        ("city",1,["369.096","4.059.940","132.106"]),
        ("caleta",1,["10.000","sous l’eau","SCHULZ"]),
        ("caleta",2,["Aucun aménagement portuaire"]),
        ("uma",44,["9727"]),
    ]
    for name,page,strings in checks:
        content = pdf(BASE/(name+".pdf"),page)
        for key in strings:
            if key not in content:
                raise ValueError(f"{name} page {page}: check {key!r}")
    return len(checks)


def draw():
    raw = (PHASE/"discovery-002-pool.json").read_bytes()
    pool = json.loads(raw)
    d = json.loads((PHASE/"discovery-002-draw.json").read_bytes())
    if (pool["id"]!=d["id"] or sha256(raw).hexdigest()!=d["poolSha256"]
            or len(set(pool["pool"]))!=8 or len(pool["pool"])!=8 or not re.fullmatch("[0-9a-f]{16}",d["seed"])
            or d["index"]!=int(d["seed"],16)%8 or d["selected"]!=pool["pool"][d["index"]]):
        raise ValueError("Check frozen draw and selection")
    return d


def dates(data):
    curve = o._curves(o.c.CACHE)[0]["IntCal20"]
    if data["assays"]!=[["231710",162,164,3735,15,4075,4150],["231711",426,428,5470,15,6274,6301]]:
        raise ValueError("Check original assays against Table 8.2")
    results = {}
    for code,top,base,age,sigma,lo,hi in data["assays"]:
        runs = []
        for step in (o.c.FINE_STEP,o.c.CHECK_STEP):
            dist = o.c.calibrate(curve,o.TERRESTRIAL,step,age,sigma)
            hpd, mass = dist.hpd(o.c.HPD_LEVEL)
            runs.append({"step":step,"median":round(dist.median(),3),"hpdCalBP":hpd,"hpdMass":round(mass,6),
                         "printedMass":round(dist.interval_mass(lo-.5,hi+.5),6),
                         "extraComponentMass":round(dist.interval_mass(*hpd[0]),6)})
        results[code] = {"hole":"MAL-CV-2","cm":[top,base],"printedCalBP":[lo,hi],"runs":runs}
    return results


def distance(point,segment):
    a,b = segment
    u,v = (b[i]-a[i] for i in range(2))
    t = ((point[0]-a[0])*u+(point[1]-a[1])*v)/(u*u+v*v)
    scale = min(1,max(0,t))
    return math.dist(point,[a[0]+u*scale,a[1]+v*scale])


def metres(a,b):
    lat1,lon1 = map(math.radians,a)
    lat2,lon2 = map(math.radians,b)
    h = math.sin((lat1-lat2)/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin((lon1-lon2)/2)**2
    return 12742017.6*math.asin(math.sqrt(h))


def geometry(data):
    cv1,cv2 = [[36+40/60+y/3600, -4-27/60-x/3600] for y,x in [(12.651,54.882),(12.128,54.436)]]
    f = data["fig89"]
    a,b = f["aaa081"],f["aaa085"]
    start,end,span = f["bar"]
    # The two disjoint x projections rule out a segment crossing, even with 4 px endpoint errors.
    assert max(x for x,y in a)+8<min(x for x,y in b)
    gap = min([distance(p,b) for p in a]+[distance(p,a) for p in b])
    scales = [span/(end-start),metres(cv1,cv2)/math.dist(*f["holes"])]
    polygon = data["vertexMetres"]
    pairs = list(zip(polygon,polygon[1:]+polygon[:1]))
    area = abs(sum(x*v-y*u for (x,y),(u,v) in pairs))/2
    cig = data["cigLatLon"]
    if cig != [polygon[0][0]/10000,-math.floor(polygon[0][1]/100)/10000]:
        raise ValueError("Check catalogue digits against vertex 1")
    return {"coreLatLon":[[round(v,8) for v in loc] for loc in (cv1,cv2)],
            "separationM":round(metres(cv1,cv2),2),"vertexAreaM2":area,
            "catalogueDistanceKm":[round(metres(cig,p)/1000,3) for p in (cv1,cv2)],
            "gapPx":round(gap,2),"minGapPxStress":round(gap-8,2),
            "barThenCoreScale":[{"mPerPixel":round(s,4),"profileMetres":[round(math.dist(*q)*s,1) for q in (a,b)],
                                 "gapMetres":round(gap*s,1)} for s in scales]}


def sands():
    upper,lower = (53,58),(65,102)
    tests = {}
    for item,z in [("glass",55),("brick",54)]:
        tests[item] = {"depthCm":z,"marginCm":min(z-upper[0],upper[1]-z),
            "insideOrOnBothBounds":[upper[0]<=z-r and z+r<=upper[1] for r in range(4)]}
    return {"intervalsCm":[upper,lower],"gapCm":lower[0]-upper[1],
            "sandPackageCm":sum(hi-lo for lo,hi in (upper,lower)), "objects":tests,
            "association":"unknown","directDatesInE1":[]}


def build(root=None):
    data = packet(root)
    return {"sensitivity":"public","controlLinks":[r["properties"]["googleMapsLink"] for r in json.loads(GEO.read_bytes())["features"]],
            "inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"placesSha256":sha256(GEO.read_bytes()).hexdigest(),
            "draw":draw(),"sourcePageChecks":anchors(),"dates":dates(data),"core":sands(),"geometry":geometry(data),
            "datedBedTie":"unknown","identity":"not-supported"}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--restored",type=Path)
    args = parser.parse_args()
    output = encode(build(args.restored))+"\n"
    if args.check:
        if OUT.read_text()!=output:
            raise SystemExit("Villar replay mismatch")
    else:
        OUT.write_text(output)
