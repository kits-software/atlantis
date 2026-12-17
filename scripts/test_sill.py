import json
import unittest
from unittest.mock import patch

import numpy as np

import curve98_check as c
import sill_check as s
import sill_map as m


class SillTests(unittest.TestCase):
    def test_scaling_and_coverage(self):
        actual = s.build()
        self.assertEqual(json.loads(json.dumps(actual)), json.loads(s.OUT.read_bytes()))
        logs = actual["section"]["logs"]
        detail = actual["section"]["upperPanel"]["detailLengths"]
        for key in ("A1", "A2"):
            self.assertLess(abs(detail[key]["lengthM"]-logs[key]["reportedLengthM"]), .1)
        self.assertGreater(logs["A4"]["graphicLengthM"]-logs["A4"]["reportedLengthM"], 5)
        self.assertLess(abs(logs["A4"]["toOlderContactM"]-14), .1)
        self.assertEqual(actual["coverage"]["missingDepth"], 12)
        self.assertEqual(len(actual["coverage"]["msInventory"]), 15)
        self.assertEqual([x["distanceM"] for x in actual["wellSymbols"].values()], [54.3, 86.6, 7.2])

    def test_duplicate_or_truncated_layer_fails(self):
        f = {"attributes": {"Id": "p"}}
        for data in [{"features": [f, f]}, {"features": [f], "exceededTransferLimit": True}]:
            with patch.object(s, "decode", return_value=data):
                with self.assertRaises(ValueError):
                    s.table("points")

    def test_figure_and_positions(self):
        m.check_images()
        m.check_maps(m.create(), dest=m.DEST, points=12, areas=2)

    def test_curves_and_repeated_assays(self):
        raw = c.build()
        self.assertEqual(c.encode(raw)+"\n", c.OUT.read_text())
        self.assertEqual(raw["2019Table3"]["unique"], 18)
        self.assertEqual(raw["2019Table3"]["identifiers"]["GX-21823"]["ids"], [27, 44])
        self.assertEqual(raw["fits"]["within2on9"], [c.TARGET])
        self.assertEqual(raw["fits"]["within2on10"], [])
        self.assertEqual(raw["targetDetails"]["B-145203"]["twoSigmaIntersections"][0][0], 2533)
        self.assertEqual(c.intervals(np.arange(.5, 5), np.array([True, True, False, True, True]), 1),
                         [[5., 3.], [2., 0.]])

    def test_curve_copy_cannot_disagree(self):
        with patch.object(c.np, "loadtxt", side_effect=[np.ones((1569, 3)), np.zeros((1569, 3))]):
            with self.assertRaises(ValueError):
                c.load("marine98")


if __name__ == "__main__":
    unittest.main()
