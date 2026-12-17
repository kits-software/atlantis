"""Check commerce, reported water levels and editorial restorations in the letters dossier."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import unicodedata
from itertools import permutations

from helike_event import PHASE, ROOT, encode
from source_archive import CACHE, read_index, validate

BASE = CACHE/"epistle"
INPUT = PHASE/"epistle-inputs.json"
GEO = PHASE/"epistle-places.geojson"
OUT = PHASE/"epistle-check.json"


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="epistle" or len(data["files"])!=70:
        raise ValueError("Check file list")
    index = read_index()
    snapshots = data["catalogueSnapshots"]
    keys = ["Generalidades","Ilustraciones","Contexto","Bibliografia"]
    for row,key in zip(snapshots,keys,strict=True):
        expected = "hesperia" if key=="Generalidades" else key.lower()
        record = f"BDHesp V.04.61 (3091), {key}"
        if row["name"]!=expected+".html" or row["record"]!=record:
            raise ValueError("Check catalogue page")
        saved = (BASE/row["name"]).read_bytes()
        if sha256(saved).hexdigest()!=row["sha256"] or b"GV 02/2065-265" not in saved:
            raise ValueError("Check catalogue label")
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|png)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<100_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("epistle/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root:
                validate(root/"epistle"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
        if "extractOf" in row:
            src = data["files"][row["extractOf"]]
            if (src["bytes"]<=1048576 or row["url"]!=src["url"]
                    or not re.fullmatch(r"[1-9][0-9]*(,[1-9][0-9]*)*",row["pdfPages"])):
                raise ValueError("Check extract provenance")
    return data


def pdf(path,page=None):
    which = ["-f",str(page),"-l",str(page)] if page else []
    content = subprocess.check_output(["pdftotext","-q","-layout",*which,path,"-"],encoding="utf-8")
    return " ".join(content.split())


def greek(s):
    return "".join(c for c in unicodedata.normalize("NFD",s.casefold())
                   if unicodedata.category(c)!="Mn")


def anchors():
    # Keep lacunae as barriers: deleting them could manufacture a continuous word.
    pages = [greek(pdf(BASE/"letter.pdf",n)) for n in (1,2,6,7)]
    if not re.search(r"βασπεδ\s*\[\s*\.{3}\]π\[λοιον",pages[1]):
        raise ValueError("Ship restoration changed")
    tests = [("Saiganthe",0,"ἐν Σαιγάνθηι ἔσηι"),("EmporitansDative",0,"μππορίταισιν"),
             ("tow",1,"ἔλξει ἐς δ["),("EmporitansGenitive",2,"Ἐμποριτέων"),
             ("river",3,"ἐν τῶι ποταμῶι"),("moor",3,"τἀκάτια104 ὀρμίζεται")]
    for name,i,phrase in tests:
        if greek(phrase) not in pages[i]:
            raise ValueError("Check reading "+name)
    if "πλοιον" in re.sub(r"\[[^][]*\]","|",pages[1]):
        raise ValueError("Review possible whole ship word")
    other = {"archive.pdf":["S-18-26/GV 02/2065-265","GV 02/2057","24/1/2018"],
             "record.pdf":["RS 18.031","DO 4775","KTU 2.38"],
             "chart.pdf":["9,30 m","8,30 m","+1,75 m","685-885 cal."],
             "ceramics.pdf":["n-1090/1033, n-1095 y n-1086","84%, 75% y 72%"]}
    for filename,terms in other.items():
        sheet = pdf(BASE/filename)
        for t in terms:
            if t not in sheet:
                raise ValueError("Check "+filename+": "+t)
    return {"fragmentChecks":[k for k,_,_ in tests],"shipNoun":"restored after pi",
            "normalizedAccentsAndSubdots":True,"catalogue":other,"missingText":"not searchable evidence"}


def bars(raster,cut=672,quorum=4):
    # Read the native image, not a rescaled page. Ignore the lower axis stroke.
    if raster.shape!=(3,1164,766):
        raise ValueError("Check chart dimensions")
    dark = raster.sum(axis=0)<cut
    result = []
    for i in range(10):
        row = []
        for j in range(7):
            x = round(90+61.85*i+7*j)
            hits = (dark[646:1042,x-2:x+3].sum(axis=1)>=quorum).nonzero()[0]
            row.append(396-int(hits[0]) if len(hits) else 0)
        result.append(row)
    return result


def invert(n,heights):
    if n<=0 or len(heights)!=7 or not all(0<=h<=403 for h in heights):
        raise ValueError("Check column height or denominator")
    nearest = [round(n*h/403) for h in heights]
    residual = max(abs(h-403*c/n) for c,h in zip(nearest,heights))
    return {"pixels":heights,"nearest":nearest,"sum":sum(nearest),"n":n,
            "maxResidualPx":round(residual,3),"compatible":sum(nearest)==n and residual<1.6}


def chart(data):
    from osgeo import gdal
    gdal.UseExceptions()
    source = gdal.Open(str(BASE/"pots-001.png"))
    raster = source.ReadAsArray()
    contexts = data["contexts"]
    if (len(contexts)!=10 or len({c["id"] for c in contexts})!=10 or len(data["categories"])!=7
            or any(c["domestic"]+c["transport"]!=c["total"] for c in contexts)):
        raise ValueError("Check fig. 5")
    def read(cut,q):
        return {c["id"]:invert(c["transport"],row)
                for c,row in zip(contexts,bars(raster,cut,q),strict=True)}
    rows = read(672,4)
    stress = {}
    for cut in (648,672,696):
        for q in (3,4,5):
            alt = read(cut,q)
            stress[f"{cut}/{q}"] = [k for k,r in rows.items() if r["nearest"]!=alt[k]["nearest"]]
    prose = data["proseP90"]
    nearest = {k:round(100*rows[k]["nearest"][0]/rows[k]["n"]) for k in prose}
    candidates = [dict(zip(prose,order)) for order in permutations(prose.values())
                  if dict(zip(prose,order))==nearest]
    possible = {k:[i for i in range(rows[k]["n"]+1) if round(100*i/rows[k]["n"])==v]
                for k,v in prose.items()}
    return {"series":rows,"changedRoundedRowsByThresholdQuorum":stress,"roundedFig9b":nearest,
            "assignmentsMatchingReadout":candidates,"proseCompatibleIntegers":possible,
            "rawCountsAvailable":False,"provenanceOfPunicRims":"unknown"}


def water(data):
    core = data["berre"]
    out = {}
    for name in ("shell","sediment"):
        (lower,a,u),(upper,b,v) = core[name]
        if not lower<upper<core["unsampled"][0]<core["unsampled"][1]<0 or min(a,u,b,v)<=0:
            raise ValueError("Check levels and age fields")
        out[name] = {"riseCm":round(100*(upper-lower)),"upperOlderByCalYears":b-a,
                     "gapBetweenQuotedRanges":(b-v)-(a+u)}
    rock = data["empuries"]
    return {"SC03":out,"unobservedMetres":core["unsampled"][1]-core["unsampled"][0],
            "rockVsModernMSL":[round(rock["elevation"]-x,2) for x in rock["rock"]],
            "navigableDepth":"unknown","lossDate":"unknown"}


def build(root=None):
    data = packet(root)
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"placesSha256":sha256(GEO.read_bytes()).hexdigest(),
            "anchors":anchors(),"chart":chart(data),"water":water(data),
            "saiganthe":"unresolved","namedLoss":"not-established","identity":"not-supported"}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--restored",type=Path)
    args = parser.parse_args()
    output = encode(build(args.restored))+"\n"
    if args.check:
        if OUT.read_text()!=output:
            raise SystemExit("Maritime letters replay mismatch")
    else:
        OUT.write_text(output)
