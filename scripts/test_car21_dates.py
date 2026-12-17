import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import car21_dates as replay
import donana_calibration as calibration


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.thesis = replay.load_pages(calibration.CACHE, replay.THESIS)
        cls.article = replay.load_pages(calibration.CACHE, replay.ARTICLE)

    def test_refuses_unpinned_pdf(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / replay.ARTICLE
            path.parent.mkdir()
            path.write_bytes(b"not the pinned article")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                replay.load_pages(Path(temporary), replay.ARTICLE)

    def test_rejects_figure_and_prose_conflicts_after_extraction(self):
        for pdf_page, original, changed in ((35, "108 ±31", "109 ±31"), (36, "3200 ± 30", "3200 ± 31")):
            with self.subTest(pdf_page=pdf_page):
                article = self.article | {pdf_page: self.article[pdf_page].replace(original, changed, 1)}
                self.assertNotEqual(article[pdf_page], self.article[pdf_page])
                with self.assertRaisesRegex(ValueError, "Conflicting published"):
                    replay.parse_publications(self.thesis, article)


class AlgorithmTests(unittest.TestCase):
    def test_hpd_membership_does_not_fill_a_gap_or_convert_point_to_window(self):
        dist = calibration.Distribution(3050, 25, (0.48, 0.02, 0.48, 0.02))
        result = replay.summarize(dist, dist, include_windows=True)
        self.assertEqual(result["hpd_cal_bp"], [[3125, 3100], [3075, 3050]])
        self.assertFalse(result["point_1150_bce_inside_hpd"])
        self.assertEqual(result["hpd_intersection_with_2018_cal_bp"], [])
        self.assertEqual(result["model_mass_in_2018_window"], 0.008)
        self.assertEqual(result["model_mass_in_2015_window"], 1)

    def test_mean_curve_crossings_preserve_wiggles_and_deduplicate_knots(self):
        curve = calibration.Curve((0, 10, 20, 30), (3000, 3200, 3000, 3400), (12, 12, 12, 12))
        self.assertEqual(replay.mean_crossings(curve, 3100), [22.5, 15, 5])
        self.assertEqual(replay.mean_crossings(curve, 3200), [25, 10])


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = replay.build_report(calibration.CACHE)
        cls.rows = {row["id"]: row for row in cls.report["scenarios"]}

    def test_generated_report_matches_snapshot(self):
        actual = replay.OUTPUT.read_text(encoding="utf-8")
        self.assertEqual(actual, json.dumps(self.report, indent=2, ensure_ascii=False) + "\n")
        self.assertLess(len(actual.splitlines()), 700)

    def test_matches_same_ages_and_preserves_incompatible_printed_conventions(self):
        self.assertEqual(self.report["samples"], {
            "CAR21": {"lab_id": "Beta-412221", "age_c14_bp": 3200, "lab_sigma_c14_yr": 30, "elevation_m_asl": -0.1},
            "CAR19": {"lab_id": "Beta-412800", "age_c14_bp": 5510, "lab_sigma_c14_yr": 30, "elevation_m_asl": 0.4},
        })
        legacy = self.report["publications"]["thesis"]
        self.assertEqual(legacy["CAR21"]["bounds_cal_bp_as_printed"], [3090, 2345])
        self.assertEqual(legacy["CAR21"]["bounds_cal_bp_from_bce"], [3089, 2344])
        self.assertEqual(legacy["CAR21"]["printed_bp_minus_bce_conversion_yr"], [1, 1])
        self.assertEqual(legacy["CAR21"]["intercept"]["printed_bp_minus_bce_conversion_yr"], 1)
        self.assertEqual(legacy["CAR19"]["bounds_cal_bce_as_printed"], [3990, 3360])
        article = self.report["publications"]["article_2024"]
        self.assertEqual(article["CAR21"]["bounds_cal_bp_as_printed"], [3197, 2829])
        self.assertEqual(article["CAR21"]["printed_bp_minus_bce_conversion_yr"], [0, 0])
        self.assertEqual(article["CAR19"]["bounds_cal_bce_as_printed"], [4028, 3685])
        self.assertEqual(self.report["comparison_targets"]["approximate_1150_bce_point"]["cal_bp"], 3099)

    def test_replays_frozen_inputs_and_retains_misses(self):
        scenarios = {
            "thesis_marine13": ("Marine13", [228, 142]),
            "article_marine20_carryover": ("Marine20", [-108, 31]),
            "historical_marine13": ("Marine13", [-108, 31]),
            "andalusian_all": ("Marine20", [-216, 38]),
            "andalusian_low": ("Marine20", [-270, 43]),
            "andalusian_high": ("Marine20", [-23, 81]),
        }
        self.assertEqual({key: (row["curve"], row["delta_r_mean_sigma_c14_yr"]) for key, row in self.rows.items()}, scenarios)
        checks = self.report["publication_interval_checks"]
        self.assertEqual(checks["thesis_labeled"]["CAR21"]["hpd_envelope_minus_reference_old_young_cal_yr"], [-0.25, 0])
        self.assertEqual(checks["thesis_labeled"]["CAR19"]["hpd_envelope_minus_reference_old_young_cal_yr"], [6.25, -1.25])
        latest = checks["article_labeled"]
        self.assertEqual(latest["CAR21"]["hpd_envelope_minus_reference_old_young_cal_yr"], [-44.75, -42.25])
        self.assertEqual(latest["CAR21"]["nearest_crossing_minus_reported_bce_conversion_cal_yr"], -39.91)
        self.assertEqual(latest["CAR19"]["hpd_envelope_minus_reference_old_young_cal_yr"], [1.25, -0.75])
        historical = checks["article_historical_curve_diagnostic"]["CAR21"]
        self.assertEqual(historical["hpd_envelope_minus_reference_old_young_cal_yr"], [101.75, 178.5])

    def test_refinement_stabilizes_both_curves_and_separate_window_comparisons(self):
        for row in self.rows.values():
            for borehole in ("CAR21", "CAR19"):
                with self.subTest(scenario=row["id"], borehole=borehole):
                    case = row[borehole]
                    check = case["resolution_check"]
                    self.assertGreaterEqual(case["hpd_mass"], calibration.HPD_LEVEL)
                    self.assertLess(check["median_abs_diff_cal_yr"], 0.001)
                    self.assertLessEqual(check["hpd_symmetric_difference_cal_yr"], 1)
            car21 = row["CAR21"]
            check = car21["resolution_check"]
            self.assertTrue(check["point_classification_agrees"])
            self.assertLess(check["2018_window_mass_abs_diff"], 0.00001)
            self.assertLess(check["2015_window_mass_abs_diff"], 0.00001)
            self.assertGreater(car21["model_mass_in_2015_window"], car21["model_mass_in_2018_window"])
        self.assertTrue(self.rows["article_marine20_carryover"]["CAR21"]["point_1150_bce_inside_hpd"])
        legacy = self.rows["thesis_marine13"]["CAR21"]
        self.assertFalse(legacy["point_1150_bce_inside_hpd"])
        self.assertEqual(legacy["hpd_intersection_with_2018_cal_bp"], [])
        self.assertGreater(legacy["model_mass_in_2018_window"], 0)
        self.assertAlmostEqual(legacy["model_mass_in_2018_window"], 0.0073251, places=7)

    def test_window_masses_against_independent_quadrature_split_at_knots(self):
        spec = next(spec for spec in calibration.CURVES if spec.name == "Marine20")
        curve = calibration.load_curve(calibration.CACHE, spec)
        knots = list(zip(curve.calendar_bp, curve.means, curve.sigmas))
        node = math.sqrt(3 / 5)

        def integrate(young, old):
            # Three-point Gauss–Legendre integration on each clipped curve segment.
            terms = []
            for (a, y, u), (b, z, v) in zip(knots, knots[1:]):
                lo, hi = max(a, young), min(b, old)
                if lo >= hi:
                    continue
                midpoint, half = (hi + lo) / 2, (hi - lo) / 2
                for position, weight in ((-node, 5 / 9), (0, 8 / 9), (node, 5 / 9)):
                    fraction = (midpoint + half * position - a) / (b - a)
                    mean, sigma = y + fraction * (z - y), u + fraction * (v - u)
                    width = math.sqrt(30**2 + 31**2 + sigma**2)
                    terms.append(half * weight * math.exp(-0.5 * ((3308 - mean) / width)**2) / width)
            return math.fsum(terms)

        total = integrate(0, 55000)
        row = self.rows["article_marine20_carryover"]["CAR21"]
        for key, (young, old) in ((2018, (3140, 3185)), (2015, (3000, 3300))):
            self.assertAlmostEqual(row[f"model_mass_in_{key}_window"], integrate(young, old) / total, delta=0.000001)


if __name__ == "__main__":
    unittest.main()
