"""Independent single-assay sensitivity. Not the published Bayesian phase model."""
from __future__ import annotations

from collections import Counter
import json
import re
import subprocess

import numpy as np

from atlas_grid import CACHE as ATLAS, PHASE, pinned
from atlas_offsets import _curves, c
from helike_event import encode
from marcellus import CACHE

OUT = PHASE/"marcellus-dates.json"
MOR = "95344cd31895dd519ecbe6793c675651b2647c93ec4714eaa50b4cab2313098c"
DUP = "D-AMS-041796"
LIMITS = (440, 485)
MIX = (0, 3, 13, 23, 33)


def extract(path):
    from openpyxl import load_workbook
    book = load_workbook(path, read_only=True, data_only=False)
    try:
        table = book["Dataset 1"]
        header, *rows = table.iter_rows(values_only=True)
        for k, v in {2: "Island", 7: "Material", 8: "Life", 11: "Proxy", 12: "Type sample",
                     15: "LabID", 16: "CRA", 17: "Error", 23: "Class"}.items():
            if header[k].strip() != v:
                raise ValueError(f"Check workbook column {k+1}")
    finally:
        book.close()
    counts = Counter()
    usable = {}
    for i, row in enumerate(rows, 2):
        if row[2] != "Gran Canaria":
            continue
        category = row[23]
        counts[str(category)] += 1
        if category == 3:
            continue
        lab = row[15].strip()
        if (not lab or lab in usable or any(type(row[k]) is not int or row[k] < 1 for k in (16, 17, 23))
                or category not in (1, 2) or row[12] not in ("Terrestrial", "Mixed", "Marine")
                or (category == 1 and (row[8], row[12]) != ("Short-live", "Terrestrial"))):
            raise ValueError(f"Check selected row {i}")
        usable[lab] = (row[16], row[17], row[12], category, row[11], row[7].strip(), i)
    if counts != {"1": 110, "2": 209, "3": 30} or len(usable) != 319:
        raise ValueError("Check island count and quality classes")
    return dict(counts), usable


def crosswalk(text, usable):
    reports = {}
    for num in ("6.2.5.", "6.4.3.", "6.5.3."):
        head = num+"   "
        if text.count(head) != 1:
            raise ValueError(f"Check heading {num}")
        part = text.split(head)[1].split('Boundary("End Gran Canaria')[0]
        if 'Sequence("Gran Canaria")' not in part or part.count("R_Date") != 319:
            raise ValueError("Check phase boundaries")
        _, marine, terr, mixed = re.split(r"(?:Mix_)?Curve\(", part)
        model = {}
        for tag, scope in zip(("Marine", "Terrestrial", "Mixed"), (marine, terr, mixed), strict=True):
            for lab, age, error in re.findall(r'R_Date\("([^"]+)",\s*(\d+),\s*(\d+)\)', scope):
                key = lab.strip()
                if not key or key in model:
                    raise ValueError("Check repeated ID")
                model[key] = (int(age), int(error), tag)
        if len(model) != 319:
            raise ValueError("Unparsed assay")
        reports[num] = {
            "counts": dict(Counter(v[2] for v in model.values())),
            "sheetOnlyIDs": sorted(set(usable)-set(model)),
            "codeOnlyIDs": sorted(set(model)-set(usable)),
            "disagreements": {k: {"sheet": list(usable[k][:3]), "code": list(model[k])}
                              for k in sorted(model.keys() & usable.keys()) if usable[k][:3] != model[k]},
            "exact": sum(usable[k][:3] == model[k] for k in model.keys() & usable.keys())}
    return reports


def source_check(text):
    # Printed lab identifiers collide even though the contexts and material differ.
    rows = {}
    for i in ("041796", "041797"):
        hits = re.findall(r"d-ams-"+i+r"\s+(hueso animal|óseo humano)\s+(\d+)\s+(\d+)\s+(\d+-\d+)", text)
        if len(hits) != 2 or len({h[0] for h in hits}) != 2:
            raise ValueError("Check duplicate publication codes")
        rows[i] = [[m, int(v), int(s), bounds] for m, v, s, bounds in hits]
    return rows


