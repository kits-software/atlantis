"""Protect the distinction between water, fill, sample age and loss of access."""
from html import unescape
import json
import unittest
from xml.etree import ElementTree as ET

import wells as e


class TestWells(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=e.packet()
        cls.r=e.build()

    def test_batch(self):
        self.assertEqual(e.encode(self.r)+"\n",e.OUT.read_text())
        self.assertEqual(self.r["anchors"],22)
        self.assertEqual(self.r["identity"],"not-supported")
        self.assertEqual(self.r["wellAssociation"],"unknown")
        for item in self.data["files"].values():
            if "extractOf" in item and "/" not in item["extractOf"]:
                self.assertEqual(item["url"],self.data["files"][item["extractOf"]]["url"])

    def test_tides(self):
        tide=e.tides
        p=tide.events(e.BASE,"petri")
        c=tide.events(e.BASE,"cadiz")
        self.assertEqual((len(p),len(c)),(1411,1410))
        self.assertEqual(p[:4],[(1,270),(370,58),(754,275),(1115,59)])
        self.assertEqual(c[:3],[(372,70),(749,306),(1114,71)])
        self.assertEqual([(t%1440,z) for t,z in p if t//1440==180],[(146,263),(494,86),(876,281),(1245,75)])
        self.assertEqual(c[-1],(364*1440+20*60+42,258))
        elapsed=[v[0] for v in p]
        for minute,expected in [(0,("missing","missing")),(1,("turn","high")),(310,("ebb","low")),
                                (370,("turn","low")),(431,("flood","neither"))]:
            self.assertEqual(tide.classify(p,elapsed,minute),expected)
        summary=self.r["timing"]["stations"]["petri"]
        self.assertEqual([x["onlyEbb"] for x in summary["runs"]],[82,34,0,0])
        for h,n in [("0",4),("3",62),("6",61)]:
            v=summary["clockHours"][h]["phases"]["llena"]
            self.assertEqual(sum(v["phase"].values()),65)
            self.assertEqual(v["phase"]["ebb"],n)
        self.assertEqual(self.r["timing"]["midnightAgreement"],{"match":359,"differ":5,"missing":1})

    def test_models(self):
        d=self.r["dates"]
        self.assertLess(self.r["maxAnnualDifference"],.0001)
        self.assertEqual({(s["offset"],s["sigma"]) for s in d["marineStress"]},{(-216,38),(-270,43),(-23,81)})
        for key in ["IntCal13","IntCal20"]:
            a=d["air"][key]
            self.assertEqual(a["Beta-591064"],a["Beta-540789"])
            self.assertLess(d["orderOnly"][key]["pre347Conditional"],.03)
            self.assertLess(a["UE36"]["pre347"],.001)
        self.assertAlmostEqual(d["air"]["IntCal20"]["UE39"]["pre347"],.014769,places=5)
        self.assertAlmostEqual(d["air"]["IntCal20"]["Beta-591064"]["pre347"],.52252,places=5)
        self.assertAlmostEqual(d["marineStress"][2]["pre347ByLabAge"]["2280"],.1298734,places=6)
        for f,expected in [(0,(2300,15)),(1,(2500,30))]:
            mean,sd=e.ages.mix((2300,15),(2700,30),f,-200,0)
            self.assertAlmostEqual(mean,expected[0])
            self.assertAlmostEqual(sd,expected[1])
        with self.assertRaises(ValueError):
            e.ages.mix((0,0),(0,0),1.01,0,0)

    def test_geography(self):
        path = e.ROOT/"spatial/phase2/wells"
        data = json.loads(e.GEO.read_bytes())["features"]
        exported = json.loads((path/"map-handoff.geojson").read_bytes())["features"]
        self.assertEqual(data,exported)
        marks = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        src = {r["id"]:r for r in data}
        self.assertEqual(set(src),{r.get("id") for r in marks})
        self.assertEqual(len(marks),13)
        for k,r in self.r["relief"].items():
            self.assertEqual(src[k]["geometry"]["coordinates"],e.relief.wgs(*e.relief.xy(*r["pixel"])))
        self.assertEqual(src["ward"]["geometry"]["coordinates"],e.relief.wgs(206150+460/1.5,4047200-942/1.5))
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
