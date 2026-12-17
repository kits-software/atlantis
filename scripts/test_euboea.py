"""Preserve separation of the two texts, geographical subjects and X2 samples."""
import json
from html import unescape
import unittest
from xml.etree import ElementTree as ET

import euboea as e
import euboea_ages as a


class Gulf(unittest.TestCase):
    def setUp(self):
        self.input = e.packet()
        self.doc = json.loads(e.OUT.read_bytes())
        self.ages = json.loads(a.OUT.read_bytes())

    def test_locations(self):
        d = self.doc
        self.assertEqual([r[0] for r in d["Thucydides"]["atalantStem"]],["2.32.1","2.100.3","3.89.3","5.18.7"])
        self.assertEqual(d["Thucydides"]["atlanStem"],[])
        self.assertEqual([r["atalantStem"] for r in d["Plato"].values()],[[],[]])
        self.assertIn(["25d","ατλαντισ"],d["Plato"]["031"]["atlanStem"])
        self.assertIn("3.89.2",d["Thucydides"]["sections"])
        self.assertFalse(d["demonstratedTransmission"])

    def test_manuscripts(self):
        readings = e.folios(self.input)
        self.assertEqual([r["cityInManualReading"] for r in readings],[False,True])
        self.assertTrue(all(r["nameNotAtlantis"] for r in readings))
        self.input["leaf"][1][3] = self.input["leaf"][0][3]
        with self.assertRaises(ValueError):
            e.folios(self.input)

    def test_markers(self):
        X = self.input["stratigraphy"]
        result = e.section(X)
        self.assertEqual(result["markChainageM"],[8.3,114.4])
        self.assertEqual(result["approxDistanceM"],106.1)
        self.assertFalse(result["TtoB1SameVerticalExposureDemonstrated"])
        self.assertEqual(result["earliestAminus426IfSecure"],426)
        X["newer"]["sampleTriangleX"][1] = -1
        with self.assertRaises(ValueError):
            e.section(X)

    def test_direction(self):
        shell = self.ages["T"]
        self.assertEqual(self.ages["event426"]["centralDeltaRIfRaw"],-388)
        self.assertEqual(self.ages["simpleSubtractionBce"],[580,420])
        for item in shell.values():
            values = list(item["formedByEndOfSignedYear"].values())
            self.assertEqual(values,sorted(values))
        self.assertLess(shell["raw"]["formedByEndOfSignedYear"]["-426"],.0001)
        self.assertLess(shell["noti"]["formedByEndOfSignedYear"]["-426"],.01)
        self.assertGreater(shell["undo320"]["formedByEndOfSignedYear"]["-426"],.3)
        self.assertEqual(len(self.ages["B1"]["signed95_45"]),2)

    def test_same_exposure(self):
        shells = self.input["alope"][:-1]
        coin = self.input["alope"][-1]
        shared = [r for r in shells if r[1]==coin[1]]
        self.assertEqual(len(shared),2)
        self.assertEqual(coin[2]-max(row[3] for row in shared)-1,1101)
        self.assertTrue(all(row[2]!=2450 for row in self.input["distinct"]))

    def test_geography(self):
        path = e.ROOT/"spatial/phase2/euboea"
        data = json.loads(e.PLACES.read_bytes())["features"]
        exported = json.loads((path/"map-handoff.geojson").read_bytes())["features"]
        self.assertEqual(data,exported)
        marks = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        src = {r["id"]:r for r in data}
        self.assertEqual(set(src),{r.get("id") for r in marks})
        self.assertEqual(len(marks),5)
        for mark in marks:
            item = src[mark.get("id")]
            x,y = item["geometry"]["coordinates"]
            props = item["properties"]
            self.assertEqual(props["sourceUrl"],"https://topostext.org/place/"+mark.get("id"))
            self.assertFalse(props["fieldwork_authorized"])
            self.assertEqual(props["sensitivity"],"public")
            url = f"https://www.google.com/maps/search/?api=1&query={y:.6f}%2C{x:.6f}"
            self.assertEqual(props["googleMapsLink"],url)
            self.assertIn(url,unescape(mark.findtext("{*}description")))
            self.assertEqual([x,y,0],list(map(float,mark.findtext("{*}Point/{*}coordinates").split(","))))


if __name__=="__main__":
    unittest.main()