def surfaces(curves, step):
    # Same 0–55 ka calendar support as the installed IntCal and Marine estimates.
    x = np.arange(step/2, 55000, step)
    def surface(k, offset, extra):
        curve = curves[k]
        mu = np.interp(x, curve.calendar_bp, curve.means)+offset
        sigma = np.interp(x, curve.calendar_bp, curve.sigmas)
        fraction = np.exp(-mu/8033)
        return fraction, fraction*np.hypot(sigma, extra)/8033

    a, sa = surface("IntCal20", 0, 0)
    b, sb = surface("Marine20", -201.9, 32.4)
    for pct in MIX:
        w = pct/100.
        frac = (1-w)*a+w*b
        # Mix fraction modern carbon, not ages. Approximate independent errors.
        yield pct, x, -8033*np.log(frac), 8033*np.hypot((1-w)*sa, w*sb)/frac


def single(x, mu, sigma, age, error):
    var = sigma*sigma+error*error
    p = np.exp(-.5*((mu-age)**2/var))/np.sqrt(var)
    p /= p.sum()
    if not np.isfinite(p).all():
        raise ValueError("Invalid density")
    return {str(year): float(p[x >= 1950-year].sum()) for year in LIMITS}


def overlap(usable):
    from openpyxl import load_workbook
    p = CACHE/"serrano.xlsx"
    pin = "eb81d3253a6f68b77b2aa24b1fb3c757042af674b7af367e226386504b632af0"
    pinned(p, pin)
    book = load_workbook(p, read_only=True, data_only=False)
    try:
        rows = list(book["Supplementary Data 1"].iter_rows(max_col=10, values_only=True))
    finally:
        book.close()
    if rows[2][5:8] != ("radiocarbon dating code", "radiocarbon date BP", "error"):
        raise ValueError("Check prior study columns")
    matches = {}
    for i, row in enumerate(rows, 1):
        if row[3] != "Gran Canaria" or not isinstance(row[6], int) or row[6] < 1600:
            continue
        lab, age, err, bounds, part = row[5:10]
        if lab in matches or type(err) != int or part != "tooth":
            raise ValueError("Check earliest Gran Canaria rows")
        prev = usable.get(lab)
        matches[lab] = {"row": i, "BP": age, "sigma": err, "published95": bounds,
                        "sameIDinAccepted2024": [prev[-1], prev[0], prev[1]] if prev else None}
    if set(matches) != {"Beta-571823", "Beta-571821", "Beta-510948"}:
        raise ValueError("Check prior study subset")
    return {"dataSha256": pin, "sheet": "Supplementary Data 1", "granCanariaAtLeast1600BP": matches}


def ranking(rows, x, mu, sigma):
    scores = {k: single(x, mu, sigma, v[0], v[1]) for k, v in rows.items()}
    ranked = {}
    for year in map(str, LIMITS):
        order = sorted(scores, key=lambda k: -scores[k][year])
        k = order[0]
        second = order[1]
        ranked[year] = {"highest": k, "row": rows[k][-1], "material": rows[k][5],
                        "ageBP": rows[k][0], "error": rows[k][1],
                        "mass": round(scores[k][year], 8),
                        "next": second, "nextMass": round(scores[second][year], 8),
                        "aboveHalf": sum(s[year] > .5 for s in scores.values()),
                        "atLeast95": sum(s[year] >= .95 for s in scores.values())}
    return {"n": len(scores), "thresholds": ranked}


