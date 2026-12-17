"""Check publication conflicts and modern flood coverage in the Banasa test."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from html import unescape

from helike_event import PHASE, ROOT, encode
from banasa_map import analyze
from source_archive import CACHE, read_index, validate

BASE = CACHE/"banasa"
INPUT = PHASE/"banasa-inputs.json"
GEO = PHASE/"banasa-places.geojson"
OUT = PHASE/"banasa-check.json"


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="banasa" or len(data["files"])!=57:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|json|tif|png|md|csv)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<100_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("banasa/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root:
                validate(root/"banasa"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
        if "extractOf" in row:
            src = data["files"].get(row["extractOf"])
            if row["extractOf"]=="motya/thap.pdf":
                original = json.loads((PHASE/"motya-inputs.json").read_bytes())
                src = original["files"]["thap.pdf"]
            if (src["bytes"]<=1048576 or row["url"]!=src["url"]
                    or not re.fullmatch(r"[1-9][0-9]*(,[1-9][0-9]*)*",row["pdfPages"])):
                raise ValueError("Check extract provenance")
    if data["archiveReferences"]!=["motya/thap.pdf"]:
        raise ValueError("Check prior source")
    if root:
        validate(root/"motya/thap.pdf",index["motya/thap.pdf"])
    return data


def inventory(table):
    units,rows = table["units"],table["rows"]
    if (units!=[18,19,21,22,24,25] or len(rows)!=26
            or any(len(row)!=6 or any(v is not None and (type(v)!=int or v<1) for v in row)
                   for row in rows.values())):
        raise ValueError("Keep printed blanks and the six separate US columns")
    columns = {n:{k:row[i] for k,row in rows.items() if row[i] is not None} for i,n in enumerate(units)}
    def sole(kind):
        hits = [n for n,counts in columns.items() if kind in counts]
        if len(hits)!=1:
            raise ValueError("No unique printed column for "+kind)
        return hits[0]
    control = table["narrative"]["sterile"]
    if table["narrative"]["bowlUnit"] is not None:
        raise ValueError("Do not allocate the rim from a generic pottery row")
    return {"reportedSterile":control,"populatedRows":len(columns[control]),
            "reportedInventory":columns[control],"silverUnit":sole("silver earring"),
            "illustrated":table["plate"]["ornament"],"association":"inferred from sole table entry",
            "punicUnit":sole("Punic"),"rimUnit":None,"unfiredUnit":sole("dried unfired"),
            "unfiredLegend":table["legend"]["unfired"],"unfiredAgreement":sole("dried unfired")==table["legend"]["unfired"],
            "boneCounts":rows["animal bones"],"eventDate":None}


def anchors():
    tests = {"note.pdf":["port fluvial","pas démontrée"],"report.pdf":["chalands en pleine charge"],
             "return.pdf":["implantés de nouveaux fours","nappe phréatique"],
             "sail.pdf":["cent quinze ou cent vingt","33 à 39 km"],
             "workshop.pdf":["17 km","ateliers de potiers"],
             "gold.html":["Secteur 1945","niveau II ?"],"gold2.html":["d. 33 mm","à Cadix et Aliseda","Quillard"],
             "boat.html":["80 centimètres","24 décembre","Bel Ksiri"],
             "lap.html":["détruits par des crues","étaient au séchage"],
             "field.md":["2 – 4 February 2026","ploughed agricultural fields"],"pliny.html":["praeter Banasam coloniam"]}
    for name,phrases in tests.items():
        path = BASE/name
        if name.endswith(".pdf"):
            body = subprocess.check_output(["pdftotext","-q","-layout",path,"-"],encoding="utf-8")
        else:
            body = path.read_text(encoding="latin1" if name=="boat.html" else "utf-8")
            if name.endswith(".html"):
                body = unescape(re.sub("<[^>]*>"," ",body))
        content = " ".join(body.split())
        for phrase in phrases:
            if phrase not in content:
                raise ValueError(f"{name}: check {phrase}")
    return tests


def build(root=None):
    data = packet(root)
    design = PHASE/"banasa-design.json"
    water = analyze(BASE,json.loads(design.read_bytes()),data["files"],root)
    features = {f["id"]:f for f in json.loads(GEO.read_bytes())["features"]}
    for key,point in water["references"].items():
        xy = features["banasa" if key=="city" else key]["geometry"]["coordinates"]
        if any(abs(a-b)>0.00000051 for a,b in zip(xy,point["xy"])):
            raise ValueError("Check displayed coordinates")
    margins = [data["riverKm"][0]-data["craftKm"][1],data["riverKm"][1]-data["craftKm"][0]]
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"placesSha256":sha256(GEO.read_bytes()).hexdigest(),
            "designSha256":sha256(design.read_bytes()).hexdigest(),"sourceAnchors":anchors(),
            "levelVI":inventory(data["table"]),"riverDistanceShortfallKm":margins,
            "gadesMuseumTotal":sum(data["gades"]),"laterBanasaTotal":sum(data["laterBreakdown"]),
            "objectJoin":"unresolved","water":water,"ancientFloodExtent":"unknown","portLoss":"unknown",
            "independentTransmission":"not-established","identity":"not-supported"}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("--restored",type=Path)
    args = parser.parse_args()
    output = encode(build(args.restored))+"\n"
    if args.check:
        if OUT.read_text()!=output:
            raise SystemExit("Banasa replay mismatch")
    else:
        OUT.write_text(output)
