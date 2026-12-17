from itertools import combinations
import importlib.util
import json
import unittest

import marcellus as m
import marcellus_plate as p
import marcellus_dates as dates


class IslandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = m.build()
        cls.age = json.loads(dates.OUT.read_bytes())

    def test_artifacts_match(self):
        self.assertEqual(self.data, json.loads(m.OUT.read_bytes()))
        self.assertEqual(p.chart(self.data, self.age), (p.OUT/"measures.svg").read_bytes())
        src = json.loads(p.SOURCE.read_bytes())
        p.check_maps(src, dest=p.DEST, points=44, areas=0)
        self.assertEqual({q["id"][1:]: q["geometry"]["coordinates"] for q in src["features"]},
                         {k: v["landRef"] for k, v in self.data["islands"].items()})

    def test_controls_and_sensitivity(self):
        self.assertEqual(len(self.data["tested"]), 41)
        self.assertTrue(set(self.data["tested"]).isdisjoint(self.data["controls"]))
        fits = self.data["canaries"]["within10at185"]
        self.assertEqual(fits["full"], ["Lanzarote"])
        self.assertEqual(fits["high"], ["Gran Canaria"])
        self.assertFalse(fits["survey"])
        self.assertEqual(max(r["span"] for r in self.data["islands"].values()), 98.1154)
        self.assertGreater(self.data["controls"]["Ikaria"]["metresImplied"]["hull"], 280)

    def test_bearings_and_filter(self):
        self.assertEqual(sum(r["pairsExamined"] for r in self.data["positions"].values()), 2142)
        joint = self.data["joint"]["high@185"]
        self.assertEqual(joint["a150-s25-n10"], ["Gran Canaria"])
        self.assertFalse(joint["a150-s40-n10"])
        self.assertFalse(self.data["joint"]["full@185"]["a150-s25-n10"])

    def test_geometry_rejects_bad_input(self):
        for stream in (b"\\x00", m.HEADER.pack(1, 10, 15*256+1, 0, 0, 0, 0, 10, 10, -1, -1)):
            with self.assertRaises(ValueError):
                m.near_islands(stream, {})
        ring = [(2, 10), (2, 9.99), (1, 9), (0, 10), (2, 10)]
        self.assertEqual(max(m.km(m.far_pairs(ring))), max(m.km(list(combinations(ring[:-1], 2)))))

    def test_publication_conflicts_remain_visible(self):
        self.assertEqual(self.age["publishedTable2"]["n"], 322)
        for part in self.age["bySection"].values():
            self.assertEqual(sum(part["counts"].values()), 319)
        self.assertEqual(len(self.age["D-AMS-041796_page_and_age"]), 9)
        self.assertEqual(self.age["bySection"]["6.2.5."]["disagreements"][dates.DUP]["code"],
                         [483, 21, "Terrestrial"])
        self.assertEqual(self.age["screen"]["mixed13"]["thresholds"]["440"]["aboveHalf"], 1)
        self.assertEqual(self.age["screen"]["mixed33"]["thresholds"]["440"]["aboveHalf"], 0)
        early = self.age["earlier"]["granCanariaAtLeast1600BP"]
        self.assertIsNone(early["Beta-510948"]["sameIDinAccepted2024"])
        self.assertLess(early["Beta-510948"]["intcalMassInPrintedRange"]["wholeYear"], .39)
        self.assertGreater(early["Beta-571823"]["intcalMassInPrintedRange"]["continuous"], .95)

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"), "requires read-only spreadsheet runtime")
    def test_all_assay_replay(self):
        self.assertEqual(dates.build(), self.age)


if __name__ == "__main__":
    unittest.main()
