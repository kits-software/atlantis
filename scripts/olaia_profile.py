"""Audit map/section scales and the northern excavation labels; no georeferencing."""
import argparse
from hashlib import sha256
import json
from math import dist, hypot
from pathlib import Path

from helike_event import PHASE, encode
from olaia import INPUT, match
from source_archive import CACHE, read_index, validate

BASE = PHASE / "olaia-profile.json"
# Manual readings on the listed Poppler crops; dots, not number labels.
READINGS = {
    "render": "pdftoppm -singlefile -scale-to 3400 -png; crop x,y,width,height from page top left; local pixels",
    "map": {"page": 229, "crop": [280,190,1360,1400], "barCrop": [610,1870,700,110],
            "scale": [74,579,300], "station": {"04":[609,647], "06":[641,713],
            "01":[998,1018], "03":[975,1075], "02":[976,1110]}, "sandEdge":[629,687]},
    "south": {"page":230, "crop":[470,270,1750,1170], "scale":[78,1664,41],
              "station":{"01":311,"03":866,"02":1314}, "depthTicks":[213,992,6]},
    "north": {"page":230, "crop":[470,1630,1750,660], "scale":[60,1658,130],
              "station":{"06":1096,"04":1584}, "sandEdge":1301, "depthTicks":[128,567,8],
              "sandY":[248,283]},
}
# Table 3. Cal BP limits given old to young; retain disconnected intervals.
# Figure 5 only prints six ages vs seven table rows. Do not assign its basal date twice.
AGES = [
    ["02",174231,1.75,2.0,[[2350,2300],[2250,2170]]],
    ["02",174232,2.45,2.45,[[2840,2730]]],
    ["02",174233,2.7,2.9,[[2790,2740]]],
    ["02",174234,3.5,3.5,[[3900,3600]]],
    ["02",174235,4.5,5.0,[[4830,4420]]],
    ["02",174236,6.1,6.25,[[4710,4490]]],
    ["02",174237,6.25,6.4,[[4410,4210]]],
    ["04",174238,3.7,3.7,[[3170,2940]]],
    ["04",174239,3.9,4.0,[[3600,3400]]],
    ["04",174240,4.75,4.85,[[3350,3040]]],
    ["04",174241,6.2,6.3,[[4300,4080]]],
    ["06",174242,4.3,4.3,[[3440,3270]]],
    ["06",174243,8.0,8.0,[[4840,4610]]],
]

# Figure, number, sector, square, layer; one row per explicit S0/S1 grid label.
POTS = [
    [7,3,0,28,1],[7,4,1,21,1],[7,7,1,6,1],[7,8,1,25,1],
    [8,3,1,25,2],[8,4,1,25,1],[8,5,1,19,2],
    [9,1,0,30,1],[9,2,1,20,1],[9,3,1,26,1],
    [13,2,1,11,1],[13,4,0,21,1],
]
TOTALS = {7:8,8:5,9:3,10:3,11:8,12:5,13:8,14:7}
CONVENTIONAL = [(2290,40),(2640,50),(2640,40),(3480,60),(4090,70),(4430,40),
                (4220,40),(3240,40),(3280,40),(3350,60),(4130,40),(3480,40),(4550,50)]
PLUS = {174231,174232,174233,174234,174235,174239}


def interval(span, scale, radius):
    # Bound displacement of each picked end, and of both scale ends.
    a,b,length = scale
    if not (b-a > 2*radius >= 0 and length > 0 and span > 0):
        raise ValueError("Invalid graphical scale")
    return [round(max(span-2*radius,0)*length/(b-a+2*radius),2),
            round(span*length/(b-a),2), round((span+2*radius)*length/(b-a-2*radius),2)]


def compare(picks, error=8):
    result = {}
    plan = picks["map"]
    for field,a,b in (("north","06","04"), ("north","06","edge"), ("south","01","02"),
                      ("south","03","02"), ("south","01","03")):
        sec = picks[field]
        if b=="edge":
            point,x = plan["sandEdge"],sec["sandEdge"]
        else:
            point,x = plan["station"][b],sec["station"][b]
        dx = dist(point,plan["station"][a])
        dy = abs(x-sec["station"][a])
        m = interval(dx,plan["scale"],error)
        s = interval(dy,sec["scale"],error)
        result[a+"-"+b] = {"mapM":m, "sectionM":s, "overlap":max(m[0],s[0])<=min(m[2],s[2])}
    return result


