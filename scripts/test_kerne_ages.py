from copy import deepcopy
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

import donana_calibration as c
import kerne_ages as k


EXPECTED = k.ASSAY_INPUT.with_name("kerne-ages.json")


def direct_ordered_mass(upper, lower, lag_years):
    # On matching grids and whole-cell lags, survival is linear within
    # each upper cell. Integrate it by averaging the two endpoint values.
    end = lower.edge(len(lower.mass))

    def survival(edge):
        return lower.interval_mass(min(edge + lag_years, end), end)

    return math.fsum(
        mass * (survival(upper.edge(i)) + survival(upper.edge(i + 1))) / 2
        for i, mass in enumerate(upper.mass)
    )


class PairwiseTests(unittest.TestCase):
    def test_same_cell_has_two_orders_not_a_continuous_tie(self):
        distribution = c.Distribution(0, 1, (1.0,))
        result = k.pairwise_mass(distribution, distribution, gaps=(1,))
        self.assertEqual(result, {"upper_younger": 0.5, "upper_older": 0.5,
                                  "same_grid_cell_before_split": 1.0, "upper_younger_within_1_years": 0.5})

    def test_cells_separated_by_25_years_split_at_25_year_cutoff(self):
        upper = c.Distribution(0, 25, (1.0, 0.0))
        lower = c.Distribution(0, 25, (0.0, 1.0))
        result = k.pairwise_mass(upper, lower)
        self.assertEqual(result, {"upper_younger": 1.0, "upper_older": 0.0,
                                  "same_grid_cell_before_split": 0.0,
                                  "upper_younger_within_25_years": 0.5, "upper_younger_within_50_years": 1.0})
        flipped = k.pairwise_mass(lower, upper)
        self.assertEqual(flipped["upper_younger"], 0)
        self.assertEqual(flipped["upper_older"], 1)

    def test_sweep_matches_independent_survival_integration(self):
        upper = c.Distribution(7, 0.25, (0.4, 0.2, 0, 0.3, 0.1, 0))
        lower = c.Distribution(7, 0.25, (0.1, 0, 0.1, 0.2, 0.5, 0.1))
        result = k.pairwise_mass(upper, lower, gaps=(1, 2))
        expected = direct_ordered_mass(upper, lower, 0)
        self.assertAlmostEqual(result["upper_younger"], expected)
        self.assertAlmostEqual(result["upper_older"], direct_ordered_mass(lower, upper, 0))
        for lag in (1, 2):
            self.assertAlmostEqual(result[f"upper_younger_within_{lag}_years"],
                                   expected - direct_ordered_mass(upper, lower, lag))

    def test_published_union_does_not_count_gap(self):
        d = c.Distribution(2400, 1, (0.1, 0.8, 0.1))
        summary = k._assay_summary(d, d, ((2402, 2403), (2400, 2401)))
        self.assertEqual(summary["mass_in_published_components"], 0.2)


