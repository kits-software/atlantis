"""One-sided shell-age tests. Do not equate time of growth and deposition."""
from __future__ import annotations

import argparse
import json
from math import hypot

import atlas_offsets as o
import tahaddart as t

OUT = t.PHASE/"tahaddart-ages.json"
SCENARIOS = [
    o.c.Scenario("paper","Marine20",0,0,"2023 no local correction"),
    o.c.Scenario("modern","Marine20",-122,66,"1921 Mohammedia oyster, Soulet et al., S1 row 3; stress only"),
    o.c.Scenario("stress","Marine20",-300,0,"Illustrative negative offset, not a local estimate")
]


def compare(intervals):
    old = min(bounds[0] for bounds in intervals)
    young = max(bounds[1] for bounds in intervals)
    return [old,young] if old>=young else None


def one(curve,scenario,age,sd,fine=False):
    a = o.c.calibrate(curve,scenario,1,age,sd)
    d = o.c.calibrate(curve,scenario,.25,age,sd) if fine else a
    bounds,mass = d.hpd(o.c.HPD_LEVEL)
    assert mass>=o.c.HPD_LEVEL
    tests = {}
    for year in (3150,3073,2700,o._older_than_cutoff(595),o._older_than_cutoff(411),o._older_than_cutoff(347)):
        at = d.interval_mass(year,55000)
        tests[str(year)] = float(f"{at:.7g}")
        if fine:
            assert abs(a.interval_mass(year,55000)-at)<.0001
    return {"yrStep":d.step,"hpd95_45Signed":o.g._hpd_signed_years(bounds),
            "hpdEdgesCalBP":bounds,"olderThanCalBPMass":tests}


def build():
    sel = t.dates(json.loads(t.ASSAYS.read_bytes()))
    spain = json.loads((t.PHASE/"rajaldabas-chronology.json").read_bytes())["rows"]
    ref = compare([[r["oldCalBP"],r["youngCalBP"]] for r in spain])
    if ref!=[3203,3073] or [r["core"] for r in spain]!=["S7","S11","MT1","MT3"]:
        raise ValueError("Check published Spanish comparison")
    curves,pins = o._curves(o.c.CACHE)
    curve = curves["Marine20"]
    results = {}
    for scenario in SCENARIOS:
        results[scenario.id] = {"basis":scenario.basis,"offsetAndSD":[scenario.delta_r,scenario.sigma_delta_r],
            "byDepth":{str(r[2]):one(curve,scenario,r[4],r[5],r[2]==214) for r in sel}}
    same_curve = {r["core"]:one(curve,SCENARIOS[0],r["age"],r["sigma"]) for r in spain}
    spans = [r[7] for r in sel]
    envelope = [[max(a for a,b in block),min(b for a,b in block)] for block in (spans[:2],spans[2:])]
    # Reverse the age equation, not the inequality: a more negative offset
    # requires older calendar material for a given measured carbon age.
    return {"samplesSha256":t.sha256(t.ASSAYS.read_bytes()).hexdigest(),
            "spainSha256":t.sha256((t.PHASE/"rajaldabas-chronology.json").read_bytes()).hexdigest(),
            "curve":pins["Marine20"],"condition":"Uniform calendar grid. Mass for shell formation before cutoff; "
            "not a depositional posterior. Scenario parameters conditional, not a local reservoir history.",
            "spanIntersectionAllFour":compare(spans),"envelopes":envelope,
            "intersectionOfEnvelopes":compare(envelope),"SpainPublishedOuterIntersection":ref,
            "oldest214MinusYoungestSpanishComparisonBP":spans[0][0]-ref[1],
            "rawAgeDifferenceAndZ":[[b[4]-a[4],round((b[4]-a[4])/hypot(a[5],b[5]),3)]
                                     for a,b in [(sel[0],sel[1]),(sel[2],sel[3]),(sel[0],sel[3])]],
            "meanCurveDeltaRNeededFor214":{str(k):round(sel[0][4]-curve.estimate(k)[0],2) for k in (3073,3150)},
            "scenarios":results,"SpainMarine20ZeroSensitivity":same_curve}


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    t.emit(OUT,build(),parser.parse_args().check)
    print("Marine20 one-sided tests replayed.")
