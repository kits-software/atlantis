from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import donana_calibration as c
import gades_calibration as g


INPUT = c.ROOT / "research/phase2/gades-inputs.json"
CACHE = c.ROOT / "sources/cache/open-data/gades"


class CalendarTests(unittest.TestCase):
    def test_inclusive_year_bins_span_the_era_boundary_without_year_zero(self):
        bounds = g._printed_window_cal_bp
        self.assertEqual(bounds((-1, -1), "1 BCE"), (1949.5, 1950.5))
        self.assertEqual(bounds((1, 1), "1 CE"), (1948.5, 1949.5))
        self.assertEqual(bounds((-1, 1), "1 BCE to 1 CE"), (1948.5, 1950.5))
        self.assertEqual(bounds((-350, -350), "350 BCE"), (2298.5, 2299.5))

        distribution = c.Distribution(1948.0, 1.0, (0.05, 0.30, 0.40, 0.25))
        self.assertAlmostEqual(distribution.interval_mass(*bounds((-1, 1), "two years")), 0.525)

    def test_hpd_edges_touching_a_bin_do_not_include_it(self):
        self.assertEqual(g._hpd_signed_years(((1948.5, 1949.5),)), [[1, 1]])
        self.assertEqual(g._hpd_signed_years(((1949.5, 1950.5),)), [[-1, -1]])
        self.assertEqual(g._hpd_signed_years(((1949.25, 1949.75),)), [[-1, 1]])

    def test_reject_invalid_printed_windows(self):
        for years in ((0, 1), (True, 1), (1, -1), (-1, 1.5), (-1, 1950), (-50000, 1)):
            with self.subTest(years=years), self.assertRaises(ValueError):
                g._printed_window_cal_bp(years, "invalid")


