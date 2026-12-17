"""Track Guadalete dates through four publications and a public map snapshot."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import asin, cos, hypot, radians, sin, sqrt
from pathlib import Path
import re
import subprocess

from xml.etree import ElementTree as ET

import atlas_offsets as o

from euboea import plain, STRABO, check_xml
from helike_event import PHASE, ROOT, encode
import kerne_text as k
from source_archive import CACHE, read_index, validate

BASE = CACHE/"guadalete"
INPUT = PHASE/"guadalete-inputs.json"
GEO = PHASE/"guadalete-places.geojson"
OUT = PHASE/"guadalete-check.json"


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="guadalete" or len(data["files"])!=46:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|json)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<100_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("guadalete/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root:
                validate(root/"guadalete"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
    return data


def pdf(path,page=None):
    which = ["-f",str(page),"-l",str(page)] if page else []
    content = subprocess.check_output(["pdftotext","-q","-layout",*which,path,"-"],encoding="utf-8")
    return " ".join(content.split())


def records(data):
    rows = data["rows"]
    if len(rows)!=29 or len({r[0] for r in rows})!=29 or len({r[1] for r in rows})!=29:
        raise ValueError("Check snapshot record count and identifiers")
    for row in rows:
        key,idx,lon,lat,age,sd,cal,err,level,rsl,kind,material = row
        if not (re.fullmatch(r"(PSM1\d{2}_C?\d+|S\d+_a\d+)",key) and int(idx)>0
                and -6.4<float(lon)<-6 and 36.3<float(lat)<36.7 and 0<int(sd)<int(age)
                and min(int(cal),int(err))>0 and -40<float(level)<1 and kind and material):
            raise ValueError("Check site or named measurement "+key)
    return {r[0]:r for r in rows}


def compare(data,first=None,second=None,third=None):
    if first is None:
        first = pdf(BASE/"thesis-pages.pdf")
        second = pdf(BASE/"dabrio-clip.pdf",3)
        third = pdf(BASE/"lario.pdf",3)
    raw = re.findall(r"PSM(\d{3}/C?[\dO]+) Guadalete (GX-\d+) ([\d.,]+) (\d+) (\d+) (\d+)",third)
    if len(raw)!=20 or len({r[1] for r in raw})!=20:
        raise ValueError("Check Lario (2002) Table 1 coverage")
    snap = records(data)
    unmatched,matched = [],{}
    for alias,lab,depth,age,error,calendar in raw:
        key = "PSM"+alias.replace("/","_").replace("O","0")
        def select(text,pattern):
            hits = re.findall(lab+pattern,text)
            if len(hits)!=1:
                raise ValueError("Check unique lab ID "+lab)
            return hits[0]
        a,b,c,d,old = map(int,select(first,r" (\d+) (\d+) (\d+) (\d+) (\d+)"))
        f,g,h,mat,level = select(second,r"(?: c)? (\d+) (\d+) ([0-9,]+) -? ?[0-9.]+ (shell|p!ant debris|plant debris|peat) ([0-9.]+)")
        if (a,b)!=(int(age),int(error)) or (c,d,old)!=(int(f),int(g),int(h.replace(",",""))):
            raise ValueError("Inconsistent original ages "+key)
        if key not in snap:
            unmatched.append(key)
            continue
        row = snap[key]
        kind = mat.replace("!","l")
        if kind not in row[-1]:
            raise ValueError("Changed material "+key)
        x,y = int(row[4]),int(row[5])
        matched[key]={"lab":lab,"material":kind,"depthDabrioLario":[float(level),float(depth.replace(",","."))],
                      "raw":[a,b],"printed":[c,d],"database":[x,y],"difference":[x-c,y-d],
                      "calPoints":[old,int(calendar),int(row[6])]}
    if set(matched)!={n for n in snap if n.startswith("PSM")} or len(matched)!=16:
        raise ValueError("Check alias or incomplete coverage")
    shift = [k for k,r in matched.items() if r["difference"]==[-440,85]]
    unchanged = [k for k,r in matched.items() if r["difference"]==[0,0]]
    shells = [k for k,r in matched.items() if r["material"]=="shell"]
    if any((v["raw"][0]-v["printed"][0])!=(440 if k in shells else 0) for k,v in matched.items()):
        raise ValueError("Inspect first correction by material")
    return {"bySample":matched,"unmatched":unmatched,"shift":shift,"unchanged":unchanged,
            "shellCount":len(shells),"shiftedShells":len(set(shells)&set(shift)),
            "shiftedOther":len(set(shift)-set(shells)),"allMaterialCount":len(raw)}


def marine(age,sd,curve,scenario,fine=False):
    a = o.c.calibrate(curve,scenario,1,age,sd)
    dist = o.c.calibrate(curve,scenario,.25,age,sd) if fine else a
    spans,mass = dist.hpd(o.c.HPD_LEVEL)
    cutoff = o._older_than_cutoff(347)
    test = dist.interval_mass(cutoff,55000)
    assert abs(test-a.interval_mass(cutoff,55000))<.0001 and mass>=o.c.HPD_LEVEL
    lo,hi = spans[0][0],spans[-1][-1]
    return {"input":[age,sd],"step":dist.step,"intervalsCalBP":spans,"signed":o.g._hpd_signed_years(spans),
            "outerCenterAndHalfWidth":[(lo+hi)/2,(hi-lo)/2],"before347BCE":float(f"{test:.7g}")}


def calibrations(data,comparison):
    curves,pins = o._curves(o.c.CACHE)
    carry = o.c.SCENARIOS[-1]
    assert (carry.curve,carry.delta_r,carry.sigma_delta_r)==("Marine20",-108,31)
    primary = "PSM108_6"
    snap = records(data)
    tests = {}
    for key in data["controls"]:
        row = comparison["bySample"][key]
        if row["material"]!="shell":
            raise ValueError("Do not apply marine scenario to "+key)
        ref = list(map(int,snap[key][6:8]))
        scenarios = {tag:marine(*row[tag],curves["Marine20"],carry,key==primary)
                     for tag in ("raw","printed","database")}
        residuals = {tag:[x-y for x,y in zip(run["outerCenterAndHalfWidth"],ref,strict=True)]
                     for tag,run in scenarios.items()}
        tests[key]={"mapCenterHalfWidth":ref,"diagnostics":scenarios,"differences":residuals}
    r = comparison["bySample"][primary]
    alternatives = [o.c.Scenario("zero","Marine20",0,0,"Global reference"),*o.c.SCENARIOS[2:5]]
    return {"curves":pins,"mapReplay":tests,"appliedDeltaR":[-108,31],
            "conditional":"No correction selected. Flat calendar prior. Carbon formation, not event or deposition.",
            "legacyAtmosphericCheck":marine(*r["printed"],curves["IntCal20"],o.TERRESTRIAL),
            "rawSensitivity":{s.id:{"dR":[s.delta_r,s.sigma_delta_r],"basis":s.basis,
                                   "result":marine(*r["raw"],curves["Marine20"],s,True)} for s in alternatives}}


def originals(root,data,crosswalk):
    validate(root/STRABO,read_index()[STRABO])
    base = root/"guadalete"
    snapshot = json.loads((base/"data.json").read_bytes())
    selection = []
    for feature in snapshot["features"]:
        prop = feature["properties"]
        if prop["Longitude"].startswith("-6") and re.match("PSM|S[0-9]+_a",prop["Unique_sample_ID"]):
            if feature["geometry"]["coordinates"]!=[prop["Longitude"],prop["Latitude"]]:
                raise ValueError("Check geometry")
            selection.append([prop[k] for k in data["columns"]])
    if selection!=data["rows"] or len(snapshot["features"])!=604:
        raise ValueError("Recheck frozen map selection")
    if crosswalk!=compare(data,pdf(base/"thesis.pdf",186),pdf(base/"dabrio.pdf",10),pdf(BASE/"lario.pdf",3)):
        raise ValueError("Original and clipped tables disagree")
    return {"mapEntries":604,"mapSha256":data["files"]["data.json"]["sha256"],
            "publicationCheck":check_xml(root/STRABO,{"3.1.9":["μενεσθεωσ καλουμενοσ λιμην","ασταν",
              "εκβολαι του βαιτιοσ","ενταυθα δε που και το μαντειον του μενεσθεωσ","καιπιωνοσ"]})["sections"],
            "straboHash":read_index()[STRABO][1]}


def readings():
    edition = CACHE/"syracuse/data/tlg0059/tlg032/tlg0059.tlg032.perseus-grc2.xml"
    seal = json.loads((PHASE/"plato-target-freeze.json").read_bytes())
    frozen, = [e for w in seal["works"] if w["work"]=="critias" for e in w["editions"] if e["language"]=="greek"]
    if sha256(edition.read_bytes()).hexdigest()!=frozen["fileSha256"]:
        raise ValueError("Check Critias source")
    c = check_xml(edition,{"114b":["γαδειρικησ","γαδειρον","μνησεα"]})
    word, = re.findall(r'<div class="greek-text [^>]+>(.*?)</div>',(BASE/"marikas.html").read_text())
    e = k.check(word,["ευπολισ εν μαρικα","ταριχοσ φρυγιον η γαδειρικον"])
    phil = k.check(plain(BASE/"philost.html"),["μενεσθει τω αθηναιω θυειν"])
    return {"critias":c["sections"],"critiasEdition":c["sha256"],"stephanus":e,"philostratus":phil}


def abridged_checks(data):
    sample,deep = data["S1"]
    if sample!=[4.8,2895,50,[973,729],[2997,2729]] or deep!=[6,2615,50,[702,357],[2695,2357]]:
        raise ValueError("Check S1 row identities")
    paths = {
        "thesis-extract.pdf":["Figura 4.23","Estuario del Guadalete"],
        "tsunami-clip.pdf":["VALS1_4.8 2895 50","973-729","VALS1_6 2615 50","702-357"],
        "palaeo-pages.pdf":["S1_a1 U1 Shells 6.0 2615","2695-2357 BP","S1_a2 U3 Shells 4.8 2895",
                            "2997-2729 BP","taken in the U4 unit"],
        "rsl-pages.pdf":["1.67 ± 0.445","PSM102_18 Shell 5.52 ± 0.21","PSM110_2 Shell 5.30 ± 0.18",
                         "4 m, a shell sample","S1_a2 Shell 2.89"],
        "corinth.pdf":["178 amphorae","two-thirds of the Punic amphorae","other Punic"],
        "dig24-pages.pdf":["29 m s.n.m.","un fragmento de figuras rojas griegas"],
        "gpr-pages.pdf":["Only the non-invasive survey","not geo-referenced"]}
    for filename,anchors in paths.items():
        text = pdf(BASE/filename)
        if not all(key in text for key in anchors):
            raise ValueError((filename,[key for key in anchors if key not in text]))
    return {"deepYoungerBy14CYears":sample[1]-deep[1],
            "differenceOverIndependentLabError":round((sample[1]-deep[1])/hypot(sample[2],deep[2]),3),
            "publishedGapYears":[sample[i][1]-deep[i][0] for i in [3,4]],"ageModelImposed":False}


def geography(data):
    places = json.loads(GEO.read_bytes())["features"]
    coords = {p["id"]:p["geometry"]["coordinates"] for p in places}
    rows = records(data)
    for name,row in rows.items():
        site = name.split("_")[0]
        if site.startswith("PSM") or site in ("S1","S4","S5"):
            if coords[site]!=list(map(float,row[2:4])):
                raise ValueError("Mismatched position "+site)
    if len(coords)!=len(places) or len(coords)!=14 or coords["PSM107"]!=coords["PSM109"]:
        raise ValueError("Retain both original labels for the shared map point")
    def metres(i,j):
        lon,lat = map(radians,coords[i])
        u,v = map(radians,coords[j])
        return round(12742000*asin(sqrt(sin((lat-v)/2)**2+cos(lat)*cos(v)*sin((lon-u)/2)**2)))
    return {i+"-"+j:metres(i,j) for i,j in [("PSM107","PSM109"),("PSM108","S1"),("PSM108","db"),
                                            ("S1","S4"),("S4","db")]}


def build(data,root=None):
    comparison = compare(data)
    if root:
        checked = originals(root,data,comparison)
    else:
        checked = json.loads(OUT.read_bytes())["originals"]
        if (checked["mapSha256"]!=data["files"]["data.json"]["sha256"] or
                checked["straboHash"]!=read_index()[STRABO][1]):
            raise ValueError("Stale original check")
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"placesSha256":sha256(GEO.read_bytes()).hexdigest(),
            "publishedRows":comparison,"originals":checked,"texts":readings(),"s1":abridged_checks(data),
            "metres":geography(data),"calibration":calibrations(data,comparison),
            "exactPreprocessingKnown":False,"passageLossDated":False,"identityEstablished":False}


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--originals",type=Path,help="Restored open-data root")
    p.add_argument("--check",action="store_true")
    args = p.parse_args()
    if not args.check and not args.originals:
        p.error("Supply --originals when generating source evidence")
    body = encode(build(packet(args.originals),args.originals))+"\n"
    if args.check:
        if OUT.read_text()!=body:
            raise ValueError("Recheck sources or excerpt")
    else:
        OUT.write_text(body,encoding="utf-8")
    print("Guadalete: original/legacy ages, chart inputs and Greek evidence checked.")
