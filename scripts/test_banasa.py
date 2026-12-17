"""Keep missing pixels, missing links and contradictions distinct from negative evidence."""
import copy
import json
import unittest
from html import unescape
from xml.etree import ElementTree as ET

import banasa as b


class TestBanasa(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = b.packet()
        cls.output = b.build()
        cls.w = cls.output["water"]

    def test_replay(self):
        self.assertEqual(b.encode(self.output)+"\n",b.OUT.read_text())
        self.assertEqual(self.output["gadesMuseumTotal"],77)
        self.assertEqual(self.output["laterBanasaTotal"],18)
        self.assertEqual(self.output["riverDistanceShortfallKm"],[76,87])
        self.assertEqual(self.output["portLoss"],"unknown")
        self.assertEqual(self.output["identity"],"not-supported")

    def test_inventory(self):
        row = self.output["levelVI"]
        self.assertEqual((row["reportedSterile"],row["populatedRows"]),(18,8))
        self.assertEqual(row["boneCounts"],[59,86,126,27,None,2])
        self.assertEqual((row["silverUnit"],row["punicUnit"]),(21,19))
        self.assertIsNone(row["rimUnit"])
        self.assertIsNone(row["eventDate"])
        self.assertEqual((row["unfiredUnit"],row["unfiredLegend"]),(22,21))
        self.assertFalse(row["unfiredAgreement"])

    def test_dont_fill_gaps(self):
        for key in ("shift","rim","zero","duplicate"):
            table = copy.deepcopy(self.data["table"])
            if key=="shift":
                table["units"].reverse()
            if key=="rim":
                table["narrative"]["bowlUnit"]=19
            if key=="zero":
                table["rows"]["Punic"][0]=0
            if key=="duplicate":
                table["rows"]["silver earring"][0]=1
            with self.assertRaises(ValueError):
                b.inventory(table)

    def test_footprint(self):
        self.assertEqual(self.w["controlWaterOf9"],9)
        self.assertEqual(self.w["references"]["control"]["scl"],[6,8,6])
        self.assertEqual(self.w["radar"]["cells"]["BAN-100"],[0,0,78])
        self.assertEqual(self.w["radar"]["cells"]["BANQS-100"],[71,0,6])
        scenes = self.w["scenes"]
        self.assertEqual(scenes["wet"]["cells"]["BAN-100"][:2],[78,0])
        self.assertEqual(scenes["last"]["comparison"]["BAN-100"],[78,0,4,4,0,4,11,7,0])
        self.assertEqual(scenes["last"]["comparison"]["BANQS-500"],[1963]+8*[0])
        for frame in scenes.values():
            for key,cell in frame["cells"].items():
                n,visible,water,a,b0,c,agree,classes = cell
                self.assertEqual(n,sum(classes))
                self.assertEqual(visible,sum(classes[4:7]))
                self.assertTrue(visible>=a>=b0>=c and min(water,b0)>=agree)
                if "comparison" in frame:
                    valid,p,q,gain,loss,r,s,new,gone = frame["comparison"][key]
                    self.assertTrue(visible>=valid>=max(p,q,r,s))
                    self.assertEqual((p+gain-loss,r+new-gone),(q,s))

    def test_map(self):
        path = b.ROOT/"spatial/phase2/banasa"
        source = json.loads(b.GEO.read_bytes())["features"]
        exported = json.loads((path/"map-handoff.geojson").read_bytes())["features"]
        report = (b.PHASE/"banasa-water.md").read_text()
        kml = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        self.assertEqual(len(source),8)
        self.assertEqual(len(kml),len(exported))
        links = [f["properties"]["googleMapsLink"] for f in exported]
        for f in source:
            url = f["properties"]["googleMapsLink"]
            self.assertIn(url,report)
            self.assertIn(url,links)
            self.assertEqual(1,sum(url in unescape("".join(p.itertext())) for p in kml))
            self.assertFalse(f["properties"]["fieldwork_authorized"])


if __name__=="__main__":
    unittest.main()
