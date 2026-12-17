"""Audit La Algaida shell dates without fitting a settlement or a wave."""
from collections import Counter
import hashlib
import json
import math
import re
import subprocess

import numpy as np

from kerne_routes import PHASE, ROOT
from helike_event import encode
import donana_calibration as c

CACHE = ROOT/"sources/cache/open-data/cartare"
INPUT = PHASE/"cartare-inputs.json"
OUT = PHASE/"cartare-dates.json"
OFFSETS = {"paperDefault": (-108, 31), "paperExceptional": (100, 100),
           "regional": (-216, 38), "regionalLow": (-270, 43), "regionalHigh": (-23, 81)}
WINDOWS = {"eighthToSixthBCE": (2449.5, 2749.5), "sixthBCE": (2449.5, 2549.5),
           "fifthBCE": (2349.5, 2449.5), "218to209BCE": (2157.5, 2167.5)}
FILES = {"csic.pdf", "abril.pdf", "ruiz.pdf", "giles.pdf", "malta.pdf", "front.pdf",
         "context.tif", "mdt.xml", "wcs.xml", "soares.pdf", "legacy.pdf",
         "frontiers-2024-appendix-ora-maritima.pdf", "pisanus-1488-bpl-n105.jpg"}


def inputs():
    raw = INPUT.read_bytes()
    meta = json.loads(raw)
    if meta["caseId"] != "cartare" or set(meta["files"]) != FILES:
        raise ValueError("Check publication register")
    for k, v in meta["files"].items():
        if not v["url"].startswith("https://") or hashlib.sha256((CACHE/k).read_bytes()).hexdigest() != v["sha256"]:
            raise ValueError(f"{k}: check input")
    return meta, hashlib.sha256(raw).hexdigest()


def pdf(name, a, b):
    return subprocess.check_output(["pdftotext", "-layout", "-f", str(a), "-l", str(b),
                                    str(CACHE/name), "-"], text=True)


def assays(text, rows):
    lines = [line.split() for line in text.splitlines() if re.match(r"\s*[AQ]\d", line)]
    if len(lines) != 14 or Counter(r[0] for r in rows) != Counter(["A1"]*3+["A2"]*5+["Q1","Q2","Q4","Q5","Q8","Q9"]):
        raise ValueError("Check Table 1 coverage")
    for line, row in zip(lines, rows, strict=True):
        name, depth, ident, age, err, pmc, s, old, young = row
        key = name if name.startswith("A") else name+"(a)"
        code = (["D-AMS", ident] if pmc else [ident]) if ident else []
        if (line[:1] != [key] or float(line[1]) != depth or line[2] != "m" or line[3:-5] != code
                or line[-5] != f"{age}±{err}" or line[-3:] != [str(old), "-", str(young)]
                or type(err) is not int or err <= 0 or not old > young > 0):
            raise ValueError(f"Check Table 1: {name}, {depth}")
        if pmc is None:
            if line[-4] != "--" or s is not None:
                raise ValueError("Check pMC availability")
        elif ([float(q) for q in line[-4].split("±")] != [pmc, s]
              or abs(-8033*math.log(pmc/100)-age) > 1 or abs(8033*s/pmc-err) > 2):
            raise ValueError("Check percent modern carbon")
    return rows


def surface(step, name="Marine20"):
    curve = c.load_curve(c.CACHE, next(k for k in c.CURVES if k.name == name))
    x = np.arange(step/2, curve.calendar_bp[-1], step)
    return step, x, np.interp(x, curve.calendar_bp, curve.means), np.interp(x, curve.calendar_bp, curve.sigmas)


