"""What, if anything, do published Helike core ages require about the contact?"""
from __future__ import annotations

from hashlib import sha256
import json
import math
from pathlib import Path

import donana_calibration as c
from gades_calibration import _astronomical_year, _hpd_signed_years, _read_curve

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
CONFIG = PHASE / "helike-inputs.json"
OUT = PHASE / "helike-model.json"
INDEX = {15374: (1, 10), 15375: (1, 15), 15377: (8, 7), 15378: (8, 10),
         15379: (8, 19), 15380: (11, 8), 15387: (22, 12), 15388: (22, 14)}
COLUMNS = ["UtC", "HEL", "sample", "top", "bottom", "material", "14C BP", "sigma",
           "older 2sigma", "younger 2sigma"]


def read(meta):
    if (not isinstance(meta, dict) or meta.get("version") != 1
            or meta.get("curves") != "gades-inputs.json"
            or not isinstance(meta.get("study"), dict)):
        raise ValueError("Check Helike input version and curve registry")
    study = meta["study"]
    if (study.get("columns") != COLUMNS or not isinstance(study.get("samples"), list)
            or study.get("contact") != {"1": 6400, "8": 6800, "22": 7770}):
        raise ValueError("Check Engel table or contact depths")
    samples = {}
    for row in study["samples"]:
        if not isinstance(row, list) or len(row) != len(COLUMNS):
            raise ValueError("Invalid sample row")
        lab, core, item, top, base, material, age, sigma, old, young = row
        if (any(type(x) is not int for x in row[:5]+row[6:])
                or lab in samples or INDEX.get(lab) != (core, item)
                or not 0 < top <= base < study["contact"].get(str(core), math.inf)
                or not 0 < sigma < age or not old or not young or young < old
                or material not in {"peat", "charcoal", "seed", "plant fragment"}):
            raise ValueError(f"Check sample ID, depth, material or age: {lab}")
        samples[lab] = row
    if set(samples) != set(INDEX):
        raise ValueError("Incomplete Engel table")
    probes = meta.get("probes")
    if (not isinstance(probes, list) or any(type(y) is not int or not -3000 < y < 1500 or not y for y in probes)
            or sorted(set(probes)) != probes or not {-373, -372} <= set(probes)):
        raise ValueError("Invalid calendar probes")
    return samples


def rate_ranges(event, height, ages):
    """Intersect the height slab with each separate age component; never fill age gaps."""
    low, high = height
    assert 0 < low <= high
    spans = []
    for young, old in ages:
        if young >= event:
            continue
        lo = low / (event-young)
        hi = high / (event-old) if old < event else math.inf
        if spans and lo <= spans[-1][1]:
            spans[-1] = (spans[-1][0], max(hi, spans[-1][1]))
        else:
            spans.append((lo, hi))
    return spans


def common(*sets):
    spans = [(0.0, math.inf)]
    for bounds in sets:
        spans = [(max(a, c1), min(b, d)) for a, b in spans for c1, d in bounds if max(a, c1) < min(b, d)]
    return spans


def monotonic(event, from_deepest):
    # Choose the oldest feasible limit each time. This maximizes the remaining
    # room for the shallower samples. A touching edge by itself is not a fit.
    for ranges in from_deepest:
        oldest = max((min(event, b) for a, b in ranges if a < event), default=None)
        if oldest is None:
            return False
        event = oldest
    return True


def display(spans):
    return [[round(a, 6), round(b, 6) if math.isfinite(b) else None] for a, b in spans]


def screen(year, contacts, samples, ages):
    event = 1950 - _astronomical_year(year)
    limits = {}
    possible = {}
    for core in (1, 8, 22):
        ids = sorted((i for i in samples if samples[i][1] == core),
                     key=lambda i: -samples[i][3])
        possible[core] = monotonic(event, [ages[i] for i in ids])
        local = []
        for i in ids:
            top, bottom = samples[i][3:5]
            depth = contacts[str(core)]
            local.append(rate_ranges(event, (depth-bottom, depth-top), ages[i]))
        limits[core] = common(*local)
        assert not limits[core] or possible[core]
    return {"year": year, "calBP": event, "ordered1And8": possible[1] and possible[8],
            "ordered22Control": possible[22], "oneRateHEL1": display(limits[1]),
            "oneRateHEL8": display(limits[8]), "sameRateBoth": display(common(limits[1], limits[8]))}


