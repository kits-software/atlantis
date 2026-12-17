#!/usr/bin/env python3
"""Recompute date sensitivity for one publicly reported Doñana marine shell."""

import argparse
from bisect import bisect_right
from dataclasses import dataclass
from hashlib import sha256
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "sources/cache/open-data"
HPD_LEVEL = math.erf(2 / math.sqrt(2))
FINE_STEP = 0.25
CHECK_STEP = 1.0
AGE, LAB_SIGMA = 4060, 40
WINDOW_BP = (4149, 4249)


@dataclass(frozen=True)
class CurveSpec:
    name: str
    maximum_cal_bp: int
    sha256: str
    citation: str

    @property
    def filename(self):
        return f"intcal-{self.name.lower()}.14c"

    @property
    def url(self):
        return f"https://intcal.org/curves/{self.name.lower()}.14c"


CURVES = (
    CurveSpec("Marine04", 26000, "8da32e9908264f887eddbccac2ce093efe34ddc40f9692552b59e396774985f2",
              "https://doi.org/10.1017/S0033822200033002"),
    CurveSpec("Marine13", 50000, "28f520cbc5d5ff882b4f27cf2d925cce534d7d6cb4434193c9a06cc25627fb17",
              "https://doi.org/10.2458/azu_js_rc.55.16947"),
    CurveSpec("Marine20", 55000, "3ce3741050016b6febeced357c334df39cf75356c28d4ae8e1c935be5ee3f168",
              "https://doi.org/10.1017/RDC.2020.68"),
)


@dataclass(frozen=True)
class Scenario:
    id: str
    curve: str
    delta_r: float
    sigma_delta_r: float
    basis: str


SCENARIOS = (
    Scenario("rodriguez_2015", "Marine04", 100, 100, "Rodríguez-Ramírez et al. 2015, Table 2 caption and row; conflicting methods text"),
    Scenario("pozo_2020", "Marine13", -108, 31, "Published B-228881 input; Pozo et al. 2020, §3.4 and Table 2"),
    Scenario("andalusian_all", "Marine20", -216, 38, "Soares & Valério 2025, Table 1, all paired-context offsets"),
    Scenario("andalusian_low", "Marine20", -270, 43, "Soares & Valério 2025, Table 1, low-offset subset"),
    Scenario("andalusian_high", "Marine20", -23, 81, "Soares & Valério 2025, Table 1, high-offset subset"),
    Scenario("incorrect_carryover_control", "Marine20", -108, 31,
             "Invalid as a local calibration: deliberate Marine13-offset carryover control, not a reconstruction"),
)


@dataclass(frozen=True)
class Publication:
    id: str
    url: str
    locator: str
    label: str
    bounds_cal_bp_as_printed: tuple[int, int]
    software: str
    curve_reported: str | None
    delta_r_reported: tuple[int, int] | None
    setup_note: str


PUBLICATIONS = (
    Publication("rodriguez_2015", "https://doi.org/10.1016/j.yqres.2014.08.005", "Table 2",
                "14C cal yr BP (2σ intervals)", (3665, 4269), "CALIB rev. 6.0 (Table 2 caption)", "Marine04", (100, 100),
                "General methods instead report CALIB 7.0 and cite Stuiver et al. (1998); this tests the caption, not an identified run."),
    Publication("pozo_2020", "https://www.mdpi.com/2075-163X/10/11/956", "§3.4 and Table 2",
                "cal BP (2σ)", (4400, 4090), "CALIB 7.1", "Marine13", (-108, 31),
                "Methods state both the curve and the local offset; these are not original CALIB files."),
    Publication("romero_2025", "https://www.mdpi.com/2075-163X/15/8/801", "§2.4 and Table 1",
                "Age Cal Yr BP (2σ)", (3845, 4256), "CALIB 8.2", None, None,
                "Methods cite Martins & Soares 2013 but do not identify their selected curve or numerical offset."),
)


@dataclass(frozen=True)
class ShellRow:
    id: str
    core: str
    depth_m: float
    age_c14_bp: int
    lab_sigma_c14_yr: int
    reported_bounds_cal_bp: tuple[int, int]


ROMERO_OTHER_SHELLS = (
    ShellRow("B-228880", "PN", 0.3, 3550, 40, (3215, 3580)),
    ShellRow("B-228885", "PN", 14.1, 4200, 40, (4026, 4433)),
    ShellRow("B-228882", "PN", 26.1, 6090, 40, (6270, 6619)),
    ShellRow("B-228873", "CM", 11.7, 2030, 40, (1370, 1714)),
    ShellRow("B-228876", "CM", 31.0, 2830, 40, (2349, 2704)),
)


