"""Replay the Gades specimen, vertical order and signed-year checks from published records."""
from __future__ import annotations

import hashlib
import json
import math
import re
import subprocess
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
INPUT = PHASE / "gades-inputs.json"
CACHE = ROOT / "sources/cache/open-data/gades"
CORPUS = ROOT / "sources/cache/perseus-canonical-greekLit"
MATERIALS = {"Cerámica": "Pottery", "Madera": "Wood", "Piedra": "Stone",
             "Hueso": "Bone", "Concha": "Shell", "Vegetal": "Vegetal"}
ROW = re.compile(r"^\s*(\d{1,2})\s+(\d{2}(?:,\d{1,2})?)\s+(\w+)\b")


def verify(inputs):
    required = {"salomon", "bernal", "res2021", "cad2023", "paleo2", "saez-2025",
                "teatro-andalucia-1995", "casa-obispo-2023", "arteaga-2001-rampas",
                "arteaga-2001-aaa", "alvarez-cataclismo"}
    files = inputs["files"]
    if set(files) != {n + ".pdf" for n in required} | {"ic13.14c", "ic20.14c"}:
        raise ValueError("Check input inventory")
    for name, info in files.items():
        if hashlib.sha256((CACHE / name).read_bytes()).hexdigest() != info["sha256"]:
            raise ValueError(f"Publication drift: {name}")


def pages(name, start, end):
    return subprocess.check_output(
        ["pdftotext", "-q", "-layout", "-f", str(start), "-l", str(end), str(CACHE / name), "-"],
        encoding="utf-8")


def catalogue(text, expected):
    result = {}
    for line in unicodedata.normalize("NFC", text).splitlines():
        m = ROW.match(line)
        if not m:
            continue
        key, depth, kind = m.groups()
        key = int(key)
        cm = int(Decimal(depth.replace(",", ".")) * 100)
        material = MATERIALS.get(kind, kind)
        if key in result or material not in MATERIALS.values() or not 2400 <= cm <= 4500:
            raise ValueError(f"Unresolved catalogue row {key}")
        result[key] = (cm, material)
    if len(result) != expected or not set(result) <= set(range(1, 62)):
        raise ValueError("Incomplete catalogue")
    return result


def compare(early, later, val):
    if any(later.get(k) != row for k, row in early.items()) or not early:
        raise ValueError("Reconcile overlapping catalogue observations")
    if val["catalogueIsSampleBook"] is not False:
        raise ValueError("2021 p.22 separates the additional samples")
    if later[15] != (3580, "Pottery") or later[57] != (4500, "Pottery"):
        raise ValueError("Recheck archaeological anchors 15 and 57")
    depth, _, _, alt, what = val["rows"][1][1:]
    if what != "bone":
        raise ValueError("Wrong assay")
    bones = [[k, cm] for k, (cm, name) in later.items() if name == "Bone"]
    candidates = [i for i, d in bones if d in (depth, alt)]
    return {"columns": ["catalogue number", "cm below grade", "material"],
            "inventory": [[i, *later[i]] for i in sorted(later)],
            "earlierSubset": sorted(early), "matched": len(early),
            "counts": dict(Counter(v[1] for v in later.values())),
            "bones": bones, "boneDepthHits": candidates, "assayToInventoryId": None,
            "limit": "Even a matching depth does not establish a specimen link. Two publications, one recovery."}


def stratigraphy(val, three):
    units, top = val["unitsCm"], val["surfaceCm"]
    previous = 0
    if top != 380 or set(units) != set("ABCDEF") or val["bottomCm"] != 4500:
        raise ValueError("Unrecognised VAL18-2")
    for label in "FEDCBA":
        start, end = units[label]
        if start != previous or end <= start:
            raise ValueError(f"Gap or reversal at {label}")
        previous = end
    if previous != val["bottomCm"] or units["C"] != [985, 2400] or units["B"] != [2400, 3600]:
        raise ValueError("Review order and logged contacts")
    expected = {"Beta-509383": ("seed", "B"), "Beta-509385": ("bone", "A"),
                "Beta-509384": ("grape", "A"), "MADN6650": ("ceramic 57", "A")}
    if [r[0] for r in val["rows"]] != list(expected):
        raise ValueError("Check dated sample identifiers")
    checks = {}
    for name, grade, sea, label, alt, what in val["rows"]:
        kind, unit = expected[name]
        lo, hi = units[unit]
        if grade - top != sea or kind != what or not all(lo < v <= hi for v in (grade, label, alt)):
            raise ValueError(f"Datum, material or unit mismatch: {name}")
        checks[name] = dict(unit=unit, tableSeaCm=sea, labelSeaCm=label-top, otherTextSeaCm=alt-top)
    if three["assay"] is not None or three["id"] == val["id"] or three["oldUnitFSeaCm"] != [1500, 1800]:
        raise ValueError("Unreviewed Core 3 date or correlation")
    gap = val["rows"][0][1] - units["C"][1]
    assert gap > 0
    return {"datum": "cm below current sea, not palaeodepth", "sampleChecks": checks,
            "unitCSeaCm": [v-top for v in units["C"]], "seedBelowCCm": gap,
            "M2CaptionMinusSeedCm": val["photoM2"]-val["rows"][0][1],
            "literalGrapeProseBelowEndCm": val["rows"][2][3]-(previous-top),
            "core3FGradeCm": [v+three["surfaceCm"] for v in three["oldUnitFSeaCm"]],
            "core3FDate": None, "correlatedBeds": None,
            "condition": "Intact superposition and non-intrusive seed: Unit C postdates or is coeval with seed growth; no event dated."}


def slope(mm, top, base):
    if mm <= 0 or top <= base:
        raise ValueError("No forward accumulation interval")
    return round(mm / (top - base), 4)


