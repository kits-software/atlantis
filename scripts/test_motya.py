"""Exercise the inconsistent depths, map calibration, assay selection and source checks."""
import copy
from html import unescape
import json
import unittest
from xml.etree import ElementTree as ET

import motya as m


class Passage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = m.packet()
        cls.output = m.build()

    def test_replay(self):
        self.assertEqual(self.output,json.loads(m.OUT.read_bytes()))
        self.assertFalse(self.output["eventIdentified"])
        self.assertEqual(self.output["datedHarbourLoss"],"unknown")
        self.assertEqual(self.output["draw"]["selected"],"Morocco: Thamusida and the Sebou")

    def test_lab_and_prose(self):
        rates = self.output["rates"]
        self.assertEqual([k for k,r in rates.items() if not r["withinSample"]],["2"])
        self.assertEqual(rates["2"]["nominalCm"],73.875)
        self.assertEqual(rates["2"]["boundaries"][0]["fromRate"],3920)
        self.assertEqual(rates["10"]["proseImpliedCm"],42.951)
        self.assertFalse(rates["8"]["retainedInClustering"] or rates["12"]["retainedInClustering"])
        bad = copy.deepcopy(self.data["fossil"])
        bad["samples"][1][4] = 100
        with self.assertRaises(ValueError):
            m.rates(bad)

    def test_clock(self):
        self.assertLess(self.output["maxAnnualGridDrift"],.0001)
        self.assertEqual(self.output["offsetCheck"]["difference"],-88.03)
        samples = self.output["conditionalAges"]
        self.assertEqual(set(samples["OZE739"]),{"plantOnly"})
        self.assertLess(samples["OZE612"]["upperStress"]["older397"],.15)
        self.assertGreater(samples["OZE612"]["lowerStress"]["older397"],.99)
        for code in ("OZE611","OZE609"):
            self.assertTrue(all(row["qCalBP"][2]<1600 for row in samples[code].values()))
            self.assertTrue(all(row["older347"]<.0001 for row in samples[code].values()))

    def test_as_printed(self):
        results = self.output["waterways"]
        for key in ["east","west"]:
            self.assertEqual(results["profiles"][key]["matchingColumns0"],[3])
        self.assertEqual(results["profiles"]["east"]["printedMinusArithmetic"],40)
        self.assertFalse(results["profiles"]["east"]["printedInputPresent"])
        self.assertFalse(results["surveyDatumMatched"] or results["navigableRouteIdentified"])
        self.assertEqual(results["roadHeightRelativeToHypotheticalWaterCm"]["65"],[50,35,15,5])
        self.assertEqual(results["trenchDepthCm"],[96,81,71])

    def test_map(self):
        fit = self.output["mapCheck"]
        self.assertEqual(fit["BANtoSouthernCoreM"],501)
        self.assertEqual(fit["readings"]["PB1"]["differenceM"],21980)
        self.assertLessEqual(max(row["differenceM"] for key,row in fit["readings"].items() if key!="PB1"),120)
        dx,dy = fit["PS3MinusTownMetres"]
        self.assertGreater(dx,4500)
        self.assertLess(dy,0)
        rows = list(self.output["satellite"].values())
        self.assertEqual([r["waterCentres"] for r in rows],[6,12,12])
        self.assertEqual([r["islandControl"][2] for r in rows],[8,5,5])
        self.assertTrue(all(len(r["cores"])==12 for r in rows))
        bad = copy.deepcopy(self.data["fossil"]["stations"])
        bad[0][2] = 100
        with self.assertRaises(ValueError):
            m.mapping.core_positions(bad)

    def test_export(self):
        path = m.ROOT/"spatial/phase2/motya"
        data = json.loads(m.GEO.read_bytes())["features"]
        self.assertEqual(data,json.loads((path/"map-handoff.geojson").read_bytes())["features"])
        marks = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        features = {f["id"]:f for f in data}
        self.assertEqual(set(features),{n.get("id") for n in marks})
        self.assertEqual(len(marks),25)
        points = m.mapping.core_positions(self.data["fossil"]["stations"])
        for mark in marks:
            key = mark.get("id")
            item = features[key]
            coords = item["geometry"]["coordinates"]
            props = item["properties"]
            self.assertFalse(props["fieldwork_authorized"])
            self.assertIn(props["googleMapsLink"],unescape(mark.findtext("{*}description")))
            if key=="scene":
                self.assertEqual(len(coords[0]),5)
                self.assertTrue((m.ROOT/props["imagePath"]).is_file())
                continue
            x,y = coords
            if key in points:
                self.assertAlmostEqual(x,points[key][0],places=7)
                self.assertAlmostEqual(y,points[key][1],places=7)
            self.assertEqual([x,y,0],list(map(float,mark.findtext("{*}Point/{*}coordinates").split(","))))


if __name__=="__main__":
    unittest.main()
