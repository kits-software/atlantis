"""Keep PSM aliases, sample ages and geographic scope independent."""
from html import unescape
import json
import unittest
from xml.etree import ElementTree as ET

import guadalete as e


class TestGuadalete(unittest.TestCase):
    def setUp(self):
        self.data = e.packet()

    def test_materials(self):
        v = e.compare(self.data)
        self.assertEqual(len(v["shift"]),15)
        self.assertEqual(v["unchanged"],["PSM109_4"])
        self.assertEqual((v["shellCount"],v["shiftedShells"],v["shiftedOther"]),(10,10,5))
        self.assertEqual(v["unmatched"],["PSM104_C3","PSM105_3","PSM105_4","PSM105_5"])
        self.assertEqual(v["bySample"]["PSM107_1"]["depthDabrioLario"],[28.8,28.2])

    def test_missing_and_duplicate(self):
        self.data["rows"][2][0]=self.data["rows"][0][0]
        with self.assertRaises(ValueError):
            e.records(self.data)
        self.data["rows"].pop()
        with self.assertRaises(ValueError):
            e.records(self.data)

    def test_disagreeing_tables(self):
        a,b,c = (e.pdf(e.BASE/file,p) for file,p in
                 [("thesis-pages.pdf",1),("dabrio-clip.pdf",3),("lario.pdf",3)])
        for wrong in [a.replace("2985","2986"),a.replace("GX-21805","GX-21804")]:
            with self.assertRaises(ValueError):
                e.compare(self.data,wrong,b,c)

    def test_calibration(self):
        doc = e.build(self.data)
        self.assertEqual(json.loads(e.encode(doc)),json.loads(e.OUT.read_bytes()))
        for v in doc["calibration"]["mapReplay"].values():
            self.assertLessEqual(max(map(abs,v["differences"]["database"])),2)
            self.assertGreater(v["differences"]["raw"][0],900)
        self.assertTrue(all(v["result"]["before347BCE"]>.99
                            for v in doc["calibration"]["rawSensitivity"].values()))
        self.assertLess(doc["calibration"]["mapReplay"]["PSM108_6"]["diagnostics"]["database"]["before347BCE"],.01)
        self.assertIs(doc["passageLossDated"],False)
        self.assertIs(doc["exactPreprocessingKnown"],False)

    def test_contact_and_reversal(self):
        self.assertEqual(e.geography(self.data)["PSM107-PSM109"],0)
        self.assertEqual(e.abridged_checks(self.data)["publishedGapYears"],[27,34])
        self.data["S1"].reverse()
        with self.assertRaises(ValueError):
            e.abridged_checks(self.data)

    def test_geography(self):
        path = e.ROOT/"spatial/phase2/guadalete"
        data = json.loads(e.GEO.read_bytes())["features"]
        exported = json.loads((path/"map-handoff.geojson").read_bytes())["features"]
        self.assertEqual(data,exported)
        marks = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        src = {r["id"]:r for r in data}
        self.assertEqual(set(src),{r.get("id") for r in marks})
        self.assertEqual(len(marks),14)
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
