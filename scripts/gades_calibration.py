"""Recompute the Gades assays without stratigraphic or event modeling."""

from dataclasses import dataclass
from hashlib import sha256
import math
from pathlib import Path
import re

import donana_calibration as c


CURVES = {
    "IntCal20": ("ic20.14c", 55000),
    "IntCal13": ("ic13.14c", 50000),
}
ASSAY_FIELDS = ["reference", "mean14CBP", "labSigma", "printedLower", "printedUpper", "context"]
ASSAY_IDS = {
    "Beta-509383", "Beta-509385", "Beta-509384", "V5-D", "V5-E", "V5-F",
    "Beta-591060", "Beta-630842", "Beta-630841",
}
SAGASTA_WINDOWS = {"Beta-630842": "SU24", "Beta-630841": "SU22preferredComponent"}
OLDEST_SHARED_CAL_BP = min(oldest for _, oldest in CURVES.values())
EXACT_FLOAT_INT_LIMIT = 2**53


@dataclass(frozen=True)
class Assay:
    reference: str
    age: int
    sigma: int
    printed_years: tuple[int, int]
    printed_cal_bp: tuple[float, float]
    context: str


def _astronomical_year(signed_year: int) -> int:
    assert signed_year != 0
    return signed_year if signed_year > 0 else signed_year + 1


def _signed_year(astronomical_year: int) -> int:
    return astronomical_year if astronomical_year > 0 else astronomical_year - 1


def _printed_window_cal_bp(years, label: str) -> tuple[float, float]:
    if (not isinstance(years, (list, tuple)) or len(years) != 2
            or any(type(year) is not int or year == 0 for year in years) or years[0] > years[1]):
        raise ValueError(f"{label}: expected ordered, nonzero integer BCE/CE labels")
    old_center, young_center = (1950 - _astronomical_year(year) for year in years)
    if not 0 < young_center <= old_center < OLDEST_SHARED_CAL_BP:
        raise ValueError(f"{label}: year bins must lie inside both curves")
    return young_center - 0.5, old_center + 0.5


def _hpd_signed_years(ranges) -> list[list[int]]:
    # Count bins with positive overlap, including partial boundary years.
    # Exact BP edges preserve any gap hidden by the integer display labels.
    return [
        [_signed_year(math.floor(1950 - old + 0.5)), _signed_year(math.ceil(1950 - young - 0.5))]
        for young, old in reversed(ranges)
    ]


def _read_assays(inputs: dict) -> list[Assay]:
    rows = inputs.get("assays")
    if inputs.get("assayFields") != ASSAY_FIELDS or not isinstance(rows, list) or len(rows) != len(ASSAY_IDS):
        raise ValueError("Expected the nine Gades assay rows and their declared columns")
    assays = []
    seen = set()
    for row in rows:
        if not isinstance(row, list) or len(row) != len(ASSAY_FIELDS):
            raise ValueError("Invalid Gades assay row")
        reference, age, sigma, old, young, context = row
        if not isinstance(reference, str) or reference not in ASSAY_IDS or reference in seen:
            raise ValueError(f"Unknown or duplicate Gades assay: {reference!r}")
        if any(type(n) is not int or not 0 < n <= EXACT_FLOAT_INT_LIMIT for n in (age, sigma)):
            raise ValueError(f"{reference}: expected positive integer radiocarbon age and lab sigma")
        if not isinstance(context, str) or not context.strip():
            raise ValueError(f"{reference}: missing sample context")
        years = (old, young)
        assays.append(Assay(reference, age, sigma, years, _printed_window_cal_bp(years, reference), context))
        seen.add(reference)
    assert seen == ASSAY_IDS
    return assays


def _read_curve(name: str, cache: Path, files: dict) -> tuple[c.Curve, dict]:
    filename, oldest = CURVES[name]
    entry = files.get(filename)
    expected = entry.get("sha256") if isinstance(entry, dict) else None
    if not isinstance(expected, str) or not re.fullmatch(r"[a-f0-9]{64}", expected):
        raise ValueError(f"{filename}: missing or invalid SHA-256 pin")
    payload = (cache / filename).read_bytes()
    actual = sha256(payload).hexdigest()
    if actual != expected:
        raise ValueError(f"{filename}: SHA-256 {actual}, expected {expected}")

    # IntCal13 has non-UTF-8 comments. Hash the raw bytes, then blank comment
    # lines without decoding so the shared parser still reports source lines.
    lines = payload.removeprefix(b"\xef\xbb\xbf").splitlines()
    data = b"\n".join(b"" if line.lstrip().startswith(b"#") else line for line in lines)
    curve = c.parse_curve(data, name)
    if curve.calendar_bp[-1] != oldest:
        raise ValueError(f"{filename}: unexpected calendar coverage")
    return curve, {"file": filename, "sha256": actual, "domainCalBP": [curve.calendar_bp[0], oldest]}


def _mass_number(value: float) -> float:
    return float(f"{value:.9g}")


