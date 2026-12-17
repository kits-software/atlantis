#!/usr/bin/env python3
"""Recalibrate the individual Lobos 1 assays under two published offset choices."""

import argparse
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path

import donana_calibration as c
import gades_calibration as g


CURVE_PINS = c.ROOT / "research/phase2/gades-inputs.json"
MARINE20 = next(spec for spec in c.CURVES if spec.name == "Marine20")
OLDER_THAN_BCE = (347, 400)
SOURCES = {
    "santana_2024_si": {
        "publication": "Santana et al. (2024), SI Appendix",
        "doi": "https://doi.org/10.1073/pnas.2302924121",
        "url": "https://pmc-oa-opendata.s3.amazonaws.com/PMC11252820.1/pnas.2302924121.sapp.pdf",
        "sha256": "e101d1a0b3d465ab50aaaeea8fefc757b3c4c7e83d7791fcff1c6b292bb8c7bc",
        "locator": "§3.3 and Table S4 (pooled offset); §6.2.1, PDF p. 53 (five model inputs)",
    },
    "soares_2025": {
        "publication": "Monge Soares, Mederos Martín and Valério (2025)",
        "doi": "https://doi.org/10.15366/cupauam2025.51.2.005",
        "url": "https://revistas.uam.es/cupauam/article/download/23219/20305",
        "sha256": "91126c6f5a58cf4c910b20d74e2f8cdbaff9be57791f06a06855faa9ec277231",
        "locator": (
            "Table 2 (island offset); Table 4 (shell identification); "
            "Table 6, p. 137 (Lobos contexts, assays and calibration footnote)"
        ),
    },
    "santana_2024_dataset": {
        "publication": "Santana et al. (2024), Dataset S1",
        "url": "https://pmc-oa-opendata.s3.amazonaws.com/PMC11252820.1/pnas.2302924121.sd01.xlsx",
        "sha256": "be8e8363fc9a894d9a1a9c6f735c9bdab7edf697f5e9639c957e728b2470c574",
        "locator": "Dataset 1!P12:R12 (lab ID, age, error) and X12:Y12 (class, outlier rationale)",
    },
}

MARINE_SCENARIOS = (
    c.Scenario("santana_2024_si", "Marine20", -201.9, 32.4,
               "Pooled estimate from Gran Canaria, La Palma and El Hierro; applied to Lobos in SI §6.2.1."),
    c.Scenario("soares_2025", "Marine20", 0, 29,
               "Fuerteventura estimate from three paired contexts at Rosita del Vicario, applied to Lobos in Table 6. "
               "The pairs' terrestrial calibrations in Table 2 are much later than the Lobos context."),
)
TERRESTRIAL = c.Scenario("terrestrial_intcal20", "IntCal20", 0, 0, "Conditional on terrestrial carbon.")


@dataclass(frozen=True)
class Assay:
    lab_id: str
    material: str
    context: str
    age_c14_bp: int
    lab_sigma_c14_years: int


SHELLS = (
    Assay("Beta-331838", "marine shell", "M12-V", 2380, 30),
    Assay("Beta-331835", "marine shell", "P11-V", 2370, 30),
    Assay("Beta-331834", "marine shell", "P11-IV", 2340, 30),
    Assay("Beta-331837", "marine shell", "M12-III", 2320, 30),
)
CONTROL = Assay("Beta-510608", "ovicaprid bone", "O12.73", 2030, 30)
CONFLICT = {
    "soares_2025": Assay("Beta-510610", "ovicaprid", "P13.81", 1980, 30),
    "santana_2024_dataset": Assay("Beta-510610", "ovicaprid bone", "P13.81", 2980, 30),
}


def _older_than_cutoff(year: int) -> float:
    # The cutoff is the older edge of the named BCE bin, not its center.
    assert type(year) is int and year > 0
    return g._printed_window_cal_bp((-year, -year), f"{year} BCE")[1]


