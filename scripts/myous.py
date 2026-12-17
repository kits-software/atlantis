"""Audit Myous rock limits, named routes and the Acropolis water evidence."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from math import asin, cos, isclose, radians, sin, sqrt
from pathlib import Path
import re
import subprocess
from xml.etree import ElementTree as ET

from euboea import plain, targets, STRABO, check_xml
from helike_event import PHASE, ROOT, encode
import kerne_text as k
from source_archive import CACHE, read_index, validate
from water_text import canonical

BASE = CACHE/"myous"
INPUT = PHASE/"myous-inputs.json"
GEO = PHASE/"myous-places.geojson"
OUT = PHASE/"myous-check.json"
LAWS = "syracuse/data/tlg0059/tlg034/tlg0059.tlg034.perseus-grc2.xml"
ATLAS = "tahaddart/atlas.pdf"


def packet(root=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="myous" or len(data["files"])!=70:
        raise ValueError("Check file list")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.(pdf|html|png)",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or not 0<row["bytes"]<100_000_000):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576:
            if index.get("myous/"+name)!=spec:
                raise ValueError("Wrong archive record "+name)
            if root:
                validate(root/"myous"/name,spec)
        if spec[0]<=1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
    return data


def curve_paths(svg):
    tree = ET.fromstring(svg)
    paths = tree.findall(".//{*}path")
    def select(width):
        return [p for p in paths if p.get("stroke-width")==width]
    def points(path):
        vals = [float(s) for s in re.findall(r"-?\d+(?:\.\d+)?(?:e[+-]?\d+)?",path.get("d"))]
        a,b,c,d,x,y = map(float,path.get("transform")[7:-1].split(","))
        if b or c or a<=0 or d>=0 or len(vals)%2:
            raise ValueError("Unexpected coordinate system")
        return [(x+u*a,y+v*d) for u,v in zip(vals[::2],vals[1::2],strict=True)]
    axes, = [points(p) for p in select("0.295") if p.get("d").count("M ")==14]
    curves = {"dashed" if p.get("stroke-dasharray") else "solid":points(p)
              for p in select("0.737") if p.get("d").count("C ")>=6}
    xt = [x for x,y in axes[:12:2]]
    yt = [y for x,y in axes[12::2]]
    if (len(xt)!=6 or len(yt)!=8 or sorted(curves)!=["dashed","solid"]
            or not all(47<v-u<49 for u,v in zip(xt,xt[1:]))
            or not all(23<v-u<25 for u,v in zip(yt,yt[1:]))):
        raise ValueError("Reinspect Figure 2 tick labels")
    return xt,yt,curves


def interpolate(points,x):
    if (len(points)-1)%3:
        raise ValueError("Non-cubic curve")
    for pos in range(0,len(points)-1,3):
        part = points[pos:pos+4]
        if part[0][0]>part[-1][0]:
            part.reverse()
        if not part[0][0]<=x<=part[-1][0]:
            continue
        if sorted(part)!=part:
            raise ValueError("Non-monotone curve")
        def at(t,dim):
            a,b,c,d = [p[dim] for p in part]
            v = 1-t
            return v**3*a+3*v*v*t*b+3*v*t*t*c+t**3*d
        low,high = 0,1
        for _ in range(52):
            t = (high+low)/2
            if at(t,0)<x:
                low=t
            else:
                high=t
        assert abs(at(t,0)-x)<1e-6
        return at(t,1)
    raise ValueError("Outside plotted time axis")


def ceiling(level,data):
    if not -10<level<5 or data["innerRockM"]!=[["MYU 2",-0.45],["MYU 4",-1.35]]:
        raise ValueError("Check bare-rock bounds")
    return [round(level-z,2) for _,z in data["innerRockM"]]


def sealevel(data):
    svg = subprocess.run(["pdftocairo","-svg","-f","1","-l","1",BASE/"report-229.pdf","-"],
                         capture_output=True,check=True).stdout
    xt,yt,curves = curve_paths(svg)
    # First vertical tick: 4000 BCE; fifth: era boundary. Horizontal ticks are −1 through −8 m.
    sx = (xt[-1]-xt[0])/5000
    sy = (yt[-1]-yt[0])/7
    values = []
    for year in [-500,-428,-350,-300,-200,-160,-100,1,100]:
        x = xt[4]+year*sx
        solid,dashed = [-1-(interpolate(curves[key],x)-yt[0])/sy for key in ("solid","dashed")]
        values.append([year,round(solid,2),round(dashed,2),*ceiling(solid,data)])
    return {"horizontalTicks":[round(x,2) for x in xt],"verticalTicks":[round(y,2) for y in yt],
            "columns":["signed plot year","local solid m","motion-adjusted dashed m",
                       "solid minus MYU2 rock m","solid minus MYU4 rock m"],
            "illustrativeOnly":True,"model":values,
            "early":[[name,v,*ceiling(v,data)] for name,v in data["olderWater"]]}


def distances():
    places = json.loads(GEO.read_bytes())["features"]
    coords = {p["id"]:p["geometry"]["coordinates"] for p in places}
    if len(places)!=len(coords) or len(coords)!=8:
        raise ValueError("Check eight map controls")
    def distance(k,j):
        lon,lat = map(radians,coords[k])
        u,v = map(radians,coords[j])
        return round(12742000*asin(sqrt(sin((lat-v)/2)**2+cos(lat)*cos(v)*sin((lon-u)/2)**2)))
    return {f"{i}-{j}":distance(i,j) for i,j in [("myous","vici"),("vici","hormos"),
            ("myous","bafa"),("well","klepsydra"),("well","ask")]}


def texts():
    specs = {"0016": {"2.10.1":["μεμφιν","κολποσ θαλασσησ","μαιανδρου πεδιον"],
                     "2.10.3":["αχελωου","εχιναδων","ηπειρον πεποιηκε"],
                     "5.32.1":["διηκοσιασ τριηρεασ"],"5.33.1":["εκ τησ μιλητου","εν χιω"],
                     "5.36.4":["πλωσαντα εσ μυουντα","στρατοπεδον","τησ ναξου"],
                     "5.37.1":["ιητραγορεω","συλλαβοντοσ"],"6.8.1":["μυησιοι τρισι νηυσι"]},
             "0003":{"3.19.1":["ναυσ δωδεκα"],"3.19.2":["εκ μυουντοσ αναβασ","μαιανδρου πεδιου"],
                     "2.102.3":["εχιναδων","προσχοι","ηπειρωνται"]},
             "0525":{"7.2.10":["μυουντοσ δε οι οικητορεσ","εξελιπον την πολιν"],
                     "7.2.11":["κολποσ εσειχεν ου μεγασ","αποτεμομενοσ τον εσπλουν τη ιλυι","κωνωπεσ",
                               "εσ μιλητον","διονυσου ναοσ","αταρνειτασ"]}}
    result = {}
    for author,checks in specs.items():
        path,raw = canonical(f"tlg{author}.tlg001")
        doc = ET.fromstring(raw)
        output = {}
        for label,phrases in checks.items():
            selected = k.section(doc,*zip(("book","chapter","section"),map(int,label.split(".")),strict=True))
            output[label] = k.check(k.body(selected),phrases)
        result[author] = {"sha256":sha256(raw).hexdigest(),"path":path,"sections":output}
    p = CACHE/"kerne/scylax.xml"
    if sha256(p.read_bytes()).hexdigest()!=json.loads((PHASE/"kerne-inputs.json").read_bytes())["files"]["scylax.xml"]["sha256"]:
        raise ValueError("Check Greek edition")
    result["Scylax102"] = k.check(k.body(k.section(ET.parse(p),("section",102))),
                                  ["μυουσ","κελενδερισ","λιμην αφροδισιοσ"])
    passage = "Myus Harbour, which is also called Aphrodite's Harbour; it is a large harbour with a winding entrance"
    for file in ("vici.html","eryth.html"):
        result[file] = targets(plain(BASE/file),[passage,"three islands"])
    result["vitruv"] = targets(plain(BASE/"vitruv.html"),["Myunta, quae olim ab aqua est devorata","suffragium Milesiis"])
    result["arbitration"] = targets(plain(BASE/"arb.html"),["temple of Apollo at Myous"])
    return result


def contrast():
    anchors = {
        "031":{"20e":["παλαια εργα","ηφανισμενα"],"24e":["τοτε γαρ πορευσιμον"],
               "25d":["ατλαντισ νησοσ","δυσα ηφανισθη","απορον","πηλου","ιζομενη"]},
        "032":{"108e":["σεισμων δυσαν απορον πηλον"],"109d":["ονοματα σεσωται","εργα","ηφανισθη"],
               "111a":["αγχιβαθεσ"],"111b":["χωμα","προχοι","εισ βαθοσ αφανιζεται"],
               "111d":["κρηνων και ποταμων","ιερα λελειμμενα"],
               "112a":["μια γενομενη νυξ","σεισμων","δευκαλιωνοσ"],
               "112b":["εξωθεν","δημιουργων","γεωργων","επανω το μαχιμον","προσβορρα"],
               "112c":["κρηνη δ ην μια"],"112d":["αποσβεσθεισησ υπο των σεισμων","ναματα μικρα"],
               "113e":["θερμον ψυχρον"],"117a":["του ψυχρου και τη του θερμου"]}}
    return {n:check_xml(CACHE/f"syracuse/data/tlg0059/tlg{n}/tlg0059.tlg{n}.perseus-grc2.xml",items)
            for n,items in anchors.items()}


def long_checks(root):
    for path in (STRABO,LAWS,ATLAS):
        validate(root/path,read_index()[path])
    strabo = check_xml(root/STRABO,{"14.1.10":["εκβολην του μαιανδρου","τεναγωδησ","αναπλευσαντι",
            "υπηρετικοισ σκαφεσι τριακοντα σταδιουσ","πολισ μυουσ","ολιγανδριαν"],
            "16.4.5":["μυοσ ορμον","αφροδιτησ ορμον","τον εισπλουν","νησουσ τρεισ","θηβαιδα"],
            "16.4.24":["μυοσ ορμον","κοπτον","καμηλοισ","νειλου"]})
    def pdf(name,page):
        return " ".join(subprocess.check_output(["pdftotext","-q","-layout","-f",str(page),"-l",str(page),
                            root/name,"-"],encoding="utf-8").split())
    return {"strabo":strabo,
            "Laws":check_xml(root/LAWS,{"682b":["ιλιον","ποταμουσ"]}),
            "bafa":targets(pdf("myous/bafa.pdf",8),["AA91152 88","466075","470525","AA91151","466076 186","498189","AA91153"]),
            "landing":targets(pdf("myous/van.pdf",268),["AP 2557","AP 2574","132–134"]),
            "atlas":targets(pdf(ATLAS,1283),["161.03.","161.04.","161.05."])}


def measure(data):
    for _,collar,depth,elev,_ in data["depths"]:
        if not (0<depth<15 and isclose(collar-depth,elev,abs_tol=1e-8)):
            raise ValueError("Check collar and depth")
    bafa = data["bafa"]
    if ([r[1] for r in bafa]!=[88,138,139,145,186,189,240,298,298] or
            len(set(r[0] for r in bafa))!=9 or any(not 0<r[3]<r[2] for r in bafa)):
        raise ValueError("Check Bafa depth and row identities")
    offsets = []
    for i,j in [(1,2),(7,8)]:
        a,b = bafa[i],bafa[j]
        offsets.append([a[0],b[0],a[2]-b[2],round((a[3]**2+b[3]**2)**.5,1)])
    index = "\n".join(subprocess.check_output(["pdftotext","-q","-layout",BASE/f"broneer-{n}.pdf","-"],
                                             encoding="utf-8") for n in (115,116))
    for label,ident,_ in data["wells"]["vessels"]:
        if not re.search(r"\b"+label[-1]+r"\s+A\.?P\.\s*"+str(ident)+r"\b",index):
            raise ValueError("Check original plate index "+label)
    count,capacity = data["wells"]["containers"]
    if (count,capacity)!=(5,.227):
        raise ValueError("Check reported containers and units")
    return {"BafaRawAgeDifferencesNotLocalOffsets":offsets,"bailingContainerCapacityL":round(1000*count*capacity),
            "plateLetterAndInventoryMatches":len(data["wells"]["vessels"]),
            "closureDated":False,"waterFailureEstablished":False,"identityEstablished":False}


def build(data,root=None):
    if root:
        checked = long_checks(root)
    else:
        checked = json.loads(OUT.read_bytes())["largeFiles"]
        if checked["strabo"]["sha256"]!=read_index()[STRABO][1]:
            raise ValueError("Stale Strabo check")
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"placesSha256":sha256(GEO.read_bytes()).hexdigest(),
            "edition":k.REV,"sources":texts(),"largeFiles":checked,"sea":sealevel(data),
            "Plato":contrast(),"controls":measure(data),"metres":distances()}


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
    print("Myous profile, route, manuscript edition and inventory checks passed.")