def _summarize(curve: c.Curve, name: str, assay: Assay, additional: dict) -> dict:
    scenario = c.Scenario("plain", name, 0, 0, "assume terrestrial")
    coarse = c.calibrate(curve, scenario, c.CHECK_STEP, assay.age, assay.sigma)
    fine = c.calibrate(curve, scenario, c.FINE_STEP, assay.age, assay.sigma)
    ranges, covered = coarse.hpd(c.HPD_LEVEL)
    fine_ranges, fine_covered = fine.hpd(c.HPD_LEVEL)
    mass = coarse.interval_mass(*assay.printed_cal_bp)
    intersection_years = math.fsum(c.measure(c.intersection(ranges, interval)) for interval in fine_ranges)
    check = {
        "hpdSymmetricDifferenceYears": c.measure(ranges) + c.measure(fine_ranges) - 2 * intersection_years,
        "hpdComponentsAtRefinement": len(fine_ranges),
        "absoluteHpdMassDelta": _mass_number(abs(covered - fine_covered)),
        "absolutePrintedWindowMassDelta": _mass_number(abs(mass - fine.interval_mass(*assay.printed_cal_bp))),
    }
    summary = {
        "hpdSignedYears": _hpd_signed_years(ranges),
        "hpdCalBPEdgesOldYoung": c.bounds_old_to_young(ranges),
        "hpdMass": _mass_number(covered),
        "printedWindowMass": _mass_number(mass),
        "resolutionCheck": check,
    }
    if additional:
        values, deltas = {}, {}
        for label, (young, old) in additional.items():
            if old is None:
                old = curve.calendar_bp[-1]
            value = coarse.interval_mass(young, old)
            values[label] = _mass_number(value)
            deltas[label] = _mass_number(abs(value - fine.interval_mass(young, old)))
        summary["additionalWindowMass"] = values
        check["absoluteAdditionalWindowMassDelta"] = deltas
    return summary


def calibrations(inputs: dict, cache: Path) -> dict:
    if not isinstance(inputs, dict):
        raise ValueError("Expected the decoded Gades input object")
    assays = _read_assays(inputs)
    alternate = inputs.get("alternateSagasta")
    if not isinstance(alternate, dict) or set(alternate) != set(SAGASTA_WINDOWS.values()):
        raise ValueError("Expected the SU24 and SU22 alternate window labels")
    additional = {
        ref: {label: _printed_window_cal_bp(alternate[label], label)}
        for ref, label in SAGASTA_WINDOWS.items()
    }
    pre_350_bp = _printed_window_cal_bp((-350, -350), "350 BCE")[1]
    additional["Beta-509383"] = {"pre350BCE": (pre_350_bp, None)}
    files = inputs.get("files")
    if not isinstance(files, dict):
        raise ValueError("Expected pinned Gades curve files")
    sources = {name: _read_curve(name, cache, files) for name in CURVES}
    results = []
    for assay in assays:
        windows = additional.get(assay.reference, {})
        row = {
            "reference": assay.reference,
            "mean14CBP": assay.age,
            "labSigma": assay.sigma,
            "context": assay.context,
            "printedSignedYears": list(assay.printed_years),
            "curves": {name: _summarize(curve, name, assay, windows) for name, (curve, _) in sources.items()},
        }
        if windows:
            row["additionalWindows"] = {
                label: ({"olderThanCalBP": young} if old is None else {"signedYears": list(alternate[label])})
                for label, (young, old) in windows.items()
            }
        results.append(row)
    return {
        "mainCurve": "IntCal20",
        "comparisonCurve": "IntCal13",
        "curves": {name: info for name, (_, info) in sources.items()},
        "model": ("Independent unmodelled terrestrial assays: uniform calendar prior over each curve's domain, "
                  "linearly interpolated curve mean and sigma, Gaussian likelihood with lab and curve variances added."),
        "stepYears": c.CHECK_STEP,
        "refinementStepYears": c.FINE_STEP,
        "hpdTargetMass": c.HPD_LEVEL,
        "calendarConvention": (
            "Negative years are BCE and positive years are CE, without year zero. BP = 1950 minus astronomical "
            "year (1 BCE = astronomical 0). Printed endpoints are inclusive whole-year bins, with outer "
            "edges 0.5 years from their astronomical centers. HPD labels cover every bin overlapping each "
            "component for positive time; exact BP edges distinguish gaps the labels can obscure. "
            "Components and edges run old to young. Pre-350 BCE excludes the 350 BCE bin."
        ),
        "massConvention": (
            "Midpoint cells ranked by density (ties favor younger cells). Whole HPD cells can exceed the target. "
            "Printed-window mass sums all overlapping cells weighted by the fraction inside the window, "
            "not just HPD cells. Mass values are fractions reported to nine significant digits."
        ),
        "limits": (
            "No pooling, phase model, or deposition or event date. No reservoir or dietary correction; "
            "the bone and unconfirmed V5 materials use conditional terrestrial calibrations, and V5-F's age "
            "uses the conditional 1506 ± 45 BP reading. A window comparison does not reconstruct the published "
            "software run or identify an archaeological event."
        ),
        "assays": results,
    }
