"""Verify the Agora crosswalk and the restricted-passage witnesses."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET

import sicily_screen as s

from euboea import plain, THUC, CORPUS
from helike_event import PHASE, ROOT, encode
import kerne_text as k
from source_archive import CACHE, read_index, validate

BASE = CACHE/"attica"
INPUT = PHASE/"attica-inputs.json"
GEO = PHASE/"attica-places.geojson"
OUT = PHASE/"attica-check.json"


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="attica" or len(data["files"])!=57:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|xls|jpg|kml)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<100_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("attica/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root:
                validate(root/"attica"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
    return data


def pdf(path,page=None):
    which = ["-f",str(page),"-l",str(page)] if page else []
    content = subprocess.check_output(["pdftotext","-q","-layout",*which,path,"-"],encoding="utf-8")
    return " ".join(content.split())


def confirm(text,needles):
    missing = [v for v in needles if v not in text]
    if missing:
        raise ValueError(f"Check source: {missing}")
    return len(needles)


def records():
    pages={
        "depositg":["G 6:3","Rectangular Rock-Cut Shaft","Ca. 510-480 B.C.","0.00m. to 12.00m.","sorted by depths"],
        "p21992":["Handle and connecting part of body","Well, box 28.","N 7:3","P.H. 0.135","pl. 40, no. 170"],
        "p21937":["boxes 29-41","N 7:3","0.37","pl. 34, no. 107","removed from wall for analysis"],
        "depositn":["N 7:3","No period of use was distinguished","only rims, handles and feet","Ca. 460-440 B.C."],
        "p31689":["Handle and part of neck","P.H. 0.13","965","85-42-11","H 4:5","Period: Roman","no. 355, pl. 60"],
        "deposith":["Pit in shop I","third quarter","public dining place","container 238"],
        "photo":["2012.75.0707","85-42-11","P 31689"]}
    printed={
        "tin-pages":["Tin A42025","Deposit G 6:3","No Agora inventorynumber","no. 107, pl. 40",
                     "no. 355","7:5","6:5","8:5","Villaricos"],
        "boulter-pages":["107. Pointed amphora","P 21937. H. 0.37","170. Handle of wine jar",
                         "P 21992. Pres. H. 0.135","Cypriote","Palestine"],
        "typo-pages":["Moroccan-Punic amphora","Antonio Sáez Romero","Region um Cádiz"],
        "pit-pages":["Deposit H 4: 5","Roman stoa","about425"],
        "will-pages":["floor of room 4","mixed evenly","0.045","0.06 m.","adhering to the walls","blockade by Phormio"],
        "seec-pages":["Corinto, Olimpia y Atenas","Gadir"]}
    return {**{k:confirm(plain(BASE/(k+".html")),v) for k,v in pages.items()},
            **{k:confirm(pdf(BASE/(k+".pdf")),v) for k,v in printed.items()}}


def portal():
    counts = {}
    for i,site in enumerate(["Athens","Piraeus","Corinth","Kommos"]):
        text = plain(BASE/f"grp{i}.html")
        count = text.count("Lorem ipsum")
        if i<3 and (not count or site not in text):
            raise ValueError("Check portal template")
        if i==3:
            confirm(text,["AK1","AK8","10.12795/2022.grepure_project.notice_09"])
        counts[site] = count
    return {"placeholderOccurrences":counts,"corinthPositiveLost":True,"archaeologicalAbsence":False}


def per_author(file,clauses):
    raw = file.read_bytes()
    words,refs = s.read(ET.fromstring(raw).find(".//tei:text",s.greek.TEI))
    sections = {ref:[] for ref in clauses}
    matches = []
    broad = []
    for i,(word,ref) in enumerate(zip(words,refs,strict=True)):
        if ref in sections:
            sections[ref].append(word)
        if word.startswith("στηλ") and any(w.startswith("ηρακλ") for w in words[max(0,i-30):i+31]):
            broad.append([ref,i,word])
        if word.startswith("στηλ") and any(w.startswith("ηρακλ") for w in words[max(0,i-5):i+6]):
            matches.append([ref,i,word])
    return {"hash":sha256(raw).hexdigest(),"words":len(words),"pillarWindow":matches,"additionalAt30":[h for h in broad if h not in matches],
            "passages":{k0:k.check(" ".join(sections[k0]),v) for k0,v in clauses.items()}}


def texts():
    hdt = per_author(CORPUS/"data/tlg0016/tlg001/tlg0016.tlg001.perseus-grc2.xml",{
        "2.44.1":["τυρον","ιρον ηρακλεοσ"],"2.44.2":["στηλαι δυο"],
        "4.8.2":["ερυθειαν νησον","γαδειροισι","εξω ηρακλεων στηλεων"],
        "4.42.4":["τριτω ετει","καμψαντεσ ηρακλεασ στηλασ","αιγυπτον"],
        "4.43.1":["σατασπησ","δεισασ","το τε μηκοσ του πλοου","την ερημιην"],
        "4.43.4":["διεκπλωσασ","σολοεισ","προσ μεσαμβριην","πολλοισι μησι","οπισω"],
        "4.43.6":["το πλοιον","προβαινειν αλλ ενισχεσθαι","ξερξησ δε ου οι συγγινωσκων"],
        "4.43.7":["απεδρη εσ σαμον","χρηματα μεγαλα"],
        "4.152.2":["απηλιωτη ανεμω","ηρακλεασ στηλασ","ταρτησσον"],
        "4.196.1":["καρχηδονιοι","εξω ηρακλεων στηλεων","τα φορτια"],
        "8.132.2":["μεχρι δηλου"],
        "8.132.3":["σαμον","ηρακλεασ στηλασ ισον","δεοσ το μεσον εφυλασσε"],
        "9.96.1":["εκ τησ δηλου προσ την σαμον","καλαμισοισι"]})
    thuc = per_author(THUC,{"2.69.1":["εικοσι","φορμιωνα","εκ ναυπακτου","φυλακην","εκπλειν","εσπλειν"],
                            "2.83.2":["εξω του κολπου","ετηρει"],"2.103.1":["εκ τησ ακαρνανιασ","εσ τασ αθηνασ"]})
    mir = k.check(pdf(BASE/"mirabile.pdf",14),["τα γαδειρα","ηρακλειων στηλων","απηλιωτη ανεμω",
        "ημερασ τετταρασ","αμπωτισ","πλημμυρα","θυννων","εποκειλωσιν","ταριχευοντεσ","εισ καρχηδονα","εξαγωγην"])
    return {"edition":k.REV,"Herodotus":hdt,"Thucydides":thuc,"Mirabilia":mir}


def locations(chem):
    features = json.loads(GEO.read_bytes())["features"]
    coords = {v["id"]:v["geometry"]["coordinates"] for v in features}
    if len(coords)!=23 or len(features)!=23:
        raise ValueError("Check location count")
    observed={}
    for file,target,name in [("depositg","g","G 6:3"),("depositn","n","N 7:3"),("deposith","h","H 4:5"),
                             ("p31689","h","P 31689"),("p21992","n","P 21992")]:
        marker, = ET.parse(BASE/(file+".kml")).findall(".//{*}Placemark")
        xy = list(map(float,marker.findtext(".//{*}coordinates").split(",")))
        if marker.findtext("{*}name")!=name or len(xy)!=3 or xy[:2]!=coords[target]:
            raise ValueError("Check collection KML "+name)
        observed[name]=xy
    source = chem["source"]
    for i,dms in enumerate([source["CorinthDMS"],*source["workshopDMS"].values()]):
        a,b,c,d,e,f=map(float,re.findall(r"[0-9.]+",dms))
        lon = round(d+e/60+f/3600,6)*(-1 if "W" in dms else 1)
        if [lon,round(a+b/60+c/3600,6)]!=coords["ref"+str(i) if i else "pab"]:
            raise ValueError("Check degree conversion")
    for site in ("delos","piraeus","kommos","naupaktos"):
        x,y=coords[site]
        confirm(plain(BASE/f"{site}.html"),[f"{x:.6f}",f"{y:.6f}"])
    return observed


def build(data,root=None):
    if root:
        checked = {
            "tin":confirm(pdf(root/"attica/tin.pdf",7),["Tin A42025","No Agora inventorynumber"]),
            "grace":confirm(pdf(root/"attica/boulter.pdf",51),["P 21992","170. Handle"]),
            "falseJoin":confirm(pdf(root/"attica/boulter.pdf",35),["107. Pointed amphora","P 21937"]),
            "pit":confirm(pdf(root/"attica/pit.pdf",26),["about425"]),
            "attribution":confirm(pdf(root/"attica/typo.pdf",113),["Moroccan-Punic","Sáez Romero","Region um Cádiz"]),
            "fish":confirm(pdf(root/"attica/will.pdf",14),["adhering to the walls","blockade by Phormio"])}
    else:
        checked = json.loads(OUT.read_bytes())["sourceAnchors"]
        if checked!={"tin":2,"grace":2,"falseJoin":2,"pit":1,"attribution":3,"fish":2}:
            raise ValueError("Recheck originals")
    table = PHASE/"attica-chemistry.json"
    chem = json.loads(table.read_bytes())
    for name in ("samples.xls","sites.xls"):
        if chem["files"][name]!=data["files"][name]["sha256"]:
            raise ValueError("Check laboratory supplement")
    source = CACHE/"guadalete/corinth.pdf"
    pin = json.loads((PHASE/"guadalete-inputs.json").read_bytes())["files"]["corinth.pdf"]
    validate(source,(pin["bytes"],pin["sha256"]))
    confirm(pdf(source,14),["67.5%","369 amphorae","T-11213"])
    confirm(pdf(source,16),["FG 1 (PAB 18/43, PAB 18/44)","FG 6 (PAB 18/157)","CPA-31"])
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"placesSha256":sha256(GEO.read_bytes()).hexdigest(),
            "chemistrySha256":sha256(table.read_bytes()).hexdigest(),"sourceAnchors":checked,"catalogue":records(),
            "negativeControl":portal(),"sourceCoordinatesNotHeights":locations(chem),"texts":texts(),
            "datedWesternContact":True,"cadizMatchedToAtticID":False,
            "directVoyage":False,"passageLossDated":False,"identityEstablished":False}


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
    print("Attica catalogue, geographic records, language and assay controls checked.")