def chronology(rows, north):
    if [r[1] for r in rows] != list(range(174231,174244)):
        raise ValueError("Check thirteen Santa Olaia assays")
    zero,end,metres = north["depthTicks"]
    if not end>zero or metres<=0:
        raise ValueError("Invalid depth axis")
    def depth(y):
        return round(metres*(y-zero)/(end-zero),2)
    result = {}
    reversals = []
    for core,lab,lo,hi,ranges in rows:
        if not (core in {"02","04","06"} and 0<lo<=hi<=10 and ranges and
                all(old>=young>0 for old,young in ranges)):
            raise ValueError("Invalid sample record")
        older_end, younger_end = max(r[0] for r in ranges),min(r[1] for r in ranges)
        for c,other,_,base,other_ranges in rows:
            if c==core and lo>=base and lab!=other and older_end < min(r[1] for r in other_ranges):
                reversals.append([other,lab])
        if core=="06":
            result[str(lab)] = {"tableM":lo,"distanceBelow3m":round(lo-3,2),
                                "reportedCalBP":ranges, "labOlderThan2600":younger_end>2600}
    # Read the black bars, not the text baselines. These associations by order are provisional.
    bars = {"174242":329,"174243":562}
    for key,y in bars.items():
        result[key].update({"barY":y,"plottedM":depth(y),"offsetM":round(result[key]["tableM"]-depth(y),2)})
    comparisons = []
    for a,b in reversals:
        av,ae = CONVENTIONAL[a-174231]
        bv,be = CONVENTIONAL[b-174231]
        comparisons.append({"pair":[a,b],"sameFlag":(a in PLUS)==(b in PLUS),
                            "conventionalDifference":av-bv,"labErrors":round((av-bv)/hypot(ae,be),2)})
    return {"sandDrawnM":[depth(y) for y in north["sandY"]],"cores06":result,
            "conventionalAgeChecks":comparisons,
            "inBand06":[lab for core,lab,lo,hi,_ in rows if core=="06" and hi>=2 and lo<=3],
            "disjointInversionsShallowDeep":reversals,
            "directNorthernBeachDate":"unknown","continuousPassage":"unknown"}


def centre(sector, square):
    return (sector*6+(square-1)%6,(square-1)//6)


def grid(inventory, pots):
    refs = match(inventory)["youngerCandidates"]
    if (len(pots)!=12 or len({(f,n) for f,n,*_ in pots})!=len(pots)
            or any(f not in TOTALS or n not in range(1,TOTALS[f]+1) or s not in (0,1)
                   or q not in range(1,37) or layer not in (1,2) for f,n,s,q,layer in pots)):
        raise ValueError("Check labels, unique illustration IDs and grid")
    teeth = [r for r in inventory["late"] if r[0] in refs]
    cross = {}
    for fig,n,s,q,layer in pots:
        key = f"{fig}.{n}"
        cross[key] = {"squareTo16M":round(4*dist(centre(1,16),centre(s,q)),2),
                      "sameSquare":[r[0] for r in teeth if r[2:4]==[s,q]],
                      "sameLabel":[r[0] for r in teeth if r[2:5]==[s,q,layer]]}

    return {"drawings":sum(TOTALS.values()), "gridKeys":len(cross),"labelTests":cross,
            "profileLabel":[1,16,2], "teethInProfileSquare":[r[:2] for r in teeth if r[2:4]==[1,16]],
            "rightControls":[r[0] for r in inventory["late"] if r[2:6]==[1,16,2,"R"]],
            "allPossibleTeeth":refs, "assayToSquare":None, "profileToCore":None}


def sources(root):
    index = read_index()
    files = {}
    for family,names in {"portugal":["section.pdf","silva.pdf","ports.pdf","cat.pdf"],
                         "olaia":["plans.pdf","sone.pdf","row5.jpg","bone.pdf"]}.items():
        info = json.loads((PHASE/(family+"-inputs.json")).read_bytes())["files"]
        for name in names:
            spec = info[name]["bytes"],info[name]["sha256"]
            key = family+"/"+name
            if key in index:
                if index[key]!=spec:
                    raise ValueError(f"Check archive identity for {key}")
                if root:
                    validate(root/key,spec)
            else:
                validate(CACHE/key,spec)
            files[key] = spec[1]
    return files


def build(root=None):
    files = sources(root)
    inventory = json.loads(INPUT.read_bytes())["inventory"]
    runs = {str(k):compare(READINGS,k) for k in (4,8,16)}
    assert len(AGES) == len(CONVENTIONAL)
    return {"asOf":"2026-12-15","sources":files, "inventoryInputSha256":sha256(INPUT.read_bytes()).hexdigest(),
            "observations":READINGS,"assays":["core, Beta suffix, depth m from, to, cal BP ranges",AGES],
            "ceramics":["fig, item, sector, square, layer",POTS], "figureTotals":TOTALS,
            "distanceBounds":"min / nominal / max. Radius in rendered pixels per pick and scale end.",
            "conventionalBpAndError":CONVENTIONAL,"markedLocalCorrection":sorted(PLUS),
            "distance":runs,"tested":list(runs["4"]),
            "compatible":{k:[p for p,v in run.items() if v["overlap"]] for k,run in runs.items()},
            "depth":chronology(AGES,READINGS["north"]), "grid":grid(inventory,POTS),
            "ironAgePassage":"unknown", "identity":"not-supported"}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--restored", type=Path)
    args = parser.parse_args()
    output = encode(build(args.restored))+"\n"
    if args.check:
        if BASE.read_text()!=output:
            raise SystemExit("Section replay mismatch")
    else:
        BASE.write_text(output)
