"""Prevent silent losses, misleading chronology and crossed object identities."""
from html import unescape
import json
import unittest
from xml.etree import ElementTree as ET

import velez as e


class TestVelez(unittest.TestCase):
    def setUp(self):
        self.data = e.packet()

    def test_denominators(self):
        records = e.census(self.data)
        self.assertEqual([(r["N"],r["unknownContext"]) for r in records.values()],[(58,47),(14,14)])
        self.assertEqual(records["east"]["marks"],[])
        self.assertEqual(records["west"]["marks"],[[2579,["Griego"]]])
        self.data["reports"]["east"][2] -= 1
        with self.assertRaises(ValueError):
            e.census(self.data)

    def test_malformed_and_misfiled(self):
        raw = (e.BASE/"cig1984.html").read_text()
        self.assertEqual(e.item(raw,"1984","Cerro del Mar",94),([400,350],"Indeterminado",[]))
        for changed in (raw.replace(e.LABEL,""),raw.replace(e.LABEL,e.LABEL+"<newField>"),
                        raw.replace("Fichas CIG1984","Fichas CIG1985"),raw.replace("/94","/24"),
                        raw.replace("</html>","")):
            with self.assertRaises(ValueError):
                e.item(changed,"1984","Cerro del Mar",94)
        marked = (e.BASE/"cig2579.html").read_text()
        with self.assertRaises(ValueError):
            e.item(marked.replace("Lengua:","Script:"),"2579","Toscanos",24)

    def test_dating(self):
        self.assertEqual(e.overlaps([[450,400],[400,350]]),[400,400])
        self.assertIsNone(e.overlaps([[600,575],[450,400]]))
        with self.assertRaises(ValueError):
            e.overlaps([[400,450]])

    def test_drawings(self):
        matrix = e.comparisons(self.data)["darkMaskIoU"]
        self.assertTrue(all(row[i]>row[1-i] for i,row in enumerate(matrix)))
        a,b = self.data["drawings"]
        a[3],b[3] = b[3],a[3]
        with self.assertRaises(ValueError):
            e.comparisons(self.data)

    def test_archive_and_outcome(self):
        check = e.build(self.data)
        self.assertEqual(check,json.loads(e.OUT.read_bytes()))
        self.assertEqual(check["metres"],{"toscanos-cerro":538,"toscanos-name":38,"cerro-name":525})
        for key in ["mouthClosureDated","catalogueReceiptEqualsLocalWriting","identityEstablished"]:
            self.assertIs(check[key],False)

    def test_geography(self):
        path = e.ROOT/"spatial/phase2/velez"
        data = json.loads(e.GEO.read_bytes())["features"]
        exported = json.loads((path/"map-handoff.geojson").read_bytes())["features"]
        self.assertEqual(data,exported)
        marks = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        src = {r["id"]:r for r in data}
        self.assertEqual(set(src),{r.get("id") for r in marks})
        self.assertEqual(len(marks),3)
        for mark in marks:
            item = src[mark.get("id")]
            x,y = item["geometry"]["coordinates"]
            props = item["properties"]
            if mark.get("id")=="toscanos":
                self.assertIn(item,json.loads((e.PHASE/"myous-places.geojson").read_bytes())["features"])
            else:
                self.assertIn(props["sourceUrl"],{f["url"] for f in self.data["files"].values()})
            self.assertFalse(props["fieldwork_authorized"])
            self.assertEqual(props["sensitivity"],"public")
            url = f"https://www.google.com/maps/search/?api=1&query={y:.6f}%2C{x:.6f}"
            self.assertEqual(props["googleMapsLink"],url)
            self.assertIn(url,unescape(mark.findtext("{*}description")))
            self.assertEqual([round(x,8),round(y,8),0],list(map(float,mark.findtext("{*}Point/{*}coordinates").split(","))))


if __name__=="__main__":
    unittest.main()
