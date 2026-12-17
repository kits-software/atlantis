import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

import atlas_offsets as a
import donana_calibration as c


REPORT = c.ROOT / "research/phase2/atlas-offsets.json"


class CalendarTests(unittest.TestCase):
    def test_strictly_older_excludes_entire_named_year_bin(self):
        self.assertEqual(a._older_than_cutoff(347), 2296.5)
        self.assertEqual(a._older_than_cutoff(400), 2349.5)
        # Both cutoffs split annual midpoint cells in half.
        toy = c.Distribution(2295.0, 1.0, (0.2, 0.3, 0.2) + (0.0,) * 51 + (0.3, 0.0))
        masses = a._tail_masses(toy)
        self.assertAlmostEqual(masses["347_bce"], 0.65)
        self.assertAlmostEqual(masses["400_bce"], 0.15)


class CurvePinTests(unittest.TestCase):
    def test_rejects_tampered_curve_bytes_even_when_only_a_comment_changes(self):
        original = Path.read_bytes
        for filename in ("ic20.14c", "intcal-marine20.14c"):
            def changed_bytes(path):
                data = original(path)
                return data + b"\n# Changed cache payload\n" if path.name == filename else data

            with self.subTest(filename=filename), patch.object(Path, "read_bytes", changed_bytes):
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    a.build_report()

    def test_rejects_invalid_intcal_pin_register_before_reading_curve_bytes(self):
        for invalid in ("[]", '{"files":[]}', '{"files":{"ic20.14c":{"sha256":"wrong"}}}'):
            with (
                self.subTest(register=invalid),
                patch.object(Path, "read_text", return_value=invalid),
                patch.object(Path, "read_bytes") as read_bytes,
            ):
                with self.assertRaises(ValueError):
                    a.build_report()
                read_bytes.assert_not_called()


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = a.build_report()
        cls.assays = cls.report["assays"]
        cls.alternatives = cls.report["excluded_assay_sensitivity"]["alternatives"]

    def test_report_reproduces_saved_json(self):
        encoded = json.dumps(self.report, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        self.assertEqual(REPORT.read_text(encoding="utf-8"), encoded)

    def test_four_shared_shell_inputs_and_negative_offset_sign(self):
        rows = [(row["lab_id"], row["age_c14_bp"], row["lab_sigma_c14_years"]) for row in self.assays]
        self.assertEqual(rows, [
            ("Beta-331838", 2380, 30), ("Beta-331835", 2370, 30),
            ("Beta-331834", 2340, 30), ("Beta-331837", 2320, 30),
            ("Beta-510608", 2030, 30),
        ])
        scenarios = self.report["marine_offset_scenarios"]
        self.assertEqual(
            {key: (row["delta_r_mean_c14_years"], row["delta_r_sigma_c14_years"])
             for key, row in scenarios.items()},
            {"santana_2024_si": (-201.9, 32.4), "soares_2025": (0, 29)},
        )
        for assay in self.assays[:-1]:
            with self.subTest(lab_id=assay["lab_id"]):
                self.assertEqual(set(assay["calibrations"]), set(scenarios))
                older = assay["calibrations"]["santana_2024_si"]
                younger = assay["calibrations"]["soares_2025"]
                self.assertEqual(older["adjusted_age_c14_bp"], assay["age_c14_bp"] + 201.9)
                self.assertEqual(younger["adjusted_age_c14_bp"], assay["age_c14_bp"])
                self.assertAlmostEqual(older["adjusted_sigma_c14_years"], math.hypot(30, 32.4), places=5)
                self.assertAlmostEqual(younger["adjusted_sigma_c14_years"], math.hypot(30, 29), places=5)
                self.assertGreater(older["median_cal_bp"] - younger["median_cal_bp"], 240)
                self.assertEqual(older["curve"], younger["curve"])
                self.assertEqual(older["curve"], "Marine20")

    def test_hpd_components_preserve_gaps_and_consistent_grid_refinement(self):
        results = [(result, 0.001) for assay in self.assays for result in assay["calibrations"].values()]
        # Whole annual cells overshoot the target more for the 1980 BP alternative.
        results.extend((assay["calibration"], 0.0025) for assay in self.alternatives.values())
        for result, hpd_mass_tolerance in results:
            with self.subTest(curve=result["curve"], age=result["adjusted_age_c14_bp"]):
                labels, edges = result["hpd_signed_years_old_young"], result["hpd_cal_bp_edges_old_young"]
                check = result["resolution_check"]
                self.assertEqual(len(labels), len(edges))
                self.assertTrue(all(old <= young and old and young for old, young in labels))
                self.assertTrue(all(old > young for old, young in edges))
                self.assertTrue(all(a[1] > b[0] for a, b in zip(edges, edges[1:])))
                self.assertGreaterEqual(result["hpd_mass"], c.HPD_LEVEL)
                self.assertLess(result["hpd_mass"], 0.955)
                self.assertEqual(check["hpd_components_at_coarser_step"], len(edges))
                self.assertLessEqual(check["hpd_symmetric_difference_years"], 3)
                self.assertLess(check["absolute_hpd_mass_delta"], hpd_mass_tolerance)
                self.assertLess(check["absolute_median_delta_years"], 0.05)
                self.assertLess(max(check["absolute_calendar_mass_delta"].values()), 3e-6)

        control, = self.assays[-1]["calibrations"].values()
        self.assertEqual(control["curve"], "IntCal20")
        self.assertEqual(control["adjusted_age_c14_bp"], 2030)
        self.assertEqual(control["adjusted_sigma_c14_years"], 30)
        self.assertEqual(control["hpd_signed_years_old_young"], [[-147, -139], [-107, 68]])
        self.assertEqual(control["hpd_cal_bp_edges_old_young"], [[2096.25, 2087.75], [2056.25, 1881.75]])

    def test_retains_older_tail_mass_outside_hpd_and_correctly_scales_fractions(self):
        expected = (
            ((9.77183e-3, 5.07138e-4), (2.26167e-7, 1.58872e-10)),
            ((6.95045e-3, 3.02832e-4), (1.10659e-7, 6.21483e-11)),
            ((2.26802e-3, 5.75432e-5), (1.16405e-8, 3.31141e-12)),
            ((9.88231e-4, 1.72783e-5), (2.36744e-9, 4.24838e-13)),
        )
        for assay, (santana, soares) in zip(self.assays[:-1], expected, strict=True):
            for label, (pre347, pre400) in (("santana_2024_si", santana), ("soares_2025", soares)):
                with self.subTest(lab_id=assay["lab_id"], scenario=label):
                    result = assay["calibrations"][label]
                    self.assertLess(result["hpd_cal_bp_edges_old_young"][0][0], 2296.5)
                    self.assertAlmostEqual(result["calendar_mass_older_than"]["347_bce"] / pre347, 1, delta=5e-6)
                    self.assertAlmostEqual(result["calendar_mass_older_than"]["400_bce"] / pre400, 1, delta=5e-6)
        control = self.assays[-1]["calibrations"]["terrestrial_intcal20"]["calendar_mass_older_than"]
        self.assertAlmostEqual(control["347_bce"] / 3.84621e-8, 1, delta=5e-6)
        self.assertAlmostEqual(control["400_bce"] / 1.44416e-23, 1, delta=5e-6)

    def test_inconsistent_second_bone_readings_are_kept_out_of_assay_comparison(self):
        self.assertNotIn("Beta-510610", {assay["lab_id"] for assay in self.assays})
        self.assertEqual(
            {key: (row["lab_id"], row["age_c14_bp"], row["lab_sigma_c14_years"])
             for key, row in self.alternatives.items()},
            {"soares_2025": ("Beta-510610", 1980, 30), "santana_2024_dataset": ("Beta-510610", 2980, 30)},
        )
        young = self.alternatives["soares_2025"]["calibration"]
        old = self.alternatives["santana_2024_dataset"]["calibration"]
        self.assertEqual(young["curve"], "IntCal20")
        self.assertEqual(old["curve"], "IntCal20")
        self.assertLess(young["calendar_mass_older_than"]["400_bce"], 1e-20)
        self.assertGreater(old["calendar_mass_older_than"]["400_bce"], 0.999)


if __name__ == "__main__":
    unittest.main()
