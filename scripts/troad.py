"""Check Trojan spring groups, the proposed haulway, and the late reading of Plato."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from math import asin, cos, radians, sin, sqrt
from html import unescape

from helike_event import PHASE, ROOT, encode
import kerne_text as k
from source_archive import CACHE, read_index, validate

BASE = CACHE/"troad"
INPUT = PHASE/"troad-inputs.json"
GEO = PHASE/"troad-places.geojson"
OUT = PHASE/"troad-check.json"


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="troad" or len(data["files"])!=48:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|jpg)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<100_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("troad/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root:
                validate(root/"troad"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
        if "extractOf" in row:
            src = data["files"][row["extractOf"]]
            if (src["bytes"]<=1048576 or row["url"]!=src["url"]
                    or not re.fullmatch(r"[1-9][0-9]*(,[1-9][0-9]*)*",row["pdfPages"])):
                raise ValueError("Check extract provenance")
    if len(set(data["archiveReferences"]))!=5:
        raise ValueError("Check secondary corpus pins")
    for path in data["archiveReferences"]:
        spec = index[path]
        if root:
            validate(root/path,spec)
    return data


def pdf(path,page=None):
    which = ["-f",str(page),"-l",str(page)] if page else []
    content = subprocess.check_output(["pdftotext","-q","-layout",*which,path,"-"],encoding="utf-8")
    return " ".join(content.split())


def check_sources():
    extracts = {"degrees.pdf":["10 février 1787","thermomètre de Réaumur","vingt-deuxième degré","perdue dans les papiers"],
                "clark.pdf":["Kirk Geuse","rose to 62","rose as before, to 62"],
                "field.pdf":["17?4","21°1 Lufttemperatur"],
                "hot.pdf":["63,1","59,5","69,5","68,9"],"spring.pdf":["Kırkgöz Kaynakları 128 20"],
                "model.pdf":["150 meters","300 meters","13.7 meters","dry slipway","Homer, Ilias 14.32"]}
    for filename,terms in extracts.items():
        text = pdf(BASE/filename)
        for t in terms:
            if t not in text:
                raise ValueError(f"Check extract {filename}: {t}")
    return extracts


def reception():
    readings = {
        "eulo.html":["ὁ ἐν Φαίδωνι Σωκράτης καὶ ὅτι τῇ ἡμετέρᾳ","ἐν τῇ ἔξω θαλάττῃ νῆσον καὶ ἤπειρον",
                     "ἐν κοίλῳ φησὶν οἰκεῖν","ἐπὶ τῶν Φαιάκων καὶ ἐπὶ τοῦ τείχους",
                     "οὐ γὰρ πέπλασται","πηλός οὗ καὶ ὁ ἐν τῷ Φαίδωνι μέμνηται Σωκράτης"],
        "dam1.html":["ἡ γῆ δηλοῖ μὲν καὶ ὁ Τίμαιος","Ἀτλαντίδα νῆσον μείζω γενέσθαι","Λιβύης τε καὶ Εὐρώπης",
                     "ἡ Ἀτλαντὶς νῆσος ἔξω τῆς οἰκουμένης"],
        "dam2.html":["ἡ ἱστορία τῆς Ἀτλαντίδος νήσου","τὴν καθʼ ἡμᾶς οἰκουμένην"]}
    return {f:k.check(unescape(re.sub("<[^>]+>"," ",(BASE/f).read_text())),keys) for f,keys in readings.items()}


def spread(ranges):
    available = [r for r in ranges if r is not None]
    if len(available)<2 or any(len(r)!=2 or not 0<r[0]<=r[1]<100 for r in available):
        raise ValueError("Check discharge temperature ranges")
    lo = max(0,max(a for a,b in available)-min(b for a,b in available))
    hi = max(b for a,b in available)-min(a for a,b in available)
    return [round(lo,2),round(hi,2)]


def water(data):
    history = data["historical"]
    first,second,third = (history[k] for k in ("feb1787","mar1801","apr1879"))
    if (first["scale"],second["scale"],third["scale"])!=("Réaumur","Fahrenheit","Celsius"):
        raise ValueError("Review thermometer scales")
    shifted = {"1787":[round(x*1.25,2) for x in first["water"]],
               "1801":[round((x-32)*5/9,2) for x in second["water"]],"1879":third["water"]}
    rows = data["crosswalk"]["rows"]
    local = [rows[k] for k in ("R16","QET","QEE")]
    if [r[0] for r in local]!=["I.4","I.5","I.6"] or any(len(r)!=5 for r in local):
        raise ValueError("Check Ilion outlet grouping")
    months = {}
    for i,month in enumerate(data["crosswalk"]["dates"],1):
        intervals = [r[i] for r in local]
        months[month] = {"dry":intervals.count(None),"envelopeC":spread(intervals)}
    relative = history["jan1815"]
    if relative["air"] is not None or relative["scale"]!="Réaumur":
        raise ValueError("Check missing air measurements")
    warm,cold = relative["relative"]
    possible = [round(1.25*(warm[0]-cold[1]),3),round(1.25*(warm[1]-cold[0]),3)]
    ctrl = [t for key in ["K2","K3"] for t in data["positive"][key]]
    return {"pinarC":shifted,"spreadsC":{k:round(max(v)-min(v),2) for k,v in shifted.items()},
            "conditional1815SameAirDeltaC":possible,"absolute1815C":None,
            "virchowAirDisagreementC":round(abs(third["airTable"]-third["airProse"]),2),
            "ilion":months,"regionalPositiveC":[min(ctrl),max(ctrl)],"ancientTemperatures":"unknown"}


def canal(kesik):
    rock,high = kesik["rockM"],kesik["reportedHighM"]
    # Stress-test a lower interpretation, not a second subtraction from a bedrock contact.
    low = high-max(kesik["colluviumM"])
    if not 0<low<rock<=high or kesik["horizontalApproachM"]<=0:
        raise ValueError("Check vertical references")
    ridge = {}
    for case,z in (("reportedRock",rock),("reportedHigh",high),("lowerStressOnly",low)):
        ridge[case] = {"heightM":z,"clearanceAboveWaterM":[round(z-h,2) for h in kesik["relativeSeaSensitivityM"]],
                       "meanGradePercentIf150m":round(100*z/kesik["horizontalApproachM"],2)}
    lower,upper = kesik["core201"]
    if lower["depthCm"]<=upper["depthCm"] or kesik["calendarAges"] is not None:
        raise ValueError("Check sampled depths and age resolution")
    return {"cut":ridge,"depthDifferenceCm":lower["depthCm"]-upper["depthCm"],
            "nominalDifferenceBP":lower["roundedBP"]-upper["roundedBP"],
            "datedObstruction":False,"haulwayDemonstrated":False}


def distances():
    places = {f["id"]:f["geometry"]["coordinates"] for f in json.loads(GEO.read_bytes())["features"]}
    if len(places)!=6 or any(not 25<x<27 or not 39<y<41 for x,y in places.values()):
        raise ValueError("Check Troad map")
    a,b = map(radians,places.pop("troy"))
    result = {}
    for name,p in places.items():
        x,y = map(radians,p)
        h = sin((y-b)/2)**2+cos(y)*cos(b)*sin((x-a)/2)**2
        result[name] = round(12742.0176*asin(sqrt(h)),2)
    return result


def build(root=None):
    data = packet(root)
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"placesSha256":sha256(GEO.read_bytes()).hexdigest(),
            "greekSha256":sha256((PHASE/"troad-greek.json").read_bytes()).hexdigest(),
            "sourceAnchors":check_sources(),"lateReadings":reception(),"water":water(data),
            "ridge":canal(data["kesik"]),"modernReferenceDistanceKm":distances(),
            "borrowing":"unknown","independentAccount":"not-established","identity":"not-supported"}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--restored",type=Path)
    args = parser.parse_args()
    output = encode(build(args.restored))+"\n"
    if args.check:
        if OUT.read_text()!=output:
            raise SystemExit("Troad replay mismatch")
    else:
        OUT.write_text(output)