def _tail_masses(distribution: c.Distribution) -> dict[str, float]:
    stop = distribution.edge(len(distribution.mass))
    return {
        f"{year}_bce": distribution.interval_mass(_older_than_cutoff(year), stop)
        for year in OLDER_THAN_BCE
    }


def _summarize(curve: c.Curve, scenario: c.Scenario, assay: Assay) -> dict:
    fine = c.calibrate(curve, scenario, c.FINE_STEP, assay.age_c14_bp, assay.lab_sigma_c14_years)
    coarse = c.calibrate(curve, scenario, c.CHECK_STEP, assay.age_c14_bp, assay.lab_sigma_c14_years)
    fine_ranges, fine_hpd_mass = fine.hpd(c.HPD_LEVEL)
    coarse_ranges, coarse_hpd_mass = coarse.hpd(c.HPD_LEVEL)
    tails, coarse_tails = _tail_masses(fine), _tail_masses(coarse)
    overlap = math.fsum(c.measure(c.intersection(fine_ranges, interval)) for interval in coarse_ranges)
    median = fine.median()
    return {
        "curve": scenario.curve,
        "adjusted_age_c14_bp": round(assay.age_c14_bp - scenario.delta_r, 5),
        "adjusted_sigma_c14_years": round(math.hypot(assay.lab_sigma_c14_years, scenario.sigma_delta_r), 5),
        "median_cal_bp": round(median, 5),
        "hpd_signed_years_old_young": g._hpd_signed_years(fine_ranges),
        "hpd_cal_bp_edges_old_young": c.bounds_old_to_young(fine_ranges),
        "hpd_mass": g._mass_number(fine_hpd_mass),
        "calendar_mass_older_than": {label: g._mass_number(mass) for label, mass in tails.items()},
        "resolution_check": {
            "hpd_components_at_coarser_step": len(coarse_ranges),
            "hpd_symmetric_difference_years": c.measure(fine_ranges) + c.measure(coarse_ranges) - 2 * overlap,
            "absolute_hpd_mass_delta": g._mass_number(abs(fine_hpd_mass - coarse_hpd_mass)),
            "absolute_median_delta_years": g._mass_number(abs(median - coarse.median())),
            "absolute_calendar_mass_delta": {
                label: g._mass_number(abs(mass - coarse_tails[label])) for label, mass in tails.items()
            },
        },
    }


def _curves(curve_dir: Path) -> tuple[dict, dict]:
    pins = json.loads(CURVE_PINS.read_text(encoding="utf-8"))
    if not isinstance(pins, dict) or not isinstance(files := pins.get("files"), dict):
        raise ValueError(f"{CURVE_PINS}: expected a pinned IntCal file register")
    intcal, intcal_source = g._read_curve("IntCal20", curve_dir / "gades", files)
    marine = c.load_curve(curve_dir, MARINE20)
    return {"IntCal20": intcal, "Marine20": marine}, {
        "IntCal20": {
            **intcal_source,
            "url": "https://intcal.org/curves/intcal20.14c",
            "pin_register": str(CURVE_PINS.relative_to(c.ROOT)),
        },
        "Marine20": {
            "file": MARINE20.filename,
            "sha256": MARINE20.sha256,
            "domainCalBP": [marine.calendar_bp[0], MARINE20.maximum_cal_bp],
            "url": MARINE20.url,
            "pin_register": "scripts/donana_calibration.py",
        },
    }


