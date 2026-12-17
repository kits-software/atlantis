import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

import hinojos_relief as h
from hinojos_aerial import build as aerial, OUT as AERIAL, HANDOFF, step_scores
from hinojos_shape_controls import build as shapes, connected, controls, OUT as SHAPES


class TestRelief(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = json.loads(h.PROTOCOL.read_text())

    def test_hash_rejects_drift(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "changed"
            path.touch()
            with self.assertRaises(ValueError):
                h.verify(path, h.SEAL)

    def test_coordinate_bounds_and_rotation(self):
        points = h.locators(self.cfg)
        box = h.box_corners(self.cfg)
        self.assertAlmostEqual(points["2011"][0], box[0][0])
        self.assertEqual(len(set(h.sensitivity_points(self.cfg, points["2004"]))), 221)
        self.assertAlmostEqual(h.distance_to_polygon(points["2011"], box), 0, places=12)
        self.assertAlmostEqual(h.distance_to_polygon((1, 3), [(0, 0), (1, 1), (2, 0), (1, -1)]), 2)
        with self.assertRaises(ValueError):
            h.dms((36, 57, 60))

    def test_terrain_window_and_nodata(self):
        surface = h.Surface(np.ones((100, 100)), (-250, 5, 0, 250, 0, -5))
        self.assertIsNone(h.screen(surface, (245, 245), self.cfg))
        window = surface.subset((0, 0))
        result = h.measure(window, 0, self.cfg)
        self.assertEqual(result["n"], [1008, 192, 192, 336, 336])
        self.assertEqual(result["sideContrasts"], [0] * 4)
        surface.z[30:70, 75:85] = np.nan
        self.assertIsNone(h.measure(surface.subset((0, 0)), 0, self.cfg))
        with self.assertRaises(ValueError):
            h.Surface(np.ones((10, 10)), (0, 5, 1, 0, 0, -5))

    def test_shape_does_not_follow_from_four_sides(self):
        tests = controls(self.cfg)
        for key in ("flat", "straightStep"):
            self.assertEqual(tests[key][1], 0)
        for key in ("rectangle", "ellipse", "smoothGaussian", "openEndedRidge"):
            self.assertGreater(tests[key][1], 0)

    def test_connectivity_and_right_censoring(self):
        layer = h.Surface(np.eye(7), (0, 5, 0, 35, 0, -5))
        self.assertEqual(len(connected(layer, (17, 17), .5, 4)), 1)
        with self.assertRaisesRegex(ValueError, "truncated"):
            connected(layer, (17, 17), .5, 8)
        with self.assertRaisesRegex(ValueError, "Seed"):
            connected(layer, (-1, 17), .5, 4)

    def test_optical_shape_comparison_controls(self):
        y, x = np.ogrid[-199.5:200:1, -199.5:200:1]
        rect = ((np.abs(x) < 115) & (np.abs(y) < 70)).astype(float)
        step = step_scores(np.stack([rect, 1 - rect]), (200, 200),
                           {"angleStep": 10, "bandWidthsFraction": [.1]})["0.1"]
        self.assertEqual(step["rectangle"], [1, 0, [1, -1]])
        self.assertLess(step["ellipseSameAxes"][0], 1)

    def test_mapped_and_archived_sources(self):
        cross = json.loads((h.PHASE / "hinojos-survey-crosswalk.json").read_text())
        self.assertEqual(len(set(cross["cartography"]["labels"])), 15)
        self.assertEqual([x[1] for x in cross["profiles2009"]["electrical"]], ["R-8", "C-1", "A-4"])
        for src in [*cross["annualReports"], cross["profiles2009"], cross["locators"][1], cross["s2Record"]]:
            h.verify(h.ROOT / src["cache"], src["sha256"])

    def test_exact_replays_and_limits(self):
        result = h.report()
        self.assertEqual(result, json.loads(h.OUTPUT.read_text()))
        self.assertEqual(result["quality"]["api"]["finite"], 250000)
        self.assertEqual(result["quality"]["api"]["roundedEqualToNearestWcs"], 250000)
        self.assertEqual(sum(r[-1] for r in result["geometry"]["distances"]), 1)
        alternate = result["geometry"]["secondOutline"]
        row = alternate["coreToAlternateCenterM"]["WGS84_claim_WGS84_S2"]
        lo, hi = alternate["anyRotationEdgeRadiiM"]
        self.assertTrue(row[1] > hi > row[2] > lo > row[3])
        for branch in result["tests"].values():
            for model, tests in branch.items():
                self.assertEqual(tests["box"]["anglesMeasured"], 221 * 18)
                self.assertEqual(tests["2011"]["controls"]["usable"], 24)
                self.assertEqual(tests["2004"]["screen"]["anglesAtThreshold"], 0)
                self.assertEqual(tests["2011"]["screen"]["anglesAtThreshold"] > 0, model == "WGS84")
        self.assertEqual(shapes(), json.loads(SHAPES.read_text()))
        comparisons, spatial = aerial()
        self.assertEqual(comparisons, json.loads(AERIAL.read_text()))
        self.assertEqual(spatial, json.loads(HANDOFF.read_text()))
        actual = json.loads((h.ROOT / "spatial/phase2/hinojos-relief/map-handoff.geojson").read_text())
        self.assertEqual(len(actual["features"]), 11)
        manifest = json.loads((h.ROOT / "spatial/phase2/hinojos-relief/map-handoff.manifest.json").read_text())
        for src, dst, row in zip(spatial["features"], actual["features"], manifest["features"], strict=True):
            self.assertEqual(row["sensitivity"], src["properties"]["sensitivity"])
            self.assertEqual(row["geometry"], dst["geometry"])
            self.assertEqual(row["googleMapsLink"], dst["properties"]["googleMapsLink"])
            self.assertEqual(src["geometry"], dst["geometry"])
            self.assertEqual(src["id"], dst["id"])
            self.assertTrue(dst["properties"]["googleMapsLink"].startswith("https://www.google.com/maps/"))


if __name__ == "__main__":
    unittest.main()
