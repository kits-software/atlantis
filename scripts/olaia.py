"""Check the eastern crossing, archival plates and two independent age series."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from html import unescape

from helike_event import PHASE, ROOT, encode
import numpy as np
import math
from itertools import product
from motya_map import transform
import wells_ages as ages
from source_archive import CACHE, read_index, validate

BASE = CACHE/"olaia"
INPUT = PHASE/"olaia-inputs.json"
GEO = PHASE/"olaia-places.geojson"
OUT = PHASE/"olaia-check.json"


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="olaia" or len(data["files"])!=79:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|json|tif|png|jpg|xml|7z)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<3_600_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("olaia/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root:
                validate(root/"olaia"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
        if "extractOf" in row:
            src = data["files"].get(row["extractOf"])
            if row["extractOf"] in data["archiveReferences"]:
                before = json.loads((PHASE/"portugal-inputs.json").read_bytes())
                src = before["files"][row["extractOf"].split("/")[1]]
            if not src or src["url"]!=row["url"] or not re.fullmatch(r"[1-9][0-9]*(,[1-9][0-9]*)*",row["pdfPages"]):
                raise ValueError("Check extract provenance")
        if "archive" in row:
            if row["archive"]!="atlas.7z" or not re.fullmatch(r"Estampa (5|12|17|20 \(6\)|25 \(1\))\.jpg",row["member"]):
                raise ValueError("Check source plate")
            if root:
                raw = subprocess.check_output(["7z","e","-so",root/"olaia"/row["archive"],row["member"]])
                if sha256(raw).hexdigest()!=spec[1]:
                    raise ValueError("Check archive member "+name)
    if len(set(data["archiveReferences"]))!=5:
        raise ValueError("Check earlier corpus")
    for path in data["archiveReferences"]:
        spec = index[path]
        if root:
            validate(root/path,spec)
    return data


def offset(pt):
    return complex(pt[0],-pt[1])


def coords(z):
    return [round(z.real,3),round(z.imag,3)]


def reg(design,terrain):
    plans = design["maps"]
    a = design["anchor"]
    x,_,_,n = a["bounds"]
    def hit(point):
        return complex(x,n)+offset(point)*a["gsd"]
    centre = hit(a["chapel"])
    bend = hit(a["westBend"])
    road,old = plans["road"],plans["rocha"]
    origin = offset(road["chapel"])
    def delta(m,key):
        return offset(m[key])-offset(m["chapel"])
    def scale(p):
        return p["scaleM"]/p["scalePx"]
    if not (a["gsd"]==.25 and design["epsg"]==3763 and 210<abs(delta(road,"stair"))<270):
        raise ValueError("Check anchor and pixel origin")
    stations = {k:delta(road,k) for k in road["placements"]}
    curveA,curveB,length,radius = road["firstCurve"]
    theta = length/radius
    chord = 2*radius*math.sin(theta/2)
    per = chord/abs(offset(curveA)-offset(curveB))
    roof = (offset(a["roofEnds"][1])-offset(a["roofEnds"][0]))/(offset(road["chapelAxis"][1])-offset(road["chapelAxis"][0]))
    fits = {}
    checks = {}
    for key in ["site","other"]:
        plan = plans[key]
        factor = delta(plan,"stair")*scale(plan)/delta(road,"stair")
        fits[key] = factor
        checks[key] = {"stairDistance":round(abs(factor*delta(road,"stair")),2),
                       "footErrorM":round(abs(delta(plan,"foot")*scale(plan)-delta(road,"foot")*factor),2),
                       "westBendErrorM":round(abs(centre+delta(road,"junction")*factor-bend),2)}
        if key=="site":
            for title in ("junction","roadFork","upper","lower"):
                checks[key][title+"PlanDeltaM"] = round(abs(delta(plan,title)*scale(plan)-delta(road,title)*factor),2)
    fits["arc"] = per*fits["site"]/abs(fits["site"])
    fits["roof"] = per*roof/abs(roof)
    fits["bend"] = (bend-centre)/delta(road,"junction")
    main = {k:centre+v*fits["site"] for k,v in stations.items()}
    stresses = [centre+complex(dx,dy)+v*m*complex(math.cos(math.radians(t)),math.sin(math.radians(t)))
                for m,(key,v),dx,dy,t in product(fits.values(),stations.items(),[-4,0,4],[-4,0,4],[-5,0,5])]
    dxs = [(u.real,u.imag) for u in stresses]
    bounds = [math.floor(min(u[0] for u in dxs)),math.floor(min(u[1] for u in dxs)),
              math.ceil(max(u[0] for u in dxs)),math.ceil(max(u[1] for u in dxs))]
    reference = [complex(*v) for v in terrain["pts"]]
    local = {k:{"tm06":coords(p),"toUnmaskedM":round(abs(reference[0]-p),1),
                "toMasked4M":round(abs(reference[1]-p),1),
                "maxChangeAcrossFitsM":round(max(abs(p-(centre+stations[k]*v)) for v in fits.values()),1)}
             for k,p in main.items()}
    ref = plans["site"]
    old_scale = abs(delta(ref,"stair")*scale(ref)/delta(old,"stair"))
    line = abs(offset(old["hillEnds"][1])-offset(old["hillEnds"][0]))
    nominal = 0.0254*old["documentPageHeightPoints"]*old["printedScale"]/(72*old["crop"][1])
    return {"chapel":coords(centre),"bend":coords(bend),"riversideGroup":coords(centre+delta(ref,"riversideGroup")*scale(ref)),
            "checks":checks,"scalesMperPx":{k:round(abs(v),5) for k,v in fits.items()},
            "rotationsDeg":{k:round(float(np.angle(v,deg=True)),2) for k,v in fits.items()},
            "curveCheck":{"tangent":round(radius*math.tan(theta/2),2),"external":round(radius*(1/math.cos(theta/2)-1),2)},
            "crossings":local,"modelBox":bounds,"stressPositions":len(stresses),
            "spacingM":[round(abs(main[u]-main[v]),1) for u,v in [("axis","upper"),("upper","lower")]],
            "oldHillM":{"nominal":round(line*nominal,1),"stairTransfer":round(line*old_scale,1),"prose":old["textLengthM"]},
            "orthoCheckM":[round(math.dist(*pair),1) for pair in zip(terrain["old"],terrain["now"])]}


def match(rows):
    older,newer = rows["old"],rows["late"]
    if ([a[0] for a in older]!=[10,11] or [a[0] for a in newer]!=list(range(151,167))
            or any(len(a)!=9 or a[5] not in ("L","R") or a[2] not in range(3)
                   or a[3] not in range(1,37) or not re.fullmatch(r"F(\?|\d+)",a[1])
                   for a in older+newer)):
        raise ValueError("Check Plate 12 / 20 denominator and tooth labels")
    sent = [a for a in older if a[2:6]==[0,29,3,"L"] and a[0] in rows["sentForDating"]]
    if len(sent)!=1 or sent[0][7:9]!=[35,14]:
        raise ValueError("Check dispatch note and Plate 17")
    candidates = [a for a in newer if a[2]==1 and a[5]=="L"]
    def centre(row):
        return np.array([4*(6*row[2]+(row[3]-1)%6),-4*((row[3]-1)//6)])
    return {"older":sent[0],"labJoin":"inferred, not on plate","youngerCandidates":[a[0] for a in candidates],
            "squares":sorted(set(a[3] for a in candidates)),
            "separationM":{str(a[0]):round(float(np.linalg.norm(centre(a)-centre(sent[0]))),1) for a in candidates},
            "youngerLabJoin":None}


def dating(rows,step):
    if [r[0] for r in rows]!=["Beta-174231","Beta-522537","Beta-608209"]:
        raise ValueError("Check three independent sample labels")
    years,curves = ages.grids(step)
    results = {}
    for name in ("IntCal13","IntCal20"):
        weights = [ages.weights(curves[name],age,sd) for _,_,age,sd in rows]
        wood,late,early = weights
        def later_than(shift):
            # An unknown wood lag shifts deposition toward smaller BP, not older.
            cdf = np.cumsum(late)-late/2
            return round(float(wood@np.interp(years-shift,years,cdf,left=0,right=1)),5)
        def within(width):
            cdf = np.r_[0,np.cumsum(late)]
            edges = np.arange(len(cdf))*step
            return round(float(wood@(np.interp(years+width,edges,cdf)-np.interp(years-width,edges,cdf))),5)
        results[name] = {"samples":{row[0]:ages.examine(years,w) for row,w in zip(rows,weights)},
                         "lateToothAfterWoodDeposit":{str(i):later_than(i) for i in (0,25,50,100,150)},
                         "withinYearsNoLag":{str(i):within(i) for i in (10,25,50)}}
    return results


def soundings(chapel):
    proj = transform(4326,3763)
    records = {}
    for key in ("near","lower"):
        data = json.loads((BASE/(key+".json")).read_bytes())
        if data["numberMatched"]!=data["numberReturned"] or data["numberReturned"]!=len(data["features"]):
            raise ValueError("Check LNEG coverage")
        matches = {}
        for f in data["features"]:
            p = f["properties"]
            xy = f["geometry"]["coordinates"]
            if f["geometry"]["type"]!="Point" or math.dist(xy,[p["m"],p["p"]])>1.e-7:
                raise ValueError("Check published LNEG axes")
            matches[str(p["idsondagem"])] = [p["denominacao"],round(math.dist(proj.TransformPoint(*xy)[:2],chapel)),xy]
        records[key] = matches
    return records


def anchors():
    tests = {"krater.pdf":["7331","Indeterminado","Sond.III-3"],"bone.pdf":["522537","608209","2520"],
             "sone.pdf":["dente solto","A1 S0 29","Beta-522537"],"study.pdf":["break in the bedrock","film records"],
             "monitor.pdf":["Quinta de Foja","11 e 27 de abril"],"geo.pdf":["7,775","5,5 e 8,5 metros"],
             "season1992.html":["14/12/1992","20/06/1993","corredor"],"season1997.html":["seis sondagens"],
             "survey.html":["levantamento topográfico","geofísica"],"ina.html":["Relatórios (-)","3263664"],
             "project.html":["3263677","3263678","3263679"],"site.html":["98/1(456)","6A/028","00118"]}
    for name,phrases in tests.items():
        path = BASE/name
        text = (subprocess.check_output(["pdftotext","-q","-layout",path,"-"],encoding="utf-8")
                if name.endswith(".pdf") else unescape(path.read_text()))
        for term in phrases:
            if term not in " ".join(text.split()):
                raise ValueError(f"{name} missing {term}")
    return tests


def build(root=None):
    data = packet(root)
    prior = json.loads((PHASE/"portugal-check.json").read_bytes())
    original = json.loads((PHASE/"portugal-design.json").read_bytes())
    dry = original["terrain"]["windows"]["ola"]
    _,c,r = prior["neck"]["east1250Widths4and8"]["20"][0]
    if data["stream"]["pts"]!=[prior["neck"]["cell"],[dry[0]+c*10+5,dry[3]-10*r-5]]:
        raise ValueError("Check prior saddle locations")
    links = reg(data["design"],data["stream"])
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"placesSha256":sha256(GEO.read_bytes()).hexdigest(),
            "priorSha256":sha256((PHASE/"portugal-check.json").read_bytes()).hexdigest(),"anchors":anchors(),
            "links":links,"inventory":match(data["inventory"]),"boreholes":soundings(links["chapel"]),
            "fine":dating(data["assays"],.25),"coarse":dating(data["assays"],1),
            "historicWater":"reported","ironAgePassage":"unknown","occupationLoss":"unknown",
            "independentTransmission":"not-established","identity":"not-supported"}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--restored",type=Path)
    args = parser.parse_args()
    output = encode(build(args.restored))+"\n"
    if args.check:
        if OUT.read_text()!=output:
            raise SystemExit("Olaia replay mismatch")
    else:
        OUT.write_text(output)