def build_report(curve_dir: Path = c.CACHE) -> dict:
    curves, curve_sources = _curves(curve_dir)
    assays = []
    for assay in (*SHELLS, CONTROL):
        scenarios = (TERRESTRIAL,) if assay == CONTROL else MARINE_SCENARIOS
        assays.append({
            **asdict(assay),
            "calibrations": {
                scenario.id: _summarize(curves[scenario.curve], scenario, assay) for scenario in scenarios
            },
        })
    return {
        "schema_version": 1,
        "site": "Lobos 1, Canary Islands",
        "sources": SOURCES,
        "curves": curve_sources,
        "marine_offset_scenarios": {
            scenario.id: {
                "curve": scenario.curve,
                "delta_r_mean_c14_years": scenario.delta_r,
                "delta_r_sigma_c14_years": scenario.sigma_delta_r,
                "basis": scenario.basis,
            }
            for scenario in MARINE_SCENARIOS
        },
        "method": {
            "likelihood": (
                "One assay at a time, with a uniform calendar prior over the curve domain. Interpolate curve "
                "mean and sigma linearly. Use measured age minus Delta R as the curve-equivalent age; "
                "add lab, offset and curve variances in the Gaussian likelihood, treating each quoted plus/minus "
                "uncertainty as one standard deviation. Apply no offset to the terrestrial calibration."
            ),
            "offset_sign": (
                "Delta R is local minus baseline marine radiocarbon age. A negative Delta R increases the "
                "curve-equivalent BP age; the negative-offset scenario calibrates these shells older. "
                "A zero mean still uses Marine20's global marine baseline and the stated local uncertainty."
            ),
            "calendar": (
                "Cal BP = 1950 minus astronomical year (1 BCE = astronomical 0). Signed labels are negative "
                "for BCE and positive for CE, with no year zero. Each label represents a year bin centered at "
                "its astronomical year. HPD labels cover every bin overlapping the component for positive time. "
                "Exact cal BP edges preserve gaps. Each interval and the component list run old to young."
            ),
            "older_than_bce_year_bins": {
                f"{year}_bce": {
                    "cal_bp_strictly_greater_than": _older_than_cutoff(year),
                    "excluded_signed_year": -year,
                    "youngest_included_signed_year": -(year + 1),
                }
                for year in OLDER_THAN_BCE
            },
            "mass": (
                "Use midpoint densities in equally spaced cells. HPD components retain whole contiguous cells "
                "selected by density, so their mass can slightly exceed the target. Older-than masses integrate "
                "the full marginal, including the tails outside the HPD, with partial cells weighted by overlap. "
                "Values are fractions, not percentages; tiny values are model-dependent and values rounded to "
                "one are not claims of certainty."
            ),
            "step_years": c.FINE_STEP,
            "coarser_step_years": c.CHECK_STEP,
            "hpd_target_mass": c.HPD_LEVEL,
            "limits": (
                "The offset scenarios reuse the same four shells. These are sample-level marginal calibrations, "
                "not independent site dates, nor pooled or summed distributions. No stratigraphic, outlier, "
                "phase, or settlement model; no replay of the published OxCal runs. Offset transfer to Lobos "
                "is conditional. A terrestrial model for the bone assumes no dietary reservoir contribution."
            ),
        },
        "assays": assays,
        "excluded_assay_sensitivity": {
            "reason": (
                "Beta-510610 is class 3 in Dataset S1 (potential paleontological outlier) and absent from SI §6.2.1. "
                "The two reported ages conflict. They are alternatives for the same lab ID, not two samples. "
                "Pure terrestrial calibrations show the numerical effect of the conflicting inputs only; "
                "neither is used as evidence for settlement or combined with the five retained assays."
            ),
            "alternatives": {
                source: {
                    **asdict(assay),
                    "calibration": _summarize(curves[TERRESTRIAL.curve], TERRESTRIAL, assay),
                }
                for source, assay in CONFLICT.items()
            },
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--curve-dir", type=Path, default=c.CACHE, help="Cache containing Marine20 and gades/ic20.14c")
    parser.add_argument("--output", type=Path, help="Write the generated JSON instead of printing it")
    args = parser.parse_args()
    try:
        report = json.dumps(build_report(args.curve_dir), indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        if args.output is None:
            print(report, end="")
        else:
            args.output.write_text(report, encoding="utf-8")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"{exc}\nUse the pinned curves from intcal.org with the expected cache filenames.\n")


if __name__ == "__main__":
    main()
