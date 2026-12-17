"""Regression controls against mixing campaign contexts or silently repairing counts."""
from __future__ import annotations

import json
import unittest

import port_evidence as p


class PortControls(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(p.INPUT.read_text())

    def test_hash_bound_replay(self):
        result = p.extract()
        self.assertEqual(result, json.loads(p.OUTPUT.read_text()))
        self.assertIsNone(result["urban"]["bedToWallJoin"])
        self.assertIsNone(result["urban"]["physicalInventoryJoin"])
        self.assertEqual(result["dates"]["pairedRangesOverlappingBroad"], 0)
        rows = result["dates"]["rows"]
        self.assertEqual(len(rows), 10)
        self.assertEqual({row["input"] for row in rows}, {"geom", "basal"})
        for row in rows:
            self.assertLess(row["maxMassStepDifference"], 1e-5)
            if row["input"] == "basal":
                self.assertLess(row["windowMass"]["broad"], 0.000008)
            if row["scenario"] == "legacy04":
                self.assertLess(max(map(abs, row["edgeDiffVsPrinted"])), 4)

    def test_five_part_profile_and_negative_controls(self):
        result = p.fingerprint(self.data)
        self.assertEqual(result["sampleColumns"], 38)
        self.assertEqual([x["pairsMatching"] for x in result["sameLengthWindows"]], [4, 0, 0, 0, 0, 0])
        self.assertEqual(result["printedTotals"], [15, 37, 38, 12, 21])
        self.assertEqual(result["recomputedTotals"], [15, 37, 38, 11, 21])
        self.assertEqual(result["scaledLaterDensities"], result["recomputedTotals"])
        self.assertEqual(result["prefixesUsingPrintedTotals"]["equal"], 23)
        self.assertEqual(result["prefixesUsingSums"], {"equal": 28, "compared": 28, "differences": []})
        self.assertNotEqual(*result["taxonLabelChange"])

    def test_real_disagreement_survives(self):
        self.data["later"]["rows"]["1"][4] = 45.4
        row = p.fingerprint(self.data)["prefixesUsingSums"]
        self.assertEqual(row["differences"], [["1", 4, 45.5, 45.4]])
        self.assertEqual(row["equal"], 27)

    def test_reject_dropped_core_wrong_units_and_boolean_count(self):
        for mutation in ("omit", "grams", "boolean"):
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                data = json.loads(p.INPUT.read_text())
                if mutation == "omit":
                    data["geo97"]["cores"].pop()
                if mutation == "grams":
                    data["later"]["grams"] = 100
                if mutation == "boolean":
                    data["geo97"]["core3"]["countsByRow"]["1"][0] = True
                p.fingerprint(data)

    def test_no_trench_switch_or_inverted_section(self):
        for field in ("figure10", "phaseOrderOldToYoung"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                data = json.loads(p.INPUT.read_text())["urban"]
                trench = data["berdigon"]["trench1"]
                if field == "figure10":
                    trench[field][2] = "BE13/06/II/22/330"
                else:
                    trench[field].reverse()
                p.stratigraphy(data)

    def test_whole_year_window_convention(self):
        windows = p.windows_bp(self.data["dating"])
        self.assertEqual(windows["broad"], (2449, 2650))
        self.assertEqual(windows["earlySixth"], (2525, 2550))
        self.assertEqual(windows["earlySixth"][1], windows["seventh"][0])
        self.data["dating"]["windowBCE"]["broad"].reverse()
        with self.assertRaises(ValueError):
            p.windows_bp(self.data["dating"])

    def test_reject_unregistered_file(self):
        self.data["retained"]["../other.pdf"] = "0"*64
        with self.assertRaises(ValueError):
            p.sources(self.data)
