"""Preserve road-scale sensitivity, archive denominators, and alternative sample assignments."""
import copy
from html import unescape
import json
import unittest
from xml.etree import ElementTree as ET

import numpy as np
import olaia as p


class EasternNeck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = p.build()
        cls.inputs = p.packet()

    def test_replay(self):
        self.assertEqual(p.encode(self.doc)+"\n",p.OUT.read_text())
        self.assertEqual(self.doc["ironAgePassage"],"unknown")
        self.assertEqual(self.doc["identity"],"not-supported")

    def test_source_links(self):
        case = self.doc["inventory"]
        self.assertEqual(case["older"],[11,"F?",0,29,3,"L","g",35,14])
        self.assertEqual(case["youngerCandidates"],[151,152,153,155,156,157,166])
        self.assertEqual(case["squares"],[12,16,17,21,22])
        self.assertIsNone(case["youngerLabJoin"])
        for attr in ("sentForDating","late"):
            bad = copy.deepcopy(self.inputs["inventory"])
            bad[attr].pop()
            with self.assertRaises(ValueError):
                p.match(bad)

    def test_no_required_order(self):
        for curve in ("IntCal20","IntCal13"):
            f,c = [self.doc[v][curve]["lateToothAfterWoodDeposit"] for v in ("fine","coarse")]
            self.assertGreater(f["0"],.5)
            self.assertLess(f["50"],.5)
            self.assertEqual(sorted(f.values(),reverse=True),list(f.values()))
            self.assertLess(max(abs(v-c[k]) for k,v in f.items()),.001)
        self.assertEqual(len(self.doc["fine"]["IntCal20"]["samples"]["Beta-522537"]["hpdBCE"]),2)

    def test_footprint(self):
        holes = self.doc["boreholes"]
        self.assertEqual(holes["near"],{})
        self.assertEqual(len(holes["lower"]),5)
        self.assertEqual(min(h[1] for h in holes["lower"].values()),2978)
        links = self.doc["links"]
        self.assertEqual(links["stressPositions"],405)
        self.assertEqual(links["spacingM"],[22.6,34.1])
        self.assertGreater(links["checks"]["site"]["westBendErrorM"],10)
        self.assertLess(abs(links["scalesMperPx"]["arc"]/links["scalesMperPx"]["site"]-1),.01)
        pts = {f["id"]:f["geometry"]["coordinates"] for f in json.loads(p.GEO.read_bytes())["features"]}
        tx = p.transform(4326,3763)
        for k,pos in links["crossings"].items():
            np.testing.assert_allclose(tx.TransformPoint(*pts[k])[:2],pos["tm06"],atol=.01,rtol=0)

    def test_map(self):
        path = p.ROOT/"spatial/phase2/olaia"
        source = json.loads(p.GEO.read_bytes())["features"]
        exported = json.loads((path/"map-handoff.geojson").read_bytes())["features"]
        report = (p.PHASE/"olaia-map.md").read_text()
        kml = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        self.assertEqual(len(source),24)
        self.assertEqual(len(kml),len(exported))
        links = [f["properties"]["googleMapsLink"] for f in exported]
        for f in source:
            url = f["properties"]["googleMapsLink"]
            self.assertIn(url,report)
            self.assertIn(url,links)
            # Separate products can share a centre; check the named footprint and its actual vertices.
            marks = [pm for pm in kml if pm.get("id")==f["id"]]
            self.assertEqual(len(marks),1)
            self.assertIn(url,unescape("".join(marks[0].itertext())))
            pairs = marks[0].find(".//{*}coordinates").text.split()
            coords = [list(map(float,pair.split(",")[:2])) for pair in pairs]
            source_xy = f["geometry"]["coordinates"]
            want = [source_xy] if f["geometry"]["type"]=="Point" else source_xy[0]
            np.testing.assert_allclose(coords,want,atol=1.e-7,rtol=0)
            self.assertFalse(f["properties"]["fieldwork_authorized"])


if __name__=="__main__":
    unittest.main()
