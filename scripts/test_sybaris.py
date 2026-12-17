"""Cross-edition controls and the distinction between historical and measured ages."""
from html import unescape
import json
import re
import unittest
from urllib.parse import unquote
from xml.etree import ElementTree as ET

import sybaris as s


class WaterSources(unittest.TestCase):
    def setUp(self):
        self.data = s.packet()

    def test_conflicting_model_rates(self):
        self.assertEqual([r["n"] for r in s.rates(self.data) if not r["agreesAllowingRounding"]],[29])
        self.assertEqual(s.match(self.data),{"Ly-878":24,"Ly-879":29})
        self.data["rates"][7][2] = 2670
        with self.assertRaises(ValueError):
            s.match(self.data)

    def test_ages_and_dates_distinct(self):
        self.data["rates"][7][6] = 2395
        with self.assertRaises(ValueError):
            s.rates(self.data)
        self.data["lyon"][1][1] = "Cerastoderma"
        with self.assertRaises(ValueError):
            s.match(self.data)

    def test_epigraphy(self):
        result = s.heading(s.BASE/"ig67.xml")
        self.assertEqual(result["outsideBrackets"],["εναίον","ναι Ἀθε"])
        self.assertFalse(result["partnerIdentifiedBySurvivingHeading"])

    def test_pair_positions(self):
        probes = re.compile("αθων"),re.compile("ελλησποντ")
        words = ["αθων","τε","διορυττομενον","και","ελλησποντον"]
        refs = ["699a"]*len(words)
        self.assertEqual(len(s.nearby(words,refs,*probes,4)),1)
        self.assertFalse(s.nearby(words,refs,*probes,3))
        with self.assertRaises(ValueError):
            s.nearby(words,refs[:-1],*probes,4)

    def test_map_control_exports(self):
        for name,expected in [("sybaris",[16.4927745,39.71705745]),("athos",[23.92,40.37])]:
            root = s.ROOT/"spatial/phase2"/name
            manifest = json.loads((root/"map-handoff.manifest.json").read_bytes())
            feature, = manifest["features"]
            geo, = json.loads((root/manifest["geojson"]).read_bytes())["features"]
            xml = ET.parse(root/manifest["kml"])
            point, = xml.findall(".//{*}Point/{*}coordinates")
            link = feature["googleMapsLink"]
            self.assertEqual([float(n) for n in point.text.split(",")],expected+[0.0])
            self.assertEqual(geo["geometry"],feature["geometry"])
            self.assertEqual(geo["geometry"]["coordinates"],expected)
            self.assertEqual(geo["properties"]["googleMapsLink"],link)
            self.assertEqual(feature["sensitivity"],"public")
            self.assertEqual(feature["featureRole"],"control")
            self.assertFalse(feature["fieldwork_authorized"])
            self.assertIn(link,unescape(xml.find(".//{*}description").text))
            self.assertEqual([float(t) for t in unquote(link).split("query=")[1].split(",")],
                             [float(f"{n:.6f}") for n in reversed(expected)])


if __name__=="__main__":
    unittest.main()
