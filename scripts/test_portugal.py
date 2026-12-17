"""Cross-check coastal graph traversal and keep missing evidence out of the result."""
from collections import deque
from html import unescape
import json
import unittest
from xml.etree import ElementTree as ET

import numpy as np
import portugal as p
import portugal_map as m


def simple(mask,seed,n):
    if not mask[seed]:
        return None
    h,w = mask.shape
    out = np.zeros_like(mask)
    out[seed] = True
    queue = deque([seed])
    while queue:
        r,c = queue.popleft()
        for y in range(max(0,r-1),min(r+2,h)):
            for x in range(max(0,c-1),min(c+2,w)):
                if n==4 and y!=r and x!=c:
                    continue
                if mask[y,x] and not out[y,x]:
                    queue.append((y,x))
                    out[y,x] = True
    return out


class Atlantic(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = p.build()
        cls.inputs = p.packet()

    def test_components(self):
        rng = np.random.default_rng(20261213)
        for mask in [np.eye(4,dtype=bool),np.ones((3,7),dtype=bool),
                     *(rng.random((31,24))<q for q in (.2,.5,.75,.95))]:
            for loc in [(0,0),(2,2),(2,3)]:
                for n in (4,8):
                    self.assertTrue(np.array_equal(simple(mask,loc,n),m.ocean_component(mask,loc,n)))
        with self.assertRaises(ValueError):
            m.ocean_component(np.ones((3,3),bool),(0,3),4)

    def test_real_estuary(self):
        z = m.water_grid(p.BASE/"cas-ocean.tif",self.inputs["seaBoxes"]["cas"])
        seed = m.cell(self.inputs["seeds"]["cas"],self.inputs["seaBoxes"]["cas"])
        for n in (4,8):
            mask = z>=50
            self.assertTrue(np.array_equal(simple(mask,seed,n),m.ocean_component(mask,seed,n)))

    def test_saddle(self):
        plan = json.loads((p.PHASE/"portugal-design.json").read_bytes())
        z = m.raster(p.BASE/"ola-dtm.tif",3763,plan["terrain"]["windows"]["ola"],10)
        output = self.doc["relief"]["ola"]["runs"]
        self.assertEqual({v[0] for row in output.values() for opts in row["links"].values() for v in opts.values()},{4.91})
        for delta,connects in ((-.02,True),(.02,False)):
            actual = simple(z>4.91+delta,(198,257),4)
            self.assertEqual(bool(actual[:,375:].any()),connects)
        self.assertEqual(self.doc["neck"]["east1250Widths4and8"]["20"],[[2.06,273,197],[2.51,273,196]])

    def test_evidence(self):
        self.assertEqual(p.encode(self.doc)+"\n",p.OUT.read_text())
        self.assertIsNone(self.doc["optical"]["ola"]["supported"])
        for key,row in self.doc["coastal"].items():
            self.assertEqual(row["neg"]["sources"],[])
            self.assertEqual(len(row["sea"]["sources"]),1)
        for group in self.doc["routes"].values():
            for record in group["stations"].values():
                run = record["runs"]
                for level in (20,50,80,95):
                    self.assertLessEqual(run[f"{level}/8"][1][0],run[f"{level}/4"][1][0])
                for n in (4,8):
                    dist = [run[f"{level}/{n}"][1][0] for level in (20,50,80,95)]
                    self.assertEqual(dist,sorted(dist))
        self.assertEqual(self.doc["sadoToCornerM"],7369)
        self.assertEqual(self.doc["identity"],"not-supported")

    def test_chronology(self):
        self.assertEqual(self.doc["profile"]["disjointReversals"],[[174236,174237],[174239,174240]])
        self.assertFalse(self.doc["profile"]["datedAbove"])
        self.assertEqual(self.doc["profile"]["graphicalM"]["contact"],1.556)
        self.assertEqual(self.doc["arade"]["P5"]["alternative"]["ageBP"],4236.6)
        self.assertEqual(self.doc["arade"]["P5"]["uniform"]["ageBP"],3631.4)
        self.assertFalse(self.doc["arade"]["withinAnalysedZone"])
        for clock in ("IntCal13","IntCal20"):
            a,b = [self.doc[k]["174231"][clock] for k in ("fine","coarse")]
            self.assertLess(abs(a["pre347"]-b["pre347"]),.001)
            self.assertEqual(len(a["hpdBCE"]),2)
            self.assertTrue(.5<a["pre347"]<.6)
        with self.assertRaises(ValueError):
            p.arade(dict(self.inputs["arade"],coarse=900))

    def test_map(self):
        path = p.ROOT/"spatial/phase2/portugal"
        source = json.loads(p.GEO.read_bytes())["features"]
        exported = json.loads((path/"map-handoff.geojson").read_bytes())["features"]
        report = (p.PHASE/"portugal-water.md").read_text()
        kml = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        self.assertEqual(len(source),43)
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
