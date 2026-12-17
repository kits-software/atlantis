#!/usr/bin/env python3
"""Check Mogador III E assay ordering without stratigraphic conditioning."""

import argparse
import json
import math
from pathlib import Path

import donana_calibration as c
import gades_calibration as g


ASSAY_INPUT = c.ROOT / "research/phase2/kerne-assays.json"
CURVE_PINS = c.ROOT / "research/phase2/gades-inputs.json"
CURVE_DIR = c.CACHE / "gades"
UPPER, LOWER, CONTROL = "KIA36976", "KIA36977", "KIA36978"
LAYERS = {UPPER: "III E – 7", LOWER: "III E – 11", CONTROL: "III E – 13"}
GAP_YEARS = (25, 50)


def _read_windows(components, lab_id):
    if not isinstance(components, list) or not components:
        raise ValueError(f"{lab_id}: expected published calendar components")
    windows, published_masses = [], []
    for component in components:
        if not isinstance(component, dict) or set(component) != {"signed_years_old_young", "mass"}:
            raise ValueError(f"{lab_id}: malformed published calendar component")
        years, mass = component["signed_years_old_young"], component["mass"]
        edges = g._printed_window_cal_bp(years, lab_id)
        if years[1] >= 0 or (windows and edges[1] > windows[-1][0]):
            raise ValueError(f"{lab_id}: expected nonoverlapping BCE components, oldest first")
        if type(mass) not in (int, float) or not 0 < mass <= 1:
            raise ValueError(f"{lab_id}: invalid published component mass")
        windows.append(edges)
        published_masses.append(mass)
    if not math.isclose(math.fsum(published_masses), 0.954, rel_tol=0, abs_tol=1e-9):
        raise ValueError(f"{lab_id}: printed component masses must total 0.954")
    return tuple(windows)


def _read_inputs(inputs):
    if (not isinstance(inputs, dict) or type(inputs.get("schema_version")) is not int
            or inputs["schema_version"] != 1):
        raise ValueError("Expected Kerne assay inputs, schema version 1")
    source = inputs.get("source")
    source_fields = {"reference", "publisher_url", "author_copy_url", "access"}
    if (not isinstance(source, dict) or set(source) != source_fields
            or not all(isinstance(value, str) and value.strip() for value in source.values())):
        raise ValueError("Expected an identified primary source and an access note")
    rows = inputs.get("assays")
    if not isinstance(rows, list) or len(rows) != len(LAYERS):
        raise ValueError("Expected the two Mogador assays and the lower sand control")
    assays, windows = {}, {}
    for row in rows:
        fields = {"lab_id", "layer", "locator", "material", "age_c14_bp", "lab_sigma_c14_years",
                  "published_95_4_percent_components"}
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("Invalid Mogador assay fields")
        lab_id = row["lab_id"]
        if not isinstance(lab_id, str) or lab_id not in LAYERS or lab_id in assays:
            raise ValueError(f"Unknown or duplicate assay: {lab_id!r}")
        if row["layer"] != LAYERS[lab_id]:
            raise ValueError(f"{lab_id}: layer does not match the reported lab ID")
        if any(type(row[key]) is not int or not 0 < row[key] <= g.EXACT_FLOAT_INT_LIMIT
               for key in ("age_c14_bp", "lab_sigma_c14_years")):
            raise ValueError(f"{lab_id}: expected positive integer radiocarbon age and lab sigma")
        if any(not isinstance(row[key], str) or not row[key].strip() for key in ("locator", "material")):
            raise ValueError(f"{lab_id}: missing material or source locator")
        assays[lab_id] = row
        windows[lab_id] = _read_windows(row["published_95_4_percent_components"], lab_id)
    assert set(assays) == LAYERS.keys()
    return source, assays, windows


