"""Prevent changes in spatial support from turning terminal depths into a channel."""
from copy import deepcopy
import json
import unittest

import numpy as np
import cadiz_heights as c


class CrossingTests(unittest.TestCase):
    def setUp(self):
        self.plan = c.read(c.DESIGN)
        self.data = c.read(c.INPUT)
        self.rows = self.data["rows"]

    def test_fixed_centres(self):
        self.assertEqual(c.digest(c.DESIGN), c.PIN)
        self.assertEqual(c.xy(1747, 671), (204723.5, 4047834.5))
        with self.assertRaises(ValueError):
            c.xy(3000, 0)
        self.assertEqual(c.features(self.plan), c.read(c.SITES))
        c.check_map(c.read(c.SITES))

    def test_reject_missing_duplicate_or_substituted_records(self):
        for rows in [self.rows[:-1], self.rows[1:]+[self.rows[1]]]:
            with self.assertRaises(ValueError):
                c.validate(rows)
        for i, field, value in [(605, 7, 700), (613, 7, 850), (606, 6, "hard"), (615, 7, 565),
                                (614, 3, None), (612, 3, 500)]:
            copy = deepcopy(self.rows)
            copy[i-601][field] = value
            with self.subTest(i=i), self.assertRaises(ValueError):
                c.validate(copy)

    def test_dry_scenarios_do_not_become_a_closure(self):
        check = c.limits(self.data)
        self.assertEqual(check["AminusBCm"], [30, 135, 180])
        self.assertEqual(check["rows"][4][-2:], [None, None])
        self.assertEqual(check["hypotheticalWaterMinusContactCmAB"][615],
                         {"-50": [-100, -30], "0": [-50, 20], "217": [167, 237]})
        self.assertEqual(check["modernMeanMinusAlicanteMm"], 264)
        self.assertFalse(check["transferToCAD"])
        self.assertIsNone(check["continuousBarrier"])
        self.assertIsNone(check["contemporaryBottom"])

    def test_score_keeps_ties_and_predicts_without_own_offset(self):
        rows = {i: {"AminusGridCm": x, "BminusGridCm": y}
                for i, (x, y) in enumerate([(10, 0), (10, 10), (100, 110)])}
        self.assertEqual(c.score(rows)["closerABtie"], [1, 1, 1])
        self.assertEqual(c.score(rows, (2,))["closerABtie"], [0, 1, 1])
        self.assertEqual(c.offset_control(rows)["A"]["heldOutMaeCm"], 60)

    def test_radii_overlap_and_masks(self):
        test = np.full((140, 300), 5, dtype=np.int16)
        sample, score = c.sample(self.plan, self.rows, test)
        self.assertEqual(score["20"]["overlapExtraCells"], 0)
        self.assertGreater(score["40"]["overlapExtraCells"], 0)
        self.assertEqual(score["20"]["noMarket"]["n"], 8)
        self.assertEqual(sample["20"][615]["AminusGridCm"], 100)
        test[67, 174] = 0
        with self.assertRaises(ValueError):
            c.sample(self.plan, self.rows, test)

    def test_replay_actual_surface(self):
        if not (c.CACHE/"cadiz5.tif").exists():
            self.skipTest("local source cache required")
        self.assertEqual(c.digest(c.CACHE/"cadiz5.tif"), c.TERRAIN)
        got = c.sample(self.plan, self.rows, c.grid())[1]
        self.assertEqual(got["20"]["all"]["maeCm"], [141, 41])
        self.assertEqual(got["20"]["noMarket"]["closerABtie"], [0, 8, 0])
        self.assertEqual(got["20"]["postHocLeaveOneOut"]["B"]["heldOutMaeCm"], 56)
        self.assertEqual(got, json.loads(c.OUTPUT.read_text())["summary"])
