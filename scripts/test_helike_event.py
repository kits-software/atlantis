"""Regression checks for the distinction between sample, contact and narrative."""
from copy import deepcopy
import json
import unittest

import helike_event as event
import helike_text as texts


class HelikeTest(unittest.TestCase):
    def test_validate_at_boundary(self):
        meta = json.loads(event.CONFIG.read_bytes())
        self.assertEqual(len(event.read(meta)), 8)
        for col, value in [(0, 15375), (1, 8), (3, 4100), (4, 6400), (6, True), (7, 0), (9, 0)]:
            bad = deepcopy(meta)
            bad["study"]["samples"][0][col] = value
            with self.assertRaises(ValueError):
                event.read(bad)
        for probe in (0, False, -373):
            bad = deepcopy(meta)
            bad["probes"].append(probe)
            with self.assertRaises(ValueError):
                event.read(bad)
        with self.assertRaises(ValueError):
            event.fill(dict(meta["fan"], basinKm2=0))

    def test_contact_is_not_the_sample(self):
        self.assertTrue(event.monotonic(2322, [[(1886, 2298)]]))
        self.assertFalse(event.monotonic(2322, [[(4454, 4825)]]))
        self.assertFalse(event.monotonic(2322, [[(110, 150)], [(170, 180)]]))
        self.assertTrue(event.monotonic(2322, [[(110, 150)], [(130, 180)]]))

    def test_disconnected_sets_and_units(self):
        self.assertEqual(event.rate_ranges(300, (100, 100), [(100, 200), (250, 275)]),
                         [(.5, 1), (2, 4)])
        self.assertFalse(event.common([(.5, 1), (2, 4)], [(1.2, 1.8)]))
        self.assertEqual(event.common([(.5, 4)], [(1.2, 1.8)]), [(1.2, 1.8)])
        self.assertFalse(event.common([(1, 2)], [(2, 4)]))
        self.assertEqual(event.display(event.rate_ranges(300, (100, 120), [(200, 320)])), [[1, None]])
        self.assertFalse(event.rate_ranges(300, (100, 100), [(300, 400)]))

    def test_edition_checks(self):
        saved = json.loads(texts.OUT.read_bytes())
        self.assertEqual(texts.build(), saved)
        for chapters in saved["meteorology"].values():
            self.assertTrue(all(not row["explicitForms"] for row in chapters.values()))
        with self.assertRaises(ValueError):
            texts.evidence("night day wave", ["wave", "night"])
        with self.assertRaises(ValueError):
            texts.check_html(b"first day last night", "first", "last", ["night"])

    def test_published_inputs_and_two_curve_replay(self):
        actual = event.build()
        self.assertEqual(event.encode(actual)+"\n", event.OUT.read_text())
        self.assertEqual(actual["hydrology"][2]["fillHoursAt100and50Percent"], [19.81, 39.63])
        for curve in actual["curves"].values():
            self.assertEqual(curve["height15379mm"], 200)
            self.assertEqual(curve["feasible"], curve["coarserFeasible"])
            self.assertEqual(curve["sensitivity99"], curve["coarser99"])
            self.assertEqual(curve["feasible"]["sameRateBoth"], [-300, -250, -200, -150])
            self.assertFalse(curve["feasible"]["ordered22Control"])
            for year in [-373, -372]:
                self.assertIn(year, curve["feasible"]["ordered1And8"])
                self.assertNotIn(year, curve["feasible"]["oneRateHEL8"])
                self.assertIn(year, curve["sensitivity99"]["sameRateBoth"])
                self.assertIn(year, curve["filledGapsFeasible"]["sameRateBoth"])
            self.assertTrue(curve["at373"]["filledGapsHEL8"])
            self.assertFalse(event.common(curve["at373"]["plant"], curve["at373"]["bothPeats"]))


if __name__ == "__main__":
    unittest.main()
