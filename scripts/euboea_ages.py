"""Test the direction of the Kynos shell constraint under explicit correction histories."""
from __future__ import annotations

import argparse
import json
from hashlib import sha256
import math

import atlas_offsets as o
from helike_event import PHASE, encode

INPUT = PHASE/"euboea-inputs.json"
OUT = PHASE/"euboea-ages.json"


def model(curve,params,age,sd):
    coarse = o.c.calibrate(curve,params,1,age,sd)
    dist = o.c.calibrate(curve,params,.25,age,sd)
    spans,mass = dist.hpd(o.c.HPD_LEVEL)
    assert mass>=o.c.HPD_LEVEL
    tests = {}
    for year in (-426,-347,1,105,201,400,551):
        young,old = o.g._printed_window_cal_bp((year,year),"event")
        value = dist.interval_mass(young,55000)
        err = abs(coarse.interval_mass(young,55000)-value)
        assert err < .0001
        tests[str(year)] = float(f"{value:.8g}")
    return {"yrStep":dist.step,"conventionalInput":age,"curve":params.curve,
            "dR":[params.delta_r,params.sigma_delta_r],"basis":params.basis,
            "hpdCalBPEdges":spans,"signed95_45":o.g._hpd_signed_years(spans),
            "formedByEndOfSignedYear":tests}


def build():
    record = json.loads(INPUT.read_bytes())
    layer,above = record["stratigraphy"]["assays"]
    if layer[:2]!=["T","marine bivalve"] or above[:2]!=["B1","charcoal"]:
        raise ValueError("Check materials and horizon order")
    for r in (layer,above):
        if not (all(type(v) is int for v in r[2:]) and 0<r[3]<r[2]<5000 and r[4]<r[5]):
            raise ValueError("Check assay fields")
    curves,pins = o._curves(o.c.CACHE)
    age,sd = layer[2:4]
    scenarios = [
        ("raw",age,"Marine20",0,0,"Assume 2450 is conventional, no local adjustment"),
        ("noti",age,"Marine20",-58,85,"Published Aegean comparison, not a local estimate"),
        ("psatha",age,"Marine20",154,52,"Published Psatha choice only, older offset provenance"),
        ("undo320",age+320,"Marine20",0,0,"Only if an undocumented 320-year subtraction like that at the hill preceded reporting"),
        ("undo320noti",age+320,"Marine20",-58,85,"Combined sensitivity, not a preferred model"),
        ("alreadyAtmospheric",age,"IntCal20",0,0,"Only if an appropriate total reservoir correction already made this air-equivalent")
    ]
    outputs = {}
    for tag,a,kind,dr,ds,basis in scenarios:
        outputs[tag] = model(curves[kind],o.c.Scenario(tag,kind,dr,ds,basis),a,sd)
    midpoint = 1949+426
    mu,sigma = curves["Marine20"].estimate(midpoint)
    need = age-mu
    z = need / math.hypot(sigma,sd)
    return {"inputSha256":sha256(INPUT.read_bytes()).hexdigest(),"curves":pins,
            "condition":"Uniform calendar age prior. Output is material age, not chance of a tsunami. "
            "No stratigraphic constraint, shell residence time, charcoal inbuilt age or error in association imposed.",
            "simpleSubtractionBce":[age+sd-1950,age-sd-1950],
            "event426":{"calBP":midpoint,"predictedMarine14C":round(mu,2),"curveSD":round(sigma,2),
                        "centralDeltaRIfRaw":round(need,2),"standardizedDifferenceIfZero":round(z,3)},
            "T":outputs,"B1":model(curves["IntCal20"],o.TERRESTRIAL,*above[2:4])}


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    text = encode(build())+"\n"
    if parser.parse_args().check:
        if OUT.read_text()!=text:
            raise ValueError("Check calibrated results")
    else:
        OUT.write_text(text,encoding="utf-8")
    print("Six X2 shell scenarios and the separate B1 charcoal replayed.")
