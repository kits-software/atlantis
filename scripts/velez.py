"""Test the Lower Vélez catalogue, plate correspondences and limits of access."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import asin, cos, radians, sin, sqrt
from pathlib import Path
import re
import subprocess
from io import BytesIO
from PIL import Image, ImageChops, ImageStat
from html import unescape

from euboea import plain, targets, STRABO, check_xml
from helike_event import PHASE, ROOT, encode
import kerne_text as k
from source_archive import CACHE, read_index, validate

BASE = CACHE/"velez"
INPUT = PHASE/"velez-inputs.json"
GEO = PHASE/"velez-places.geojson"
OUT = PHASE/"velez-check.json"
ATLAS = "tahaddart/atlas.pdf"


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="velez" or len(data["files"])!=113:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|jpg)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<100_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("velez/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root:
                validate(root/"velez"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
    return data


WEST = "myous/velez.pdf"
LABEL = "<!-- Marcas e Inscripciones agrupadas -->"


def pdf(path,page=None):
    which = ["-f",str(page),"-l",str(page)] if page else []
    content = subprocess.check_output(["pdftotext","-q","-layout",*which,path,"-"],encoding="utf-8")
    return " ".join(content.split())


def item(raw,number,site,code):
    def one(pattern):
        found = re.findall(pattern,raw)
        if len(found)!=1:
            raise ValueError(f"{number}: check unique record field: {pattern}")
        return found[0]
    if (one(r"<title>Fichas CIG(\d+)</title>")!=number or one(r"Núm Ficha CIG:</b>\s*(\d+)")!=number
            or one(r'Procedencia:</b>\s*<a [^>]+/yacimientos/(\d+)">\s*([^<]+?)\s*</a>')!=(str(code),site)
            or raw.count(LABEL)!=1 or "</html>" not in raw or "Cronología:" not in raw):
        raise ValueError("Check catalogue identity or markup "+number)
    context = unescape(one(r'Contexto:</b>\s*<a [^>]+>\s*([^<]+?)\s*</a>'))
    dates = list(map(int,one(r"Cronología:</b>\s*(\d+) / (\d+) a\.C\.")))
    block = raw.split(LABEL)[1].lstrip()
    if block.startswith("</div>") or re.match(r"^<div [^>]+>\s*<div [^>]+>\s*<p><b>Observaciones</b>",block):
        if re.search(r"Marca \d+:|<b>Lengua:|<b>Marcas e Inscripciones|grafito|dipinto",raw,re.I):
            raise ValueError("Check unstructured mark "+number)
        marks = []
    else:
        marks = re.findall(r"<b>Lengua:</b>\s*<span[^>]*>([^,<]+)",block)
        if not marks or len(marks)!=len(re.findall(r"Marca \d+:",block)):
            raise ValueError("Unrecognized mark section "+number)
    return dates,context,marks


def census(data):
    summary = {}
    seen = set()
    for bank,(site,code,count) in data["reports"].items():
        body = pdf(BASE/f"cig-{bank}.pdf")
        rows = re.findall(r"Num\. CIG (\d+) ([^[]+?) \[\s*(\d+) (\d+)\s*\]",body)
        if len(rows)!=count or f"Fichas: {count} " not in body or body.count("Num. CIG ")!=count:
            raise ValueError("Check report denominator "+bank)
        ids,marked,unknown,periods = [],[],[],{}
        for number,inventory,a,b in rows:
            name = "cig"+number+".html"
            if number in seen or data["files"][name]["url"]!="https://bd.iberiagraeca.net/fichas/"+number:
                raise ValueError("Check record membership "+number)
            raw = (BASE/name).read_text(encoding="utf-8")
            dates,context,marks = item(raw,number,site,code)
            if dates!=[int(a),int(b)] or dates[0]<dates[1]:
                raise ValueError("Check item chronology "+number)
            ids.append(int(number))
            seen.add(number)
            if context=="Indeterminado":
                unknown.append(int(number))
            if marks:
                marked.append([int(number),marks])
            periods.setdefault(a+"-"+b,[]).append(int(number))
        summary[bank] = {"ids":ids,"N":count,"marks":marked,"unknownContext":len(unknown),
                         "BCE":periods, "sourceSha256":data["files"][f"cig-{bank}.pdf"]["sha256"]}
    if seen!={n[3:-5] for n in data["files"] if re.fullmatch(r"cig\d+\.html",n)}:
        raise ValueError("Incomplete alignment of detail pages and lists")
    if summary["west"]["marks"]!=[[2579,["Griego"]]]:
        raise ValueError("Check known marked object and its comparators")
    return summary


def overlaps(dates):
    if any(not (0<late<=early<1200) for early,late in dates):
        raise ValueError("Use conventional positive BCE endpoints")
    early,late = min(a for a,b in dates),max(b for a,b in dates)
    return [early,late] if early>=late else None


def source_pixels(data):
    raw = subprocess.check_output(["pdftoppm","-q","-f","5","-l","5","-singlefile","-scale-to","1080",
                                   "-png",BASE/"arteaga.pdf"])
    im = Image.open(BytesIO(raw)).convert("L")
    for letter,number,a,b in data["drawings"]:
        if [letter,number] not in [["a",1984],["b",1985]]:
            raise ValueError("Check plate label")
        yield im.crop(a).transpose(Image.Transpose.ROTATE_270),Image.open(BASE/f"cig{number}.jpg").convert("L").crop(b)


def comparisons(data):
    # Compare each painted silhouette with both cards, keeping hand-selected crop bias explicit.
    pairs = list(source_pixels(data))
    def mask(im):
        return im.resize((64,64),Image.Resampling.LANCZOS).point(lambda v: 255 if v<158 else 0)
    def score(p,q):
        a,b = mask(p),mask(q)
        union = ImageStat.Stat(ImageChops.lighter(a,b)).sum[0]
        if union==0:
            raise ValueError("No dark pixels")
        return round(ImageStat.Stat(ImageChops.darker(a,b)).sum[0]/union,3)
    matrix = [[score(p,q) for _,q in pairs] for p,_ in pairs]
    if len(matrix)!=2 or not all(row[i]>row[1-i] for i,row in enumerate(matrix)):
        raise ValueError("Check paired and swapped illustrations")
    return {"rows":["5a","5b"],"columns":[1984,1985],"darkMaskIoU":matrix,"manualSelection":True,
            "independentObjectAuthentication":False}


def distances():
    places = json.loads(GEO.read_bytes())["features"]
    coords = {p["id"]:p["geometry"]["coordinates"] for p in places}
    if len(places)!=len(coords) or set(coords)!={"toscanos","cerro","name"}:
        raise ValueError("Check three map controls")
    def distance(k,j):
        lon,lat = map(radians,coords[k])
        u,v = map(radians,coords[j])
        return round(12742000*asin(sqrt(sin((lat-v)/2)**2+cos(lat)*cos(v)*sin((lon-u)/2)**2)))
    return {f"{i}-{j}":distance(i,j) for i,j in
            [("toscanos","cerro"),("toscanos","name"),("cerro","name")]}


def witnesses():
    def includes(name,keys):
        text = plain(BASE/name) if name.endswith(".html") else pdf(BASE/name)
        if not all(key in text for key in keys):
            raise ValueError(f"{name}: check {[k for k in keys if k not in text]}")
        return len(keys)
    return {f:includes(f,keys) for f,keys in {
        "west.pdf":["entre 6 y 7 metros","Corte 44","1,60 m.","en el empedrado","niveles púnicos",
                    "Fig. 3.1.9","Nivel 3","relleno constructivo","finales del siglo II d.C.","finales del siglo III d.C."],
        "bremen-86.pdf":["Rio de Velez","7 Kilometer","Wassertiefe von ca. 3 m","um 1490","um 1785"],
        "mark.pdf":["siglo VII a.C.","MAN inv. TM 67/152/1018","IGEP 329; SEG 51.1468.2","τορ[ος]"],
        "dig67-74.pdf":["1018 (64/99; 64/175) Vier Wandscherben"],
        "trade-oil.pdf":["Figura 11 Toscanos. Estrato IV a-b.","SOS con grafito griego","494.","67/152/1018","Ática por el comerciante"],
        "cig2579.pdf":["Museo de Málaga","TM 67/152/1018 Y 120/134","600 - 550","a la brosse","Incisa","Griego"],
        "hek-128.pdf":["Mainobora","FGH 1 F42"],
        "cig-east.pdf":["36.73592 | -4.10848"],
        "cig1984.html":["MM S/N 110","Ática","Copa","Fondo","ARTEAGA 1979, fig. 3, a"],
        "cig1985.html":["MM S/N 105","Ática","Cratera","Cuerpo","ARTEAGA 1979, fig. 3, b"],
        "cig2467.html":["TM 67/87/13","NIEMEYER 1984, Abb. 2g"],
        **{f"cig{n}.html":[f"MM S/N {n-2608}",f"ARTEAGA 1988, Abb. 6, {letter}"]
           for n,letter in zip([2683,2684,2685],"afg",strict=True)}}.items()}


def long_checks(root,data):
    for relative in (STRABO,WEST,ATLAS):
        validate(root/relative,read_index()[relative])
    sources = {}
    for name,(relative,*pages) in data["extracts"].items():
        if relative not in read_index():
            raise ValueError("Check extract source")
        for i,page in enumerate(pages,1):
            if name=="west.pdf":
                if str(page)!=pdf(BASE/name,i).split()[-1] or str(page)!=pdf(root/relative,page).split()[-1]:
                    raise ValueError("Check retained thesis folio")
            else:
                def raster(path,n):
                    pixels = subprocess.check_output(["pdftoppm","-q","-scale-to","1100","-singlefile",
                                                      "-f",str(n),"-l",str(n),path])
                    if not pixels.startswith(b"P6"):
                        raise ValueError("Check raster output")
                    return sha256(pixels).hexdigest()
                if raster(BASE/name,i)!=raster(root/relative,page):
                    raise ValueError("Check source reproduction "+name)
        sources[name]=len(pages)
    ref = check_xml(root/STRABO,{"3.4.2":["μαλακα","μαινακη","φωκαικων πολεων","απωτερω τησ καλπησ",
                                            "κατεσκαμμενη","ελληνικησ πολεωσ","φοινικικη τω σχηματι"]})
    return {"strabo":{"sha256":ref["sha256"],"sections":ref["sections"]},
            "comparedRastersExceptThesisFolios":sources,
            "atlas":targets(pdf(root/ATLAS,1283),["161.03.","161.04.","161.05."]),
            "thesis":read_index()[WEST][1],"atlasSha256":read_index()[ATLAS][1]}


def build(data,root=None):
    if root:
        checked = long_checks(root,data)
    else:
        checked = json.loads(OUT.read_bytes())["largeFiles"]
        if [checked["strabo"]["sha256"],checked["thesis"],checked["atlasSha256"]]!=[
                read_index()[name][1] for name in (STRABO,WEST,ATLAS)]:
            raise ValueError("Stale source check")
    records = census(data)
    dates = {n:list(map(int,key.split("-"))) for rows in records.values() for key,ids in rows["BCE"].items() for n in ids}
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"placesSha256":sha256(GEO.read_bytes()).hexdigest(),
            "edition":k.REV,"sources":witnesses(),"largeFiles":checked,"metres":distances(),"catalogue":records,
            "images":comparisons(data),"markedRecords":sum(len(r["marks"]) for r in records.values()),
            "indeterminateContexts":sum(r["unknownContext"] for r in records.values()),
            "figure5ManufactureOverlapBCE":overlaps([dates[1984],dates[1985]]),
            "earlierPlatformMatchesBCE":overlaps([dates[n] for n in (2683,2684,2685)]),
            "catalogueReceiptEqualsLocalWriting":False,"mouthClosureDated":False,"identityEstablished":False}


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
    print("Vélez: catalogue, plates, river and names checked.")