class InputTests(unittest.TestCase):
    def setUp(self):
        self.inputs = json.loads(INPUT.read_text(encoding="utf-8"))

    def test_rejects_bad_assays_before_reading_any_curves(self):
        original = self.inputs["assays"][0]
        for column, value in ((0, "V5-D"), (1, True), (2, 0), (3, 0), (4, -1), (5, "")):
            with self.subTest(column=column, value=value), patch.object(Path, "read_bytes") as read_bytes:
                row = original.copy()
                row[column] = value
                self.inputs["assays"][0] = row
                with self.assertRaises(ValueError):
                    g.calibrations(self.inputs, CACHE)
                read_bytes.assert_not_called()

    def test_rejects_bad_alternate_window_before_reading_any_curves(self):
        self.inputs["alternateSagasta"]["SU24"] = [0, 1]
        with patch.object(Path, "read_bytes") as read_bytes, self.assertRaisesRegex(ValueError, "SU24"):
            g.calibrations(self.inputs, CACHE)
        read_bytes.assert_not_called()

    def test_checks_raw_hash_including_non_utf8_comments(self):
        data = b"# authors with accents: \xe9\r\n50000,40000,10,0,1\r\n0,20,2,0,1\r\n"
        pin = sha256(data).hexdigest()
        files = {"ic13.14c": {"sha256": pin}}
        with patch.object(Path, "read_bytes", return_value=data):
            curve, provenance = g._read_curve("IntCal13", CACHE, files)
        self.assertEqual(curve.calendar_bp, (0, 50000))
        self.assertEqual(provenance, {"file": "ic13.14c", "sha256": pin, "domainCalBP": [0, 50000]})
        with patch.object(Path, "read_bytes", return_value=data.replace(b"\xe9", b"e")):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                g._read_curve("IntCal13", CACHE, files)

    def test_rejects_non_utf8_data_even_with_matching_hash(self):
        data = b"# ok\n50000,40000,10,0,1\n0,20,\xe9,0,1\n"
        files = {"ic13.14c": {"sha256": sha256(data).hexdigest()}}
        with patch.object(Path, "read_bytes", return_value=data), self.assertRaises(UnicodeDecodeError):
            g._read_curve("IntCal13", CACHE, files)


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = json.loads(INPUT.read_text(encoding="utf-8"))
        cls.original = deepcopy(cls.inputs)
        cls.report = g.calibrations(cls.inputs, CACHE)
        cls.assays = {row["reference"]: row for row in cls.report["assays"]}

    def test_replays_all_nine_and_preserves_input(self):
        self.assertEqual(self.inputs, self.original)
        self.assertEqual(list(self.assays), [row[0] for row in self.original["assays"]])
        self.assertEqual(self.report["mainCurve"], "IntCal20")
        self.assertEqual(self.report["comparisonCurve"], "IntCal13")
        self.assertEqual((self.report["stepYears"], self.report["refinementStepYears"]), (1.0, 0.25))
        self.assertEqual(self.report["hpdTargetMass"], c.HPD_LEVEL)
        for curve in self.report["curves"].values():
            self.assertEqual(curve["sha256"], self.original["files"][curve["file"]]["sha256"])
        self.assertEqual(json.loads(json.dumps(self.report, allow_nan=False)), self.report)

    def test_hpd_components_are_disconnected_and_refinement_is_close(self):
        for assay in self.assays.values():
            for name, result in assay["curves"].items():
                with self.subTest(reference=assay["reference"], curve=name):
                    years, edges = result["hpdSignedYears"], result["hpdCalBPEdgesOldYoung"]
                    self.assertEqual(len(years), len(edges))
                    self.assertTrue(all(old <= young and old and young for old, young in years))
                    self.assertTrue(all(old > young for old, young in edges))
                    self.assertTrue(all(a[1] > b[0] for a, b in zip(edges, edges[1:])))
                    self.assertGreaterEqual(result["hpdMass"], c.HPD_LEVEL)
                    check = result["resolutionCheck"]
                    self.assertEqual(check["hpdComponentsAtRefinement"], len(edges))
                    self.assertLess(check["hpdSymmetricDifferenceYears"], 3.0)
                    self.assertLess(check["absoluteHpdMassDelta"], 0.001)
                    self.assertLess(check["absolutePrintedWindowMassDelta"], 0.00015)

    def test_seed_windows_and_real_era_crossing(self):
        seed = self.assays["Beta-509383"]
        self.assertEqual(seed["printedSignedYears"], [76, 231])
        self.assertEqual(seed["additionalWindows"]["pre350BCE"], {"olderThanCalBP": 2299.5})
        expected = {"IntCal20": (0.95863, 1.78e-23), "IntCal13": (0.89161, 2.21e-22)}
        for name, (printed, older) in expected.items():
            with self.subTest(curve=name):
                result = seed["curves"][name]
                self.assertAlmostEqual(result["printedWindowMass"], printed, delta=0.00001)
                self.assertAlmostEqual(result["additionalWindowMass"]["pre350BCE"] / older, 1.0, delta=0.01)
        self.assertEqual(seed["curves"]["IntCal20"]["hpdSignedYears"], [[77, 102], [103, 232]])
        self.assertEqual(seed["curves"]["IntCal20"]["hpdCalBPEdgesOldYoung"], [[1873, 1848], [1847, 1718]])
        self.assertEqual(self.assays["V5-E"]["curves"]["IntCal20"]["hpdSignedYears"][-1], [-13, 3])
        self.assertEqual(self.assays["V5-E"]["curves"]["IntCal13"]["hpdSignedYears"][-1], [-9, -3])

    def test_sagasta_keeps_hpd_and_printed_window_masses_separate(self):
        su32 = self.assays["Beta-591060"]["curves"]["IntCal20"]
        self.assertAlmostEqual(su32["printedWindowMass"], 0.91010, delta=0.00001)
        checks = (
            ("Beta-630842", "SU24", [-808, -749], (0.10521, 0.72849), (0.15337, 0.78157)),
            ("Beta-630841", "SU22preferredComponent", [-789, -725], (0.94913, 0.25719), (0.94283, 0.28836)),
        )
        for reference, key, years, intcal20, intcal13 in checks:
            row = self.assays[reference]
            self.assertEqual(row["additionalWindows"][key], {"signedYears": years})
            for name, (printed, other) in (("IntCal20", intcal20), ("IntCal13", intcal13)):
                with self.subTest(reference=reference, curve=name):
                    result = row["curves"][name]
                    self.assertAlmostEqual(result["printedWindowMass"], printed, delta=0.00001)
                    self.assertAlmostEqual(result["additionalWindowMass"][key], other, delta=0.00001)
                    self.assertLess(result["resolutionCheck"]["absoluteAdditionalWindowMassDelta"][key], 0.00008)


if __name__ == "__main__":
    unittest.main()
