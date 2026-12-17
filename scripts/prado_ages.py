"""Sensitivity of the three reported shells, not a calendar age for port closure."""
import argparse
import json
from hashlib import sha256
from math import hypot

import atlas_offsets as o
from helike_event import PHASE,encode
from prado import INPUT,sources

OUT = PHASE/"prado-ages.json"
LOCAL_ANALOGUE = o.c.Scenario("guadiaro","Marine20",-160,25,
    "Published for the neighbouring Guadiaro, not measured for Guadarranque.")
GLOBAL = o.c.Scenario("global","Marine20",0,0,"Global curve, sensitivity only.")
SCENARIOS = (LOCAL_ANALOGUE, GLOBAL, *o.c.SCENARIOS[2:5])
CUTOFF = o._older_than_cutoff(347)


def validate_table(rows):
    if (len(rows)!=10 or len({r[0] for r in rows})!=10
            or [r[-1] for r in rows]!=["P"]*6+["H","Mo","M","M"]):
        raise ValueError("Check Table 18 counts/order")
    for lab,bore,depth,elevation,bp,width,mat in rows:
        if (len(depth)!=2 or len(elevation)!=2 or not 0<depth[0]<=depth[1]<20
                or not -10<elevation[0]<=elevation[1]<15 or not 0<width<bp):
            raise ValueError("Check row "+lab)
    p,m = rows[1],rows[7]
    if p[1:4]!=m[1:4] or p[1]!=8 or p[0]!="87/68" or m[0]!="87/16":
        raise ValueError("Not the published same-depth pair")
    return {"IDs":[p[0],m[0]],"plantMinusOysterBP":p[4]-m[4],
            "differenceSigmaIfIndependent":round(hypot(p[5]/2,m[5]/2),2),
            "equalLevelNotSameAge":True}


def summarize(row,curve,sc,full_width=False):
    age = row[4]
    sigma = row[5] if full_width else row[5]/2
    fine = o.c.calibrate(curve,sc,.25,age,sigma)
    annual = o.c.calibrate(curve,sc,1,age,sigma)
    hpd,covered = fine.hpd(o.c.HPD_LEVEL)
    prob = fine.interval_mass(CUTOFF,55000)
    err = abs(annual.interval_mass(CUTOFF,55000)-prob)
    assert covered >= o.c.HPD_LEVEL and err<.0001
    return {"labSD":sigma,"years95_45":o.g._hpd_signed_years(hpd),
            "olderThan347Mass":float(f"{prob:.8g}"),"annualCheckDelta":float(f"{err:.3g}")}


def build():
    meta,_ = sources()
    rows = meta["assays"]
    pair = validate_table(rows)
    curves,pins = o._curves(o.c.CACHE)
    scenarios = {s.id:[s.curve,s.delta_r,s.sigma_delta_r,s.basis] for s in SCENARIOS}
    shell = {r[0]:{s.id:summarize(r,curves[s.curve],s) for s in
                   (SCENARIOS if r[1]==8 else (LOCAL_ANALOGUE,GLOBAL))} for r in rows[-3:]}
    controls = {"misreadAs1SD":summarize(rows[7],curves["Marine20"],LOCAL_ANALOGUE,True),
                "atmosphericEndpointOnly":summarize(rows[7],curves["IntCal20"],o.TERRESTRIAL)}
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"pair":pair,"curves":pins,
            "conditional":"BP treated as conventional and uncorrected; normalization and prior adjustments unverified. "
                          "Printed half widths interpreted as 2 SD per p. 20. No measured local offset.",
            "unit":"Signed inclusive calendar labels (negative BCE; no year zero). Mass before 347 BCE excludes that year.",
            "cutoffCalBP":CUTOFF,"scenarios":scenarios,"shells":shell,"sensitivityOnly":controls,
            "eventAgeDetermined":False}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    content = encode(build())+"\n"
    if args.check:
        if OUT.read_text()!=content:
            raise SystemExit("Check date replay")
    else:
        OUT.write_text(content)
