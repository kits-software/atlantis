"""Test biological data reuse and how shell-age inputs change a proposed historical join."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

import donana_calibration as cal

PHASE = cal.ROOT / "research/phase2"
BASE = cal.CACHE / "port-crosscheck"
INPUT = PHASE / "port-inputs.json"
OLDER = PHASE / "huelva-inputs.json"
OUTPUT = PHASE / "port-check.json"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pdf(path, first, last):
    text = subprocess.check_output(["pdftotext", "-q", "-layout", "-f", str(first), "-l", str(last),
                                    str(path), "-"], encoding="utf-8")
    return " ".join(unicodedata.normalize("NFC", text).replace("\xad", "").split())


def sources(data):
    markers = {
        "palacios2024.pdf": (234, 239, ["episodio de abandono del edificio singular", "dedicada a Heracles",
                                       "18 m conectando", "Palacio 7", "Palacio 9"]),
        "hep.pdf": (172, 173, ["243. A. J.", "8108/1", "Palacios nº 7", "Cnido y Rodas", "siglo VI a. C."]),
        "vazquez.pdf": (5, 8, ["UE 59", "UE 63", "UE 105", "UE 110", "UE 111", "UE 82", "UE 103"]),
        "berdigon.pdf": (5, 6, ["UE 27", "UE 26", "UE 21", "UE 9", "nº 330", "nº 308", "siglo V a.C."]),
        "plaza.pdf": (5, 5, ["UE 43", "curso de agua", "UE 25"]),
        "monjas.pdf": (5, 5, ["cal y conchas", "dos ollas", "cinco suelos"]),
        "san.pdf": (5, 7, ["UE 117", "UE 100", "La Esperanza"]),
        "tresdeagosto.pdf": (9, 9, ["limos y", "las lluvias"]),
    }
    if set(data["retained"]) != set(markers) | {"geo97.pdf"}:
        raise ValueError("Check nine-file source roster")
    for name, sha in data["retained"].items():
        if digest(BASE / name) != sha:
            raise ValueError(f"Unverified source {name}")
        if name in markers:
            a, b, anchors = markers[name]
            text = pdf(BASE / name, a, b)
            if missing := [key for key in anchors if key not in text]:
                raise ValueError(f"{name}: check anchors {missing}")


def fingerprint(data):
    early, late = data["geo97"], data["later"]
    if (early["grams"], late["grams"], late["densityPerG"]) != (50, 50, 10):
        raise ValueError("Changed units: do not compare unscaled densities")
    cores = early["cores"]
    lengths = [2, 3, 5, 5, 6, 6, 3, 4, 4]
    if len(cores) != len(lengths):
        raise ValueError("Incomplete core roster")
    for i, (number, counts, species) in enumerate(cores):
        if (number != i + 1 or len(counts) != lengths[i] or len(species) != lengths[i]
                or any(type(n) is not int or n < 0 for n in counts + species)
                or any(s > n for s, n in zip(species, counts))):
            raise ValueError("Check abundance or species row")
    vr = late["series"]["VR-3"]
    if (len(vr["density"]) != 5 or len(vr["richness"]) != 5
            or any(type(d) not in (int, float) or not 0 <= d < 1000 for d in vr["density"])):
        raise ValueError("Check later density or species coverage")
    target = [round(d * late["grams"] / late["densityPerG"], 6) for d in vr["density"]]
    # Compare contiguous windows with no thinning, rearrangement or inter-core splicing.
    windows = []
    for number, totals, rich in cores:
        for i in range(len(totals) - 4):
            pair = list(zip(totals[i:i+5], rich[i:i+5]))
            matches = [a == b for a, b in zip(pair, zip(target, vr["richness"]))]
            windows.append({"core": number, "startColumn": i+1, "pairsMatching": sum(matches),
                            "richnessMatching": sum(a == b for (_, a), b in zip(pair, vr["richness"]))})
    detail = early["core3"]
    rows = detail["countsByRow"]
    if (len(detail["rowKeys"]) != 24 or not set(rows) <= set(late["rows"])
            or any(len(row) != 5 or any(type(n) is not int or n < 0 for n in row)
                   for row in rows.values())):
        raise ValueError("Check third-core taxon transcription")
    totals = [sum(col) for col in zip(*rows.values())]
    richness = [sum(x > 0 for x in col) for col in zip(*rows.values())]
    if min(totals) < 1 or richness != cores[2][2]:
        raise ValueError("Core 3 richness incompatible with taxon cells")
    # Later web text preserves row order, not blank cells. Check nonzero row prefixes only.
    def compare(denom):
        compared = equal = 0
        differences = []
        for key, row in rows.items():
            percentages = [round(100*n/d, 1) for n, d in zip(row, denom) if n]
            actual = late["rows"][key][1:]
            if len(actual) < len(percentages):
                raise ValueError("Missing later nonzero percentages")
            for pos, (old, new) in enumerate(zip(percentages, actual)):
                compared += 1
                equal += old == new
                if old != new:
                    differences.append([key, pos + 1, old, new])
        return {"equal": equal, "compared": compared, "differences": differences}
    return {"coreCount": len(cores), "sampleColumns": sum(lengths), "sameLengthWindows": windows,
            "printedTotals": cores[2][1], "recomputedTotals": totals, "scaledLaterDensities": target,
            "recomputedRichness": richness, "laterRichness": vr["richness"],
            "prefixesUsingPrintedTotals": compare(cores[2][1]), "prefixesUsingSums": compare(totals),
            "taxonLabelChange": [detail["rowKeys"][0], late["rows"]["1"][0]],
            "interpretation": "Numerical dependency test, not taxon synonymy or a proof of specimen identity."}


def windows_bp(data):
    windows = data["windowBCE"]
    if set(windows) != {"broad", "seventh", "earlySixth"}:
        raise ValueError("Missing historical control window")
    if any(len(pair) != 2 or any(type(n) is not int or n <= 0 for n in pair) or pair[0] <= pair[1]
           for pair in windows.values()):
        raise ValueError("Expected descending positive BCE pairs")
    # Half-open whole civil years: 1 BCE starts 1950 years before AD 1950.
    return {k: (young + 1949, old + 1950) for k, (old, young) in windows.items()}


def model(data, old):
    bounds = windows_bp(data["dating"])
    pairs = data["dating"]["pairedBoundsBP"]
    if len(pairs) != 9 or any(len(pair) != 2 or not (pair[0] >= pair[1] > 0) for pair in pairs):
        raise ValueError("Check paired controls")
    table = cal.CACHE / "estuary/del.pdf"
    region = json.loads((PHASE / "estuary-source-checks.json").read_text())["retained"]
    if digest(table) != next(s["sha256"] for s in region if s["file"] == "del.pdf"):
        raise ValueError("Regional source changed")
    text = pdf(table, 6, 6).replace(" ", "").replace("−", "-")
    if any(f"{a}-{b}" not in text for a, b in pairs):
        raise ValueError("Verify all nine Table 1 intervals")
    settings = [cal.Scenario("legacy04", "Marine04", 100, 100, "legacy comparison"),
                cal.Scenario("alternative13", "Marine13", 100, 100, "curve control only"),
                *cal.SCENARIOS[2:5]]
    if any(f"{s.delta_r}±{s.sigma_delta_r}" not in text for s in settings[2:]):
        raise ValueError("Check regional offsets against Table 1")
    curves = {spec.name: cal.load_curve(cal.CACHE, spec) for spec in cal.CURVES}
    results = []
    for source in ("geom", "basal"):
        age, error = old["tables"][source]["VR-3"]
        if type(age) is not int or type(error) is not int or age <= 0 or error <= 0:
            raise ValueError("Invalid reported age or uncertainty")
        printed = old["vr3ReportedCalBP"][source]["twoSigma"]
        for s in settings:
            fine, coarse = (cal.calibrate(curves[s.curve], s, step, age, error)
                            for step in (cal.FINE_STEP, cal.CHECK_STEP))
            hpd, covered = fine.hpd(cal.HPD_LEVEL)
            mass = {key: fine.interval_mass(*pair) for key, pair in bounds.items()}
            changes = [abs(mass[key] - coarse.interval_mass(*pair)) for key, pair in bounds.items()]
            assert 0 < covered <= 1.0000001 and max(changes) < 0.0001
            results.append({
                "input": source, "reportedBP": [age, error], "scenario": s.id, "curve": s.curve,
                "deltaR": [s.delta_r, s.sigma_delta_r], "medianCalBP": round(fine.median(), 1),
                "hpdCalBPYoungFirst": [list(r) for r in hpd],
                "edgeDiffVsPrinted": [hpd[0][0] - printed[0], hpd[-1][1] - printed[-1]],
                "windowMass": {k: float(f"{x:.7g}") for k, x in mass.items()},
                "maxMassStepDifference": float(f"{max(changes):.4g}"),
            })
    return {"windowCalBP": {k: list(v) for k, v in bounds.items()},
            "pairedRangesOverlappingBroad": sum(max(bounds["broad"][0], b) <= min(bounds["broad"][1], a)
                                               for a, b in pairs),
            "curves": {s.name: {"url": s.url, "sha256": s.sha256} for s in cal.CURVES},
            "cellsYears": [cal.FINE_STEP, cal.CHECK_STEP], "targetMass": cal.HPD_LEVEL, "rows": results,
            "model": "Independent analytical replay: linear interpolation, Gaussian ages, age minus delta R, summed variances, flat calendar prior. No averaging of alternatives.",
            "scope": "Conditional age of shell, assuming conventional marine age. Not a probability of deposition, wall damage, a tsunami or identity."}


def stratigraphy(urban):
    b = urban["berdigon"]
    assigned = {}
    for trench, code in (("trench1", "I"), ("trench2", "II")):
        for label in b[trench]["figure10"]:
            match = re.fullmatch(rf"BE13/06/{code}/(\d+)/(\d+)", label)
            if not match or match[2] in assigned:
                raise ValueError(f"Check trench or duplicate item: {label}")
            assigned[match[2]] = [code, int(match[1])]
    if assigned.get("330") != ["I", 22] or assigned.get("308") != ["II", 21]:
        raise ValueError("Check Fig. 10 against dated entries")
    if b["trench1"]["phaseOrderOldToYoung"] != [25, 27, 26, 23, 22]:
        raise ValueError("Check Fig. 2 with prose and plate I")
    return {"figure10": assigned, "palacioFieldLabel": urban["palacio"]["figure3"][0],
            "physicalInventoryJoin": None, "bedToWallJoin": None, "transmission": "not-supported"}


def extract():
    data = json.loads(INPUT.read_text())
    sources(data)
    return {"inputs": {p.name: digest(p) for p in (INPUT, OLDER, Path(cal.__file__))},
            "foraminifera": fingerprint(data), "urban": stratigraphy(data["urban"]),
            "dates": model(data, json.loads(OLDER.read_text()))}


if __name__ == "__main__":
    report = extract()
    OUTPUT.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print("Port checks:", report["foraminifera"]["prefixesUsingSums"], len(report["dates"]["rows"]), "scenarios")
