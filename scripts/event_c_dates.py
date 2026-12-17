"""Audit the four published Event C shell dates without pooling them."""

import argparse
import hashlib
import json
import math
import re
import subprocess

from event_a_dates import DIGEST, PDF, PHASE, URL, Shell, compatibility

OUTPUT = PHASE / "rajaldabas-chronology.json"
CERTIFICATE = PHASE / "hinojos-certificate-comparison.json"
LAB = {"S7": "B-285000", "S11": "D-AMS 002422", "MT1": "D-AMS-1217-179", "MT3": "D-AMS-1217-180"}
LAB_PATTERN = "|".join(re.escape(lab) for lab in LAB.values())
SELECTED_LAB = re.compile(rf"\b(?:{LAB_PATTERN})\b")
ROW = re.compile(
    rf"([A-Z][A-Z0-9]*) −([0-9]+(?:\.[0-9]+)?) m ({LAB_PATTERN}) "
    r"([0-9]+) ± ([0-9]+) −?[0-9]+(?:\.[0-9]+)? ([0-9]+)–([0-9]+) 100 ± 100"
)


def parse_rows(text):
    lines = [" ".join(line.split()) for line in text.splitlines()]
    if lines.count("Table 2") != 1:
        raise ValueError("Cannot locate Table 2 on PDF page 7")

    rows = {}
    for line in lines[lines.index("Table 2") + 1:]:
        if line.split(" ", 1)[0] == "MT2":
            raise ValueError("Table 2 now contains an MT2 row; recheck the dating scope")
        if not SELECTED_LAB.search(line):
            continue
        match = ROW.fullmatch(line)
        if not match:
            raise ValueError(f"Cannot parse selected Table 2 row: {line}")
        core, depth, lab, *values = match.groups()
        row = Shell(core, -float(depth), lab, *map(int, values))
        if (LAB.get(core) != lab or core in rows or row.age <= 0 or row.sigma <= 0
                or not math.isfinite(row.depth) or not row.depth < 0
                or not 0 < row.youngCalBP < row.oldCalBP):
            raise ValueError(f"Unusable or duplicate selected Table 2 row: {line}")
        rows[core] = row
    if rows.keys() != LAB.keys():
        raise ValueError(f"Missing selected Table 2 rows: {', '.join(sorted(LAB.keys() - rows.keys()))}")
    return [rows[core] for core in LAB]


def rows_from_pdf():
    if hashlib.sha256(PDF.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Check original PDF before updating the Table 2 extraction")
    page = subprocess.check_output(
        ["pdftotext", "-layout", "-f", "7", "-l", "7", str(PDF), "-"], encoding="utf-8"
    )
    return parse_rows(page)


def calendar_year(cal_bp):
    # Astronomical year zero is 1 BCE in historical notation.
    astronomical_year = 1950 - cal_bp
    return f"{astronomical_year} CE" if astronomical_year > 0 else f"{1 - astronomical_year} BCE"


def ranges(endpoints):
    assert not endpoints or endpoints[0] >= endpoints[-1]
    return {"calBP": endpoints, "calendar": [calendar_year(endpoint) for endpoint in endpoints]}


def marginal_overlap(rows):
    older, younger = min(r.oldCalBP for r in rows), max(r.youngCalBP for r in rows)
    return ranges([older, younger] if older >= younger else [])


def s7_certificate_comparison(row, certificate_data):
    assert (row.core, row.lab) == ("S7", "B-285000")
    try:
        assay = certificate_data["assays"]["285000"]
        depths = assay["depthCm"]
        certificate = assay["certificate"]
        if (assay["core"] != row.core or assay["material"] != "shell"
                or assay["conventionalBP"] != [row.age, row.sigma]
                or not isinstance(certificate, str) or not certificate
                or not isinstance(depths, list) or len(depths) != 2
                or any(type(depth) is not int for depth in depths)
                or not 0 < depths[0] <= depths[1]):
            raise ValueError("S7 certificate match or submitted depths are invalid")
    except (KeyError, TypeError) as error:
        raise ValueError("Cannot read the B-285000 certificate comparison") from error

    table_depth = -100 * row.depth
    return {
        "source": CERTIFICATE.name,
        "certificate": certificate,
        "lab": row.lab,
        "conventionalAgeMatches": True,
        "submittedDepthCm": depths,
        "table2DepthCm": table_depth,
        "depthConflict": not depths[0] <= table_depth <= depths[1],
        "limit": "A lab ID and age match does not resolve the link between the submitted sample and the printed layer.",
    }


def comparison(rows):
    return {
        "marginalOverlap": marginal_overlap(rows),
        "conventionalCommonAge": {
            "labErrorsOnly": compatibility(rows),
            "plus100IndependentScatter": compatibility(rows, extra=100),
        },
    }


def report(rows, certificate_data):
    assert [(r.core, r.lab) for r in rows] == list(LAB.items())
    return {
        "source": URL,
        "doi": "10.1016/j.yqres.2014.08.005",
        "sha256": DIGEST,
        "location": "Table 2, PDF page 7 (printed page 29); Event C discussion on printed page 37",
        "selection": "Four shell determinations from the S7, S11, MT1 and MT3 Event C contexts.",
        "mt2": {"inTable2": False, "limit": "No Table 2 dating row for MT2; M2 is a different core."},
        "units": "Signed depths in meters; conventional ages and errors in radiocarbon years BP and years. "
                 "Published 2σ calendar endpoints are oldest first. 0 cal BP is 1950 CE; there is no year zero.",
        "publishedCalibration": {
            "table2Caption": {"curve": "Marine04", "program": "CALIB rev. 6.0"},
            "methodsPrintedPage27": {"program": "CALIB 7.0", "datasetCitationYear": 1998},
            "deltaRYears": [100, 100],
            "actualRunVerified": False,
        },
        "rows": [r._asdict() | {"published2Sigma": ranges([r.oldCalBP, r.youngCalBP])} for r in rows],
        "s7DepthComparison": s7_certificate_comparison(rows[0], certificate_data),
        "allFour": comparison(rows),
        "withoutS7": comparison(rows[1:]),
        "overlapLimit": "Intersection of marginal published 2σ ranges only. Not a joint interval or a recalibration.",
        "commonAgeNull": "One expected conventional shell age, a common reservoir offset, and independent Gaussian lab errors. "
                         "The sensitivity adds 100 radiocarbon years of independent one-sigma scatter per shell in quadrature; "
                         "a common offset cancels and is not scatter.",
        "limit": "Conditional comparison of sampled shell ages. Reworked shells can differ in age even in one deposit. "
                 "Neither test dates a site or deposit, proves synchrony, or identifies a cause.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the saved chronology without writing")
    args = parser.parse_args()
    data = report(rows_from_pdf(), json.loads(CERTIFICATE.read_text(encoding="utf-8")))
    if args.check:
        if json.loads(OUTPUT.read_text(encoding="utf-8")) != data:
            raise ValueError("Event C chronology result drift")
    else:
        OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Event C chronology checked" if args.check else "Event C chronology generated")


if __name__ == "__main__":
    main()
