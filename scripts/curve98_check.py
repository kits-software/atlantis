"""Reverse-check printed ranges without mistaking a close replay for correct dating."""
import argparse
import hashlib
import json
import re
import subprocess

import numpy as np

from breach_dates import IDS, OUT as ASSAYS
from cartare_dates import scenario
from helike_event import encode
from sill_check import CACHE, PHASE, digest

INP = PHASE/"curve98-inputs.json"
OUT = PHASE/"curve98-check.json"
# The negative shift is tested as an input convention, not a local estimate.
SHIFTS = {"neg": (-440, 85), "none": (0, 0), "pos": (440, 85),
          "negExact": (-440, 0), "nearZero": (-40, 85), "zeroWide": (0, 85)}
TARGET = "marine98.neg.band"


def load(name):
    values = np.loadtxt(CACHE/f"{name}.14c", delimiter=",")[::-1, :3]
    copy = np.loadtxt(CACHE/f"3Col_{name}.14C")
    if (values.shape != ({"marine98": 1569, "intcal98": 1538}[name], 3)
            or not np.array_equal(values, copy) or not np.isfinite(values).all()
            or np.any(np.diff(values[:, 0]) <= 0) or values[-1, 0] != 24000 or np.min(values[:, 2]) <= 0):
        raise ValueError(f"Check archival transcriptions: {name}")
    return values


def catalogue(assays):
    raw = subprocess.check_output(["pdftotext", "-layout", "-f", "74", "-l", "74",
                                   str(CACHE/"nuevas.pdf"), "-"], text=True)
    found = {}
    for line in raw.splitlines():
        m = re.match(r"\s*(\d+)\s+.*?\b((?:R-|B-|GX-|DAMS-|CNA)\d+)\b.*?(\d{4})\s*[+±]\s*(\d+)\b", line)
        if m and 24 <= int(m[1]) <= 49:
            code = m[2]
            age = list(map(int, m.groups()[2:]))
            record = found.setdefault(code, {"ids": [], "age": age})
            if age != record["age"]:
                raise ValueError("Check catalogue discrepancy: "+code)
            record["ids"].append(int(m[1]))
    if (sorted(i for item in found.values() for i in item["ids"]) != list(range(24, 50))
            or any(found[k]["age"] != [v["age_c14_bp"], v["assay_error_c14_yr"]] for k, v in assays.items())):
        raise ValueError("Incomplete 2019 table")
    return found


def intervals(t, mask, step):
    indices = np.flatnonzero(mask)
    if not len(indices):
        raise ValueError("Check intersection domain")
    pieces = np.split(indices, np.where(np.diff(indices) > 1)[0]+1)
    return [[float(t[s[-1]]+step/2), float(t[s[0]]-step/2)] for s in reversed(pieces)]


def runs(assays, step):
    outputs = {}
    diagnostics = {}
    for family in ("marine98", "intcal98"):
        curve = load(family)
        t = np.arange(curve[0, 0]+step/2, 24000, step)
        mu, err = [np.interp(t, curve[:, 0], curve[:, col]) for col in (1, 2)]
        for label, (shift, uncertainty) in SHIFTS.items():
            ident = f"{family}.{label}"
            for lab, row in assays.items():
                measured, sigma = row["age_c14_bp"], row["assay_error_c14_yr"]
                old, young = row["ruiz_2004"]["bounds_cal_bp_old_to_young"]
                residual = mu + shift - measured
                total = np.sqrt(err**2+sigma**2+uncertainty**2)
                band = intervals(t, np.abs(residual) <= 2*total, step)
                hpd = scenario([lab, None, None, measured, sigma, None, None, old, young],
                               (shift, uncertainty), (step, t, mu, err))["HPDcalBP"]
                for method, spans in [("band", band), ("hpd", hpd)]:
                    name = ident+"."+method
                    diffs = [spans[0][0]-old, spans[-1][1]-young]
                    outputs.setdefault(name, {})[lab] = diffs
                    if name == TARGET:
                        point = float(t[np.argmin(abs(residual))])
                        diagnostics[lab] = {
                            "printed": [old, young], "twoSigmaIntersections": band, "hpd": hpd,
                            "nearestCentralIntercept": point,
                            "printedCentral": row["ruiz_2004"]["highest_probability_age_cal_bp"],
                            "oldEndResidualInSigma": round(float(np.interp(old, t, residual/total)), 5)}
    return outputs, diagnostics


def build():
    meta = json.loads(INP.read_bytes())
    for name, info in meta["files"].items():
        if digest(CACHE/name) != info["sha256"]:
            raise ValueError("Changed file: "+name)
    rows = json.loads(ASSAYS.read_bytes())["assays"]
    if tuple(rows) != IDS:
        raise ValueError("Changed sample set")
    codes = catalogue(rows)
    errors, info = runs(rows, .125)
    coarse, _ = runs(rows, .25)
    delta = max(abs(a-b) for k, items in errors.items() for lab, pair in items.items()
                for a, b in zip(pair, coarse[k][lab], strict=True))
    fits = {}
    for cap, minimum in [(2, 9), (10, 9), (20, 9), (2, 10), (65, 10)]:
        fits[f"within{cap}on{minimum}"] = [
            k for k, items in errors.items() if sum(abs(v) <= cap for pair in items.values() for v in pair) >= minimum]
    return {"inputSha256": digest(INP), "assaysSha256": digest(ASSAYS),
            "2019Table3": {"idRange": [24, 49], "identifiers": codes, "unique": len(codes)},
            "shifts": SHIFTS, "tested": list(errors), "fits": fits, "target": TARGET,
            "targetDetails": info, "maxEndpointChangeWithQuarterYearGrid": delta,
            "minusPublishedOldYoung": errors,
            "limits": "Exploratory: includes invalid sign and curve controls. Fit to a publication is not a valid correction, an original software log or an event date."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    result = encode(build())+"\n"
    if parser.parse_args().check:
        if result != OUT.read_text():
            raise SystemExit("Check curve reproduction")
    else:
        OUT.write_text(result)
