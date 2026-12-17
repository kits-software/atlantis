"""Cross-check image hashes, blind design, readout counts and spatial handoff."""
import json
import re
import unittest
from xml.etree import ElementTree as ET
from coast_frames import OUT, SRC, ROOT, PLATES, CONFIG, sha
from coast_review import grid_test, mesa

def read(name):
    return json.loads((OUT/name).read_text())


class TestAtlas(unittest.TestCase):
    def test_draw(self):
        draw,plan=read("draw.json"),read("design.json")
        self.assertEqual(draw["designSha256"],sha(OUT/"design.json"))
        self.assertEqual(plan["pool"][int(draw["seed"],16)%4],draw["selected"])

    def test_sources(self):
        for k in CONFIG:
            rec=read(k+"-sources.json")["frames"]
            if k in "AC":
                rec.append(read("earlier-sources.json")[k])
            self.assertEqual(rec[0]["png"],read("picks.json")["firstSha256"][k])
            for i,v in enumerate(rec,1):
                self.assertEqual(sha(PLATES/f"{k}{i}.png"),v["png"])
                for b,digest in v["windows"].items():
                    self.assertEqual(sha(SRC/f"{k}{i}-{b}.tif"),digest)
        for k,v in read("independent.json")["files"].items():
            self.assertEqual(sha(SRC/k),v["sha256"])

    def test_negative_control(self):
        self.assertEqual(grid_test(),read("checks.json")["junctions"])
        self.assertEqual(json.loads(json.dumps(mesa())),read("checks.json")["mesa"]["rows"])
        self.assertEqual([sum(p["best"][0] for p in v) for v in grid_test()["C3"].values()],[3,3,3])
        self.assertEqual(sum(p["at"][1] for p in grid_test()["C3"]["0"]),0)
        self.assertEqual(sum(len(x) for k in read("overlap.json").values() for x in k["hitsInReaderBoxes"]),2)

    def test_handoff(self):
        maps=ROOT/"spatial/phase2/blind-coasts"
        items=read("places.geojson")["features"]
        rendered=json.loads((maps/"map-handoff.geojson").read_text())["features"]
        self.assertEqual(len(items),24)
        self.assertEqual(len(ET.parse(maps/"map-handoff.kml").findall(".//{*}Placemark")),24)
        geo={v["id"]:v["geometry"] for v in items}
        self.assertEqual(geo,{v["id"]:v["geometry"] for v in rendered})
        for v in rendered:
            if v["properties"]["featureRole"]!="candidate-point":
                continue
            x,y=v["geometry"]["coordinates"]
            for key in [v["id"][0],v["id"]+"-window"]:
                ring=geo[key]["coordinates"][0]
                turns=[(u-x)*(b-y)-(a-x)*(w-y) for (u,w),(a,b) in zip(ring,ring[1:])]
                self.assertTrue(min(turns)>0 or max(turns)<0)
        self.assertEqual((PLATES/"fieldbook.html").read_text().count("data:image/"),20)
        doc=(OUT/"README.md").read_text()
        for v in rendered:
            self.assertIn(v["properties"]["googleMapsLink"],doc)
        for target in re.findall(r"\]\((?!https://)([^)]+)\)",doc):
            self.assertTrue((OUT/target).is_file(),target)


if __name__=="__main__":
    unittest.main()
