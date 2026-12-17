"""Guard source identity, alternate date ranges and spatial exclusions."""
from html import unescape
import json
import unittest
from xml.etree import ElementTree as ET

import villar as e


class TestVillar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = e.packet()
        cls.result = e.build()

    def test_batch(self):
        self.assertEqual(e.encode(self.result)+"\n",e.OUT.read_text())
        self.assertEqual(self.result["sourcePageChecks"],19)
        self.assertEqual(self.result["draw"]["index"],6)
        self.assertEqual(self.result["draw"]["seed"],"e7dc0c120276d206")
        self.assertEqual(self.result["draw"]["selected"],"Spain: Sa Caleta and its coastal approaches")
        for r in self.data["files"].values():
            if "extractOf" not in r:
                continue
            original = r["extractOf"]
            if original.startswith("water/"):
                parent = json.loads((e.PHASE/"water-inputs.json").read_bytes())["files"][original[6:]]
            else:
                parent = self.data["files"][original]
            self.assertEqual(parent["url"],r["url"])

    def test_age(self):
        for code,mass in [("231710",.60841),("231711",.675308)]:
            row = self.result["dates"][code]
            self.assertEqual(row["hole"],"MAL-CV-2")
            for run in row["runs"]:
                self.assertAlmostEqual(run["printedMass"],mass,delta=.0002)
                self.assertGreaterEqual(run["hpdMass"],.95449)
                self.assertEqual(len(run["hpdCalBP"]),2)
                self.assertLess(run["hpdCalBP"][0][1],row["printedCalBP"][0])
                self.assertGreater(run["extraComponentMass"],.27)
        with self.assertRaises(ValueError):
            e.dates({"assays":self.data["assays"][::-1]})

    def test_crosswalk(self):
        core,g = self.result["core"],self.result["geometry"]
        self.assertEqual(core["objects"]["glass"]["insideOrOnBothBounds"],[True,True,True,False])
        self.assertEqual(core["objects"]["brick"]["insideOrOnBothBounds"],[True,True,False,False])
        self.assertEqual(core["directDatesInE1"],[])
        self.assertEqual((core["association"],self.result["datedBedTie"]),("unknown","unknown"))
        self.assertEqual(g["separationM"],19.57)
        self.assertGreater(g["minGapPxStress"],43)
        self.assertGreater(min(g["catalogueDistanceKm"]),44)
        self.assertEqual(g["vertexAreaM2"],130822)
        self.assertAlmostEqual(e.distance([2,4],[[0,0],[4,0]]),4)
        self.assertAlmostEqual(e.distance([5,0],[[0,0],[4,0]]),1)
        self.assertEqual(self.result["identity"],"not-supported")

    def test_geography(self):
        path = e.ROOT/"spatial/phase2/villar"
        data = json.loads(e.GEO.read_bytes())["features"]
        exported = json.loads((path/"map-handoff.geojson").read_bytes())["features"]
        self.assertEqual(data,exported)
        marks = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        src = {r["id"]:r for r in data}
        self.assertEqual(set(src),{r.get("id") for r in marks})
        self.assertEqual(len(marks),3)
        self.assertEqual(set(src),{"MAL-CV-1","MAL-CV-2","sa-caleta"})
        for i,coords in enumerate(self.result["geometry"]["coreLatLon"],1):
            self.assertEqual(src[f"MAL-CV-{i}"]["geometry"]["coordinates"],coords[::-1])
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