@dataclass(frozen=True)
class Curve:
    calendar_bp: tuple[int, ...]
    means: tuple[float, ...]
    sigmas: tuple[float, ...]

    def estimate(self, calendar_bp):
        # Callers stay inside the source domain; no extrapolation.
        assert self.calendar_bp[0] <= calendar_bp <= self.calendar_bp[-1]
        upper = min(bisect_right(self.calendar_bp, calendar_bp), len(self.calendar_bp) - 1)
        lower = upper - 1
        fraction = (calendar_bp - self.calendar_bp[lower]) / (self.calendar_bp[upper] - self.calendar_bp[lower])
        return tuple(values[lower] + fraction * (values[upper] - values[lower]) for values in (self.means, self.sigmas))


def parse_curve(payload, name):
    rows = []
    for line_number, line in enumerate(payload.decode("utf-8-sig").splitlines(), 1):
        if not (line := line.strip()) or line.startswith("#"):
            continue
        try:
            calendar_bp, mean, sigma, d14c, sigma_d14c = map(float, line.split(","))
        except ValueError as exc:
            raise ValueError(f"{name}:{line_number}: expected five numeric curve columns") from exc
        if (not all(math.isfinite(x) for x in (calendar_bp, mean, sigma, d14c, sigma_d14c))
                or not calendar_bp.is_integer() or calendar_bp < 0 or sigma <= 0 or sigma_d14c < 0):
            raise ValueError(f"{name}:{line_number}: invalid curve values")
        if rows and calendar_bp >= rows[-1][0]:
            raise ValueError(f"{name}:{line_number}: curve years must be strictly descending")
        rows.append((int(calendar_bp), mean, sigma))
    if len(rows) < 2 or rows[-1][0] != 0:
        raise ValueError(f"{name}: expected at least two rows and a 0 cal BP endpoint")
    return Curve(*map(tuple, zip(*reversed(rows))))


def load_curve(directory, spec):
    path = directory / spec.filename
    payload = path.read_bytes()
    actual = sha256(payload).hexdigest()
    if actual != spec.sha256:
        raise ValueError(f"{path}: SHA-256 {actual}, expected {spec.sha256}")
    curve = parse_curve(payload, spec.name)
    if curve.calendar_bp[-1] != spec.maximum_cal_bp:
        raise ValueError(f"{path}: unexpected calendar coverage")
    return curve


@dataclass(frozen=True)
class Distribution:
    start: float
    step: float
    mass: tuple[float, ...]

    def interval_mass(self, young, old):
        assert young <= old
        first = max(0, math.floor((young - self.start) / self.step))
        end = min(len(self.mass), math.ceil((old - self.start) / self.step))
        return math.fsum(self.mass[i] * self.cell_fraction(i, young, old) for i in range(first, end))

    def cell_fraction(self, i, young, old):
        left, right = self.edge(i), self.edge(i + 1)
        return max(0.0, min(old, right) - max(young, left)) / self.step

    def edge(self, i):
        return self.start + i * self.step

    def median(self):
        cumulative = 0.0
        for i, mass in enumerate(self.mass):
            if cumulative + mass >= 0.5:
                return self.edge(i) + (0.5 - cumulative) / mass * self.step
            cumulative += mass
        raise AssertionError("normalized mass did not reach 0.5")

    def hpd(self, level):
        assert 0 < level < 1
        # Equal-width cells rank by density; ties favor younger cells. Include
        # whole cells, so the achieved mass can slightly exceed the target.
        ranked = sorted(range(len(self.mass)), key=lambda i: self.mass[i], reverse=True)
        covered = 0.0
        count = 0
        for i in ranked:
            covered += self.mass[i]
            count += 1
            if covered >= level:
                break
        assert covered >= level
        runs = []
        for i in sorted(ranked[:count]):
            if runs and runs[-1][1] == i:
                runs[-1][1] += 1
            else:
                runs.append([i, i + 1])
        return tuple((self.edge(first), self.edge(end)) for first, end in runs), covered


