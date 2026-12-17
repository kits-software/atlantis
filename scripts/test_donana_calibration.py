import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import donana_calibration as calibration


REPORT = calibration.ROOT / "research/phase2/donana-calibration-sensitivity.json"


class CurveTests(unittest.TestCase):
    def test_parser_interpolates_in_cal_bp(self):
        curve = calibration.parse_curve(b"# header\r\n20,30,8,2,1\r\n0,10,4,0,1\r\n", "fixture")
        self.assertEqual(curve.calendar_bp, (0, 20))
        self.assertEqual(curve.estimate(5), (15.0, 5.0))
        self.assertEqual(curve.estimate(20), (30.0, 8.0))

    def test_parser_rejects_bad_sources(self):
        rows = (
            b"20,30,8,2,1\n20,30,8,2,1\n0,10,4,0,1",
            b"0,10,4,0,1\n20,30,8,2,1",
            b"20,30,8,2,1\n1,10,4,0,1",
            b"20,NaN,8,2,1\n0,10,4,0,1",
            b"20,30,-8,2,1\n0,10,4,0,1",
            b"20,30,8\n0,10,4",
        )
        for data in rows:
            with self.subTest(data=data), self.assertRaises(ValueError):
                calibration.parse_curve(data, "fixture")

    def test_loader_refuses_changed_curve_bytes(self):
        spec = calibration.CURVES[0]
        with TemporaryDirectory() as directory:
            path = Path(directory)
            (path / spec.filename).write_bytes(b"not the pinned file")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                calibration.load_curve(path, spec)


class AlgorithmTests(unittest.TestCase):
    def test_linear_curve_against_truncated_normal_cdf(self):
        curve = calibration.Curve((0, 200), (0.0, 200.0), (12.0, 12.0))
        scenario = calibration.Scenario("fixture", "linear", 7, 4, "analytic control")
        distribution = calibration.calibrate(curve, scenario, 0.25, age=60, lab_sigma=3)

        # 60 - 7 = 53; sqrt(12² + 4² + 3²) = 13. The full model is a
        # normal centered at 53, truncated to the official curve domain.
        def cdf(x):
            return (1 + math.erf((x - 53) / (13 * math.sqrt(2)))) / 2

        expected = (cdf(70.1) - cdf(50.9)) / (cdf(200) - cdf(0))
        self.assertAlmostEqual(distribution.interval_mass(50.9, 70.1), expected, delta=0.00002)
        self.assertAlmostEqual(distribution.median(), 53.0, delta=0.01)
        ranges, covered = distribution.hpd(calibration.HPD_LEVEL)
        self.assertEqual(len(ranges), 1)
        self.assertAlmostEqual(ranges[0][0], 27.0, delta=0.25)
        self.assertAlmostEqual(ranges[0][1], 79.0, delta=0.25)
        self.assertGreaterEqual(covered, calibration.HPD_LEVEL)

    def test_hpd_preserves_below_threshold_gaps(self):
        distribution = calibration.Distribution(0, 1, (0.43, 0.02, 0.45, 0.10))
        ranges, covered = distribution.hpd(0.87)
        self.assertEqual(ranges, ((0, 1), (2, 3)))
        self.assertEqual(calibration.gaps(ranges), ((1, 2),))
        self.assertAlmostEqual(covered, 0.88)
        self.assertAlmostEqual(distribution.interval_mass(0.5, 2.5), 0.46)


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = calibration.build_report(calibration.CACHE)
        cls.scenarios = {row["id"]: row for row in cls.report["scenarios"]}

    def test_generated_report_matches_snapshot(self):
        expected = json.dumps(self.report, indent=2, ensure_ascii=False) + "\n"
        actual = REPORT.read_text(encoding="utf-8")
        self.assertEqual(actual, expected)
        self.assertLess(len(actual.splitlines()), 700)

    def test_main_scenarios_and_calendar_window(self):
        self.assertEqual(self.report["case"]["comparison_window_cal_bp"], [4249, 4149])
        published = {entry["id"]: entry for entry in self.report["publication_records"]}
        self.assertEqual({entry["origin_family"] for entry in published.values()}, {"PN/PLN B-228881 Beta Analytic AMS"})
        self.assertIsNone(published["romero_2025"]["curve_reported"])
        self.assertIsNone(published["romero_2025"]["delta_r_mean_sigma_c14_yr_reported"])
        self.assertEqual(published["romero_2025"]["reported_envelope_overlap_years"], 100)
        for name, reference, mass in (
            ("rodriguez_2015", (4269, 3665), 0.0753),
            ("pozo_2020", (4400, 4090), 0.3945),
            ("incorrect_carryover_control", (4256, 3845), 0.1418),
        ):
            with self.subTest(scenario=name):
                row = self.scenarios[name]
                self.assertEqual(len(row["hpd_cal_bp"]), 1)
                for actual, expected in zip(row["hpd_cal_bp"][0], reference):
                    self.assertAlmostEqual(actual, expected, delta=4.0)
                self.assertAlmostEqual(row["endpoint_window"]["mass"], mass, delta=0.0005)
        for row in self.scenarios.values():
            with self.subTest(scenario=row["id"]):
                self.assertGreaterEqual(row["hpd_mass"], calibration.HPD_LEVEL)
                self.assertLess(row["resolution_check"]["absolute_window_mass_diff"], 0.00001)
                self.assertLessEqual(row["resolution_check"]["hpd_symmetric_difference_yr"], 1.0)

    def test_marine20_against_independent_native_grid_quadrature(self):
        spec = next(spec for spec in calibration.CURVES if spec.name == "Marine20")
        curve = calibration.load_curve(calibration.CACHE, spec)
        nodes = []
        for bp, mean, curve_sigma in zip(curve.calendar_bp, curve.means, curve.sigmas):
            # Same physical model, independent trapezoidal integration on
            # published knots rather than ranking on the interpolated grid.
            total_sigma = math.sqrt(40**2 + 38**2 + curve_sigma**2)
            density = math.exp(-((4060 - (-216) - mean) / total_sigma)**2 / 2) / total_sigma
            nodes.append((bp, density))
        total, in_window = 0.0, 0.0
        for (start, a), (stop, b) in zip(nodes, nodes[1:]):
            total += (stop - start) * (a + b) / 2
            young, old = max(start, 4149), min(stop, 4249)
            if old > young:
                slope = (b - a) / (stop - start)
                in_window += (old - young) * (a + slope * ((young + old) / 2 - start))
        self.assertAlmostEqual(self.scenarios["andalusian_all"]["endpoint_window"]["mass"],
                               in_window / total, delta=0.001)

    def test_no_fit_cross_check_keeps_all_table_rows_and_the_miss(self):
        cross_check = self.report["romero_table_1_cross_check"]
        self.assertEqual(cross_check["exclusions"], [])
        self.assertEqual([row["lab_id"] for row in cross_check["rows"]],
                         ["B-228880", "B-228885", "B-228882", "B-228873", "B-228876"])
        key = "incorrect_carryover_control"
        larger_errors = [(row["lab_id"], error) for row in cross_check["rows"]
                         for error in row["signed_envelope_errors_old_young_cal_yr"][key] if abs(error) > 1]
        self.assertEqual(larger_errors, [("B-228876", 5.75)])
        self.assertEqual(cross_check["maximum_absolute_endpoint_error_cal_yr"][key], 5.75)


if __name__ == "__main__":
    unittest.main()