def scenario(row, shift, grid):
    _, _, _, age, err, _, _, old, young = row
    offset, dev = shift
    step, x, mu, sigma = grid
    var = sigma*sigma+err*err+dev*dev
    p = np.exp(-.5*(mu+offset-age)**2/var)/np.sqrt(var)
    p /= p.sum()
    if not np.isfinite(p).all():
        raise ValueError("Unusable calibration")
    idx = np.argsort(-p, kind="stable")
    part = np.sort(idx[:1+np.searchsorted(np.cumsum(p[idx]), c.HPD_LEVEL)])
    pieces = np.split(part, np.flatnonzero(np.diff(part) > 1)+1)
    ranges = [[float((k[-1]+1)*step), float(k[0]*step)] for k in reversed(pieces)]
    a, b = ranges[0][0], ranges[-1][1]
    result = {"HPDcalBP": ranges, "minusPublished": [a-old,b-young],
              "massInPublication": round(float(p[(x >= young) & (x < old)].sum()), 6),
              "windows": {k: round(float(p[(x >= lo) & (x < hi)].sum()), 7) for k,(lo,hi) in WINDOWS.items()}}
    return result


def crosswalk(rows):
    source = subprocess.check_output(["pdftotext", "-raw", "-f", "51", "-l", "51",
                                      str(CACHE/"legacy.pdf"), "-"], text=True)
    if "Marine13" not in pdf("legacy.pdf", 41, 41):
        raise ValueError("Check prior curve")
    result = {}
    for row in rows:
        name, depth, code, age, err, _, _, old, young = row
        if not name.startswith("Q"):
            continue
        line, = [l for l in source.splitlines() if l.startswith(name+"(a) ")]
        if not line.startswith(f"{name}(a) {code} {depth} ") or f" {age}±{err} " not in line:
            raise ValueError(f"Check legacy identity {code}")
        dates = re.findall(r"(\d+) (BC|AD)", line)
        converted = [1950+(int(v)-1 if era == "BC" else -int(v)) for v,era in dates]
        result[name] = {"legacy": dates, "legacyCalBP": converted,
                        "printed2023MinusLegacy": [a-b for a,b in zip([old,young],converted,strict=True)]}
    return result


def build():
    meta, digest = inputs()
    rows = assays(pdf("csic.pdf", 50, 50), meta["shells"])
    variants = {curve: (surface(.25, curve), surface(.5, curve))
                for curve in ("Marine04", "Marine13", "Marine20")}
    results = {}
    dist = []
    for row in rows:
        key = row[0]+"@"+str(row[1])
        values = {}
        for curve, (primary, check) in variants.items():
            for tag, shift in OFFSETS.items():
                if curve != "Marine20" and not tag.startswith("paper"):
                    continue
                value = scenario(row, shift, primary)
                other = scenario(row, shift, check)
                dist.extend(abs(value["windows"][k]-other["windows"][k]) for k in WINDOWS)
                values[curve+"_"+tag] = value
        results[key] = {"id": row[2] or None, "models": values}
    fit = {}
    for curve in variants:
        # Deliberately give every curve the same optimistic choice per row.
        # No claim that these fitted assignments were actually the authors' settings.
        smallest = {}
        for name, result in results.items():
            scores = {k: max(map(abs, val["minusPublished"])) for k, val in result["models"].items()
                      if k.startswith(curve+"_paper")}
            winner = min(scores, key=scores.get)
            smallest[name] = [winner, scores[winner]]
        errors = sorted(v[1] for v in smallest.values())
        fit[curve] = {"nearestByRow": smallest, "medianMaxError": (errors[6]+errors[7])/2,
                      "withinThreeYears": sum(e <= 3 for e in errors),
                      "withinTenYears": sum(e <= 10 for e in errors)}
    # Post-hoc reproduction check only. Also remove the six republished dates
    # to avoid treating the known historical curve as an independent prediction.
    fits = {}
    for label, scope in (("all", list(results)), ("new", [k for k in results if k.startswith("A")])):
        for limit in (3,10):
            fits[f"{label}{limit}"] = [
                name for name, rec in fit.items()
                if sum(rec["nearestByRow"][k][1] > limit for k in scope) <= 2]
    return {"inputSha256": digest, "unit": "cal BP, older to younger; marine shell, not human activity",
            "tested": list(variants), "fitsAllowingTwoMisses": fits,
            "offsets": OFFSETS, "windowsCalBP": WINDOWS, "maxWindowDelta": round(max(dist), 7),
            "fitDiagnostic": fit, "legacy": crosswalk(rows),
            "results": results}


if __name__ == "__main__":
    OUT.write_text(encode(build())+"\n", encoding="utf-8")