def screen(usable, curves, step, prior):
    result = {}
    short = {k: v for k, v in usable.items() if v[3] == 1}
    mixed = {k: v for k, v in usable.items() if v[2] == "Mixed"}
    # Direct evidence is deliberately kept separate from natural seeds and
    # commensals; these are neither independent settlement phases nor priors.
    for pct, x, mu, sigma in surfaces(curves, step):
        if not pct:
            result["class1"] = ranking(short, x, mu, sigma)
            direct = {k: v for k, v in short.items() if v[4] == "Anthropogenic"}
            result["direct1"] = ranking(direct, x, mu, sigma)
        result[f"mixed{pct}"] = ranking(mixed, x, mu, sigma)
        for item in prior.values():
            val = single(x, mu, sigma, item["BP"], item["sigma"])
            item.setdefault("byMarinePercent", {})[str(pct)] = {k: round(v, 8) for k, v in val.items()}
            if pct == 0:
                # Integrate the published continuous endpoints, then expand by
                # half a year on each side to check whole-year rounding.
                a, b = map(int, item["published95"].split("-"))
                if not 0 < a < b < 1950:
                    raise ValueError("Check published CE interval")
                v = item["sigma"]**2+sigma**2
                density = np.exp(-.5*(mu-item["BP"])**2/v)/np.sqrt(v)
                item["intcalMassInPrintedRange"] = {
                    key: round(float(density[(x >= 1950-b-pad) & (x < 1950-a+pad)].sum()/density.sum()), 8)
                    for key, pad in (("continuous", 0), ("wholeYear", .5))}
    return result


def build():
    pins = json.loads((PHASE/"atlas-inputs.json").read_bytes())["files"]
    for f in ("santana-si.xlsx", "santana-si.pdf", "santana-2024-main.pdf"):
        pinned(ATLAS/f, pins[f]["sha256"])
    pinned(CACHE/"moreno.pdf", MOR)
    counts, usable = extract(ATLAS/"santana-si.xlsx")
    def pdf(path):
        return subprocess.check_output(["pdftotext", "-layout", str(path), "-"], text=True)

    code = pdf(ATLAS/"santana-si.pdf")
    main = pdf(ATLAS/"santana-2024-main.pdf").replace("\xad", "")
    if not re.search(r"Gran Canaria\s+Single-phase\s+322\s+505\s+525\s+490\s+530", main):
        raise ValueError("Check published start model")
    assays = [[n, int(v)] for n, page in enumerate(code.split("\f"), 1)
              for v in re.findall(r'R_Date\("D-AMS-041796",\s*(\d+),\s*21\)', page)]
    curves, _ = _curves(c.CACHE)
    earlier = overlap(usable)
    fine = screen(usable, curves, .5, earlier["granCanariaAtLeast1600BP"])
    coarse = screen(usable, curves, 1, {})
    delta = max(abs(fine[k]["thresholds"][str(y)]["mass"]-coarse[k]["thresholds"][str(y)]["mass"])
                for k in fine for y in LIMITS)
    return {"moreno": {"url": "https://revistas.usal.es/uno/index.php/0514-7336/it/article/download/30029/28492/110990",
                       "sha256": MOR, "pages": "2–3, ordered material, age BP, sigma and printed range",
                       "duplicateSuffixes": source_check(pdf(CACHE/"moreno.pdf"))},
            "sheet": "Santana et al. 2024, Dataset 1!A2:AA715, column C = Gran Canaria.",
            "counts": counts, "publishedTable2": {"n": 322, "start95CE": [490, 530]},
            "bySection": crosswalk(code, usable), "D-AMS-041796_page_and_age": assays,
            "earlier": earlier, "screen": fine, "maxAbsChangeHighestOneVsHalfYear": round(delta, 8),
            "limits": "Individual calibrated mass at or before the two calendar cutoffs, flat calendar-time prior. "
                      "No phase model or joint site probability. Mixed suffix = fixed marine carbon percentage, "
                      "not an estimate of individual diet. No pooled chronology from duplicated IDs."}


if __name__ == "__main__":
    OUT.write_text(encode(build())+"\n", encoding="utf-8")
