"""Check the stronger common-shell-age assumption behind the published Event A correlation."""

import argparse
import hashlib
import json
import math
import re
import subprocess
from pathlib import Path
from typing import NamedTuple

from audit_ew0107_spartel import inverse_wgs84

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
OUTPUT = PHASE / "event-a-dates.json"
PDF = ROOT / "sources/cache/open-data/rodriguez-event-a-2015.pdf"
DIGEST = "1c7e48a021d0107582a93d26e2131905236ee38f1eac4e6dc9ffd7b48a8fc279"
URL = "https://www.ancientportsantiques.com/wp-content/uploads/Documents/ETUDESarchivees/Tsunamis/TsunamisTartessos-Rodriguez2015.pdf"
LAB = {"S7": "B-285002", "S9": "B-285004", "S11": "D-AMS 001538", "PN": "B-228881", "ML": "CX-238339"}
S1_PDF = PDF.with_name("lopez-saez-s1-2018.pdf")
S1_DIGEST = "463b8b3eaba8ab8a2e0d1818a0881b19425bace87c0b3e6d5bb3773309dc70af"
ROW = re.compile(
    r"^(S7|S9|S11|PN|ML) −([\d.]+) m (B-\d+|D-AMS \d+|CX-\d+)(?:\(\d\))? "
    r"(\d+) ± (\d+) [−–.\d]+ (\d+)–(\d+) 100 ± 100$"
)


class Shell(NamedTuple):
    core: str
    depth: float
    lab: str
    age: int
    sigma: int
    youngCalBP: int
    oldCalBP: int


def parse_rows(text):
    rows = {}
    for line in text.splitlines():
        match = ROW.fullmatch(" ".join(line.split()))
        if not match:
            continue
        core, depth, lab, *values = match.groups()
        if LAB[core] != lab:
            continue
        row = Shell(core, -float(depth), lab, *map(int, values))
        if (core in rows or row.sigma <= 0 or row.age <= 0 or not math.isfinite(row.depth)
                or not row.depth < 0 or not 0 < row.youngCalBP < row.oldCalBP):
            raise ValueError(f"Unusable or duplicate row for {core}")
        rows[core] = row
    if rows.keys() != LAB.keys():
        raise ValueError(f"Missing selected Table 2 rows: {LAB.keys() - rows.keys()}")
    return [rows[core] for core in LAB]


