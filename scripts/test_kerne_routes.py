"""The same name, a travel time, and an event are not interchangeable."""
from copy import deepcopy
import json
import unittest
from xml.etree import ElementTree as ET

import kerne_plate as plate
import kerne_routes as geo
import kerne_text as words
from helike_event import encode


class KerneTests(unittest.TestCase):
    def test_points_boundary(self):
        points = json.loads(geo.CONFIG.read_bytes())["points"]
        self.assertEqual(len(geo.points(points)), 8)
        for i, bad in [(0, ""), (1, True), (2, float("nan")), (2, 19), (3, "file:local"), (4, "")]:
            table = deepcopy(points)
            table["mogador"][i] = bad
            with self.assertRaises(ValueError):
                geo.points(table)
        points["lixus"] = points["draa"]
        with self.assertRaises(ValueError):
            geo.points(points)

    def test_apparatus_is_not_a_second_reading_in_the_body(self):
        node = ET.fromstring('<p><milestone unit="section" n="199"/>ab ea V<note>II</note> dierum</p>')
        self.assertEqual(words.sections(node)["199"], "ab ea V dierum")
        with self.assertRaises(ValueError):
            words.check(words.body(node), ["ab ea", "II"])
        with self.assertRaises(ValueError):
            words.check("Kerne. A different island.", ["island", "Kerne"])
        with self.assertRaises(ValueError):
            words.span('NAME="a" text NAME="a" text NAME="b"', "a", "b")

    def test_edition_replay(self):
        result = words.build()
        self.assertEqual(result, json.loads(words.OUT.read_bytes()))
        self.assertIn("II", result["Latin"]["6.199apparatus"])
        self.assertIn("ab ea V dierum", result["Latin"]["6.199"]["anchors"])
        self.assertIn("δυο ημερας", result["Greek"]["Hanno8"]["anchors"])
        self.assertIn("δωδεκα ημερας", result["Greek"]["Hanno10-11"]["anchors"])

    def test_ties_not_decided_by_order(self):
        dist = {("carthage", "gate"): 15, ("gate", "mogador"): 10,
                ("gate", "herne"): 20, ("gate", "arguin"): 30}
        scenarios = {"Skylax": {"outsideStades": 6000, "insideStades": 7000, "outsideKm": [10, 11]}}
        test = geo.compare(dist, "gate", scenarios)["equal"]
        self.assertEqual(test["nearest"], ["herne", "mogador"])
        self.assertEqual(test["leadOverSecondKm"], 0)

    def test_distance_replay(self):
        result = geo.build()
        self.assertEqual(encode(result)+"\n", geo.OUTPUT.read_text())
        self.assertEqual(result["kyrauisMinimumCircuitStades"], 400)
        self.assertEqual(result["accountingOnly"]["Skylax"]["insideStades"], 7000)
        self.assertEqual(result["accountingOnly"]["Skylax"]["outsideStades"], 6000)
        self.assertEqual(len(result["orderInversions"]), 2)
        for row in result["equalVoyageDistanceStress"]:
            self.assertGreater(row["insideKm"], 1400)
            self.assertEqual(row["records"][0]["endpoint"], "herne")
        runs = result["nearestDistanceOnly"]
        self.assertEqual(len(runs), 4)
        for row in runs.values():
            self.assertEqual(row["SkylaxRatio"]["nearest"], ["herne"])
            self.assertAlmostEqual(row["SkylaxRatio"]["referenceKm"], row["equal"]["referenceKm"]*6/7,
                                   delta=0.01)
            self.assertEqual(row["Skylax1"]["nearest"], ["mogador"])
            self.assertGreater(row["Skylax1"]["minGapKm"], 380)
            self.assertEqual(row["Herodotus1"]["nearest"], ["herne"])
        self.assertLess(runs["direct-spartel"]["Skylax2"]["leadOverSecondKm"], 4)
        self.assertLess(result["snap"]["lixus"]["offsetKm"], 10)
        self.assertEqual([r["to"] for r in result["riverChange"] if r["deltaLatitudeDeg"] > 0], ["mogador"])

    def test_modern_extent_and_links(self):
        doc, _, _ = geo.config()
        features = plate.features(doc)
        self.assertEqual(json.loads(plate.SPATIAL.read_bytes()), features)
        plate.check_maps(features)
        self.assertEqual(len(features["features"]), 9)
        for row in features["features"][:-1]:
            x, y = row["geometry"]["coordinates"]
            self.assertEqual(doc["points"][row["id"]][1:3], [y, x])
            self.assertFalse(row["properties"]["fieldwork_authorized"])
        self.assertEqual(features["features"][-1]["properties"]["featureRole"], "image-footprint")


if __name__ == "__main__":
    unittest.main()