def _older_by_mass(younger, older, cells):
    # For older - younger > cells * step, an aligned cell pair at the
    # threshold contributes half its area. Cells further right contribute all.
    tail = 0.0
    contributions = []
    for i in range(len(younger) - cells - 1, -1, -1):
        boundary = older[i + cells]
        contributions.append(younger[i] * (tail + 0.5 * boundary))
        tail += boundary
    return math.fsum(contributions)


def pairwise_mass(upper: c.Distribution, lower: c.Distribution, gaps=GAP_YEARS) -> dict[str, float]:
    assert upper.start == lower.start and upper.step == lower.step > 0
    assert len(upper.mass) == len(lower.mass) > 0
    normal = _older_by_mass(upper.mass, lower.mass, 0)
    reversed_order = _older_by_mass(lower.mass, upper.mass, 0)
    assert math.isclose(normal + reversed_order, 1, rel_tol=0, abs_tol=1e-10)
    masses = {"upper_younger": normal, "upper_older": reversed_order,
              "same_grid_cell_before_split": math.fsum(u * l for u, l in zip(upper.mass, lower.mass))}
    for years in gaps:
        cells = years / upper.step
        assert 0 < cells and cells.is_integer()
        within = normal - _older_by_mass(upper.mass, lower.mass, int(cells))
        assert 0 <= within <= normal
        masses[f"upper_younger_within_{years}_years"] = within
    return masses


def _rounded(value):
    return float(f"{value:.9g}")


def _assay_summary(fine, coarse, windows):
    ranges, covered = fine.hpd(c.HPD_LEVEL)
    coarse_ranges, coarse_covered = coarse.hpd(c.HPD_LEVEL)
    inside = math.fsum(fine.interval_mass(*window) for window in windows)
    coarse_inside = math.fsum(coarse.interval_mass(*window) for window in windows)
    overlap = math.fsum(c.measure(c.intersection(ranges, interval)) for interval in coarse_ranges)
    return {
        "hpd_signed_years_old_young": g._hpd_signed_years(ranges),
        "hpd_cal_bp_edges_old_young": c.bounds_old_to_young(ranges),
        "hpd_mass": _rounded(covered),
        "mass_in_published_components": _rounded(inside),
        "resolution_check": {
            "hpd_components_at_coarser_step": len(coarse_ranges),
            "hpd_symmetric_difference_years": c.measure(ranges) + c.measure(coarse_ranges) - 2 * overlap,
            "absolute_hpd_mass_delta": _rounded(abs(covered - coarse_covered)),
            "absolute_published_components_mass_delta": _rounded(abs(inside - coarse_inside)),
        },
    }


def _curve_summary(name, curve, assays, windows):
    scenario = c.Scenario("terrestrial", name, 0, 0, "short-lived terrestrial botanicals")
    fine, coarse, summaries = {}, {}, {}
    for lab_id in LAYERS:
        row = assays[lab_id]
        age, sigma = row["age_c14_bp"], row["lab_sigma_c14_years"]
        fine[lab_id] = c.calibrate(curve, scenario, c.FINE_STEP, age, sigma)
        coarse[lab_id] = c.calibrate(curve, scenario, c.CHECK_STEP, age, sigma)
        summaries[lab_id] = _assay_summary(fine[lab_id], coarse[lab_id], windows[lab_id])
    pair_fine = pairwise_mass(fine[UPPER], fine[LOWER])
    pair_coarse = pairwise_mass(coarse[UPPER], coarse[LOWER])
    return {
        "assays": summaries,
        "pairwise_mass": {key: _rounded(value) for key, value in pair_fine.items()},
        "pairwise_mass_at_coarser_step": {key: _rounded(value) for key, value in pair_coarse.items()},
        "absolute_pairwise_mass_delta": {key: _rounded(abs(value - pair_coarse[key]))
                                         for key, value in pair_fine.items()},
    }


