"""Adversarial checks on attribution, order, rates and observation opportunities."""
import copy
import json
import unittest

import gades_evidence as g


class Gades(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(g.INPUT.read_text())
        self.val = self.data["val18"]
        self.three = self.data["core3"]

    def test_table_keys_and_missingness(self):
        early = g.catalogue(" 1 24,9 Pottery\n15 35,80 Pottery", 2)
        late = g.catalogue("1 24,90 Cerámica\n15 35,80 Cerámica\n12 35,8 Hueso\n57 45 Cerámica", 4)
        match = g.compare(early, late, self.val)
        self.assertEqual(match["matched"], 2)
        self.assertEqual(match["boneDepthHits"], [])
        late[12] = (4044, "Bone")
        hit = g.compare(early, late, self.val)
        self.assertEqual(hit["boneDepthHits"], [12])
        self.assertIsNone(hit["assayToInventoryId"])
        late[15] = (3580, "Bone")
        with self.assertRaises(ValueError):
            g.compare(early, late, self.val)

    def test_fail_incomplete_duplicate_and_wrong_material(self):
        for text in ["1 25 Hueso", "1 25 Hueso\n1 25 Hueso", "1 25 Hueso\n2 25 Rock"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                g.catalogue(text, 2)

    def test_core_local_constraints(self):
        logged = g.stratigraphy(self.val, self.three)
        self.assertEqual(logged["seedBelowCCm"], 28)
        self.assertEqual(logged["core3FGradeCm"], [1800, 2100])
        self.assertEqual(logged["literalGrapeProseBelowEndCm"], 37)
        self.assertIsNone(logged["correlatedBeds"])
        self.three["assay"] = "Beta-509383"
        with self.assertRaises(ValueError):
            g.stratigraphy(self.val, self.three)

    def test_mixed_depth_or_sample_swap(self):
        for idx, value in [(0, "Beta-509384"), (1, 2048), (2, 2428), (5, "bone")]:
            altered = copy.deepcopy(self.val)
            altered["rows"][0][idx] = value
            with self.subTest(idx=idx), self.assertRaises(ValueError):
                g.stratigraphy(altered, self.three)
        self.val["unitsCm"]["C"][1] = 2450
        with self.assertRaises(ValueError):
            g.stratigraphy(self.val, self.three)

    def test_estimates_not_measurements(self):
        out = g.rates(self.val, self.data["assays"])
        self.assertEqual(out["printedRounded"], [65, 10, 79, 12])
        self.assertAlmostEqual(out["changedEndMmPerYear"], 45.4438)
        self.assertAlmostEqual(out["omitFigurineGrapeToSeed"], 23.8832)
        self.assertTrue(-400 < out["linearAtFigurineSignedYear"] < 200)
        with self.assertRaises(ValueError):
            g.slope(11520, 153.5, 200)
        self.val["rates"][0][1] = 76
        with self.assertRaises(ValueError):
            g.rates(self.val, self.data["assays"])

    def test_real_opportunities(self):
        audit = json.loads((g.PHASE/"gades-audit.json").read_text())
        results = {r["claimId"]: r for r in audit["claimResults"]}
        self.assertEqual(results["inventory"]["originFamilyCount"], 1)
        for key, state, strength in [("bone-link", "supported", "weak"), ("passage", "unknown", "not-testable")]:
            row = results[key]
            self.assertEqual((row["declaredState"], row["silenceStrength"]), (state, strength))
            self.assertFalse(row["silenceDiagnostics"]["contrast"]["discriminates"])
        self.assertEqual(results["event"]["declaredState"], "unknown")
        self.assertEqual(results["identity"]["declaredState"], "not-supported")
