"""Pin competing ancient readings and the published model's inclusion boundary."""
from copy import deepcopy
import json
import unittest

import atlas_grid as grid
import atlas_clues as plate
import atlas_sources as ages
from helike_event import encode


class AtlasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = grid.build()

    def test_grid_is_not_wgs84(self):
        for bad in ([2, 60, 3, 0], [1, 0, 0, -1], [1, 0, False, 0], [-4, 0, 5, 0], [5, 1, 2]):
            with self.assertRaises(ValueError):
                grid.decode_position(bad)
        self.assertAlmostEqual(grid.arc((0, 0), (0, 1)), 500)
        self.assertEqual(grid.arc((5, 17), (5, 17)), 0)
        self.assertAlmostEqual(grid.arc((0, 5), (0, 0)), 2500)

    def test_alternate_readings_cannot_silently_change(self):
        meta = json.loads(grid.CONFIG.read_bytes())
        page = (grid.CACHE/"ptolemy.html").read_text()
        for row, col, value in [(0, 3, 7), (1, 6, 31), (11, 2, "Autolala")]:
            altered = deepcopy(meta["positions"])
            altered[row][col] = value
            with self.assertRaises(ValueError):
                grid.verify_rows(altered, page)
        with self.assertRaises(ValueError):
            grid.verify_rows(meta["positions"][:-1], page)

    def test_replay_and_path_choice(self):
        self.assertEqual(grid.OUT.read_text(), encode(self.data)+"\n")
        rows = self.data["reproduction"]
        self.assertEqual([round(x["stades"]) for x in rows["chariotVariants"]], [3337, 3454, 3955, 4032])
        self.assertEqual([round(r[-1]) for r in rows["controls"]], [6287, 5820, 1875, 5113])
        self.assertEqual(round(rows["gadesAlternative"]), 6412)
        self.assertEqual(plate.plot(self.data), (plate.FOLDER/"clues.svg").read_text())
        plate.verify_handoff()

    def test_denominator_and_control_recovery(self):
        self.assertNotIn("L94", self.data["tested"])
        self.assertEqual(len(set(self.data["tested"])), 9)
        count = 0
        for key, screen in self.data["screen"].items():
            self.assertEqual(screen["trials"][1]["nearOthers"], ["M69", "L95"])
            self.assertEqual(screen["trials"][1]["shortest"], 8270.88)
            self.assertEqual(screen["minimumAddedStadesOnBothRadiiGreaterAtlas"], 1770.88)
            self.assertEqual(screen["withoutAtlas"]["L23"]["5"]["1300"],
                             ["L99", "L100", "L101"] if key == "one" else ["L100"])
            self.assertFalse(any(screen["jointUnion"].values()))
            for trial in screen["trials"]:
                self.assertFalse(trial["latitudeMaxFit"])
                for day in trial["days"].values():
                    count += len(day["survivesBySpeed"])
                    self.assertFalse(any(day["survivesBySpeed"].values()))
        self.assertEqual(count, 160)

    def test_model_input_boundary(self):
        book = json.loads(ages.OUT.read_bytes())
        tables = ages.pages("soares-2025.pdf", 13, 13)
        snippet = ages.pages("santana-si.pdf", 53, 53).split("6.2.1.")[1].split("6.2.2.")[0]
        self.assertEqual(ages.reconcile(book["reported"], snippet, tables), book["lobosVsTable6"])
        self.assertEqual(len(book["reported"]), 17)
        with self.assertRaises(ValueError):
            ages.reconcile(book["reported"], snippet.replace("-201.9", "201.9"), tables)
        with self.assertRaises(ValueError):
            ages.reconcile(book["reported"], snippet.replace("Beta-510608", "Beta-510610"), tables)
        book["reported"]["Beta-510610"][7] = 1
        with self.assertRaises(ValueError):
            ages.reconcile(book["reported"], snippet, tables)

    def test_change_landmark_separately_from_radius(self):
        for variant, screen in self.data["screen"].items():
            trial = screen["trials"][1]
            self.assertAlmostEqual(trial["triangleLowerBound"]-6500, 229.5, places=1)
            self.assertLess(screen["trials"][5]["triangleLowerBound"], 6500)
            for key, rows in screen["inlandMaxCape"].items():
                self.assertFalse(rows["fixed2"]["radialFit"])
                self.assertFalse(rows["moving1"]["radialFit"])
                expected = {"L100", "L101", "L99"} if variant == "one" else {"L100"}
                self.assertEqual(set(rows["moving2"]["radialFit"]), set() if key == "M44" else expected)
            self.assertAlmostEqual(screen["inlandMaxCape"]["L26"]["moving2"]["radius"], 10658.79)


if __name__ == "__main__":
    unittest.main()