class InputTests(unittest.TestCase):
    def setUp(self):
        self.inputs = json.loads(k.ASSAY_INPUT.read_text(encoding="utf-8"))

    def test_requires_matching_identity_and_positive_measurements_before_curve_io(self):
        for key, value in (("lab_id", k.LOWER), ("layer", k.LAYERS[k.LOWER]), ("age_c14_bp", True),
                           ("lab_sigma_c14_years", 0), ("material", "")):
            with self.subTest(key=key), patch.object(k.g, "_read_curve") as read_curve:
                inputs = deepcopy(self.inputs)
                inputs["assays"][0][key] = value
                with self.assertRaises(ValueError):
                    k.build_report(inputs, {"files": {}}, k.CURVE_DIR)
                read_curve.assert_not_called()

    def test_printed_windows_reject_zero_overlap_and_wrong_mass(self):
        _, _, windows = k._read_inputs(self.inputs)
        self.assertEqual(windows[k.UPPER][0], (2675.5, 2740.5))
        for key, value in (("signed_years_old_young", [-693, 0]),
                           ("signed_years_old_young", [-727, -658]),
                           ("mass", 0.999)):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                inputs = deepcopy(self.inputs)
                inputs["assays"][0]["published_95_4_percent_components"][1][key] = value
                k._read_inputs(inputs)

    def test_curve_bytes_fail_closed_on_wrong_pin(self):
        pins = json.loads(k.CURVE_PINS.read_text(encoding="utf-8"))
        with patch.object(Path, "read_bytes", return_value=b"unexpected bytes"), self.assertRaisesRegex(
                ValueError, "SHA-256"):
            k.build_report(self.inputs, pins, k.CURVE_DIR)


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = json.loads(k.ASSAY_INPUT.read_text(encoding="utf-8"))
        cls.pins = json.loads(k.CURVE_PINS.read_text(encoding="utf-8"))
        cls.report = k.build_report(deepcopy(cls.inputs), cls.pins, k.CURVE_DIR)

    def test_source_rows_control_and_replay(self):
        self.assertEqual(self.report["published_assays"], self.inputs["assays"])
        self.assertEqual(self.report["source_context"]["lower_sand_control_not_in_pair"], k.CONTROL)
        self.assertEqual([(row["lab_id"], row["layer"], row["age_c14_bp"], row["lab_sigma_c14_years"])
                          for row in self.report["published_assays"]],
                         [("KIA36976", "III E – 7", 2520, 27), ("KIA36977", "III E – 11", 2383, 31),
                          ("KIA36978", "III E – 13", 6793, 54)])
        actual = json.dumps(self.report, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        self.assertEqual(actual, EXPECTED.read_text(encoding="utf-8"))

    def test_order_and_lag_masses_are_stable_across_resolutions(self):
        expected = {"IntCal20": (0.04864648, 0.00550076, 0.01480391),
                    "IntCal13": (0.04406623, 0.00480104, 0.01162484)}
        self.assertEqual(tuple(self.report["curves"]), ("IntCal20", "IntCal13"))
        self.assertEqual((self.report["method"]["step_years"], self.report["method"]["coarser_step_years"]),
                         (0.25, 1.0))
        keys = ("upper_younger", "upper_younger_within_25_years", "upper_younger_within_50_years")
        for name, result in self.report["curves"].items():
            with self.subTest(curve=name):
                for key, value in zip(keys, expected[name]):
                    self.assertAlmostEqual(result["pairwise_mass"][key], value, delta=0.00000002)
                for label in ("pairwise_mass", "pairwise_mass_at_coarser_step"):
                    mass = result[label]
                    self.assertAlmostEqual(mass["upper_younger"] + mass["upper_older"], 1.0, places=8)
                    self.assertLess(mass[keys[1]], mass[keys[2]])
                    self.assertLess(mass[keys[2]], mass[keys[0]])
                    self.assertGreater(mass["same_grid_cell_before_split"], 0)
                for key in (*keys, "upper_older"):
                    self.assertLess(result["absolute_pairwise_mass_delta"][key], 0.00005)

    def test_hpd_components_preserve_gaps_and_pins(self):
        for name, result in self.report["curves"].items():
            pin = result["source"]
            self.assertEqual(pin["sha256"], self.pins["files"][pin["file"]]["sha256"])
            for lab_id, summary in result["assays"].items():
                with self.subTest(curve=name, assay=lab_id):
                    years = summary["hpd_signed_years_old_young"]
                    edges = summary["hpd_cal_bp_edges_old_young"]
                    self.assertTrue(all(old <= young < 0 for old, young in years))
                    self.assertTrue(all(old > young for old, young in edges))
                    self.assertTrue(all(a[1] > b[0] for a, b in zip(edges, edges[1:])))
                    self.assertGreater(len(edges), 1 if lab_id != k.CONTROL else 0)
                    self.assertGreaterEqual(summary["hpd_mass"], c.HPD_LEVEL)
                    self.assertLess(summary["resolution_check"]["hpd_symmetric_difference_years"], 4.0)


if __name__ == "__main__":
    unittest.main()
