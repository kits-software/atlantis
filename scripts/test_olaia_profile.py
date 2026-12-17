import copy
import json
import unittest

import olaia_profile as p


class NorthernApproach(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = p.build()

    def test_exact_replay(self):
        self.assertEqual(p.encode(self.doc)+"\n",p.BASE.read_text())
        self.assertIsNone(self.doc["grid"]["assayToSquare"])
        self.assertIsNone(self.doc["grid"]["profileToCore"])

    def test_not_a_survey(self):
        for run in self.doc["distance"].values():
            self.assertTrue(run["06-edge"]["overlap"])
            self.assertTrue(run["06-04"]["overlap"])
            self.assertFalse(run["01-02"]["overlap"])
        self.assertFalse(self.doc["distance"]["4"]["03-02"]["overlap"])
        self.assertTrue(self.doc["distance"]["8"]["03-02"]["overlap"])
        with self.assertRaises(ValueError):
            p.interval(22,[1,1,100],4)

    def test_shells_and_inversions(self):
        depth = self.doc["depth"]
        self.assertEqual(depth["inBand06"],[])
        self.assertEqual(depth["cores06"]["174242"]["distanceBelow3m"],1.3)
        self.assertEqual([row["pair"] for row in depth["conventionalAgeChecks"]
                          if row["conventionalDifference"]>0],[[174236,174237]])
        self.assertEqual(depth["directNorthernBeachDate"],"unknown")
        broken = copy.deepcopy(p.AGES)
        broken[0][4] = [[2170,2350]]
        with self.assertRaises(ValueError):
            p.chronology(broken,p.READINGS["north"])

    def test_square_alone_is_not_a_join(self):
        grid = self.doc["grid"]
        self.assertEqual((grid["drawings"],grid["gridKeys"]),(47,12))
        self.assertEqual(grid["rightControls"],[159,161])
        self.assertEqual(grid["teethInProfileSquare"],[[156,"F1862"]])
        self.assertEqual(grid["labelTests"]["7.4"]["sameSquare"],[166])
        self.assertTrue(all(not t["sameLabel"] for t in grid["labelTests"].values()))
        self.assertEqual(len(grid["allPossibleTeeth"]),7)

    def test_positive_join_and_corrupt_key(self):
        inventory = json.loads(p.INPUT.read_bytes())["inventory"]
        pots = copy.deepcopy(p.POTS)
        pots[0][2:] = [1,16,2]
        self.assertEqual(p.grid(inventory,pots)["labelTests"]["7.3"]["sameLabel"],[156])
        pots[0] = pots[1]
        with self.assertRaises(ValueError):
            p.grid(inventory,pots)


if __name__=="__main__":
    unittest.main()
