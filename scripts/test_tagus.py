import json
from hashlib import sha256
import unittest

import numpy as np

import tagus as t
from source_archive import CACHE,read_index,validate


class RiverIsland(unittest.TestCase):
    def test_hashes(self):
        pack = json.loads((t.PHASE/"tagus-inputs.json").read_bytes())
        index = read_index()
        self.assertEqual(len({f["k"] for f in pack["files"]}),61)
        for f in pack["files"]:
            k = f["k"]
            self.assertTrue(k.startswith(("tagus/","portugal/tag")) and ".." not in k)
            spec = (f["bytes"],f["sha256"])
            if k in index:
                self.assertEqual(index[k],spec)
            else:
                validate(CACHE/k,spec)
        for key,digest in pack["outputsAndRecipes"].items():
            self.assertEqual(sha256((t.ROOT/key).read_bytes()).hexdigest(),digest)

    def test_footprint(self):
        a = np.zeros((9,10),bool)
        a[1:6,2:9] = True
        self.assertEqual(t.rectangle(a,10),(70,50))
        self.assertEqual(t.fits(5400,2500,True),[])
        self.assertIn(185,t.fits(5550,5250,False))

    def test_gap_is_not_water(self):
        valid = np.ones((8,8),bool)
        land = np.zeros_like(valid)
        land[1:6,2:5] = True
        self.assertEqual(t.analyze(land,valid,(3,3),10,4)["state"],"bounded")
        valid[0,2] = False
        self.assertEqual(t.analyze(land,valid,(3,3),10,4)["state"],"unbounded")
        self.assertEqual(t.analyze(land,valid,(0,2),10,4)["state"],"no-coverage")
        with self.assertRaises(ValueError):
            t.analyze(land,valid[:-1],(0,2),10,4)
        with self.assertRaises(ValueError):
            t.analyze(land,valid,(0,2),10,5)

    def test_thresholds(self):
        d = json.loads(t.OUT.read_bytes())
        self.assertEqual(len(d["terrain"]),104)
        self.assertEqual(len(d["observed"]),18)
        self.assertEqual(sum(r["boundedLarge"] for r in d["terrain"]),0)
        self.assertEqual([(r["product"],r["water"],r["adj"]) for r in d["observed"]
                          if r["state"]=="bounded"],[(1,50,4),(1,50,8)])
        self.assertFalse(any(q["wide"] for r in d["observed"] for q in r["records"]))
        self.assertEqual(len(d["exploratoryShift"]),30)
        bounds = json.loads((t.PHASE/"tagus-bounds.json").read_bytes())
        self.assertEqual(bounds["inputSha256"],sha256(t.OUT.read_bytes()).hexdigest())
        for i,r in enumerate(q for q in d["exploratoryShift"] if q["threshold"]==50):
            expected = ["Tapada" if c["target"] else "NE-control" for c in r["records"] if c["eligible"]]
            self.assertEqual(bounds["runs"]["trial-"+str(i)],{"shift":r["shiftM"],"eligible":expected})

    def test_routing(self):
        routes = json.loads((t.PHASE/"tagus-routes.json").read_bytes())
        self.assertEqual(routes["fromTapadaM"]["marsh"],3832)
        self.assertEqual(len(routes["routes"]),18)
        self.assertEqual([r["km"]["8"] for r in routes["routes"]
                          if r["fromPoint"]=="sea" and r["destination"]=="santarem"],[95.401,96.234,None])


if __name__=="__main__":
    unittest.main()
