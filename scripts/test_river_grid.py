from copy import deepcopy
import json
import unittest

import river_grid as grid
import river_plate as plate


class RiverGridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = grid.build()
        cls.src = json.loads(plate.SOURCE.read_bytes())
        cls.hydro = json.loads((grid.PHASE/"river-hydro.json").read_bytes())

    def test_from_edition_to_handoff(self):
        self.assertEqual(self.data, json.loads(grid.OUT.read_bytes()))
        plate.check_maps(self.src, dest=plate.SPATIAL, points=8, areas=0)
        self.assertEqual(plate.draw(self.data, self.src, self.hydro), (plate.OUT/"comparison.svg").read_bytes())

    def test_caption_is_selective(self):
        scan = self.data["caption"]
        self.assertIn("Ἰάρζειθα", scan["anchors"])
        self.assertEqual(scan["hits"], [])
        self.assertEqual(scan["riverWord"], [])
        html = (grid.CACHE/"ar-book8.html").read_text()
        self.assertEqual(grid.caption(html.replace("Γαράμη", "Γαράμη Νίας"))["hits"], ["Νίας"])
        with self.assertRaises(ValueError):
            grid.caption(html.replace("Γαράμη", "other"))

    def test_cross_chapter_control(self):
        self.assertEqual(len(self.data["rows"]), 47)
        for key, n, pairs in (("comparison", 45, 903), ("noCrossChapterWindows", 43, 823)):
            run = self.data[key]
            self.assertEqual((run["windows"], run["nonOverlappingPairs"]), (n, pairs))
            self.assertEqual(len(run["constantLongitudeShift"]), 9)
            self.assertEqual(len(run["noWorseBoth"]), 6)
            self.assertEqual(run["exactTranslations"], [])
            self.assertEqual(run["rcrStarts"], ["L4", "L8", "L20"])
            self.assertEqual(run["namedPair"]["dx"], [210]*3)
            self.assertEqual(run["namedPair"]["dy"], [-560, -570, -590])
            self.assertEqual([len(s) for s in run["fits"].values()], [1, 2, 3])
            self.assertIn("L4/L8", run["fits"]["x30y30"])
            self.assertEqual(run["fits"], self.data["comparison"]["fits"])

    def test_reject_displaced_labels_and_units(self):
        rows = deepcopy(self.data["rows"])
        rows[31]["feature"] = "Another river mouth"
        with self.assertRaises(ValueError):
            grid.compare(rows)
        page = (grid.ATLAS/"ptolemy.html").read_text()
        with self.assertRaises(ValueError):
            grid.extract(page.replace("6°40'", "6°80'"))

    def test_map_cannot_silently_change(self):
        self.assertEqual(self.data["modern"]["northToSouth"], ["massa", "noun", "draa"])
        self.assertEqual(self.data["modern"]["straightKm"], [126.03, 85.76])
        inputs = json.loads((grid.PHASE/"river-hydro-inputs.json").read_bytes())
        coords = {item["id"]: item["geometry"]["coordinates"] for item in self.src["features"]}
        for k, item in inputs["locators"].items():
            if "longitudeLatitude" in item:
                self.assertEqual(coords[k], item["longitudeLatitude"])
        modified = deepcopy(self.hydro)
        modified["levels"]["08"]["fakoSummit"]["inOpenNigerBasin"] = True
        with self.assertRaises(ValueError):
            plate.draw(self.data, self.src, modified)


if __name__ == "__main__":
    unittest.main()
