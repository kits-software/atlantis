"""Read the two Fantuzzi et al. supplements, without workbook changes."""
import argparse
from hashlib import sha256
import json
from math import dist, isfinite, log
from pathlib import Path
import re
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT/"research/phase2"
BASE = ROOT/"sources/cache/open-data/attica"
INPUT = PHASE/"attica-inputs.json"
OUT = PHASE/"attica-chemistry.json"
COLUMNS = "MgO Al2O3 SiO2 K2O CaO TiO2 Fe2O3 V Cr Ni Zn Rb Sr Y Zr Ba La Ce Nd Th".split()
TESTS = {"PAB 18/43":"FG1","PAB 18/44":"FG1","PAB 18/149":"FG7",
         "PAB 18/157":"FG6","CPA-31":"singleton"}


def read(name,tab,shape,pins):
    import xlrd
    raw = (BASE/name).read_bytes()
    if sha256(raw).hexdigest()!=pins[name]["sha256"] or len(raw)!=pins[name]["bytes"]:
        raise ValueError("Check file identity: "+name)
    doc = xlrd.open_workbook(file_contents=raw)
    sheet = doc.sheet_by_index(0)
    if doc.sheet_names()!=[tab] or (sheet.nrows,sheet.ncols)!=shape:
        raise ValueError("Check sheet and bounds")
    return sheet


def group_ids(sites):
    sites_by_id = {}
    coords = {}
    for i in range(19,32):
        district = "Cadiz" if i<29 else "Malaga"
        name = sites.cell_value(i,2)
        coords[name] = sites.cell_value(i,3)
        text = sites.cell_value(i,6)
        ids = list(map(int,re.findall(r"WPS 18/(\d+)",text)))
        if " to " in text:
            ids = list(range(ids[0],ids[1]+1))
        if not name or len(ids)!=int(sites.cell_value(i,5)):
            raise ValueError("Missing or repeated workshop codes")
        for code in ids:
            key = "WPS 18/"+str(code)
            if key in sites_by_id:
                raise ValueError("Duplicate reference")
            sites_by_id[key]=(district,name)
    if len(coords)!=13 or len(sites_by_id)!=42:
        raise ValueError("Check reference coverage")
    return sites_by_id,coords


def samples(pins):
    sites = read("sites.xls","Hoja1",(58,10),pins)
    lab = read("samples.xls","PAB WDXRF",(220,29),pins)
    lookup,coords = group_ids(sites)
    if ("Corinth" not in sites.cell_value(14,0) or not sites.cell_value(14,4).startswith("24 (old")
            or sites.cell_value(16,4)!="154 (new sampling)" or lab.cell_value(13,0)!="Sample"
            or sites.cell_value(35,1)!="Kouass" or sites.cell_value(35,9)!="-"):
        raise ValueError("Verify populations")
    col = [lab.row_values(13).index(n) for n in COLUMNS]
    if len(set(col))!=20 or col!=[2,3,4,6,7,8,9,10,11,14,16,17,18,19,20,21,22,23,24,26]:
        raise ValueError("Check Fig. 10 subcomposition")
    groups,values,positions = {},{},{}
    for prefix,start,end in (("PAB 18/",16,166),("CPA-",167,173),("WPS 18/",176,200),("WPS 18/",203,214),("GS ",217,220)):
        for row in range(start,end+1):
            ident = lab.cell_value(row-1,0)
            if ident in positions or not ident.startswith(prefix):
                raise ValueError("Check sample IDs and blocks")
            positions[ident]=row
            vec = [lab.cell_value(row-1,j) for j in col]
            if ident=="PAB 18/148" and vec[COLUMNS.index("Rb")]=="n.d.":
                continue
            if any(type(x) not in (float,int) or not isfinite(x) or x<=0 for x in vec):
                raise ValueError("Unexpected missing or non-positive analyte")
            if prefix=="WPS 18/":
                groups[ident]=lookup[ident]
                if (row<=200)!=(groups[ident][0]=="Cadiz"):
                    raise ValueError("Site code mismatch")
            values[ident]=vec
    expected = {f"PAB 18/{i}" for i in range(1,158) if i not in (3,15,45,146,147,155)}
    expected.update("CPA-"+str(i) for i in [1,2,11,14,15,16,31])
    if {k for k in positions if k.startswith(("PAB","CPA"))}!=expected or len(groups)!=37:
        raise ValueError("Check Corinth samples and references")
    excluded = set(lookup)-set(groups)
    if excluded!={f"WPS 18/{i}" for i in [15,17,24,26,29]}:
        raise ValueError("Check missing Málaga references")
    return groups,values,{"CorinthDMS":sites.cell_value(14,3),"workshopDMS":coords,
                          "referencesWithXRF":len(groups),"withoutXRF":sorted(excluded),
                          "rows":{k:positions[k] for k in TESTS},"firstPhaseAbsent":["CPA-8","CPA-30"],
                          "PAB":151,"CPA":7,"geology":4,"selectedHeaders":COLUMNS}