def rows_from_pdf():
    if hashlib.sha256(PDF.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Check original PDF before updating the Table 2 extraction")
    text = subprocess.check_output(["pdftotext", "-layout", "-f", "7", "-l", "7", str(PDF), "-"], encoding="utf-8")
    return parse_rows(text)


def survival(t, df):
    # Half-integer chi-square survival via the incomplete gamma recurrence.
    if df not in (2, 3, 4, 5) or not math.isfinite(t) or t < 0:
        raise ValueError("Unsupported chi-square argument")
    z = t / 2
    if df in (3, 5):
        scale = 1 if df == 3 else 1 + 2 * z / 3
        return math.erfc(math.sqrt(z)) + 2 * math.sqrt(z / math.pi) * math.exp(-z) * scale
    return math.exp(-z) * (1 if df == 2 else 1 + z)


def compatibility(rows, extra=0.0):
    assert 3 <= len(rows) <= 6 and extra >= 0
    # A shared reservoir shift cancels. Only independent deviations increase
    # the variance of differences. Never pool these shells into an event date.
    weights = [1 / (r.sigma**2 + extra**2) for r in rows]
    center = math.fsum(r.age * w for r, w in zip(rows, weights)) / math.fsum(weights)
    t = math.fsum(w * (r.age - center)**2 for r, w in zip(rows, weights))
    df = len(rows) - 1
    return {"T": round(t, 6), "df": df, "tail": float(f"{survival(t, df):.8g}")}


def extra_core(rows):
    if hashlib.sha256(S1_PDF.read_bytes()).hexdigest() != S1_DIGEST:
        raise ValueError("S1 publication changed")
    page = subprocess.check_output(["pdftotext", "-layout", "-f", "5", "-l", "5", str(S1_PDF), "-"], encoding="utf-8")
    if "D-AMS 006936 850 4286 ± 30 4544–3962 4266 100 ± 100" not in " ".join(page.split()):
        raise ValueError("Cannot verify S1 Table 1")
    s1 = Shell("S1-as-published-2018", -8.5, "D-AMS 006936", 4286, 30, 3962, 4544)
    annual = [-(6 + 23/60 + 12/3600), 36 + 57/60 + 31/3600]
    later = [-(6 + 23/60 + 8.80/3600), 36 + 57/60 + 36.62/3600]
    spatial = json.loads((ROOT / "spatial/phase2/frontier-aoi-controls.geojson").read_text())
    feature = next(f for f in spatial["features"] if f["id"] == "hinojos-original-imagery-negative-control")
    center = feature["properties"]["published_rectangle_center_wgs84"]
    half_diagonal = math.hypot(*feature["properties"]["claimed_rectangle_size_m"]) / 2
    return {
        "source": "https://doi.org/10.1016/j.jasrep.2018.09.014", "sha256": S1_DIGEST,
        "row": s1._asdict(), "comparison": "2018 EWE-2, modeled 4200–4000 cal BP at 860–800 cm",
        "sixReportedAges": compatibility(rows + [s1]),
        "withoutML": compatibility([s for s in rows if s.core != "ML"] + [s1]),
        "withoutMLorS11": compatibility([s for s in rows if s.core not in {"ML", "S11"}] + [s1]),
        "conditionalGeometry": {
            "assumption": "WGS84 for both DMS pairs solely for comparison. No surveyed datum transformation.",
            "annualReportS1LonLat": [round(x, 8) for x in annual],
            "s1AsPrinted2018LonLat": [round(x, 8) for x in later],
            "separationM": round(inverse_wgs84(*annual, *later), 1),
            "distancesToClaimedRectangleCenterM": [round(inverse_wgs84(*p, *center), 1) for p in (annual, later)],
            "rectangleHalfDiagonalM": round(half_diagonal, 1),
            "status": "Reported points outside nominal rectangle. Borehole identity unresolved. Two dates predate the claimed 2016 drilling."
        }
    }


def report(rows):
    context = json.loads((PHASE / "el-abalario-occupied-context-audit.json").read_text())["event_a"]
    prior = {item["id"]: item["calibrated_2sigma_cal_bp"] for item in context["dated_contexts"]}
    if prior != {r.core: [r.oldCalBP, r.youngCalBP] for r in rows}:
        raise ValueError("The cited Event A contexts differ from Table 2")
    event = json.loads((PHASE / "valencina-donana-synchronization-test.json").read_text())
    window = [v + 1949 for v in event["occupation"]["near_end_cal_bce"]]
    older, younger = min(r.oldCalBP for r in rows), max(r.youngCalBP for r in rows)
    return {
        "asOf": "2026-12-12", "source": URL, "doi": "10.1016/j.yqres.2014.08.005",
        "sha256": DIGEST, "location": "Table 2 p. 29 and Event A discussion p. 36",
        "units": "Signed depths in m as tabulated. Age and sigma in radiocarbon yr BP and yr. Reported calendar endpoints in cal BP.",
        "selection": "Five shells in the authors' Event A discussion. CV1 dates a separate context.",
        "rows": [r._asdict() for r in rows],
        "publishedIntersectionCalBP": [older, younger] if older >= younger else [],
        "windowCalBP": window,
        "separationFromValencinaWindowYears": max(0, window[1] - older, younger - window[0]),
        "null": "One expected conventional shell age, common reservoir offset, independent Gaussian lab errors",
        "allFive": compatibility(rows),
        "leaveOneOut": {r.core: compatibility([s for s in rows if s != r]) for r in rows},
        "dropS11andML": compatibility([r for r in rows if r.core not in {"S11", "ML"}]),
        "s1Extension": extra_core(rows),
        "addedIndependentScatter": {str(e): compatibility(rows, e) for e in (25, 50, 75, 100, 125)},
        "limit": "Exploratory sensitivity. Tail areas apply only to the conditional common-age test. A single wave can transport shells of different ages. No pooled event date or conditional odds for Atlantis.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = report(rows_from_pdf())
    if args.check:
        if json.loads(OUTPUT.read_text()) != data:
            raise ValueError("Event A result drift")
    else:
        OUTPUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print(data["allFive"], data["dropS11andML"])