def rates(val, assays):
    rows = val["rates"]
    if [r[0] for r in rows] != [val["rows"][0][2], 3580-val["surfaceCm"], *(r[2] for r in val["rows"][1:])]:
        raise ValueError("Rate anchors or datum changed")
    result = []
    for i, (depth, lower, upper, mean, years, mm, rounded) in enumerate(rows):
        if not lower < upper or (lower+upper)/2 != mean:
            raise ValueError("Check printed midpoint")
        if i == len(rows)-1:
            if [years, mm, rounded] != [None]*3:
                raise ValueError("No underlying anchor")
            break
        below = rows[i+1]
        estimate = slope(mm, mean, below[3])
        if mean-below[3] != years or mm != (below[0]-depth)*10 or round(estimate) != rounded:
            raise ValueError("Cannot reproduce printed rate")
        result.append(estimate)
    lo, hi = val["proseSeedCE"]
    if [lo, hi] != assays[0][3:5] or rows[0][1:3] != [-lo, hi] or not 0 < lo < hi:
        raise ValueError("Check conflicting era labels")
    alternative = (lo+hi)/2
    figurine = rows[1][3]
    mm = rows[0][5]
    grape = rows[3][3]
    total = (rows[3][0]-rows[0][0])*10
    variant = (val["rows"][2][3]-val["surfaceCm"]-rows[0][0])*10
    delta = assays[2][1]-assays[1][1]
    return {"convention": "Signed printed years, not literal elapsed time. Sensitivity, not measured rates.",
            "fig7MmPerYear": result, "printedRounded": [row[-1] for row in rows[:-1]],
            "authorsDiscardIndexZeroBased": 2, "fig6SeedMean": alternative,
            "changedEndMmPerYear": slope(mm, alternative, figurine),
            "sameFixedLabelsNoYearZero": slope(mm, alternative, figurine+1),
            "varyFigurineAtFixedSeed": [[point, slope(mm, alternative, point)] for point in (-400, -100, 50, 100)],
            "omitFigurineGrapeToSeed": slope(total, alternative, grape),
            "alternateGrapeDepth": slope(variant, alternative, grape),
            "linearAtFigurineSignedYear": round(alternative-(alternative-grape)*mm/total, 2),
            "boneToSeed": slope((rows[2][0]-rows[0][0])*10, alternative, rows[2][3]),
            "grapeMinusBoneBP": delta, "combinedSigmaBP": round(math.hypot(assays[2][2], assays[1][2]), 2)}


def strabo(revision):
    if revision != "91595f89e15b4d3000cd93efcf8990720c8be2b9":
        raise ValueError("Check Greek text revision")
    elements = {"grc2": ("πλημμυρίδος", "νήσους ἀπολαμβάνεσθαι", "χώματος, ὃ τοῦ λιμένος πρόκειται τοῦ ἐν Γαδείροις"),
                "eng4": ("mole in front of the harbour of Gades",)}
    result = {}
    for version, anchors in elements.items():
        name = f"data/tlg0099/tlg001/tlg0099.tlg001.perseus-{version}.xml"
        data = (CACHE / name).read_bytes()
        record = subprocess.check_output(["git", "-C", str(CORPUS), "ls-tree", "-r", revision, "--", name],
                                         encoding="utf-8").split()
        if len(record) != 4 or record[2] != hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest():
            raise ValueError(f"Unverified text: {version}")
        path = "." + "".join(f'//{{*}}div[@subtype="{typ}"][@n="{n}"]' for typ, n in
                             (("book", 3), ("chapter", 5), ("section", 9)))
        sections = ET.fromstring(data).findall(path)
        if len(sections) != 1:
            raise ValueError("Check Geography 3.5.9 divisions")
        body = " ".join("".join(sections[0].itertext()).split())
        if not all(token in body for token in anchors):
            raise ValueError(f"Reinspect Strabo {version}")
        result[version] = {"name": name, "sha256": hashlib.sha256(data).hexdigest(),
                           "section": "3.5.9", "checkedAnchors": list(anchors)}
    return result


def build():
    meta = json.loads(INPUT.read_text(encoding="utf-8"))
    verify(meta)
    val = meta["val18"]
    early = catalogue(pages("bernal.pdf", 12, 12), 24)
    later = catalogue(pages("res2021.pdf", 16, 19), 61)
    h = meta["heights"]["theatreAndalucia"]
    cad = meta["heights"]["CAD602"]
    if cad["barAgeMeasuredHere"] is not False or meta["otherCores"]["V4"]["confirmedBedrock"] is not False:
        raise ValueError("Reinspect CAD 602 and VAL22-4")
    return {"inputSha256": hashlib.sha256(INPUT.read_bytes()).hexdigest(),
            "catalogue": compare(early, later, val),
            "vertical": stratigraphy(val, meta["core3"]), "rates": rates(val, meta["assays"]),
            "strabo": strabo(meta["edition"]),
            "nominalBottom602Cm": [cad[k]-cad["bottomCm"] for k in ("groundACm", "groundBCm")],
            "foundationMinusBeachCm": h["comicoFoundationAboveSeaCm"]-h["beachReportedAboveSeaCm"],
            "throughPassage": "unknown", "eventAttribution": "unknown", "identity": "not-supported"}


if __name__ == "__main__":
    from gades_calibration import calibrations

    report = build()
    report["calibrations"] = calibrations(json.loads(INPUT.read_text(encoding="utf-8")), CACHE)
    output = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    output = re.sub(r"\[[^\[\]{}]*?\]", lambda m: json.dumps(json.loads(m[0]), ensure_ascii=False), output)
    (PHASE / "gades-check.json").write_text(output+"\n", encoding="utf-8")