def build_report(inputs, pin_inputs, curve_dir):
    source, assays, windows = _read_inputs(inputs)
    files = pin_inputs.get("files") if isinstance(pin_inputs, dict) else None
    if not isinstance(files, dict):
        raise ValueError("Expected pinned IntCal files from the Gades input register")
    curves = {}
    for name in g.CURVES:
        curve, provenance = g._read_curve(name, curve_dir, files)
        curves[name] = {"source": {**provenance, "url": f"https://intcal.org/curves/{name.lower()}.14c"},
                        **_curve_summary(name, curve, assays, windows)}
    return {
        "schema_version": 1,
        "question": "Do the separate Mogador III E assays support upper-younger ordering if both date primary deposition?",
        "source": source,
        "published_assays": [assays[lab_id] for lab_id in LAYERS],
        "source_context": {
            "upper": UPPER,
            "lower": LOWER,
            "lower_sand_control_not_in_pair": CONTROL,
            "neef_interpretation": (
                "Neef notes that the upper assay reads older; the calibration plateau broadens and divides the ranges. "
                "He favors around 540 BCE only assuming the deposits are close in time and the lower sample is not "
                "redeposited. He interprets the much older control as evidence that the sandy layer contains at least "
                "some reworked, windblown older material."
            ),
            "sample_resolution": (
                "Each of the first two lab IDs reports a wheat grain and a grass seed but no separate constituent ages "
                "or evidence that the constituents themselves are age-mixed. Neither being short-lived nor recording a "
                "layer establishes that the seed ages date deposition. The lower sand control is not a Phoenician phase date."
            ),
        },
        "method": {
            "primary_curve": "IntCal20",
            "comparison_curve": "IntCal13",
            "curve_index": "https://intcal.org/curves.html",
            "curve_pin_register": str(CURVE_PINS.relative_to(c.ROOT)),
            "step_years": c.FINE_STEP,
            "coarser_step_years": c.CHECK_STEP,
            "hpd_target_mass": _rounded(c.HPD_LEVEL),
            "calendar": (
                "BP = 1950 minus astronomical year; signed BCE/CE labels have no year zero. Intervals run old to young. "
                "Printed bounds are inclusive year bins; recalibrated labels include every bin with positive overlap with "
                "the HPD component. Exact cal BP edges preserve gaps that integer labels may hide."
            ),
            "marginals": (
                "Treat each reported assay as one short-lived terrestrial sample with a single age (assuming coeval "
                "constituents), representative of primary deposition for this test. Each curve uses a uniform calendar "
                "prior over its domain, interpolated curve means and sigmas, and Gaussian lab and curve variances added. "
                "Use midpoint densities in equal-width cells; HPD ranges include only contiguous selected cells. "
                "Mass in printed components integrates their union, not the envelope and not just the HPD cells."
            ),
            "pairwise": (
                "Integrate the product of the full unconditioned marginal densities, uniform within each grid cell. "
                "For lag = lower minus upper in cal BP, positive lag means the upper assay is younger (expected); "
                "negative lag is reversed. Bounded results are joint masses for 0 < lag <= bound, not conditional on "
                "the expected order. Same-grid-cell mass is a diagnostic: those rectangles split equally across the "
                "two orders, so there is no separate tie mass for continuous time. Cells at the lag cutoff also split."
            ),
            "limits": (
                "No stratigraphic prior, forced common age, reordering, mixing or outlier model, or phase estimate. "
                "Per-assay curve uncertainty is included, but the product does not model shared curve or lab systematics. "
                "Curve versions are sensitivity checks, not independent evidence. These are model-conditional fractions, "
                "not empirically calibrated historical probabilities or evidence of a named place or catastrophe."
            ),
        },
        "curves": curves,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--curve-dir", type=Path, default=CURVE_DIR)
    args = parser.parse_args()
    try:
        inputs = json.loads(ASSAY_INPUT.read_text(encoding="utf-8"))
        pins = json.loads(CURVE_PINS.read_text(encoding="utf-8"))
        report = build_report(inputs, pins, args.curve_dir)
        print(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\nSee the Gades input register for the pinned IntCal curve URLs.\n")


if __name__ == "__main__":
    main()
