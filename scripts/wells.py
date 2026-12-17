"""Check the Gades water accounts, two tide tables and six carbon determinations."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import math
import unicodedata

from xml.etree import ElementTree as ET

import wells_ages as ages
import wells_tides as tides
import cadiz_heights as relief
from helike_event import PHASE, ROOT, encode
from source_archive import CACHE, read_index, validate

BASE = CACHE/"wells"
INPUT = PHASE/"wells-inputs.json"
GEO = PHASE/"wells-places.geojson"
OUT = PHASE/"wells-check.json"


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="wells" or len(data["files"])!=78:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|json|xml|png)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<100_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("wells/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root:
                validate(root/"wells"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
    if root:
        for name in ("gades/arteaga-2001-aaa.pdf","gades/arteaga-2001-rampas.pdf","gades/cadizbase.png","cartare/soares.pdf","gades/saez-2025.pdf"):
            validate(root/name,index[name])
        verify_xml(root/"wells/greek.xml")
    design = sha256((PHASE/"wells-design.json").read_bytes()).hexdigest()
    if data["designSha256"]!=design or data["sigmaBP"]!=30:
        raise ValueError("Check design and lab errors")
    return data


def pdf(path,page=None):
    which = ["-f",str(page),"-l",str(page)] if page else []
    content = subprocess.check_output(["pdftotext","-q","-layout",*which,path,"-"],encoding="utf-8")
    return " ".join(unicodedata.normalize("NFKC",content).split())



def verify_xml(path):
    book = ET.parse(path).find(".//{*}div[@subtype='book'][@n='3']")
    chapter = book.find("./{*}div[@subtype='chapter'][@n='5']")
    for n,terms in {7:["κρήνην","πότιμον","δύο","φρέατα","νύκτωρ","ἀντιπαθεῖν"],
                    8:["ἰσάκις","λειψυδρίαν"],9:["δέκα πήχεις","πανσέληνόν"]}.items():
        node=chapter.find(f"./{{*}}div[@subtype='section'][@n='{n}']")
        words=" ".join("".join(node.itertext()).split())
        for term in terms:
            if term not in words:
                raise ValueError(f"Check 3.5.{n} {term}")


def anchors():
    tests=[
        ("trial",2,["FER 239","FER 240","19 perforaciones"]),
        ("challenge",2,["Candelaria","factoría","Cómico"]),
        ("water",1,["Horca de los Franceses","Sebastián"]),
        ("water",3,["Xara","San Francisco"]),
        ("water",4,["manantiales","menguando cuando mengua"]),
        ("water",6,["yo he bebido de dos","Harnao","Caleta de Santa Catalina"]),
        ("memoir",2,["Retamar","Urrutia"]),("ground",1,["10 y 15 cm","Bahía-Caleta"]),
        ("collection",1,["33 pozos","en 24","otros 5","4 en firme natural"]),
        ("collection",3,["diez eventos","SMM/83/P-1"]),
        ("field",1,["Pozo 3:","Pozo 4:","3 ́50"]),
        ("bone",1,["CAJA 21","P.3/UE 508/6","P.3/UE 508/7"]),
        ("units",2,["cuatro niveles","arena castaña","diez niveles"]),
        ("pavement",2,["1 2,50 m","3,30 m","9,20 m"]),
        ("lubet",5,["6.50","cinco perforaciones","ostionera"]),
        ("east",2,["37-39","San Juan","escalera"]),
        ("channel",3,["0.97 m","M2"]),("equation",1,["Jacob","(3-4)"]),
        ("workshop",1,["12:00 Lisa Feist","of 2021"]),("mem",2,["335","Cerro","fluvial y marino"]),
        ("cadiz0",1,["3,668","5,595"]),("petri0",1,["2,733","4,513"])]
    for name,p,keys in tests:
        content=pdf(BASE/(name+".pdf"),p)
        for k in keys:
            if k not in content:
                raise ValueError(f"Check {name} {p}: {k!r}")
    return len(tests)


def timing():
    days=tides.phase_days(BASE)
    runs={k:tides.station_check(BASE,k,days) for k in tides.STATIONS}
    vals={}
    for k,row in runs.items():
        phases=row.pop("lunarWindows")
        row["lunarMidnights"]={name:["".join(s[0].upper() for s in r["midnights"]) for r in series]
                               for name,series in phases.items()}
        for hour in row["clockHours"].values():
            assert sum(hour["phase"].values())==365
    vals["midnightAgreement"]=dict(Counter("missing" if "M" in (a,b) else "match" if a==b else "differ"
        for a,b in zip(runs["petri"]["midnight"],runs["cadiz"]["midnight"],strict=True)))
    return {**vals,"stations":runs,"moonDates":{k:[(tides.START+tides.dt.timedelta(days=i)).isoformat() for i in v]
                                              for k,v in days.items()},
            "phaseKey":"E ebb, F flood, T exact turn, M missing, sequence starts 1 January UTC plus solar offset",
            "pureM2":{"amplitudeCm":97,"periodH":12.42,"halfPeriodH":6.21,"amplitudeRatio":round(math.exp(-math.pi),7),
                      "swingCm":round(194*math.exp(-math.pi),3)}}


def surface():
    z=relief.grid()
    import numpy as np
    y,x=np.indices(z.shape)*5+2.5
    output={}
    for label,u,v,depth in [("abreu",1525,974,12.5),("lubet",792,927,3.5)]:
        e,n=relief.xy(u,v)
        radii={}
        for radius in (10,20,40):
            vals=z[(x-(e-relief.BBOX[0]))**2+(y-(relief.BBOX[3]-n))**2<=radius**2]
            radii[str(radius)]={"n":len(vals),"surfaceMetres":[int(vals.min()),float(np.median(vals)),int(vals.max())],
                               "medianMinusDepth":float(np.median(vals))-depth}
        output[label]={"depthBelowGround":depth,"pixel":[u,v],"comparisonOnly":radii}
    return output


def build(root=None):
    data=packet(root)
    fine=ages.run(data["assays"],.25)
    annual=ages.run(data["assays"],1.)
    drift=max([abs(v["pre347"]-annual["air"][curve][k]["pre347"])
               for curve,group in fine["air"].items() for k,v in group.items()]
              +[abs(f["pre347ByLabAge"][key]-a["pre347ByLabAge"][key])
                for f,a in zip(fine["marineStress"],annual["marineStress"],strict=True)
                for key in f["pre347ByLabAge"]])
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"placesSha256":sha256(GEO.read_bytes()).hexdigest(),
            "anchors":anchors(),"timing":timing(),"dates":fine,"maxAnnualDifference":round(drift,7),
            "relief":surface(),"harbourPassage":"unknown","wellAssociation":"unknown","identity":"not-supported"}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--restored",type=Path)
    args = parser.parse_args()
    output = encode(build(args.restored))+"\n"
    if args.check:
        if OUT.read_text()!=output:
            raise SystemExit("Gades wells replay mismatch")
    else:
        OUT.write_text(output)
