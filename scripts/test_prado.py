import copy
import json
import unittest

import numpy as np

import prado as p
import prado_ages as a
import prado_figure as fig


class PradoEvidence(unittest.TestCase):
    def test_permutation_with_shift_and_extra_row(self):
        points = np.array([[0.,0.],[1,1],[0,2]])
        other = np.vstack([points[[1,2,0]]+17, [100,100]])
        self.assertEqual(p.best_disagreement(points,other),(24,0.))

    def test_grid_join(self):
        result = p.build()
        self.assertEqual(p.encode(result)+"\n",p.OUT.read_text())
        s = result["survey"]
        for datum in ("ED50","WGS84"):
            self.assertGreater(s[datum]["bestMaximumPairErrorM"],1100)
            self.assertEqual(s[datum]["arrangements"],40320)
        for plan in s["plans"].values():
            self.assertLess(max(plan["later"]["withheldErrorM"]),15)
            self.assertGreater(min(plan["earlier"]["withheldErrorM"]),60)

    def test_reject_unknown_labels(self):
        _,data = p.sources()
        data["dms"][1][0] = 1
        with self.assertRaises(ValueError):
            p.arrays(data)

    def test_layer_and_elevations(self):
        data,_ = p.sources()
        z = p.stratigraphy(data)
        self.assertEqual(z["S2depthsBelow2015HeadM"]["ue209bTextM"],4.42)
        self.assertEqual(z["deeperToUpperMarginsM"],[1.85,2.02])
        self.assertIsNone(z["reportedDirectAge"])
        data["figure5"]["ue209bTextM"] = 1.71
        with self.assertRaises(ValueError):
            p.stratigraphy(data)

    def test_same_level_not_interchangeable(self):
        data,_ = p.sources()
        rows = copy.deepcopy(data["assays"])
        self.assertEqual(a.validate_table(rows)["plantMinusOysterBP"],2660)
        rows[7][2] = [2.4,2.4]
        with self.assertRaises(ValueError):
            a.validate_table(rows)

    def test_calibration_sensitivity(self):
        doc = a.build()
        self.assertEqual(doc,json.loads(a.OUT.read_bytes()))
        oyster = doc["shells"]["87/16"]
        self.assertEqual(oyster["guadiaro"]["labSD"],100)
        self.assertEqual(len(oyster),5)
        for row in oyster.values():
            self.assertGreater(row["years95_45"][0][0],-347)
            self.assertGreater(row["olderThan347Mass"],0)
        self.assertLess(doc["sensitivityOnly"]["misreadAs1SD"]["years95_45"][0][0],-347)
        self.assertIs(doc["eventAgeDetermined"],False)

    def test_figure(self):
        fig.render(check=True)
