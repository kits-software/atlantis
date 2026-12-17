#!/usr/bin/env python3
"""Replay published CAR21 shell calibration inputs and check them against CAR19."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
import math
import re
import subprocess

import donana_calibration as calibration


OUTPUT = calibration.ROOT / "research/phase2/car21-dates.json"
THESIS = "estuary/barragan.pdf"
ARTICLE = "estuary/b24.pdf"
ARTICLE_DOI = "10.15366/cupauam2024.50.2.001"
PDFS = {
    THESIS: ("e23066f8cc4684398362e9c2cbe54c6046e98041abfab71695f10a31e0432d72", (153, 158, 159, 290)),
    ARTICLE: ("fbcc3f026ccd996ef29fbdf5b0c5dab3c88067046efdeb492c693ad67c5602a4", (8, 35, 36)),
}
REGIONAL_IDS = ("andalusian_all", "andalusian_low", "andalusian_high")
REGIONAL_SOURCE = "https://recyt.fecyt.es/index.php/CUGEO/article/view/117029"
WINDOW_2018_BP = (3140, 3185)
WINDOW_2015_BP = (3000, 3300)
POINT_BCE = 1150


@dataclass(frozen=True)
class Shell:
    borehole: str
    lab_id: str
    age: int
    sigma: int
    elevation_m_asl: float


def load_pages(directory, filename):
    path = directory / filename
    expected, pages = PDFS[filename]
    actual = sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise ValueError(f"{path}: SHA-256 {actual}, expected {expected}")
    return {
        page: subprocess.check_output(
            ["pdftotext", "-layout", "-q", "-f", str(page), "-l", str(page), str(path), "-"],
            encoding="utf-8",
        )
        for page in pages
    }


def flatten(text):
    text = re.sub(r"\u00ad\s*", "", text)
    return " ".join(text.translate(str.maketrans("‑–−", "---")).split())


def extract(pattern, text, locator):
    matches = re.findall(pattern, text)
    if len(matches) != 1:
        raise ValueError(f"{locator}: expected one occurrence of {pattern!r}, found {len(matches)}")
    return matches[0]


def bce_to_bp(year):
    assert year >= 1
    return year + 1949


def published_range(bce, bp=None, crossing_bce=None, crossing_bp=None):
    if bce[0] <= bce[1] or bce[1] < 1 or (bp and (bp[0] <= bp[1] or bp[1] < 1)):
        raise ValueError("Invalid older-to-younger published calendar bounds")
    converted = list(map(bce_to_bp, bce))
    report = {"bounds_cal_bce_as_printed": list(bce), "bounds_cal_bp_from_bce": converted}
    if bp is not None:
        report["bounds_cal_bp_as_printed"] = list(bp)
        report["printed_bp_minus_bce_conversion_yr"] = [a - b for a, b in zip(bp, converted)]
    if crossing_bce is not None:
        crossing = {"cal_bce_as_printed": crossing_bce, "cal_bp_from_bce": bce_to_bp(crossing_bce)}
        if crossing_bp is not None:
            crossing["cal_bp_as_printed"] = crossing_bp
            crossing["printed_bp_minus_bce_conversion_yr"] = crossing_bp - crossing["cal_bp_from_bce"]
        report["intercept"] = crossing
    return report


def parse_publications(thesis, article):
    # Read the columns independently: the methods span page 18's right column,
    # while the CAR19 cross-check is in the left column on page 45.
    right = flatten("\n".join(line[63:] for line in article[8].splitlines()))
    left = flatten("\n".join(line[:62] for line in article[35].splitlines()))
    fig = flatten(article[36])
    page = {i: flatten(text) for i, text in thesis.items()}
    t21_point, t21_point_bp, t21_old_bp, t21_young_bp, lab_offset, lab_sd = map(int, extract(
        r"(\d+) cal BC \(Beta-412221: (\d+) cal BP\).*?\((\d+) a (\d+) cal BP\)"
        r".*?protocolos del laboratorio Beta, en ([+-]?\d+) ± (\d+)\.", page[153], "Thesis PDF 153"
    ))
    t19_age, t19_sd, curve, t19_offset, t19_offset_sd, t21_age, t21_sd, t21_offset, t21_offset_sd = extract(
        r"Beta- 412800: (\d+) ± (\d+) BP\).*?curva de calibración (Marine\d+) un valor de ΔR de "
        r"([+-]?\d+) ± (\d+)\..*?Beta-412221: (\d+) ± (\d+) BP\).*?un valor de de ([+-]?\d+) ± (\d+)",
        page[158], "Thesis PDF 158"
    )
    t21_old, t21_young, t21_point_repeat = map(int, extract(
        r"cuyo resultado calibrado con un 95% de probabilidad es (\d+) a (\d+) cal BC\."
        r".*?da una fecha de (\d+) cal BC", page[159], "Thesis PDF 159"
    ))
    t19_offset_repeat, t19_offset_sd_repeat, t19_old, t19_young, t19_age_repeat, t19_sd_repeat = map(int, extract(
        r"CAR 19,.*?mismo valor de ΔR de (\d+) ± (\d+), arrojó una datación de (\d+)-(\d+) cal BC "
        r"\((\d+) ± (\d+) BP", page[290], "Thesis PDF 290"
    ))
    a21_old_bp, a21_young_bp, a21_old, a21_young, a21_point, a21_offset, a21_offset_sd, software, curve_version = extract(
        r"result of (\d+)-(\d+) cal BP at 2 sigma range \((\d+)-(\d+) cal BC\)\..*?at (\d+) cal BC\."
        r".*?Soares, 2015, in ([+-]?\d+) ±\s*(\d+)\. The calibration was made with the program "
        r"Calib\. Rev\. (\d+\.\d+)\., with the calibration dataset Marine (\d+)\.14c\.",
        right, "Article PDF 8, right column"
    )
    a19_offset, a19_offset_sd, a19_old, a19_young, a19_age, a19_sd = map(int, extract(
        r"same ΔR value of ([+-]?\d+) ±\s*(\d+) has been calculated.*?is (\d+)-(\d+) cal BC "
        r"\((\d+) ±\s*(\d+) BP", left, "Article PDF 35, left column"
    ))
    table_21 = extract(
        r"CAR 21 \(Cerro Beta-412221 (-0\.1) m a\.s\.l\. Permanently Shell No (\d+) ± (\d+) BP "
        r"Macareno\) submerged \(bivalve (\d+)-(\d+) cal BC \(2 indet\.\) sigma range\) (\d+) cal BC "
        r"\(intersection with calibration curve\)", fig, "Article PDF 36, Figure 36 CAR21"
    )
    table_19 = extract(
        r"CAR 19 Beta-412800 (\+0\.4) m a\.s\.l\. Intertidal transition Shell No (\d+) ± (\d+) BP "
        r"\(Palomares del \(Cardiidae\) (\d+)-(\d+) cal BC Río\) \(2 sigma range\)",
        fig, "Article PDF 36, Figure 36 CAR19"
    )
    if "Figure 36. 14C datings" not in fig:
        raise ValueError("Article PDF 36: missing Figure 36 caption")

    t21_age, t21_sd, t21_offset, t21_offset_sd = map(int, (t21_age, t21_sd, t21_offset, t21_offset_sd))
    t19_age, t19_sd, t19_offset, t19_offset_sd = map(int, (t19_age, t19_sd, t19_offset, t19_offset_sd))
    a21_old_bp, a21_young_bp, a21_old, a21_young, a21_point, a21_offset, a21_offset_sd = map(
        int, (a21_old_bp, a21_young_bp, a21_old, a21_young, a21_point, a21_offset, a21_offset_sd)
    )
    legacy_offset = (t21_offset, t21_offset_sd)
    article_offset = (a21_offset, a21_offset_sd)
    if curve != "Marine13" or curve_version != "20":
        raise ValueError("Unexpected curve labels; recheck the published calibration setups")
    if (t21_age <= 0 or t19_age <= 0 or t21_sd <= 0 or t19_sd <= 0 or t21_offset_sd <= 0 or a21_offset_sd <= 0
            or legacy_offset != (lab_offset, lab_sd) or legacy_offset != (t19_offset, t19_offset_sd)
            or legacy_offset != (t19_offset_repeat, t19_offset_sd_repeat) or t21_point != t21_point_repeat
            or (t19_age, t19_sd) != (t19_age_repeat, t19_sd_repeat)
            or (t19_age, t19_sd) != (a19_age, a19_sd) or article_offset != (a19_offset, a19_offset_sd)
            or tuple(map(int, table_21[1:])) != (t21_age, t21_sd, a21_old, a21_young, a21_point)
            or tuple(map(int, table_19[1:])) != (a19_age, a19_sd, a19_old, a19_young)):
        raise ValueError("Conflicting published age, offset, or table and prose transcription")

    legacy = calibration.Scenario("thesis_marine13", curve, *legacy_offset, "Thesis input; positive ΔR")
    carryover = calibration.Scenario(
        "article_marine20_carryover", f"Marine{curve_version}", *article_offset,
        "Article's stated CAR21 setup. Deliberate cross-curve carryover of an older offset, not a local Marine20 estimate.",
    )
    shells = (Shell("CAR21", "Beta-412221", t21_age, t21_sd, float(table_21[0])),
              Shell("CAR19", "Beta-412800", t19_age, t19_sd, float(table_19[0])))
    publications = {
        "thesis": {
            "source": THESIS,
            "locator": "Printed pp. 152, 157–158 (PDF pp. 153, 158–159); CAR19 also printed p. 289 (PDF p. 290)",
            "curve_label": legacy.curve,
            "curve_label_scope": "Marine13 is stated for CAR19; the same ΔR is then stated for CAR21.",
            "software_label": None,
            "delta_r_mean_sigma_c14_yr": list(legacy_offset),
            "range_label": "CAR21 95% probability as printed; CAR19 endpoints as stated in prose",
            "CAR21": published_range((t21_old, t21_young), (t21_old_bp, t21_young_bp), t21_point, t21_point_bp),
            "CAR19": published_range((t19_old, t19_young)),
        },
        "article_2024": {
            "source": ARTICLE,
            "doi": ARTICLE_DOI,
            "locator": "Printed p. 18 (PDF p. 8), p. 45 (PDF p. 35) and Fig. 36, p. 46 (PDF p. 36)",
            "curve_label": carryover.curve,
            "software_label": f"CALIB Rev. {software}",
            "curve_label_scope": "CALIB and Marine20 are stated in the CAR21 paragraph; CAR19 is explicitly assigned the same ΔR, not separately assigned a curve or program.",
            "delta_r_mean_sigma_c14_yr": list(article_offset),
            "range_label": "2 sigma range as printed",
            "CAR21": published_range((a21_old, a21_young), (a21_old_bp, a21_young_bp), a21_point),
            "CAR19": published_range((a19_old, a19_young)),
        },
    }
    historical = calibration.Scenario(
        "historical_marine13", "Marine13", *article_offset,
        "Historical pairing for the Soares 2015 offset; a diagnostic, not what the 2024 CAR21 paragraph states.",
    )
    prior = {scenario.id: scenario for scenario in calibration.SCENARIOS}
    scenarios = (legacy, carryover, historical, *(prior[key] for key in REGIONAL_IDS))
    return shells, publications, scenarios


def point_inside(point, intervals):
    return any(young <= point <= old for young, old in intervals)


def summarize(fine, coarse, include_windows):
    hpd, covered = fine.hpd(calibration.HPD_LEVEL)
    coarse_hpd, _ = coarse.hpd(calibration.HPD_LEVEL)
    median = fine.median()
    covered_twice = 2 * math.fsum(calibration.measure(calibration.intersection(hpd, run)) for run in coarse_hpd)
    resolution = {
        "median_abs_diff_cal_yr": round(abs(median - coarse.median()), 6),
        "hpd_symmetric_difference_cal_yr": calibration.measure(hpd) + calibration.measure(coarse_hpd) - covered_twice,
    }
    summary = {
        "median_cal_bp": round(median, 2),
        "hpd_cal_bp": calibration.bounds_old_to_young(hpd),
        "hpd_mass": round(covered, 7),
        "resolution_check": resolution,
    }
    if include_windows:
        for year, window in ((2018, WINDOW_2018_BP), (2015, WINDOW_2015_BP)):
            mass = fine.interval_mass(*window)
            summary[f"model_mass_in_{year}_window"] = round(mass, 7)
            resolution[f"{year}_window_mass_abs_diff"] = round(abs(mass - coarse.interval_mass(*window)), 9)
        summary["hpd_intersection_with_2018_cal_bp"] = calibration.bounds_old_to_young(
            calibration.intersection(hpd, WINDOW_2018_BP)
        )
        point = bce_to_bp(POINT_BCE)
        summary["point_1150_bce_inside_hpd"] = point_inside(point, hpd)
        resolution["point_classification_agrees"] = summary["point_1150_bce_inside_hpd"] == point_inside(point, coarse_hpd)
    return summary


def mean_crossings(curve, corrected_age):
    # Keep every crossing; a wiggle can give more than one solution for the mean.
    crossings = set()
    for x1, x2, y1, y2 in zip(curve.calendar_bp, curve.calendar_bp[1:], curve.means, curve.means[1:]):
        if min(y1, y2) <= corrected_age <= max(y1, y2):
            assert y1 != y2, "A flat crossing is not an isolated intercept"
            crossings.add(x1 + (corrected_age - y1) / (y2 - y1) * (x2 - x1))
    return sorted(crossings, reverse=True)


def publication_check(source, replay, crossings):
    check = {}
    for borehole in ("CAR21", "CAR19"):
        bounds = source[borehole]
        reference = "bounds_cal_bp_as_printed" if "bounds_cal_bp_as_printed" in bounds else "bounds_cal_bp_from_bce"
        hpd = replay[borehole]["hpd_cal_bp"]
        check[borehole] = {
            "interval_reference": reference,
            "hpd_envelope_minus_reference_old_young_cal_yr": [
                hpd[0][0] - bounds[reference][0], hpd[-1][1] - bounds[reference][1]
            ],
        }
    target = source["CAR21"]["intercept"]["cal_bp_from_bce"]
    check["CAR21"]["adjusted_age_mean_curve_crossings_cal_bp"] = [round(x, 2) for x in crossings]
    check["CAR21"]["nearest_crossing_minus_reported_bce_conversion_cal_yr"] = (
        round(min(crossings, key=lambda x: abs(x - target)) - target, 2) if crossings else None
    )
    return {"scenario": replay["id"], **check}


def build_report(directory):
    shells, publications, scenarios = parse_publications(load_pages(directory, THESIS), load_pages(directory, ARTICLE))
    specs = [spec for spec in calibration.CURVES if any(s.curve == spec.name for s in scenarios)]
    curves = {spec.name: calibration.load_curve(directory, spec) for spec in specs}
    rows = {}
    for scenario in scenarios:
        curve = curves[scenario.curve]
        row = rows[scenario.id] = {
            "id": scenario.id,
            "curve": scenario.curve,
            "delta_r_mean_sigma_c14_yr": [scenario.delta_r, scenario.sigma_delta_r],
            "basis": scenario.basis,
        }
        for shell in shells:
            fine, coarse = (calibration.calibrate(curve, scenario, step, age=shell.age, lab_sigma=shell.sigma)
                            for step in (calibration.FINE_STEP, calibration.CHECK_STEP))
            row[shell.borehole] = summarize(fine, coarse, include_windows=shell.borehole == "CAR21")

    checks = {}
    for key, scenario, source in (("thesis_labeled", scenarios[0], "thesis"),
                                  ("article_labeled", scenarios[1], "article_2024"),
                                  ("article_historical_curve_diagnostic", scenarios[2], "article_2024")):
        crossings = mean_crossings(curves[scenario.curve], shells[0].age - scenario.delta_r)
        checks[key] = publication_check(publications[source], rows[scenario.id], crossings)

    return {
        "schema_version": 1,
        "scope": "Independent numerical sensitivity of one CAR21 shell determination, with an unpooled CAR19 shell as a settings cross-check. Not a date on deposition, a wave, or occupation, and not a reproduction of the original calibration runs.",
        "samples": {shell.borehole: {"lab_id": shell.lab_id, "age_c14_bp": shell.age,
                                     "lab_sigma_c14_yr": shell.sigma, "elevation_m_asl": shell.elevation_m_asl}
                    for shell in shells},
        "sources": {file: {"sha256": digest, "pdf_pages": list(pages)} for file, (digest, pages) in PDFS.items()},
        "publications": publications,
        "comparison_targets": {
            "2018_window": {"cal_bp": list(reversed(WINDOW_2018_BP)), "label": "López-Sáez et al. 2018, EWE-4 at S1",
                            "source": "https://doi.org/10.1016/j.jasrep.2018.09.014"},
            "approximate_1150_bce_point": {
                "cal_bce": POINT_BCE, "cal_bp": bce_to_bp(POINT_BCE),
                "source": "2022 chapter / 2024 discussion, as distinguished in research/phase2/rajaldabas.md",
                "test": "Check the approximate year against the model HPD intervals; no point mass or uncertainty interval is assigned.",
            },
            "2015_window": {"cal_bp": list(reversed(WINDOW_2015_BP)), "label": "Rodríguez-Ramírez et al. 2015, Event C discussion, p. 37",
                            "source": "https://doi.org/10.1016/j.yqres.2014.08.005"},
        },
        "method": {
            "pdf_readback": "SHA-256-pinned PDFs, pdftotext -layout -q, numeric agreement across prose and figure where repeated",
            "interval_order": "Oldest first",
            "cal_bp_from_bce": "BCE + 1949 (no year zero); printed values preserved separately",
            "hpd_target_mass": calibration.HPD_LEVEL,
            "fine_step_cal_yr": calibration.FINE_STEP,
            "coarse_step_cal_yr": calibration.CHECK_STEP,
            "density": "Shared donana_calibration.py model: Gaussian in radiocarbon years; adjusted age = lab age − ΔR; lab, curve and ΔR variances summed; flat calendar prior over the curve domain; linear curve interpolation and midpoint cells.",
            "hpd": "Equal-width cells ranked by density; join contiguous cells only. Window masses include tails outside HPD. The published 95% and 2 sigma labels are kept distinct from this calculation.",
            "intercept": "An adjusted radiocarbon age crossing the nominal curve is not the calendar median. Differences use the reported BCE converted without a year zero.",
            "regional_offset_source": REGIONAL_SOURCE,
            "regional_offset_limit": "The three 2025 values are alternative regional settings, not measured offsets for either shell, borehole, or age. No offsets are fitted to the printed endpoints.",
        },
        "curves": [{"name": spec.name, "filename": spec.filename, "sha256": spec.sha256, "url": spec.url} for spec in specs],
        "scenarios": list(rows.values()),
        "publication_interval_checks": checks,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the saved report without writing")
    args = parser.parse_args()
    try:
        payload = json.dumps(build_report(calibration.CACHE), indent=2, ensure_ascii=False) + "\n"
        if args.check:
            if OUTPUT.read_text(encoding="utf-8") != payload:
                raise ValueError(f"CAR21 replay result drift: {OUTPUT}")
        else:
            OUTPUT.write_text(payload, encoding="utf-8")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"{error}\n")
    print("CAR21 replay checked" if args.check else "CAR21 replay generated")


if __name__ == "__main__":
    main()
