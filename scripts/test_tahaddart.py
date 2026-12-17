"""Regression tests for material age, blanks, normalization and source identity."""
import json
import unittest

import tahaddart as t
import tahaddart_ages as a


class Tahaddart(unittest.TestCase):
    def setUp(self):
        self.data = t.packet()
        self.samples = json.loads(t.ASSAYS.read_bytes())
        self.check = json.loads(t.OUT.read_bytes())
        self.ages = json.loads(a.OUT.read_bytes())

    def test_duplicates_and_exclusions(self):
        self.assertEqual([r[2] for r in t.dates(self.samples)],[214,225,251,264])
        self.assertEqual([r[2] for r in self.samples["rows"] if r[8] and r[9]],[261])
        self.samples["rows"][3][1] = self.samples["rows"][2][1]
        with self.assertRaises(ValueError):
            t.dates(self.samples)

    def test_growth_does_not_bound_latest_burial(self):
        pair = [r[7] for r in t.dates(self.samples)]
        self.assertIsNone(a.compare(pair))
        self.assertEqual(a.compare(self.ages["envelopes"]),[2983,2933])
        self.assertLess(pair[0][0],3073)
        self.assertLess(2400,pair[0][1])
        west = json.loads(t.WEST.read_bytes())["tahaddartKouass"]["events"][1]
        self.assertIsNone(west["synchronizesWithKouassUrbanism"])
        self.assertEqual(west["shellEnvelopeBce"][-1],2554-1949)
        self.assertNotIn("youngestPossibleLimitBeforeEarliestKouassUrbanismYearsApprox",west)

    def test_reservoir_sensitivity(self):
        cases = self.ages["scenarios"]
        masses = [cases[k]["byDepth"]["214"]["olderThanCalBPMass"] for k in ("paper","modern","stress")]
        self.assertLess(masses[0]["3073"],.00001)
        self.assertTrue(.03<masses[1]["3073"]<.04)
        self.assertGreater(masses[2]["3073"],.5)
        for group in masses:
            self.assertLess(group["3150"],group["3073"])
        self.assertEqual(self.ages["oldest214MinusYoungestSpanishComparisonBP"],-213)
        same = self.ages["SpainMarine20ZeroSensitivity"]
        self.assertIsNone(a.compare([[r["hpdEdgesCalBP"][-1][1],r["hpdEdgesCalBP"][0][0]]
                                     for r in same.values()]))

    def test_missing_is_not_zero(self):
        rows = [[0,20,1,1],[1,None,None,None],[2,100,1,0]]
        band = t.band(rows,0,2)
        self.assertEqual((band["medianPct"],band["ratios"]),(60,1))
        self.assertIsNone(t.band(rows,1,1)["medianPct"])
        with self.assertRaises(ValueError):
            t.band(rows,1,3)
        full = self.check["profiles"][1]
        self.assertEqual((full["missingSand"],full["measuredSand"],full["above70"]),(25,36,14))
        self.assertEqual(self.check["core5"]["missingN"],43)
        self.assertEqual(self.check["reversedPrintedLimits"],["SacA 54457"])

    def test_local_not_global_shift(self):
        traces = self.check["lags"]
        for k,offsets in (("Zr",[0,-25,0,0]),("Rb",[0,-25,1,1])):
            self.assertEqual([row["best"]["lag_cm"] for row in traces[k]],offsets)
            self.assertIsNone(traces[k][1]["zero_shift"]["r"])

    def test_units_and_figure(self):
        result = self.check["fauna"]
        self.assertEqual(result["positiveBenthicAndPlanktonic"],{"1":[21,22],"4":[30,27],"5":[7,7]})
        self.assertLess(max(v for _,v in result["absPixelErrorCorrected"]),1)
        self.assertGreater(result["minAbsPixelErrorAQ"],120)
        self.assertAlmostEqual(result["core1"]["210"][5],58/.125/8.38,places=3)

    def test_sequence_and_missing_mass(self):
        offsets = t.witnesses()["startTokens0"]
        self.assertEqual(offsets,sorted(set(offsets)))
        self.assertEqual(len(offsets),12)
        self.assertEqual(self.data["reportedCharcoal"][1],["FC1 US 6a",595,411,53.2])
        self.assertTrue(all(0<row[-1]<95 for row in self.data["reportedCharcoal"]))


if __name__=="__main__":
    unittest.main()
