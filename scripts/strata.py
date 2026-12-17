"""Cross-check Montilla core geometry and the published radiocarbon sequence."""
from __future__ import annotations

import argparse
from collections import Counter
from hashlib import sha256
from itertools import pairwise
import json
from math import dist, hypot, isfinite
from pathlib import Path
import re

import atlas_offsets as o
from helike_event import PHASE, ROOT, encode
from source_archive import CACHE, read_index, validate

BASE = CACHE/"strata"
INPUT = PHASE/"strata-inputs.json"
OUT = PHASE/"strata-check.json"
SHELL = o.c.Scenario("guadiaro","Marine20",-160,25,"May et al. Table 1, note a.")


def packet(originals=None):
    data = json.loads(INPUT.read_bytes())
    if data["caseId"]!="strata" or len(data["files"])!=13:
        raise ValueError("Check input packet")
    index = read_index()
    for name,row in data["files"].items():
        if (not re.fullmatch(r"[a-z0-9-]+\.pdf",name) or not row["url"].startswith("https://")
                or not re.fullmatch("[0-9a-f]{64}",row["sha256"]) or type(row["bytes"]) is not int):
            raise ValueError("Check file identity")
        spec = row["bytes"],row["sha256"]
        if spec[0] > 1048576 and index.get("strata/"+name)!=spec:
            raise ValueError("Bad archive receipt for "+name)
        if spec[0] <= 1048576 or (BASE/name).exists():
            validate(BASE/name,spec)
        if originals and spec[0]>1048576:
            validate(originals/name,spec)
    return data


def comparison(older,fig):
    rows = older["sherds"]
    if (len(rows)!=8 or not all(0<d<10 and -5<z<5 and age in (2600,2800) and label
                               for d,z,age,label in rows)
            or any(a[0]>=b[0] for a,b in pairwise(rows))):
        raise ValueError("Expected eight ordered observations")
    heads = [round(d+z,2) for d,z,_,_ in rows]
    if len(set(heads))!=1 or not 0<older["baseDepth"]<10 or not -5<older["baseLevel"]<0:
        raise ValueError("Review core level arithmetic")
    alt = round(older["baseDepth"]+older["baseLevel"],2)
    a,b,length = fig["scaleBar"]
    w,h = fig["size"]
    points,s = fig["points"],fig["stressPx"]
    if ([w,h]!=[2050,2397] or length!=50 or not 0<s<=5 or not 0<=a<b-2*s<w
            or set(points)!={"39","M7,8","M1"} or len(set(map(tuple,points.values())))!=3
            or not all(0<=x<w and 1570<=y<h for x,y in points.values())):
        raise ValueError("Use inset pixels and its 50 m scale")
    offsets = {}
    for p,q in (("39","M7,8"),("M7,8","M1"),("39","M1")):
        d = dist(points[p],points[q])
        # Perturb each centre by s per axis and each end of the ruler by s horizontally.
        r = 2*hypot(s,s)
        offsets[p+" to "+q] = [round(x*length/t,1) for x,t in
                               [(d,b-a),(max(0,d-r),b-a+2*s),(d+r,b-a-2*s)]]
    return {"impliedHeadsM":heads,"otherHeadM":alt,"differenceM":round(alt-heads[0],2),
            "commonDatumProven":False,"distancesM_CentralLowHigh":offsets,
            "bounds":"Pixel sensitivity only, excluding map registration and station uncertainty."}