def fit(samples, contacts, probes, source, name, step):
    outcomes, ages, wider = {}, {}, {}
    scenario = c.Scenario("plain", name, 0, 0, "Conditional Northern Hemisphere terrestrial carbon")
    for lab, row in samples.items():
        dist = c.calibrate(source, scenario, step, row[6], row[7])
        ages[lab], covered = dist.hpd(c.HPD_LEVEL)
        wider[lab], _ = dist.hpd(.99)
        outcomes[str(lab)] = {"calBPyoungToOld": ages[lab], "signedYears": _hpd_signed_years(ages[lab]),
                              "mass": round(covered, 7)}
    result = [screen(y, contacts, samples, ages) for y in probes]
    envelope = {i: [(a[0][0], a[-1][1])] for i, a in ages.items()}
    relaxed = [screen(y, contacts, samples, envelope) for y in probes]
    broad = [screen(y, contacts, samples, wider) for y in probes]
    assert all(not a[k] or b[k] for a, b in zip(result, relaxed, strict=True)
               for k in ("oneRateHEL1", "oneRateHEL8", "sameRateBoth"))
    depth = contacts["8"]
    def rates(i):
        return rate_ranges(2322, (depth-samples[i][4], depth-samples[i][3]), ages[i])
    peat = common(rates(15377), rates(15378))
    gap = contacts["8"] - samples[15379][4]
    lags = {str(y): display([(max(0, 1950-_astronomical_year(y)-b), 1950-_astronomical_year(y)-a)
                             for a, b in reversed(ages[15379]) if a < 1950-_astronomical_year(y)])
            for y in (-373, -372)}
    return {"assays": outcomes, "height15379mm": gap, "lag15379yr": lags, "screen": result,
            "at373": {"plant": display(rates(15379)), "bothPeats": display(peat),
                      "filledGapsHEL8": next(r["oneRateHEL8"] for r in relaxed if r["year"] == -373)},
            "filledGapsFeasible": classify(relaxed), "sensitivity99": classify(broad)}


def classify(rows):
    return {key: [r["year"] for r in rows if r[key]] for key in
            ("ordered1And8", "ordered22Control", "oneRateHEL1", "oneRateHEL8", "sameRateBoth")}


def fill(fan):
    if (not isinstance(fan, dict) or fan.get("basinKm2") != 4.1 or fan.get("rainMmDay") != 150
            or fan.get("scenarios") != [["west", 34, 42246], ["east", 60, 401985], ["both", 64, 507720]]):
        raise ValueError("Check Katourlas parameters against Table 2")
    area = fan["basinKm2"] * 1000  # m³ per mm across the entire catchment
    return [{"case": name, "effectiveMm": round(volume / area, 2),
             "fillHoursAt100and50Percent": [round(24 * volume / (area * fan["rainMmDay"] * f), 2)
                                             for f in (1, .5)]} for name, _, volume in fan["scenarios"]]


def build():
    raw = CONFIG.read_bytes()
    meta = json.loads(raw)
    samples = read(meta)
    files = json.loads((PHASE / meta["curves"]).read_bytes())["files"]
    result = {"inputSha256": sha256(raw).hexdigest(), "testedYears": meta["probes"],
              "method": "Each 14C sample separately: terrestrial, uniform calendar prior, interpolated curve, "
                        "Gaussian lab + curve variance. HPD whole cells; negative year labels BCE, no year 0.",
              "hpdTarget": c.HPD_LEVEL, "stepYears": c.FINE_STEP, "checkStepYears": c.CHECK_STEP,
              "limits": "Existence of a fit within separate HPD sets, not confidence in a date, rate or event. "
                        "Assumes no residual carbon or mixing. No implied equal rate between sites. "
                        "Rate intervals in mm/yr, null upper = unbounded. Requires positive interval width. "
                        "HEL 22 older control; HEL 11 no matched contact. No archaeological prior.",
              "hydrology": fill(meta["fan"]), "curves": {}}
    for name in ("IntCal20", "IntCal13"):
        curve, pin = _read_curve(name, c.CACHE / "gades", files)
        params = samples, meta["study"]["contact"], meta["probes"], curve, name
        fine = fit(*params, c.FINE_STEP)
        coarse = fit(*params, c.CHECK_STEP)
        result["curves"][name] = dict(pin, **fine, feasible=classify(fine["screen"]),
                                      coarserFeasible=classify(coarse["screen"]),
                                      coarser99=coarse["sensitivity99"])
    return result


def encode(value, depth=0):
    if isinstance(value, dict) and depth < 4 and len(str(value)) > 240:
        indent = "  " * depth
        rows = [f"{indent}  {json.dumps(key)}: {encode(item, depth+1)}" for key, item in value.items()]
        return "{\n" + ",\n".join(rows) + "\n" + indent + "}"
    if isinstance(value, list) and value and isinstance(value[0], dict):
        indent = "  " * depth
        return "[\n" + ",\n".join(indent+"  "+encode(item, depth+1) for item in value) + "\n" + indent + "]"
    return json.dumps(value, ensure_ascii=False, allow_nan=False)


if __name__ == "__main__":
    OUT.write_text(encode(build())+"\n", encoding="utf-8")
