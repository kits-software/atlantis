"""Boundary checks for two inscriptions and their contexts."""
from html import unescape
import json
import unittest
from xml.etree import ElementTree as ET

import epistle as e


class Letters(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = e.packet()
        cls.output = e.build()

    def test_replay(self):
        self.assertEqual(self.output,json.loads(e.OUT.read_bytes()))
        self.assertEqual(self.output["anchors"]["shipNoun"],"restored after pi")
        self.assertEqual(self.output["identity"],"not-supported")

    def test_drawing_and_counterexample(self):
        chart = self.output["chart"]
        rows = chart["series"]
        self.assertEqual(rows["N-1086"]["nearest"],[33,5,1,1,2,1,1])
        self.assertEqual([k for k,r in rows.items() if not r["compatible"]],["MN-5017/5018"])
        self.assertEqual(rows["MN-5017/5018"]["sum"],100)
        self.assertEqual(rows["MN-5017/5018"]["n"],99)
        self.assertFalse(any(chart["changedRoundedRowsByThresholdQuorum"].values()))
        self.assertEqual(chart["assignmentsMatchingReadout"],[{"N-1033/1090":84,"N-1086":75,"N-1095":72}])
        self.assertEqual(chart["proseCompatibleIntegers"],{"N-1033/1090":[66],"N-1086":[],"N-1095":[]})
        self.assertFalse(chart["rawCountsAvailable"])
        with self.assertRaises(ValueError):
            e.invert(0,[403,0,0,0,0,0,0])
        with self.assertRaises(ValueError):
            e.invert(44,[404,0,0,0,0,0,0])

    def test_dating(self):
        d = self.output["water"]
        self.assertEqual(d["SC03"]["shell"]["riseCm"],21)
        self.assertEqual(d["SC03"]["shell"]["upperOlderByCalYears"],800)
        self.assertEqual(d["SC03"]["sediment"]["upperOlderByCalYears"],1013)
        self.assertEqual(d["unobservedMetres"],16)
        self.assertEqual(d["rockVsModernMSL"],[-7.55,-6.55])
        self.assertEqual(d["lossDate"],"unknown")
        self.assertEqual(d["navigableDepth"],"unknown")
        with self.assertRaises(ValueError):
            e.water({**self.data,"berre":{**self.data["berre"],"unsampled":[-17,-33]}})

    def test_geography(self):
        path = e.ROOT/"spatial/phase2/epistle"
        data = json.loads(e.GEO.read_bytes())["features"]
        exported = json.loads((path/"map-handoff.geojson").read_bytes())["features"]
        self.assertEqual(data,exported)
        marks = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        src = {r["id"]:r for r in data}
        self.assertEqual(set(src),{r.get("id") for r in marks})
        self.assertEqual(len(marks),9)
        for mark in marks:
            item = src[mark.get("id")]
            x,y = item["geometry"]["coordinates"]
            props = item["properties"]
            if mark.get("id") not in {"tyre"}:
                self.assertIn(props["sourceUrl"],{f["url"] for f in self.data["files"].values()})
            self.assertFalse(props["fieldwork_authorized"])
            self.assertEqual(props["sensitivity"],"public")
            url = f"https://www.google.com/maps/search/?api=1&query={y:.6f}%2C{x:.6f}"
            self.assertEqual(props["googleMapsLink"],url)
            self.assertIn(url,unescape(mark.findtext("{*}description")))
            self.assertEqual([round(x,8),round(y,8),0],list(map(float,mark.findtext("{*}Point/{*}coordinates").split(","))))


if __name__=="__main__":
    unittest.main()