def validated(data):
    rows = data["assays"]
    supplement = data["depthSupplement"]
    if (len(rows)!=21 or len(set(r[0] for r in rows))!=21 or len(set(r[1] for r in rows))!=21
            or [r[0] for r in rows if r[3] is None]!=["UBA31182"] or set(supplement)!={"UBA31182"}
            or supplement["UBA31182"]["depth"]!=6.4 or not supplement["UBA31182"]["source"]):
        raise ValueError("Recheck Table 1 and p. 142")
    groups,heads = {},{}
    for lab,sample,head,depth,mat,bp,sd,old,young in rows:
        core = sample.split("/")[0]
        if depth is None:
            depth = supplement[lab]["depth"]
        if (not re.fullmatch(r"UBA\d{5}",lab) or not all(isfinite(x) for x in (head,depth,bp,sd,old,young))
                or not 0<head<6 or not 0<depth<18 or not 0<sd<bp<12000 or not -10000<old<young<=1950
                or old*young==0 or head!=heads.setdefault(core,head) or not mat
                or (lab=="UBA31189")!=(sample.endswith(" M") and "bivalve" in mat)):
            raise ValueError("Bad assay "+lab)
        seq = groups.setdefault(core,[])
        if seq and depth<=seq[-1][1]:
            raise ValueError("Check depth order")
        seq.append((lab,depth,bp,sd,old,young,round(head-depth,2)))
    if {k:len(v) for k,v in groups.items()}!={"G2":4,"G6":3,"M1":1,"M2":3,"M3":4,"M4":4,"M7":2}:
        raise ValueError("Check core groups")
    return groups


def measure(groups):
    by_id = {r[0]:r for seq in groups.values() for r in seq}
    def gap(earlier,later):
        a,b = by_id[earlier][5],by_id[later][4]
        if a>=b:
            raise ValueError("Overlapping printed envelopes")
        return b-a-int(a<0<b)
    high,low = by_id["UBA29228"],by_id["UBA31182"]
    inversions = []
    for core,seq in groups.items():
        for a,b in pairwise(seq):
            if a[2]>b[2]:
                inversions.append({"core":core,"upper":a[0],"lower":b[0],
                                   "printedCalendarOverlap":max(a[4],b[4])<=min(a[5],b[5]),
                                   "sameCurve": "UBA31189" not in (a[0],b[0])})
    return {"countTransectB":sum(len(v) for k,v in groups.items() if k.startswith("M")),
            "G2":{"pair":[high[0],low[0]],"spacingCm":round(100*(low[1]-high[1]),2),
                  "difference14CBP":low[2]-high[2],"printedSeparationYears":gap(low[0],high[0])},
            "printedEndpointGapsYears":{"M7_to_M1":gap("UBA33451","UBA31177"),
                                        "G6_to_M1":gap("UBA31239","UBA31177"),
                                        "M1_to_G2":gap("UBA31177","UBA29228"),
                                        "M4_upper_charcoal_older_than_deeper_leaf":gap("UBA31187","UBA31190")},
            "adjacentRawAgeReversals":inversions}


def build(originals=None):
    data = packet(originals)
    groups = validated(data)
    curves,pins = o._curves(o.c.CACHE)
    results = {}
    for seq in groups.values():
        for lab,_,age,sigma,_,_,z in seq:
            sc = SHELL if lab=="UBA31189" else o.TERRESTRIAL
            distn = o.c.calibrate(curves[sc.curve],sc,1,age,sigma)
            bounds,coverage = distn.hpd(o.c.HPD_LEVEL)
            assert coverage>=o.c.HPD_LEVEL
            results[lab] = {"heightM":z,"curve":sc.curve,"HPD":o.g._hpd_signed_years(bounds)}
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),
            "publishedLevelComparison":comparison(data["bore39"],data["figure"]),"table":measure(groups),
            "curves":pins,"grid":"1 yr, signed years (BCE negative); separate from printed endpoint gaps",
            "hpdTarget":o.c.HPD_LEVEL,"ageOfMaterialOnly":results,
            "harbourProven":False,"eventDated":False,"transmissionProven":False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    p.add_argument("--originals",type=Path,help="Also verify full-size sources in this directory")
    args = p.parse_args()
    content = encode(build(args.originals))+"\n"
    if args.check:
        if OUT.read_text()!=content:
            raise SystemExit("Check strata replay")
    else:
        OUT.write_text(content)
