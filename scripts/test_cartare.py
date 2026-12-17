from hashlib import sha256
from importlib.util import find_spec
import json
import unittest

import cartare_dates as cd
import cartare_map as geo
import cartare_plate as plate


class CartareTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ages = json.loads(cd.OUT.read_bytes())
        cls.points = json.loads(geo.OUT.read_bytes())
        cls.wave = json.loads((cd.PHASE/"cartare-wave.json").read_bytes())

    def test_published_inputs(self):
        actual = cd.build()
        self.assertEqual(json.loads(cd.encode(actual)), self.ages)
        self.assertEqual(len(actual["legacy"]), 6)
        self.assertEqual(actual["fitDiagnostic"]["Marine13"]["withinThreeYears"], 12)
        self.assertEqual(actual["fitDiagnostic"]["Marine20"]["withinTenYears"], 0)
        self.assertTrue(all(max(map(abs,k["printed2023MinusLegacy"])) <= 1
                            for k in actual["legacy"].values()))

    def test_misreading_rejected(self):
        meta = cd.inputs()[0]
        meta["shells"][3][5] = 66.8
        with self.assertRaises(ValueError):
            cd.assays(cd.pdf("csic.pdf",50,50),meta["shells"])
        meta["model"]["T5"][0] -= 1
        with self.assertRaises(ValueError):
            geo.panels(meta)

    def test_scene(self):
        self.assertEqual(geo.build(),self.points)
        p = self.points["references"]
        self.assertEqual({k:v["outsideMetres"] for k,v in p.items() if not v["inside"]}, {"A2":159,"A3":932})
        self.assertEqual([v["subtractLatDegrees"] for v in self.points["figure2"].values()], [1,1,1,1,0])
        src = json.loads(plate.SRC.read_bytes())
        plate.check_maps(src,dest=plate.DEST,points=5,areas=2)
        for f in src["features"][:5]:
            self.assertEqual(f["geometry"]["coordinates"], [round(q,8) for q in p[f["id"]]["lonLat"]])
        self.assertEqual(plate.plate(src,self.points,self.ages),(plate.OUT/"landscape.svg").read_bytes())
        pins = json.loads((plate.OUT/"render.json").read_bytes())["sha256"]
        self.assertEqual(sha256((plate.OUT/"landscape.png").read_bytes()).hexdigest(),pins["landscape.png"])

    def test_not_a_new_survey(self):
        self.assertEqual(self.wave["pdfSha256"],cd.inputs()[0]["files"]["abril.pdf"]["sha256"])
        self.assertEqual(self.wave["traces"]["2200BP"]["peak"]["elevationM"],.154)
        self.assertEqual(self.wave["traces"]["4000BP"]["peak"]["elevationM"],.896)

    @unittest.skipUnless(find_spec("pypdf"),"requires PDF runtime")
    def test_pdf_replay(self):
        import cartare_wave
        self.assertEqual(cartare_wave.build(),self.wave)

    def test_seed(self):
        design = (cd.PHASE/"discovery-001-pool.json").read_bytes()
        draw = json.loads((cd.PHASE/"discovery-001-draw.json").read_bytes())
        self.assertEqual(draw["poolSha256"],sha256(design).hexdigest())
        pool = json.loads(design)["pool"]
        self.assertEqual(len(set(pool)),8)
        self.assertEqual(int(draw["seed"],16)%8,draw["index"])
        self.assertEqual(pool[draw["index"]],draw["selected"])


if __name__ == "__main__":
    unittest.main()
