"""Keep the Myus inlet, the remote lagoon and the Athenian well distinct."""
import json
from html import unescape
import unittest
from xml.etree import ElementTree as ET

import myous as e


class Water(unittest.TestCase):
    def setUp(self):
        self.data = e.packet()
        self.doc = json.loads(e.OUT.read_bytes())

    def test_signed_rock_margins(self):
        self.assertEqual(e.ceiling(-.5,self.data),[-.05,.85])
        levels = e.sealevel(self.data)
        self.assertEqual(levels["model"][2],[-350,-2.81,-1.10,-2.36,-1.46])
        self.assertTrue(all(max(row[3:])<0 for row in levels["model"]))
        self.data["innerRockM"][0][1] = .45
        with self.assertRaises(ValueError):
            e.ceiling(-.5,self.data)

    def test_non_monotonic_or_unsupported_segments(self):
        self.assertAlmostEqual(e.interpolate([(3,3),(2,2),(1,1),(0,0)],1.2),1.2)
        for points in [[(0,0),(2,2),(1,1),(3,3)],[(0,0),(5,5)],[(5,5),(6,6),(7,7),(8,8)]]:
            with self.assertRaises(ValueError):
                e.interpolate(points,1.2)

    def test_distinct_cores(self):
        contrast = e.measure(self.data)["BafaRawAgeDifferencesNotLocalOffsets"]
        self.assertEqual([x[2] for x in contrast],[1370,300])
        self.assertEqual(self.doc["metres"]["myous-bafa"],13951)
        self.assertFalse(self.doc["controls"]["closureDated"])
        self.data["depths"][3][1] = 9
        with self.assertRaises(ValueError):
            e.measure(self.data)

    def test_homonyms(self):
        refs = self.doc["largeFiles"]["strabo"]["sections"]
        self.assertIn("αφροδιτησ ορμον",refs["16.4.5"]["anchors"])
        self.assertIn("κοπτον",refs["16.4.24"]["anchors"])
        self.assertIn("πολισ μυουσ",refs["14.1.10"]["anchors"])
        self.assertLess(self.doc["metres"]["myous-vici"],25)
        self.assertGreater(self.doc["metres"]["vici-hormos"],1_400_000)

    def test_vertical_locations(self):
        self.assertIn("επανω το μαχιμον",self.doc["Plato"]["032"]["sections"]["112b"]["anchors"])
        self.assertEqual(self.doc["controls"]["bailingContainerCapacityL"],1135)
        self.assertFalse(self.doc["controls"]["waterFailureEstablished"])
        self.data["wells"]["vessels"][0][1] = 9999
        with self.assertRaises(ValueError):
            e.measure(self.data)

    def test_geography(self):
        path = e.ROOT/"spatial/phase2/myous"
        data = json.loads(e.GEO.read_bytes())["features"]
        exported = json.loads((path/"map-handoff.geojson").read_bytes())["features"]
        self.assertEqual(data,exported)
        marks = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        src = {r["id"]:r for r in data}
        self.assertEqual(set(src),{r.get("id") for r in marks})
        self.assertEqual(len(marks),8)
        for mark in marks:
            item = src[mark.get("id")]
            x,y = item["geometry"]["coordinates"]
            props = item["properties"]
            self.assertIn(props["sourceUrl"],{f["url"] for f in self.data["files"].values()})
            self.assertFalse(props["fieldwork_authorized"])
            self.assertEqual(props["sensitivity"],"public")
            url = f"https://www.google.com/maps/search/?api=1&query={y:.6f}%2C{x:.6f}"
            self.assertEqual(props["googleMapsLink"],url)
            self.assertIn(url,unescape(mark.findtext("{*}description")))
            self.assertEqual([round(x,8),round(y,8),0],list(map(float,mark.findtext("{*}Point/{*}coordinates").split(","))))


if __name__=="__main__":
    unittest.main()
