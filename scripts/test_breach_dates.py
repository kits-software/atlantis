import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np

import breach_dates as replay
import donana_calibration as c


class SourceTests(unittest.TestCase):
    def test_refuses_a_modified_pdf_before_extraction(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / replay.RUIZ.file
            path.parent.mkdir()
            path.write_bytes(b"not the pinned 2004 PDF")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                replay.load_pages(Path(temporary), replay.RUIZ)

    def test_refuses_a_conflicting_reused_assay(self):
        original = replay.load_pages(c.CACHE, replay.LEGACY)
        changed = original[51].replace("2230±60", "2231±60")
        self.assertNotEqual(changed, original[51])
        with self.assertRaisesRegex(ValueError, "B-88016: conflicting assay"):
            replay.reconcile(replay.load_pages(c.CACHE, replay.RUIZ), original | {51: changed})

    def test_era_conversion_has_no_year_zero(self):
        self.assertEqual(replay.cal_bp("1 BC"), 1950)
        self.assertEqual(replay.cal_bp("1 AD"), 1949)
        self.assertEqual(replay.WINDOWS["800–350 BCE"], (2298.5, 2749.5))
        with self.assertRaises(ValueError):
            replay.cal_bp("0 BC")


class NumericTests(unittest.TestCase):
    def test_vectorized_density_matches_stable_scalar_calibrator(self):
        curve = c.Curve((0, 40, 100, 160), (600.0, 680.0, 640.0, 720.0), (12.0, 15.0, 13.0, 16.0))
        date = {"age_c14_bp": 620, "assay_error_c14_yr": 31}
        model = c.Scenario("test", "toy", -40, 17, "Test vectorization without publication data.")
        expected = c.calibrate(curve, model, 0.25, 620, 31)
        actual, _ = replay.density(date, replay.grid(curve, 0.25), -40, 17)
        self.assertAlmostEqual(float(np.sum(actual)), 1.0, places=14)
        np.testing.assert_allclose(actual, expected.mass, rtol=1e-14)

    def test_inversion_counts_half_of_the_same_bin(self):
        shallow, deep = np.array([0.3, 0.7]), np.array([0.8, 0.2])
        self.assertAlmostEqual(replay.inversion_mass(shallow, deep), 0.75)
        self.assertAlmostEqual(replay.inversion_mass(shallow, shallow), 0.5)

    def test_shared_offset_cancels_for_a_linear_curve_away_from_edges(self):
        curve = c.Curve((0, 5000), (400.0, 5400.0), (15.0, 15.0))
        dates = ({"age_c14_bp": 2400, "assay_error_c14_yr": 48},
                 {"age_c14_bp": 2320, "assay_error_c14_yr": 60})
        model = replay.Model("toy", "marine_delta_r", (-120, 140), "Known normal difference.")
        expected = (1 + math.erf(80 / math.sqrt(2 * (48**2 + 60**2 + 2 * 15**2)))) / 2
        actual = replay.shared_offset_inversion(dates, replay.grid(curve, 0.25), model, 24)
        self.assertAlmostEqual(actual, expected, delta=0.000001)


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = replay.build()
        cls.replay_bytes = replay.render(cls.report)

    def test_report_replays_byte_for_byte(self):
        self.assertEqual(replay.OUT.read_bytes(), self.replay_bytes)
        self.assertEqual(json.loads(self.replay_bytes)["scope"], self.report["scope"])
        self.assertLess(len(self.replay_bytes.splitlines()), 700)

    def test_check_refuses_stale_output_without_writing(self):
        with TemporaryDirectory() as temporary:
            path = Path(temporary) / "breach-dates.json"
            path.write_bytes(self.replay_bytes + b"\n")
            with patch.object(replay, "build", return_value=self.report), patch.object(replay, "OUT", path):
                with self.assertRaises(SystemExit) as caught:
                    with patch("sys.stderr"):
                        replay.main(["--check"])
            self.assertEqual(caught.exception.code, 1)
            self.assertEqual(path.read_bytes(), self.replay_bytes + b"\n")

    def test_join_retains_depth_material_and_both_printed_ranges(self):
        assays = self.report["assays"]
        expected = {
            "R-2283": (2171, 36, 82, -0.8, [2511, 2056], 2304, [2022, 1762], [-489, -294]),
            "B-88016": (2230, 60, 20, -0.25, [2696, 2108], 2336, [2136, 1798], [-560, -310]),
            "B-154079": (1960, 40, 90, -0.9, [2293, 1813], 2020, [1781, 1521], [-512, -292]),
            "B-154082": (1940, 60, 31, -0.3, [2294, 1766], 1990, [1804, 1458], [-490, -308]),
            "B-145203": (2140, 70, 95, -0.9, [2593, 1975], 2288, [2054, 1658], [-539, -317]),
        }
        got = {}
        for lab, row in assays.items():
            earlier, later = row["ruiz_2004"], row["rodriguez_2016"]
            got[lab] = (row["age_c14_bp"], row["assay_error_c14_yr"], earlier["depth_cm_below_surface"],
                        later["depth_m_as_printed"], earlier["bounds_cal_bp_old_to_young"],
                        earlier["highest_probability_age_cal_bp"], list(later["bounds_cal_bp_old_to_young"]),
                        row["2016_minus_2004_bounds_cal_yr_old_to_young"])
        self.assertEqual(got, expected)
        shallow = assays["B-88016"]
        self.assertEqual(shallow["ruiz_2004"]["section_4_4_material"], "Cardium edule")
        self.assertEqual(shallow["rodriguez_2016"]["material_as_printed"], "Glycimeris sp.")

    def test_report_preserves_the_extra_legacy_model_component(self):
        for lab, models in self.report["sample_models"].items():
            value = models["marine13_2016_named"]
            delta = value["hpd_envelope_minus_published_cal_yr_old_to_young"]["rodriguez_2016"]
            with self.subTest(lab=lab):
                if lab == "B-154082":
                    self.assertEqual(value["hpd_cal_bp_old_to_young"], [[1804, 1457.75], [1452.5, 1447.5]])
                    self.assertEqual(delta, [0, -10.5])
                else:
                    self.assertLessEqual(max(map(abs, delta)), 1.25)

    def test_grid_check_and_mass_for_the_largest_regional_case(self):
        for models in self.report["sample_models"].values():
            for value in models.values():
                self.assertGreaterEqual(value["hpd_achieved_mass"], c.HPD_LEVEL)
                self.assertLess(value["window_mass_max_abs_diff_on_coarse_grid"], 0.00005)
                for mass in value["window_mass"].values():
                    self.assertTrue(0 <= mass <= 1)
        all_models = self.report["sample_models"]
        for window, expected in zip(replay.WINDOWS, (0.00325457629, 0.0425834795), strict=True):
            mass, lab, scenario = max(
                (result["window_mass"][window], lab, key)
                for lab, rows in all_models.items() for key, result in rows.items()
                if key.startswith("marine20_regional_") or key == "marine13_2016_named"
            )
            self.assertEqual((lab, scenario), ("B-88016", "marine20_regional_low"))
            self.assertAlmostEqual(mass, expected, places=8)

    def test_reports_only_within_core_inversion_and_shared_offset_convergence(self):
        order = self.report["order_diagnostics"]
        self.assertEqual(set(order), {"A", "B"})
        self.assertEqual(order["A"]["shallow_minus_deep_conventional_age_c14_yr"], 59)
        self.assertEqual(order["B"]["shallow_minus_deep_conventional_age_c14_yr"], -20)
        for core, bounds in (("A", (0.70, 0.79)), ("B", (0.41, 0.44))):
            for value in order[core]["calendar_probability_shallow_older"].values():
                with self.subTest(core=core, value=value):
                    self.assertLess(bounds[0], value["marginal_over_one_shared_offset"])
                    self.assertLess(value["marginal_over_one_shared_offset"], bounds[1])
                    self.assertLess(value["coarse_grid_and_quadrature_abs_diff"], 0.000003)


if __name__ == "__main__":
    unittest.main()