def trial(groups,values,omit=None,center=False):
    # Withhold entire production sites, not individual sherds from the same workshop.
    def transform(v):
        a = [log(x) for key,x in zip(COLUMNS,v,strict=True) if key!=omit]
        return [v-mean(a) for v in a] if center else a
    z = {k:transform(values[k]) for k in [*groups,*TESTS]}
    def classify(k,exclude):
        distances = []
        for region in ("Cadiz","Malaga"):
            panel = [z[i] for i,(r,w) in groups.items() if w!=exclude and r==region]
            if not panel:
                raise ValueError("No reference for "+region)
            distances.append(dist(z[k],list(map(mean,zip(*panel,strict=True)))))
        if distances[0]==distances[1]:
            raise ValueError("Tied reference")
        return ["Cadiz" if distances[0]<distances[1] else "Malaga",*[round(v,5) for v in distances]]
    errors = []
    held = {"Cadiz":[],"Malaga":[]}
    for key,(expected,site) in groups.items():
        guess,d1,d2 = classify(key,site)
        held[expected].append(d1 if expected=="Cadiz" else d2)
        if guess!=expected:
            errors.append(key)
    largest = {r:max(v) for r,v in held.items()}
    return {"misclassified":errors,"maxWithinRegion":largest,
            "comparisons":{key:classify(key,None) for key in TESTS}}


def build():
    pins = json.loads(INPUT.read_bytes())["files"]
    groups,values,source = samples(pins)
    result = trial(groups,values)
    sensitivity = {k:trial(groups,values,omit=k) for k in COLUMNS}
    leave = {i:trial({k:v for k,v in groups.items() if v[1]!=i},values) for i in source["workshopDMS"]}
    return {"files":{k:pins[k]["sha256"] for k in ("sites.xls","samples.xls")},"source":source,
            "definition":"Nearest of two site-pooled log centroids. Distances in listed coordinates; not an origin model.",
            "referenceDistricts":["Cadiz","Malaga"],"publishedFabric":TESTS,"simpleLog":result,
            "centeredLog":trial(groups,values,center=True),
            "withoutOneElement":{"errorCounts":{k:len(v["misclassified"]) for k,v in sensitivity.items()},
                 "nearerCadiz":{k:sum(r["comparisons"][k][0]=="Cadiz" for r in sensitivity.values()) for k in TESTS}},
            "withoutOneWorkshop":{"nearerCadiz":{k:sum(r["comparisons"][k][0]=="Cadiz" for r in leave.values()) for k in TESTS}},
            "AthensSamplesInThisPanel":0,"directSailingDemonstrated":False}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--check",action="store_true")
    args=p.parse_args()
    text=json.dumps(build(),ensure_ascii=False,allow_nan=False,indent=2)+"\n"
    if args.check:
        if OUT.read_text()!=text:
            raise ValueError("Recheck panel")
    else:
        OUT.write_text(text,encoding="utf-8")
    print("Both publisher sample tables checked.")
