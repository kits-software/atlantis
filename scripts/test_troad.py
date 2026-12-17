"""Verify the comparison without promoting textual clustering to a discovery."""
from html import unescape
import json
import unittest
from xml.etree import ElementTree as ET

import troad as e
import troad_greek as g


class Troad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = e.packet()
        cls.output = e.build()
        cls.panel = json.loads(g.OUT.read_bytes())

    def test_local_replay(self):
        self.assertEqual(self.output,json.loads(e.OUT.read_bytes()))
        self.assertEqual(self.output["identity"],"not-supported")
        self.assertEqual(self.output["borrowing"],"unknown")
        self.assertEqual(self.output["independentAccount"],"not-established")
        self.assertAlmostEqual(self.output["modernReferenceDistanceKm"]["pinar"],8.15,places=2)

    def test_reading_does_not_conflate_sources(self):
        panel = self.panel
        self.assertEqual(panel["strabo"]["2.3.6"]["aristotleStem"],0)
        self.assertEqual(panel["strabo"]["13.1.36"]["aristotleStem"],1)
        self.assertEqual(panel["runCounts"],{"4":155,"5":73,"6":57,"8":37,"12":15})
        self.assertEqual(panel["sharedIliadFormula"]["φιτρων και λαων"],["12.29","21.314"])
        items = [r[3:6] for r in panel["alignedRuns"] if r[0]=="tlg0059.tlg022" and r[1]=="340a"]
        self.assertEqual(items,[["21.308","21.309",7]])
        self.assertEqual(len(panel["afterScreenExactDisappeared"]),8)
        self.assertEqual([x[3] for x in panel["afterScreenExactDisappeared"] if x[3]],[33,8])
        self.assertEqual(sum(panel["afterScreenVariantCounts"].values()),93)
        self.assertEqual(len(panel["freedomWithin100Before"]),7)

    def test_intervals(self):
        self.assertEqual(g.span([(0,2,"P"),(3,10,"I"),(4,5,"P"),(8,9,"I")],"PI"),(6,4,9))
        self.assertIsNone(g.span([(3,4,"P")],"PI"))
        self.assertEqual(g.span([(0,1,"P"),(0,7,"I")],"PI"),(8,0,7))
        self.assertEqual(self.panel["qualifyingEditions"]["PIHMG"],[0,0,1,1,1])
        self.assertEqual(self.panel["spans"]["PIHMG"][0][:2],["tlg0059.tlg004",951])
        self.assertEqual(self.panel["spans"]["PI"][0][-2:],["4.195.1","4.196.1"])
        probes = json.loads(g.DESIGN.read_bytes())["probes"]
        terms = ["θερμον","ψυχρον"]+["δε"]*14+["υδατα"]
        self.assertNotIn("H",{h[2] for h in g.events(terms,probes)})
        self.assertIn("H",{h[2] for h in g.events(terms[0:2]+terms[3:],probes)})

    def test_thermometry(self):
        w = self.output["water"]
        self.assertEqual(w["spreadsC"],{"1787":17.5,"1801":0.0,"1879":0.6})
        self.assertEqual(w["regionalPositiveC"],[59.5,69.5])
        self.assertEqual(w["conditional1815SameAirDeltaC"],[3.125,7.5])
        self.assertIsNone(w["absolute1815C"])
        self.assertEqual(w["ilion"]["August 2002"],{"dry":1,"envelopeC":[0.1,0.5]})
        self.assertEqual(w["ancientTemperatures"],"unknown")
        with self.assertRaises(ValueError):
            e.spread([None,[16,18],None])
        with self.assertRaises(ValueError):
            e.spread([[18,16],[19,19]])

    def test_threshold(self):
        r = self.output["ridge"]
        self.assertEqual(r["cut"]["lowerStressOnly"]["clearanceAboveWaterM"],[13.2,11.2,9.2])
        self.assertEqual(r["nominalDifferenceBP"],150)
        self.assertFalse(r["datedObstruction"] or r["haulwayDemonstrated"])
        with self.assertRaises(ValueError):
            e.canal(dict(self.data["kesik"],horizontalApproachM=0))

    def test_geography(self):
        path = e.ROOT/"spatial/phase2/troad"
        data = json.loads(e.GEO.read_bytes())["features"]
        exported = json.loads((path/"map-handoff.geojson").read_bytes())["features"]
        self.assertEqual(data,exported)
        marks = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        src = {r["id"]:r for r in data}
        self.assertEqual(set(src),{r.get("id") for r in marks})
        self.assertEqual(len(marks),6)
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
