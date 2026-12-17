"""Audit Tahaddart data against the published layer and town assignments."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
from math import isclose, isfinite
from pathlib import Path
import re
from statistics import median
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from helike_event import PHASE, ROOT, encode
import kerne_text as greek
from source_archive import CACHE, read_index, validate

BASE = CACHE/"tahaddart"
INPUT = PHASE/"tahaddart-inputs.json"
ASSAYS = PHASE/"tahaddart-samples.json"
OUT = PHASE/"tahaddart-check.json"
WEST = PHASE/"western-morocco-chronology-test.json"
BOOKS = {2:("Feuil1",82), 4:("Sheet1",501), 7:("Feuil1",301)}


def packet(originals=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="tahaddart" or len(data["files"])!=34:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|zip|png)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<200_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("tahaddart/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if originals:
                validate(originals/"tahaddart"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
    return data


def western(name, root=CACHE, book=None):
    row, = [r for r in json.loads(WEST.read_bytes())["sources"] if r["id"]=="khalfaoui-"+name]
    if book:
        source,digest = row["cachePaths"][book-2],row["sha256"][book-2]
    else:
        source,digest = row["cachePath"],row["sha256"]
    path = root/Path(source).name
    if not path.is_file() or sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Source mismatch: "+source)
    return path


def assays(root):
    from docx import Document
    doc = Document(western("2023-appendix-1",root))
    rows = []
    for core,t in zip((1,5,4),doc.tables[2:],strict=True):
        for row in t.rows[1:]:
            lab,depth,kind,carbon,isotope,cal = [c.text.strip() for c in row.cells]
            dropped = any(r.underline for p in row.cells[0].paragraphs for r in p.runs)
            bp,sd = map(int,carbon.split("±"))
            rows.append([core,lab.rstrip("*"),int(depth),kind,bp,sd,isotope,
                         list(map(int,cal.split("-"))),dropped,lab.endswith("*")])
    return {"columns":["core","lab","cm","material","14C BP","SD","delta13C printed",
                       "cal BP printed order","underlined","starred"],"rows":rows}


def dates(rec):
    rows = rec["rows"]
    if (len(rows)!=34 or len({r[1] for r in rows})!=34 or sum(r[8] for r in rows)!=9
            or sum(r[9] for r in rows)!=5 or sum(r[3]=="Wood" for r in rows)!=1):
        raise ValueError("Check full sample table")
    for core,lab,d,kind,bp,sd,isotope,cal,drop,early in rows:
        if not (core in (1,4,5) and re.fullmatch(r"SacA \d{5}|Poz-\d{6}",lab)
                and 0<d<700 and kind and 0<sd<bp<10000 and isotope and len(cal)==2
                and all(0<x<10000 for x in cal) and type(drop) is type(early) is bool):
            raise ValueError("Check assay "+lab)
    valid = [r for r in rows if r[9] and not r[8]]
    if [r[2] for r in valid]!=[214,225,251,264] or any(r[0]!=1 for r in valid):
        raise ValueError("Check 1-E2 and 1-E3 assignments")
    return valid


def workbooks():
    import openpyxl as xl
    sheets = {}
    for number,(title,nrows) in BOOKS.items():
        path = western("2023-appendices-2-to-8",book=number)
        doc = xl.load_workbook(path,read_only=True,data_only=True)
        page = doc.active
        if page.title!=title or page.max_row!=nrows:
            raise ValueError("Check sheet "+str(number))
        sheets[number] = list(page.values)
        doc.close()
    with ZipFile(BASE/"soulet.zip") as zipped:
        doc = xl.load_workbook(BytesIO(zipped.read("TableS1_revised-version.xlsx")),read_only=True,data_only=True)
        row = list(doc["Table S1"].values)[2]
        if [row[i] for i in (1,3,7,14,15)]!=["SacA-68834","Mohammedia",1921,-122,66]:
            raise ValueError("Check modern control")
        doc.close()
    return sheets


def profile(table):
    rows = [[r[0],r[4],r[8],r[10]] for r in table[1:]]
    # Instrument sums run just above 100. Preserve reported values; allow 0.001 percentage point.
    if any(d!=i or (s is not None and not 0<=s<=100.001)
           or any(x is not None and (not isfinite(x) or x<0) for x in (z,b))
           for i,(d,s,z,b) in enumerate(rows)):
        raise ValueError("Invalid centimetre profiles")
    return rows


def band(rows,lo,hi):
    sub = rows[lo:hi+1]
    if len(sub)!=hi-lo+1 or sub[0][0]!=lo or sub[-1][0]!=hi:
        raise ValueError("Incomplete depth axis")
    sand = [s for _,s,_,_ in sub if s is not None]
    ratios = [(z/b,d) for d,_,z,b in sub if z is not None and b]
    return {"cm":[lo,hi],"missingSand":len(sub)-len(sand),"measuredSand":len(sand),
            "above70":sum(s>70 for s in sand),"medianPct":round(median(sand),2) if sand else None,
            "ratios":len(ratios),"medianZrOverRb":round(median(z for z,d in ratios),3) if ratios else None,
            "maxRatioAndCm":[round(max(ratios)[0],3),max(ratios)[1]] if ratios else None}


def counts(table,fig):
    out,positive = {},{}
    for core,start,end,bc,pc in ((1,5,28,42,45),(4,35,67,58,62),(5,75,82,43,47)):
        n,m = 0,0
        for line in range(start,end+1):
            values = table[line-1]
            depth,width,dry,split = values[1:5]
            total,abundance = values[bc-1:bc+1]
            plank,pabr = values[pc-1:pc+1]
            taxa = values[6:bc-1]
            if [i for i,x in enumerate(taxa,7) if x is None]!=([9] if line==40 else []):
                raise ValueError("Check blank count I40")
            if not (width==1 and 0<dry<100 and 0<split<=1 and total==sum(x for x in taxa if x is not None)
                    and all(type(x) is int and x>=0 for x in (total,plank))):
                raise ValueError(f"Check benthic counts or units at row {line}")
            normalized = total/split/dry
            if (not isclose(plank/split/dry,pabr,rel_tol=1e-6)
                    or not isclose(total/split if core==1 else normalized,abundance,rel_tol=1e-6)):
                raise ValueError(f"Check concentration comparison at row {line}")
            n += total>0
            m += plank>0
            if core==1:
                group = sum(values[i-1] for i in (8,17,24,26,39))
                out[depth] = [line,total,split,dry,abundance,round(normalized,3),group,group+values[30]]
        positive[str(core)] = [n,m]
    x0 = fig["zeroX"]
    scale = (fig["at400X"]-x0)/400
    errors = [[depth,round(abs(x0+scale*out[depth][5]-x),2)] for depth,y,x in fig["depthYRightX"]]
    return {"positiveBenthicAndPlanktonic":positive,"byCmColumns":["row","benthic","split","dry_g",
            "publishedAQ","calculatedPerG","fiveTaxa","withMilliammina"],"core1":{str(k):v for k,v in out.items()},
            "absPixelErrorCorrected":errors,"minAbsPixelErrorAQ":round(min(
                abs(x0+scale*out[depth][4]-x) for depth,y,x in fig["depthYRightX"]),2)}


def witnesses():
    src = json.loads((PHASE/"kerne-inputs.json").read_bytes())["files"]["scylax.xml"]
    xml = (CACHE/"kerne/scylax.xml").read_bytes()
    if sha256(xml).hexdigest()!=src["sha256"]:
        raise ValueError("Check Greek edition")
    passage = greek.body(greek.section(ET.fromstring(xml).find(".//{*}text"), ("section",112)))
    return greek.check(passage,["Ποντίων τόπος καὶ πόλις","περὶ δὲ τὴν πόλιν λίμνη",
               "νῆσοι πολλαί","Κηφησιὰς","Κώτης","ἕρματα","Ἀνίδης","εἰς λίμνην μεγάλην",
               "Λίξος","Κέρνη","οὐκέτι ἐστὶ πλωτὰ","πηλὸν"])


def build(data,samples):
    import tahaddart_trace as trace
    valid = dates(samples)
    tables = workbooks()
    one,five = [profile(tables[i]) for i in (4,7)]
    item = data["reportedCore5"]
    row, = [r for r in samples["rows"] if r[1]==item["lab"]]
    missing = [d for d,s,z,b in five[:250] if s is None]
    if missing!=list(range(157,200)):
        raise ValueError("Check recovery interval")
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),
            "samplesSha256":sha256(ASSAYS.read_bytes()).hexdigest(),
            "core5":{"tableCm":row[2],"figuresCm":item["figures4and10cm"],
                     "delta":row[2]-item["figures4and10cm"],"missingSandCm":[min(missing),max(missing)],
                     "missingN":len(missing)},
            "reversedPrintedLimits":[r[1] for r in samples["rows"] if r[7][0]<r[7][1]],
            "selectedCm":[r[2] for r in valid],"profiles":[band(one,*w) for w in (
                (140,159),(160,220),(160,174),(175,199),(200,220),(221,244),(245,270),
                (205,215),(246,248),(271,300))],
            "lags":trace.scan(BASE,one),"fauna":counts(tables[2],data["figure6"]),
            "periplus112":witnesses()}


def emit(path,value,check):
    body = encode(value)+"\n"
    if check:
        if path.read_text()!=body:
            raise ValueError("Replay mismatch "+str(path))
    else:
        path.write_text(body,encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--originals",type=Path,help="Restored open-data root, including tahaddart/")
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    data = packet(args.originals)
    if args.originals:
        import tahaddart_trace as trace
        samples = assays(args.originals)
        western("2023",args.originals)
        trace.verify_crops(BASE,western("2020",args.originals))
        dates(samples)
        emit(ASSAYS,samples,args.check)
    else:
        samples = json.loads(ASSAYS.read_bytes())
    emit(OUT,build(data,samples),args.check)
    print("Tahaddart: 34 dates, three count blocks, profile and sailing-order checks passed.")


if __name__=="__main__":
    main()
