#!/usr/bin/env python3
"""Reconcile and recalibrate five reused Doñana shell assays, not a breach."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
import math
from pathlib import Path
import re
import subprocess

import numpy as np

from cartare_dates import OFFSETS
import donana_calibration as c
from gades_calibration import _read_curve
from helike_event import encode


OUT = c.ROOT / "research/phase2/breach-dates.json"
IDS = ("R-2283", "B-88016", "B-154079", "B-154082", "B-145203")
CORES = dict(zip(IDS, ("A", "A", "B", "B", "C"), strict=True))
LEGACY_LOCATIONS = dict(zip(IDS, ("VL1(a)", "VL1(a)", "LV(d)", "LV(d)", "BT(d)"), strict=True))
WINDOWS = {
    "800–350 BCE": (2298.5, 2749.5),
    "2400–2200 cal BP (Ruiz phase 2)": (2200, 2400),
}
INTCAL20_SHA256 = "974a66649f2ac8a53e6c99e256b019ac6982f999b12dcf7193162d4c1c09168e"
COARSE_NODES, FINE_NODES = 24, 40


@dataclass(frozen=True)
class Source:
    file: str
    sha256: str
    url: str
    pages: dict[int, str]


RUIZ = Source(
    "sill/ruiz04.pdf", "fe70da84646ad432a9f0664f4a4ceb69398a9fef0d7692aed65d07571a157870",
    "https://idus.us.es/server/api/core/bitstreams/1ef5fa05-a558-477d-8066-e70f4c026aa9/content",
    {5: "p. 51, §3.4 dating", 6: "p. 52, Table 1 and §4.2.1",
     9: "p. 55, §4.4 core A/B dates", 11: "p. 57, §4.4 C date, §5.2 phase 2",
     13: "p. 59, §6 phase 2 interpretation"},
)
LEGACY = Source(
    "cartare/legacy.pdf", "083ddc3900fec019a070d1ab0e741f642a6ea609394c341e5194c72b7235d113",
    "https://diposit.ub.edu/server/api/core/bitstreams/41bf1c20-c4a9-4304-ba34-ac328555996b/content",
    {8: "accepted manuscript p. 7, dating methods", 41: "p. 40, Table 1 caption",
     42: "p. 41, Table 1 source footnotes", 51: "p. 50, Table 1"},
)
LARIO = Source(
    "huelva/lario.pdf", "e12b3fc8679ab96016d5e8abb140eb532fa7c26ccdd04aabaec19fd78e51191b",
    "https://doi.org/10.1016/S1040-6182(02)00015-0",
    {2: "p. 172, UtC-4028 and UtC-4031 reservoir pair"},
)
SOARES = Source(
    "cartare/soares.pdf", "9eafcc1368c42bb61ae1055b6bfbe710c6e0c2fb9a243b0da26eac79dcc8b0d3",
    "https://doi.org/10.17735/cyg.v39i3-4.117029",
    {6: "p. 60, Table 1 Marine20 regional paired-context offsets"},
)
SOURCES = {"ruiz_2004": RUIZ, "rodriguez_2016": LEGACY, "lario_2002": LARIO, "soares_valerio_2025": SOARES}

RUIZ_ROW = re.compile(
    r"(?P<core>[ABC]) (?P<depth>\d+) (?P<id>[RB]-\d+) (?P<material>Mollusc) "
    r"(?P<age>\d+) (?P<sigma>\d+) (?P<old>\d+) (?P<mode>\d+) (?P<young>\d+)"
)
LEGACY_ROW = re.compile(
    r"(?P<location>\w+\([a-z]\)) (?P<id>[RB]-\d+) (?P<depth>-\d+\.\d+) "
    r"(?P<material>[A-Za-z]+ sp\.?) (?P<age>\d+)±(?P<sigma>\d+) "
    r"(?P<delta13>--|-?\d+\.\d+) (?P<old>\d+ (?:BC|AD)) [-–] (?P<young>\d+ (?:BC|AD))"
)


def load_pages(cache: Path, source: Source) -> dict[int, str]:
    path = cache / source.file
    if sha256(path.read_bytes()).hexdigest() != source.sha256:
        raise ValueError(f"{path}: SHA-256 mismatch")
    return {
        page: subprocess.check_output(
            ["pdftotext", "-enc", "UTF-8", "-raw", "-f", str(page), "-l", str(page), str(path), "-"],
            encoding="utf-8",
        )
        for page in source.pages
    }


def fragments(page: str, label: str, *expected: str) -> None:
    compact = " ".join(page.split())
    for fragment in expected:
        if fragment not in compact:
            raise ValueError(f"{label}: missing source fragment {fragment!r}")


def read_table(page: str, pattern: re.Pattern, label: str) -> dict:
    rows = {}
    for line in page.splitlines():
        line = " ".join(line.split())
        if not set(line.split()).intersection(IDS):
            continue
        match = pattern.fullmatch(line)
        if not match or match["id"] in rows:
            raise ValueError(f"{label}: bad or duplicate row {line!r}")
        rows[match["id"]] = dict(match.groupdict(), printed_row=line)
    if set(rows) != set(IDS):
        raise ValueError(f"{label}: expected exactly the five reused shell IDs")
    return rows


def cal_bp(date: str) -> int:
    year, era = date.split()
    years = int(year)
    if years < 1 or era not in ("BC", "AD"):
        raise ValueError(f"Bad printed era date: {date!r}")
    return (1950 + years - 1) if era == "BC" else (1950 - years)


def reconcile(ruiz: dict, legacy: dict) -> dict:
    fragments(ruiz[6], "Ruiz Table 1", "Uncorrected age (yr BP)",
              "Highest probability age (cal. yr BP)", "Min. age (cal. yr BP)")
    fragments(legacy[51], "Rodríguez-Ramírez Table 1",
              "Depth (m) Sample (shells)", "C cal yr 2σ (BC-AD)")
    first = read_table(ruiz[6], RUIZ_ROW, "Ruiz Table 1")
    second = read_table(legacy[51], LEGACY_ROW, "Rodríguez-Ramírez Table 1")
    rows = {}
    for lab in IDS:
        a, b = first[lab], second[lab]
        age, sigma, depth = (int(a[k]) for k in ("age", "sigma", "depth"))
        old, mode, young = (int(a[k]) for k in ("old", "mode", "young"))
        later = tuple(cal_bp(b[k]) for k in ("old", "young"))
        if (a["core"] != CORES[lab] or b["location"] != LEGACY_LOCATIONS[lab]
                or not 0 < sigma < age or depth <= 0 or not old > mode > young > 0
                or not later[0] > later[1] > 0
                or (age, sigma) != (int(b["age"]), int(b["sigma"]))):
            raise ValueError(f"{lab}: conflicting assay, location, depth, or calibration")
        # Also compare the prose triplet against the table so the central ages
        # cannot silently become medians or endpoints in the joined result.
        prose_page = 11 if a["core"] == "C" else 9
        prose = re.sub(r"\s*\^\s*", "^", ruiz[prose_page])
        depth_text = f"; {depth}" if a["core"] == "C" else f" ({depth}"
        fragments(prose, f"Ruiz §4.4 {lab}", f"{old}^{mode}^{young} yr BP{depth_text} cm depth)")
        material_note = {
            "R-2283": "Core A prose says Cardium edule; later Cerastoderma sp is compatible with a genus-level label, not a species confirmation.",
            "B-88016": "Core A prose says Cardium edule; later Table 1 says Glycimeris sp. Conflict unresolved.",
        }.get(lab, "Ruiz gives Mollusc; later genus does not establish a conflict or original shell condition.")
        rows[lab] = {
            "age_c14_bp": age,
            "assay_error_c14_yr": sigma,
            "ruiz_2004": {"core": a["core"], "depth_cm_below_surface": depth, "material": a["material"],
                          "section_4_4_material": "Cardium edule" if a["core"] == "A" else None,
                          "bounds_cal_bp_old_to_young": [old, young], "highest_probability_age_cal_bp": mode,
                          "source_row": a["printed_row"]},
            "rodriguez_2016": {"location_with_source_footnote": b["location"], "depth_m_as_printed": float(b["depth"]),
                               "material_as_printed": b["material"], "delta13c_permil_as_printed": b["delta13"],
                               "bounds_bc_ad_as_printed": [b["old"], b["young"]],
                               "bounds_cal_bp_old_to_young": later, "source_row": b["printed_row"]},
            "2016_minus_2004_bounds_cal_yr_old_to_young": [later[0] - old, later[1] - young],
            "2016_minus_2004_depth_magnitude_cm": round(-100 * float(b["depth"]) - depth, 4),
            "material_note": material_note,
        }
    return rows


def verify_methods(pages: dict) -> None:
    ruiz = pages["ruiz_2004"]
    legacy = pages["rodriguez_2016"]
    fragments(ruiz[5], "Ruiz §3.4", "CALIB version 4.3", "(1998) calibration dataset",
              "using 2c intervals", "reservoir correction (3440Q 85 yr)", "highest probable age")
    fragments(ruiz[6], "Ruiz §4.2.1", "The upper 80 cm are composed of yellow, ¢ne to medium sands")
    fragments(ruiz[9], "Ruiz §4.4", "tuarine bivalve Cardium edule", "reworking of the upper shells")
    fragments(ruiz[13], "Ruiz §6", "Between V2400 and 2200 cal. yr BP",
              "high-energy event (storm ?, tsunami ?)", "introduction of reworked")
    offset, sigma = OFFSETS["paperDefault"]
    printed_offset = str(offset).replace("-", "−")
    fragments(legacy[8], "Rodríguez-Ramírez methods", "CALIB 7.0", "2σ uncertainty",
              f"recommended a ΔR value of {printed_offset} ± {sigma} 14 C yr")
    fragments(legacy[41], "Rodríguez-Ramírez Table 1 caption", "Marine13 curve")
    fragments(legacy[42], "Rodríguez-Ramírez Table 1 notes",
              "(a )Rodríguez-Ramírez et al., 1996", "(d )Ruiz et al., 2004")
    fragments(pages["lario_2002"][2], "Lario reservoir pair",
              "UtC-4028, radiocarbon age: 2490760yr BP",
              "UtC-4031, radiocarbon age: 2930760yr BP",
              "calculated as 440785yr (Lario, 1996; Dabrio et al., 1999, 2000)")
    for tag in ("regional", "regionalLow", "regionalHigh"):
        offset, sigma = OFFSETS[tag]
        fragments(pages["soares_valerio_2025"][6], "Soares and Valério Table 1",
                  f"Weighted Mean: Δ20 R = {offset} ± {sigma} 14 C yr")


@dataclass(frozen=True)
class Model:
    curve: str
    offset_kind: str
    shift: tuple[int, int]
    basis: str


MODELS = {
    "marine13_2016_named": Model("Marine13", "marine_delta_r", OFFSETS["paperDefault"],
                                 "2016 reported regional recommendation. Actual per-assay CALIB inputs are not archived here."),
    "marine20_regional_all": Model("Marine20", "marine_delta_r", OFFSETS["regional"],
                                  "Soares and Valério Table 1, all pairs. Regional sensitivity, not a local measurement for these shells."),
    "marine20_regional_low": Model("Marine20", "marine_delta_r", OFFSETS["regionalLow"],
                                  "Soares and Valério Table 1, low-offset subset. Not a site- or time-specific estimate."),
    "marine20_regional_high": Model("Marine20", "marine_delta_r", OFFSETS["regionalHigh"],
                                   "Soares and Valério Table 1, high-offset subset. Sensitivity stress case, not a time-matched estimate."),
    "marine20_global_only": Model("Marine20", "marine_delta_r", (0, 0),
                                 "Global marine curve alone; no local ΔR. This is not a no-reservoir model."),
    "intcal20_total_reservoir_proxy": Model("IntCal20", "total_shell_minus_atmosphere", (440, 85),
                                          "Subtract the Lario pair's total reservoir estimate before atmospheric calibration. Modern sensitivity proxy, not a replay of CALIB 4.3."),
    "intcal20_uncorrected_control": Model("IntCal20", "none_counterfactual", (0, 0),
                                        "Treat raw shell assay as atmospheric to show the effect of omitting the reservoir. Not a valid general shell calibration."),
}


def curves(cache: Path) -> tuple[dict, dict]:
    choices, pins = {}, {}
    for spec in c.CURVES:
        if spec.name in {m.curve for m in MODELS.values()}:
            choices[spec.name] = c.load_curve(cache, spec)
            pins[spec.name] = {"file": spec.filename, "sha256": spec.sha256, "url": spec.url}
    choices["IntCal20"], info = _read_curve("IntCal20", cache / "gades", {"ic20.14c": {"sha256": INTCAL20_SHA256}})
    pins["IntCal20"] = info | {"file": "gades/ic20.14c", "url": "https://intcal.org/curves/intcal20.14c"}
    return choices, pins


@dataclass(frozen=True)
class Grid:
    step: float
    means: np.ndarray
    curve_variance: np.ndarray


def grid(curve: c.Curve, step: float) -> Grid:
    start, stop = curve.calendar_bp[0], curve.calendar_bp[-1]
    assert start == 0 and step > 0 and (stop / step).is_integer()
    centres = np.arange(step / 2, stop, step)
    means = np.interp(centres, curve.calendar_bp, curve.means)
    sigmas = np.interp(centres, curve.calendar_bp, curve.sigmas)
    return Grid(step, means, sigmas ** 2)


def density(date: dict, surface: Grid, mean: float, sigma: float) -> tuple[np.ndarray, float]:
    age, lab_error = date["age_c14_bp"], date["assay_error_c14_yr"]
    assert lab_error > 0 and sigma >= 0
    var = surface.curve_variance + lab_error ** 2 + sigma ** 2
    log_p = -0.5 * ((age - mean - surface.means) ** 2 / var + np.log(var))
    peak = float(np.max(log_p))
    weights = np.exp(log_p - peak)
    total = float(np.sum(weights))
    assert total > 0 and math.isfinite(total) and math.isfinite(peak)
    return weights / total, peak + math.log(total * surface.step)


def mass_number(value: float) -> float:
    return float(f"{value:.9g}")


def model_row(date: dict, model: Model, fine: Grid, coarse: Grid) -> dict:
    p = c.Distribution(0, fine.step, tuple(density(date, fine, *model.shift)[0].tolist()))
    q = c.Distribution(0, coarse.step, tuple(density(date, coarse, *model.shift)[0].tolist()))
    ranges, covered = p.hpd(c.HPD_LEVEL)
    envelope = (ranges[-1][1], ranges[0][0])
    masses = {k: p.interval_mass(*bounds) for k, bounds in WINDOWS.items()}
    return {
        "median_cal_bp": round(p.median(), 4),
        "hpd_cal_bp_old_to_young": c.bounds_old_to_young(ranges),
        "hpd_achieved_mass": mass_number(covered),
        "window_mass": {k: mass_number(m) for k, m in masses.items()},
        "window_mass_max_abs_diff_on_coarse_grid": mass_number(max(
            abs(masses[k] - q.interval_mass(*bounds)) for k, bounds in WINDOWS.items()
        )),
        "hpd_envelope_minus_published_cal_yr_old_to_young": {
            label: [x - y for x, y in zip(envelope, date[label]["bounds_cal_bp_old_to_young"], strict=True)]
            for label in ("ruiz_2004", "rodriguez_2016")
        },
    }


def inversion_mass(shallow: np.ndarray, deep: np.ndarray) -> float:
    # A same-bin draw has a half chance of inverted order under the
    # piecewise-uniform approximation. Neither date is ordered by a prior.
    assert shallow.shape == deep.shape
    return float(np.sum(shallow * (np.cumsum(deep) - 0.5 * deep)))


def paired(date_pair: tuple[dict, dict], surface: Grid, shift: float) -> tuple[float, float]:
    shallow, deep = date_pair
    p, log_z1 = density(shallow, surface, shift, 0)
    q, log_z2 = density(deep, surface, shift, 0)
    return inversion_mass(p, q), log_z1 + log_z2


def shared_offset_inversion(date_pair: tuple[dict, dict], surface: Grid, model: Model, order: int) -> float:
    mean, sigma = model.shift
    if sigma == 0:
        return paired(date_pair, surface, mean)[0]
    # Integrate the joint model over one normal offset; reweight each node
    # by the pair's age evidence rather than multiplying marginal dates
    # that each independently integrated the same systematic uncertainty.
    nodes, weights = np.polynomial.hermite.hermgauss(order)
    terms = [paired(date_pair, surface, mean + math.sqrt(2) * sigma * node) for node in nodes]
    log_weight = [log_z + math.log(weight) for (_, log_z), weight in zip(terms, weights, strict=True)]
    relative = np.exp(np.asarray(log_weight) - max(log_weight))
    return float(np.sum(relative * [p for p, _ in terms]) / np.sum(relative))


def order_checks(samples: dict, grids: dict) -> dict:
    result = {}
    for core in ("A", "B"):
        shallow, deep = sorted((lab for lab in IDS if CORES[lab] == core),
                               key=lambda lab: samples[lab]["ruiz_2004"]["depth_cm_below_surface"])
        new_depths = [samples[lab]["rodriguez_2016"]["depth_m_as_printed"] for lab in (shallow, deep)]
        if new_depths[0] <= new_depths[1]:
            raise ValueError(f"Core {core}: publications do not agree on the depth order")
        dates = samples[shallow], samples[deep]
        diff = dates[0]["age_c14_bp"] - dates[1]["age_c14_bp"]
        err = math.hypot(*(d["assay_error_c14_yr"] for d in dates))
        p = {}
        for key, model in MODELS.items():
            if model.offset_kind != "marine_delta_r":
                continue
            fine, coarse = grids[model.curve]
            mean, sigma = model.shift
            marginal = shared_offset_inversion(dates, fine, model, FINE_NODES)
            coarse_check = shared_offset_inversion(dates, coarse, model, COARSE_NODES)
            p[key] = {
                "at_common_offset_minus_sigma_mean_plus_sigma": [
                    mass_number(paired(dates, fine, offset)[0]) for offset in (mean - sigma, mean, mean + sigma)
                ],
                "marginal_over_one_shared_offset": mass_number(marginal),
                "coarse_grid_and_quadrature_abs_diff": mass_number(abs(marginal - coarse_check)),
            }
        result[core] = {
            "shallow": shallow,
            "deep": deep,
            "shallow_minus_deep_conventional_age_c14_yr": diff,
            "independent_lab_difference_sigma_c14_yr": round(err, 5),
            "lab_only_normal_probability_difference_positive": mass_number((1 + math.erf(diff / (math.sqrt(2) * err))) / 2),
            "2004_highest_probability_ages_shallow_minus_deep_cal_yr":
                dates[0]["ruiz_2004"]["highest_probability_age_cal_bp"] - dates[1]["ruiz_2004"]["highest_probability_age_cal_bp"],
            "calendar_probability_shallow_older": p,
        }
    return result


def build(cache: Path = c.CACHE) -> dict:
    pages = {key: load_pages(cache, source) for key, source in SOURCES.items()}
    verify_methods(pages)
    assays = reconcile(pages["ruiz_2004"], pages["rodriguez_2016"])
    choices, curve_sources = curves(cache)
    grids = {name: (grid(curve, c.FINE_STEP), grid(curve, c.CHECK_STEP)) for name, curve in choices.items()}
    results = {
        lab: {key: model_row(assay, model, *grids[model.curve]) for key, model in MODELS.items()}
        for lab, assay in assays.items()
    }
    for comparisons in results.values():
        base = comparisons["marine13_2016_named"]["median_cal_bp"]
        for comparison in comparisons.values():
            comparison["median_minus_named_marine13_cal_yr"] = round(comparison["median_cal_bp"] - base, 4)
    return {
        "scope": "Five shell assays in Ruiz 2004 Table 1 reused in Rodríguez-Ramírez 2016, not five breach-event dates.",
        "source_paths_relative_to": "sources/cache/open-data",
        "sources": {key: {"file": s.file, "url": s.url, "sha256": s.sha256,
                          "pdf_pages_1_based": {str(n): label for n, label in s.pages.items()}}
                    for key, s in SOURCES.items()},
        "curve_sources": curve_sources,
        "published_method_and_labels": {
            "ruiz_2004": {
                "label": "Table 1: Max. age / Highest probability age / Min. age, all cal. yr BP; methods say 2σ",
                "calibration": "CALIB 4.3, Stuiver et al. (1998); curve branch and numerical inputs not verified.",
                "reservoir_text_as_transcribed": "3440 Q 85 yr (garbled printed symbols; no literal 3440-year model)",
                "related_total_reservoir_evidence": "Lario 2002 same-depth UtC-4028 plant 2490±60 and UtC-4031 shell 2930±60; difference +440±84.85 radiocarbon years if independent. This is shell minus plant, not marine-curve ΔR.",
                "replay_limit": "Original dated material records, CALIB inputs and exact 1998 curve file not in the supplied evidence; modern total-reservoir proxy does not reconstruct the published ages.",
            },
            "rodriguez_2016": {
                "label": "Table 1: 14C cal yr 2σ (BC-AD); no point estimate in these rows",
                "calibration": "CALIB 7.0 and Marine13. Methods state regional recommendation ΔR −108±31 14C yr; no per-row settings.",
                "lineage": "Table flags the two VL1 samples (a) to Rodríguez-Ramírez et al. 1996, and the LV and BT matches (d) to Ruiz 2004; they are not new assays.",
            },
        },
        "context_limits": {
            "A": "Vetalengua: the two reported core depths differ by 62 cm; the shallower conventional age and 2004 central age are older. Ruiz describes the upper 80 cm as sand; the 20 cm sample is within that interval and the 82 cm sample sits just below it. Neither is established as in situ at the mapped opening contact.",
            "B": "Las Nuevas chenier comparison: two separate shell assays, not a second direct age for the Vetalengua breach.",
            "C": "Inner-lagoon core at 95 cm: Ruiz correlates this age with A and describes reworked marine fauna in middle C1. Exact shell/event association is not established; cross-core depth ordering is invalid.",
            "depth": "Compare the absolute printed depth magnitudes only; a common surface datum or a rounding rule is not established.",
            "event": "Ruiz interprets washover and reworked fauna as a possible storm or tsunami breach and assigns phase 2 a broad age. This test neither dates the opening nor chooses its cause.",
            "next_test": "Recover original assay/calibration sheets, shell identifications and exact contact logs; seek independently paired short-lived terrestrial material bracketing the mapped breach or washover contact.",
        },
        "model": {
            "windows_cal_bp_old_to_young": {key: list(reversed(pair)) for key, pair in WINDOWS.items()},
            "calendar_convention": "BP relative to CE 1950; no historical year zero. Inclusive BCE year labels use full year bins; numeric cal BP endpoints are direct. Printed interval endpoint shifts compare year centres.",
            "offset_convention": "All offset means/SDs are radiocarbon years. Expected conventional assay = curve(cal BP) + offset. A total shell–atmosphere reservoir offset is not a marine-curve ΔR.",
            "density": "Gaussian lab errors (reported errors treated as 1σ) and marginal curve uncertainties. Single-date models analytically marginalize a normal offset by adding its variance. Normalize over the full pinned curve domain under a flat calendar-age prior, no extrapolation or event/stratigraphic prior.",
            "paired": "P(shallow cal BP > deep cal BP) in one core only. At a fixed common offset the draw uses independent lab and pointwise curve errors; the shared-offset calculation integrates one common normal nuisance parameter using the pair's calendar evidence. Spatial/species differences, reworking and cross-time curve covariance are not modeled.",
            "step_cal_yr_fine_coarse": [c.FINE_STEP, c.CHECK_STEP],
            "shared_offset_gauss_hermite_nodes_fine_coarse": [FINE_NODES, COARSE_NODES],
            "hpd_target_mass": c.HPD_LEVEL,
            "scenarios": {k: {"curve": m.curve, "offset_kind": m.offset_kind, "offset_mean_sd_c14_yr": m.shift,
                              "basis": m.basis} for k, m in MODELS.items()},
        },
        "assays": assays,
        "order_diagnostics": order_checks(assays, grids),
        "sample_models": results,
    }


def render(report: dict) -> bytes:
    return (encode(report) + "\n").encode("utf-8")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare replay bytes without writing")
    args = parser.parse_args(argv)
    data = render(build())
    if args.check:
        if not OUT.is_file() or OUT.read_bytes() != data:
            parser.exit(1, f"{OUT}: missing or stale replay\n")
    else:
        OUT.write_bytes(data)


if __name__ == "__main__":
    main()