def calibrate(curve, scenario, step, age=AGE, lab_sigma=LAB_SIGMA):
    assert 0 < step and lab_sigma > 0 and scenario.sigma_delta_r >= 0
    start, stop = curve.calendar_bp[0], curve.calendar_bp[-1]
    count = round((stop - start) / step)
    assert count > 0 and math.isclose(start + count * step, stop)
    corrected_age = age - scenario.delta_r
    adjusted_variance = lab_sigma**2 + scenario.sigma_delta_r**2
    log_weights = []
    for i in range(count):
        mean, sigma = curve.estimate(start + (i + 0.5) * step)
        variance = adjusted_variance + sigma**2
        log_weights.append(-0.5 * ((corrected_age - mean)**2 / variance + math.log(variance)))
    peak = max(log_weights)
    weights = [math.exp(log_weight - peak) for log_weight in log_weights]
    total = math.fsum(weights)
    assert math.isfinite(total) and total > 0
    return Distribution(start, step, tuple(weight / total for weight in weights))


def intersection(ranges, bounds):
    low, high = bounds
    return tuple((max(low, a), min(high, b)) for a, b in ranges if max(low, a) < min(high, b))


def bounds_old_to_young(intervals):
    return [[old, young] for young, old in reversed(intervals)]


def measure(ranges):
    return math.fsum(old - young for young, old in ranges)


def summarize(scenario, curve):
    fine = calibrate(curve, scenario, FINE_STEP)
    coarse = calibrate(curve, scenario, CHECK_STEP)
    ranges, covered = fine.hpd(HPD_LEVEL)
    coarse_ranges, _ = coarse.hpd(HPD_LEVEL)
    in_window = fine.interval_mass(*WINDOW_BP)
    window_hpd = intersection(ranges, WINDOW_BP)
    envelope = (ranges[0][0], ranges[-1][1])
    return {
        "id": scenario.id,
        "curve": scenario.curve,
        "delta_r_mean_c14_yr": scenario.delta_r,
        "delta_r_sigma_c14_yr": scenario.sigma_delta_r,
        "basis": scenario.basis,
        "adjusted_age_c14_bp": AGE - scenario.delta_r,
        "adjusted_sigma_c14_yr": round(math.hypot(LAB_SIGMA, scenario.sigma_delta_r), 5),
        "median_cal_bp": round(fine.median(), 2),
        "hpd_cal_bp": bounds_old_to_young(ranges),
        "hpd_gaps_cal_bp": bounds_old_to_young(gaps(ranges)),
        "hpd_mass": round(covered, 7),
        "endpoint_window": {
            "mass": round(in_window, 7),
            "hpd_intersection_cal_bp": bounds_old_to_young(window_hpd),
            "hpd_intersection_years": measure(window_hpd),
        },
        "published_envelope_comparison": {
            pub.id: {
                "scenario_mass_inside_reported_bounds": round(fine.interval_mass(*sorted(pub.bounds_cal_bp_as_printed)), 7),
                "scenario_hpd_envelope_minus_published_young_old_years": [
                    model - reported for model, reported in zip(envelope, sorted(pub.bounds_cal_bp_as_printed))
                ],
            }
            for pub in PUBLICATIONS
        },
        "resolution_check": {
            "coarser_step_yr": CHECK_STEP,
            "absolute_window_mass_diff": round(abs(in_window - coarse.interval_mass(*WINDOW_BP)), 9),
            "hpd_symmetric_difference_yr": measure(ranges) + measure(coarse_ranges) - 2 * math.fsum(
                measure(intersection(ranges, interval)) for interval in coarse_ranges
            ),
        },
    }


def gaps(ranges):
    return tuple((a[1], b[0]) for a, b in zip(ranges, ranges[1:]))


def publication_record(publication):
    bounds = tuple(sorted(publication.bounds_cal_bp_as_printed))
    overlap = intersection((bounds,), WINDOW_BP)
    return {
        "id": publication.id,
        "url": publication.url,
        "locator": publication.locator,
        "reported_range_label": publication.label,
        "reported_bounds_cal_bp_as_printed": list(publication.bounds_cal_bp_as_printed),
        "software": publication.software,
        "curve_reported": publication.curve_reported,
        "delta_r_mean_sigma_c14_yr_reported": publication.delta_r_reported,
        "setup_note": publication.setup_note,
        "origin_family": "PN/PLN B-228881 Beta Analytic AMS",
        "reported_envelope_overlap_cal_bp": bounds_old_to_young(overlap),
        "reported_envelope_overlap_years": measure(overlap),
    }


