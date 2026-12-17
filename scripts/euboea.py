"""Cross-check witnesses to the Locrian earthquake and competing Kynos chronologies."""
from __future__ import annotations

import argparse
from hashlib import sha256
from html import unescape
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from euboea_ages import INPUT, PHASE
from gades_evidence import CORPUS
from helike_event import ROOT, encode
import sicily_screen as s
import kerne_text as k
from source_archive import CACHE, read_index, validate

BASE = CACHE/"euboea"
PLACES = PHASE/"euboea-places.geojson"
OUT = PHASE/"euboea-check.json"
STRABO = "gades/data/tlg0099/tlg001/tlg0099.tlg001.perseus-grc2.xml"
THUC = CORPUS/"data/tlg0003/tlg001/tlg0003.tlg001.perseus-grc2.xml"
ANCHORS = {
    "2.8.3":["δηλος εκινηθη","προτερον ουπω σεισθεισα"],
    "2.32.1":["αταλαντη","νησος ερημη προτερον ουσα"],
    "2.100.3":["γορτυνιαν","αταλαντην"],
    "2.102.3":["εχιναδων","προσχοι","ηπειρωνται"],
    "3.89.2":["οροβιαις","πολεως μερος τι","θαλασσα νυν εστι προτερον ουσα γη","ανθρωπους διεφθειρεν"],
    "3.89.3":["περι αταλαντην","νησον","του τε φρουριου","δυο νεων","την ετεραν"],
    "3.89.4":["πεπαρηθω","ου μεντοι επεκλυσε","πρυτανειον"],
    "3.89.5":["αιτιον δ εγωγε νομιζω","ανευ δε σεισμου"],
    "5.18.7":["αποδοντων","αταλαντην"],
    "5.35.4":["ουτε πυλον","τα τε αλλα χωρια ειχον"],
}
STRABO_TEST = {
    "1.3.20":["λεγουσι δε και της αταλαντης","ρηγματος γενομενου διαπλουν δεξασθαι"],
    "9.1.14":["αταλαντη","ομωνυμος","λοκρους"],
    "9.4.2":["αταλαντη","νησος κατα οπουντα","ομωνυμος","αττικης"]
}


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="euboea" or len(data["files"])!=43:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|json|jpg|png)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<100_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("euboea/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root:
                validate(root/"euboea"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
    return data


def folios(data):
    result = []
    for meta,label,full,crop,line,note in data["leaf"]:
        ref = json.loads((BASE/meta).read_bytes())
        page, = [c for c in ref["sequences"][0]["canvases"] if c["label"]==label]
        service = page["images"][0]["resource"]["service"]["@id"]
        for file in (full,crop):
            url = data["files"][file]["url"]
            if not url.startswith(service+"/") or not url.endswith("/0/default.jpg"):
                raise ValueError("Leaf does not match crop")
        x,y,w,h = map(int,data["files"][crop]["url"][len(service)+1:].split("/")[0].split(","))
        if min(x,y,w,h)<=0 or x+w>page["width"] or y+h>page["height"]:
            raise ValueError("Off-page crop")
        if not ("Locros" in line and "facta est insula" in line and line.endswith("Plato nascitur")):
            raise ValueError("Check transcribed main column")
        result.append({"shelfmark":ref["label"],"leaf":label,"canvas":page["@id"],"cropXYWH":[x,y,w,h],
                       "cityInManualReading":"ciuitas" in line,"nameNotAtlantis":"atlantis" not in line.lower()})
    return result


def plain(path):
    raw = path.read_bytes().decode("utf-8",errors="replace")
    return " ".join(unescape(re.sub("<[^>]+>"," ",raw)).split())


def targets(text,keys):
    indices = []
    for key in keys:
        if text.count(key)!=1:
            raise ValueError("Check unique context: "+key)
        indices.append(text.index(key))
    if indices!=sorted(indices):
        raise ValueError("Unexpected order")
    return indices


def witnesses():
    dio = plain(BASE/"greek.html")
    if dio.count("Ἀταλάντην")!=2:
        raise ValueError("Check Greek name forms")
    stele = plain(BASE/"stele.html")
    evidence = ["ΙΣΤΙΑ[Ι","ΙΕΡΕΙΑ","Πλάτος: 14.0 εκ. Ύψος: 18.6 εκ.","400 BC - 351 BC",
                "Ephorate of antiquities of Euboea"]
    if "Roviés" not in stele or "000150-313156" not in stele:
        raise ValueError("Check catalogue identity")
    return {"RoviesCatalogueIndices":targets(stele,evidence),
            "Diodorus12":k.check(dio,["προκειμενην της λοκριδος νησον","ονομαζομενην αταλαντην",
            "χερρονησου καθεστωσης","τον ισθμον","ποιησαι δε νησον","την ονομαζομενην αταλαντην"]),
            "Livy35":targets(plain(BASE/"livy.html"),["in insulam Atalanten","ab Atalante signum","Thronium unde uenerat repetit"]),
            "Seneca6":targets(plain(BASE/"lat.html"),["Atalanten insulam","maxima ex parte suppressam","Thucydides ait antea quidem immotam"]),
            "Orosius2":targets(plain(BASE/"orosius.html"),["Atalante ciuitas","in insulam desolata est"]),
            "PL027":targets(plain(BASE/"migne.html"),["apud Locros, scissa Atalante, civitas facta est insula"])}


def check_xml(path,anchors):
    raw = path.read_bytes()
    words,refs = s.read(ET.fromstring(raw).find(".//tei:text",s.greek.TEI))
    sections = {ref:[] for ref in anchors}
    hits = []
    for token,ref in zip(words,refs,strict=True):
        if ref in sections:
            sections[ref].append(token)
        if token.startswith("αταλαντ"):
            hits.append([ref,token])
    atlas = [[ref,token] for token,ref in zip(words,refs,strict=True) if token.startswith("ατλαν")]
    return {"sha256":sha256(raw).hexdigest(),"words":len(words),"atalantStem":hits,"atlanStem":atlas,
            "sections":{key:k.check(" ".join(sections[key]),test) for key,test in anchors.items()}}


def versions(root):
    lat = plain(root/"euboea/jlat.html")
    eng = plain(root/"euboea/jeng.html")
    mirror = plain(root/"euboea/jerome.html")
    phr = "Among the Locrians, when Atlantis had been split off by an earthquake, the city became an island."
    expected = "Terraemotu apud Locros, scissa Atalante, civitas facta est insula."
    hits = {}
    for version,body,keys in (("Latin",lat,[expected,"Plato nascitur."]),("English",eng,[phr,"Plato is born."]),
                              ("mirror",mirror,[phr,"Plato is born."])):
        indices = targets(body,keys)
        if "[196/197]" not in body[:indices[0]] or not indices[1]<body.index("[198/199]"):
            raise ValueError("Check chronicle opening")
        hits[version] = indices
    survey = plain(root/"euboea/sack.html")
    if not all(key in survey for key in ("Orobiai or Rovies, no. 19","Sherds illustrated on Plate 11b from Rovies")):
        raise ValueError("Check accessible survey notes")
    return hits


def section(doc):
    old,later = doc["old"],doc["newer"]
    if doc["axisM"]!=[0,120] or old["lensM"]!=[0,10] or later["plottedM"]!=[[0,20],[100,120]]:
        raise ValueError("Check X2 coordinates")
    inferred = []
    for (a,b),(x0,x1),p in zip(later["plottedM"],later["scaleX0X20"],later["sampleTriangleX"],strict=True):
        if not x0<p<x1:
            raise ValueError("Mark outside panel")
        inferred.append(round(a+(b-a)*(p-x0)/(x1-x0),1))
    first,last = old["units"]
    if first[0]!="A" or last[0]!="B1" or first[1]<=0 or last[1]<=first[2]:
        raise ValueError("Check reported Roman century assignments")
    return {"markChainageM":inferred,"approxDistanceM":round(inferred[1]-inferred[0],1),
            "minimumGapBetweenShownWindowsM":later["plottedM"][1][0]-later["plottedM"][0][1],
            "earliestAminus426IfSecure":first[1]+426-1,
            "earliestB1minus105IfSecure":last[1]-105,
            "TtoB1SameVerticalExposureDemonstrated":False,"eventDateEstablished":False}


def build(data,root=None):
    if root:
        validate(root/STRABO,read_index()[STRABO])
        original = {"chronicleIndices":versions(root),"Strabo":check_xml(root/STRABO,STRABO_TEST)}
    else:
        original = json.loads(OUT.read_bytes())["largeWitnessChecks"]
        if original["Strabo"]["sha256"]!=read_index()[STRABO][1]:
            raise ValueError("Check prior Strabo replay")
    names = {"031":{"24e":["τοτε γαρ πορευσιμον"],"25d":["ατλαντις νησος","δυσα ηφανισθη","απορον","πηλου"]},
             "032":{"108e":["ατλαντιδος νησου","υπο σεισμων δυσαν απορον πηλον"]}}
    plato = {key:check_xml(s.CACHE/f"data/tlg0059/tlg{key}/tlg0059.tlg{key}.perseus-grc2.xml",clauses)
             for key,clauses in names.items()}
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"Thucydides":check_xml(THUC,ANCHORS),
            "Plato":plato,
            "largeWitnessChecks":original,"localEditions":witnesses(),"folios":folios(data),
            "X2":section(data["stratigraphy"]),"identity":False,"demonstratedTransmission":False}


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--originals",type=Path,help="Restored open-data directory including euboea/ and Greek Strabo")
    p.add_argument("--check",action="store_true")
    args = p.parse_args()
    if not args.check and not args.originals:
        p.error("Supply --originals to regenerate edition checks")
    body = encode(build(packet(args.originals),args.originals))+"\n"
    if args.check:
        if OUT.read_text()!=body:
            raise ValueError("Recheck sources or excerpt")
    else:
        OUT.write_text(body,encoding="utf-8")
    print("Verified section geometry, editions and two IIIF leaf associations.")
