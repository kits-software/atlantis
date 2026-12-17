import copy
import unittest

import samos as s


class SamosChecks(unittest.TestCase):
    def test_inventory(self):
        ig = s.inventory()
        self.assertEqual(ig["stemHits"]["ηροδοτ"], ["ηροδοτοσ"])
        self.assertEqual(ig["stemHits"]["κωλαι"], [])
        self.assertEqual(len(ig["stemHits"]["ελεφαντ"]), 2)
        self.assertEqual(len(ig["otherHyblesiosPatronymics"]), 2)

    def test_disordered_lines(self):
        ab = s.edition(261)
        ab.findall("{*}lb")[30].set("n","30")
        with self.assertRaises(ValueError):
            s.inventory_lines(ab)

    def test_crosswalk(self):
        rows = copy.deepcopy(s.sources()["combs"])
        obj = s.keys(rows)
        self.assertEqual(obj["inWellG"], ["E 89"])
        self.assertEqual(obj["motifConflict"], ["E 62","E 90","E 128"])
        rows[-1][0] = rows[-2][0]
        with self.assertRaises(ValueError):
            s.keys(rows)

    def test_bounds_and_direction(self):
        a,b,c = s.lags(639,638)
        self.assertEqual([x["yearsBeforeFill"] for x in (a,b,c)], [[-2,-1],[8,9],[18,19]])
        with self.assertRaises(ValueError):
            s.lags(638,639)

    def test_archive_replay(self):
        self.assertEqual(s.encode(s.build())+"\n", s.OUT.read_text())
        self.assertIn("quidam putant", s.latins()["Mela, Latin Library extraction 2.85"])