def cross_check_romero(curves):
    records = []
    maxima = {scenario.id: 0.0 for scenario in SCENARIOS}
    for row in ROMERO_OTHER_SHELLS:
        differences = {}
        all_gaps = {}
        reported_young, reported_old = row.reported_bounds_cal_bp
        for scenario in SCENARIOS:
            density = calibrate(curves[scenario.curve], scenario, FINE_STEP, row.age_c14_bp, row.lab_sigma_c14_yr)
            ranges, _ = density.hpd(HPD_LEVEL)
            older_error, younger_error = ranges[-1][1] - reported_old, ranges[0][0] - reported_young
            differences[scenario.id] = [older_error, younger_error]
            maxima[scenario.id] = max(maxima[scenario.id], abs(older_error), abs(younger_error))
            if split := gaps(ranges):
                all_gaps[scenario.id] = bounds_old_to_young(split)
        records.append({
            "lab_id": row.id,
            "core": row.core,
            "depth_m": row.depth_m,
            "age_c14_bp": row.age_c14_bp,
            "lab_sigma_c14_yr": row.lab_sigma_c14_yr,
            "reported_bounds_cal_bp_as_printed": list(row.reported_bounds_cal_bp),
            "signed_envelope_errors_old_young_cal_yr": differences,
            "model_hpd_gaps_cal_bp_if_any": all_gaps,
        })
    return {
        "source": "https://www.mdpi.com/2075-163X/15/8/801",
        "locator": "Table 1",
        "method": "Freeze all six scenarios from B-228881 and published offset values. Apply unchanged to all five other reported shells, without fitting. Not blind: printed intervals were visible during lookup.",
        "exclusions": [],
        "note": "B-228881 is the target and is already reported above. This is a settings fingerprint, not independent event dating; neither core's samples are pooled.",
        "rows": records,
        "maximum_absolute_endpoint_error_cal_yr": maxima,
    }


def build_report(directory):
    curves = {spec.name: load_curve(directory, spec) for spec in CURVES}
    return {
        "schema_version": 1,
        "source_review_date_utc": "2026-12-12",
        "case": {
            "question": "How sensitive is the age of B-228881 and its overlap with 2300–2200 BCE to marine calibration?",
            "scope": "One published shell measurement from Doñana, not event dating or a site survey",
            "authorization": "Public read-only sources. No contact, authentication, or fieldwork.",
            "sample": "B-228881 / PLN-7 (TSU-1) / PN at 10.8 m",
            "material": "Marine mollusk shell; sampled taxon and habitat not identified in the dating table",
            "age_c14_bp": AGE,
            "lab_sigma_c14_yr": LAB_SIGMA,
            "measurement_origin_count": 1,
            "comparison_window_bce": [2300, 2200],
            "comparison_window_cal_bp": list(reversed(WINDOW_BP)),
            "comparison_window_source": "https://publications.dainst.org/journals/efb/article/view/3984",
        },
        "method": {
            "curve_index": "https://intcal.org/curves.html",
            "regional_offset_source": "https://recyt.fecyt.es/index.php/CUGEO/article/view/117029",
            "romero_reservoir_reference": "https://doi.org/10.1017/S0033822200048037",
            "grid_cell_width_yr": FINE_STEP,
            "cal_bp_from_bce": "BCE + 1949 (no year zero)",
            "interval_order": "Oldest first unless marked as printed or young_old",
            "hpd_target_mass": HPD_LEVEL,
            "density": "Gaussian in radiocarbon years; adjusted age = lab age − ΔR; lab, curve and ΔR variances summed",
            "calendar_model": "Flat calendar prior over each curve's published domain; linear interpolation of curve mean and sigma; midpoint cells",
            "range_rule": "Rank equal-width cells by density until target mass is covered; join contiguous cells only",
            "window_rule": "Integrate all mass in the comparison window, including below-HPD density; no publication mass inferred",
            "status": "Independent sensitivity analysis, not a CALIB replay or a probability of event synchronization",
        },
        "curves": [
            {"name": spec.name, "url": spec.url, "citation": spec.citation, "sha256": spec.sha256,
             "filename": spec.filename, "rows": len(curves[spec.name].calendar_bp),
             "domain_cal_bp": [spec.maximum_cal_bp, 0]}
            for spec in CURVES
        ],
        "publication_records": [publication_record(pub) for pub in PUBLICATIONS],
        "scenarios": [summarize(scenario, curves[scenario.curve]) for scenario in SCENARIOS],
        "romero_table_1_cross_check": cross_check_romero(curves),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--curve-dir", type=Path, default=CACHE)
    parser.add_argument("--output", type=Path, help="Write the generated JSON instead of printing it")
    args = parser.parse_args()
    try:
        report = json.dumps(build_report(args.curve_dir), indent=2, ensure_ascii=False) + "\n"
        if args.output is None:
            print(report, end="")
        else:
            args.output.write_text(report, encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\nSee research/phase2/donana-calibration-sensitivity.md for curve acquisition.\n")


if __name__ == "__main__":
    main()
