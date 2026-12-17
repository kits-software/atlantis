"""Reconcile lagoon cores, published ages, road interpretations and a blind river comparison."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from math import hypot

import numpy as np
import wells_ages as ages
import motya_map as mapping
from html import unescape

from helike_event import PHASE, ROOT, encode
import kerne_text as k
from source_archive import CACHE, read_index, validate

BASE = CACHE/"motya"
INPUT = PHASE/"motya-inputs.json"
GEO = PHASE/"motya-places.geojson"
OUT = PHASE/"motya-check.json"


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="motya" or len(data["files"])!=65:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|png|tif|txt|json)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<100_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("motya/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root:
                validate(root/"motya"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
        if "extractOf" in row:
            src = data["files"][row["extractOf"]]
            if (src["bytes"]<=1048576 or row["url"]!=src["url"]
                    or not re.fullmatch(r"[1-9][0-9]*(,[1-9][0-9]*)*",row["pdfPages"])):
                raise ValueError("Check extract provenance")
    return data


def draw():
    raw = (PHASE/"discovery-003-pool.json").read_bytes()
    pool = json.loads(raw)
    receipt = json.loads((PHASE/"discovery-003-draw.json").read_bytes())
    if (len(pool["eligible"])!=len(set(pool["eligible"])) or len(pool["eligible"])!=8
            or receipt["poolSha256"]!=sha256(raw).hexdigest() or pool["seedRule"]!=receipt["method"]
            or not re.fullmatch("[0-9a-f]{16}",receipt["seed"])):
        raise ValueError("Check draw and frozen pool")
    n = int(receipt["seed"],16)%8
    if n!=receipt["index"] or pool["eligible"][n]!=receipt["selected"] or n!=7:
        raise ValueError("Check draw")
    return receipt


def rates(table):
    rows = table["samples"]
    stations = {n:recovery for n,*_,recovery in table["stations"]}
    if (len(rows)!=8 or len({r[1] for r in rows})!=8 or len({r[0] for r in rows})!=8
            or len(stations)!=12 or set(stations)-{r[0] for r in rows}!={0,6,9,11}):
        raise ValueError("Check dated core selection")
    result = {}
    for n,code,material,lo,hi,bp,sd,v in rows:
        if not (0<lo<hi<=stations[n] and 0<sd<bp<10000 and 0<v<10
                and re.fullmatch("OZE[0-9]{3}",code) and material.startswith(("Plant","Shell"))):
            raise ValueError("Invalid reported age or depth")
        implied = v*bp/100
        out = {"lab":code,"nominalCm":round(implied,3),"withinSample":lo<=implied<=hi,
               "midpointCmPerCentury":round(50*(lo+hi)/bp,4),"midpointCm":(lo+hi)/2,
               "retainedInClustering":n not in table["excludedFromClustering"]}
        if n==10:
            out["proseImpliedCm"] = round(v*table["st10ProseBP"]/100,3)
        if str(n) in table["boundariesCm"]:
            out["boundaries"] = [{"cm":z,"fromRate":round(100*z/v,1),
                                  "fromMidpoint":round(2*z*bp/(lo+hi),1),
                                  "fromSampleLimits":[round(z*bp/h,1) for h in (hi,lo)]}
                                 for z in table["boundariesCm"][str(n)]]
        result[str(n)] = out
    return result


def calibrate(data,step):
    years,curves = ages.grids(step)
    cfg = data["calibration"]
    dated = data["fossil"]["samples"]
    collection,age,sd = cfg["knownAge"]
    centre,err = (float(np.interp(1950-collection,years,a)) for a in curves["Marine20"])
    ref = {"baseline":round(centre,2),"curveSD":round(err,2),"difference":round(age-centre,2),
           "quadratureIfIndependent":round(hypot(sd,err),2)}
    sea = dict(cfg["scenarios"],regionalWide=[-88,round(hypot(sd,err))])
    marks = [ages.o._older_than_cutoff(y) for y in data["fossil"]["historical"]["comparisonYearsBCE"]]
    result = {}
    for n,code,material,lo,hi,bp,sigma,_ in dated:
        assert n in {1,2,3,7,8,10,12,13}
        name = "IntCal20" if n==1 else "Marine20"
        scenarios = {"plantOnly":[0,0]} if n==1 else sea
        dist = {}
        for label,(offset,spread) in scenarios.items():
            w = ages.weights(curves[name],bp-offset,hypot(sigma,spread))
            # Mid-cell CDF interpolation avoids a discretization shift in the median.
            qs = np.interp([.025,.5,.975],np.cumsum(w)-w/2,years)
            p,q = [float((w*np.clip((years-a)/step+.5,0,1)).sum()) for a in marks]
            dist[label] = {"qCalBP":[round(float(v),1) for v in qs],"older397":round(p,7),
                           "betweenCutoffs":round(q-p,7),"older347":round(q,7)}
            if label=="regional" and n in (8,12):
                # Required net accumulation, not an age model. No mixing or hiatus.
                oldest = marks[0]
                dz = [z-(lo+hi)/2 for z in data["fossil"]["boundariesCm"][str(n)]]
                dist[label]["to397cmPerCentury"] = [round(100*t/(oldest-qs[1]),3) for t in dz]
                dist[label]["upperCmPerCentury"] = round(50*(lo+hi)/(qs[1]+48.5),3)
        result[code] = dist
    return ref,result


def sources():
    def pdf(n):
        txt = subprocess.check_output(["pdftotext","-layout","-q",BASE/(n+".pdf"),"-"],encoding="utf-8")
        return " ".join(txt.split())
    anchors = {"sop":["1715","7-8 alla sommità","150 m"],"section":["353-55 a.C","386-204 a.C","404 269"],
                "channel":["128 cm","118 cm","191 cm","14C-Datierung"],
               "temple":["create a dry dock","0.8m","1.5m"],"after":["30% of collected sherds","Period IVB-C"],
               "siani":["Ly 6863","Sicily 1900 525 50"],"whit":["fifteen hundred metres"]}
    for n,terms in anchors.items():
        text = pdf(n)
        if any(t not in text for t in terms) or (n=="section" and text.count("404 269")!=2):
            raise ValueError("Check page anchors: "+n)
    for n,terms in {"coin":["HCR42702","Motya","400 BC","397 BC","0.67"],
                    "west24":["M2024-07","M2024-02","Imbarcadero"],
                    "dive2019":["Planum 3","7 x 8 x 15 cm","C14 Datierung"],
                    "ig18":["394/3","Dionysios","Leptines"],
                    "siege":["six stades off Sicily","narrow artificial causeway","hauled his vessels over the land"]}.items():
        text = " ".join(unescape(re.sub("<[^>]+>"," ",(BASE/(n+".html")).read_text())).split())
        for t in terms:
            if t not in text:
                raise ValueError("Check source: "+t)
    greek = {}
    for n,terms in {"phil":["Μοτύη","Φίλιστος δὲ φρούριον","παραθαλάττιον","Μοτύλαι","περὶ τὴν Μοτύην"],
                    "polg":["τὸ στόμα τοῦ λιμένος","ὁμαλὸς καὶ πηλώδης","εὖρος εἴκοσι στάδια"]}.items():
        greek[n] = k.check(unescape(re.sub("<[^>]+>"," ",(BASE/(n+".html")).read_text())),terms)
    return {"pdf":anchors,"greek":greek}


def passage(inputs):
    data = inputs["channel"]
    h = inputs["fossil"]["historical"]
    if data["yearsAssumed"]!=2500 or data["roadCoverCm"]!=h["reportedCoverCm"]:
        raise ValueError("Check scenario assumptions")
    experiment = {}
    for key in ("west","east"):
        tr = data[key]
        if (len(tr["code"])!=9 or len(tr["mmPerYear"])!=9 or len(tr["water"])!=9
                or min(tr["water"])<=0 or not all(0<r<1 for r in tr["mmPerYear"])):
            raise ValueError("Check profile arrays")
        # Undo the authors' assumed duration. A matching sum can diagnose a typo, not date sediment.
        sums = [round(w+r*data["yearsAssumed"]/10,2) for w,r in zip(tr["water"],tr["mmPerYear"],strict=True)]
        gross,rise,result = tr["printed"]
        experiment[key] = {"waterPlusAccumulationCm":sums,
                           "printedMinusArithmetic":result-(gross-rise),
                           "matchingColumns0":[i for i,t in enumerate(sums) if t==rise+result],
                           "printedInputPresent":gross in sums,
                           "netDepthByRiseCm":[round(sums[3]-a,2) for a in data["seaRiseCm"]]}
    tower = data["eastTower"]
    return {"profiles":experiment,"printedRateMmYr":round(10*tower["baseDepthCm"]/tower["reportedYears"],3),
            "alternativeRateMmYr":round(10*tower["baseDepthCm"]/data["yearsAssumed"],3),
            "capDepthCm":[tower["baseDepthCm"]-c for c in tower["hypotheticalPavingCm"]],
            "trenchDepthCm":[data["grossDepthCm"]-a for a in data["seaRiseCm"]],
            "roadHeightRelativeToHypotheticalWaterCm":{str(t):[t-d for d in data["roadCoverCm"]]
                                                        for t in data["seaRiseCm"]},
            "surveyDatumMatched":False,"navigableRouteIdentified":False}


def build(root=None):
    data = packet(root)
    rows = rates(data["fossil"])
    ref,fine = calibrate(data,.25)
    _,annual = calibrate(data,1.)
    drift = max(abs(d[key]-annual[code][name][key]) for code,cases in fine.items()
                for name,d in cases.items() for key in ["older397","betweenCutoffs","older347"])
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"placesSha256":sha256(GEO.read_bytes()).hexdigest(),
            "waterways":passage(data),
            "draw":draw(),"sources":sources(),"rates":rows,"offsetCheck":ref,"conditionalAges":fine,
            "maxAnnualGridDrift":round(drift,7),"satellite":mapping.scenes(data,BASE,root),
            "mapCheck":mapping.sebou(data["sebou"]),"eventIdentified":False,
            "datedHarbourLoss":"unknown","independentTransmission":"not-established","identity":"not-supported"}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--restored",type=Path)
    args = parser.parse_args()
    output = encode(build(args.restored))+"\n"
    if args.check:
        if OUT.read_text()!=output:
            raise SystemExit("Motya replay mismatch")
    else:
        OUT.write_text(output)
