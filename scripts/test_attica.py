"""Keep a storage reference, object, deposit and measured specimen separate."""
from html import unescape
import json
from xml.etree import ElementTree as ET
import unittest

import attica as e
import attica_chemistry as chemistry


class TestAgora(unittest.TestCase):
    def setUp(self):
        self.data=e.packet()

    def test_published_sample_panel(self):
        doc=chemistry.build()
        self.assertEqual(doc,json.loads(chemistry.OUT.read_bytes()))
        self.assertEqual(doc["source"]["referencesWithXRF"],37)
        self.assertEqual(doc["source"]["PAB"]+doc["source"]["CPA"],158)
        self.assertEqual(doc["source"]["firstPhaseAbsent"],["CPA-8","CPA-30"])
        self.assertEqual(doc["simpleLog"]["misclassified"],["WPS 18/25"])
        self.assertEqual(doc["AthensSamplesInThisPanel"],0)

    def test_reference_controls(self):
        groups,values,_=chemistry.samples(self.data["files"])
        self.assertNotIn("PAB 18/148",values)
        self.assertNotIn("WPS 18/36",groups)
        self.assertEqual(groups["WPS 18/25"],("Malaga","Juan XXIII"))
        with self.assertRaises(ValueError):
            chemistry.trial({k:v for k,v in groups.items() if v[0]=="Cadiz"},values)

    def test_sicily_not_diagnosed_as_cadiz(self):
        doc=json.loads(chemistry.OUT.read_bytes())
        k="PAB 18/157"
        self.assertEqual(doc["publishedFabric"][k],"FG6")
        self.assertEqual(doc["simpleLog"]["comparisons"][k][0],"Cadiz")
        counts=doc["withoutOneWorkshop"]["nearerCadiz"]
        self.assertEqual(counts[k],7)
        for key in ["PAB 18/43","PAB 18/44"]:
            self.assertEqual(counts[key],13)
            self.assertEqual(doc["withoutOneElement"]["nearerCadiz"][key],20)

    def test_accession_and_paper(self):
        self.assertGreater(e.records()["p21992"],2)
        with self.assertRaises(ValueError):
            e.confirm(e.plain(e.BASE/"p21992.html"),["no. 107"])
        self.assertTrue(e.portal()["corinthPositiveLost"])
        self.assertFalse(e.portal()["archaeologicalAbsence"])

    def test_words_and_scope(self):
        doc=e.build(self.data)
        self.assertEqual(json.loads(e.encode(doc)),json.loads(e.OUT.read_bytes()))
        h=doc["texts"]["Herodotus"]
        self.assertEqual(len(h["pillarWindow"]),10)
        self.assertEqual([x[0] for x in h["additionalAt30"]],["2.44.2"])
        self.assertTrue(doc["datedWesternContact"])
        for name in ["cadizMatchedToAtticID","directVoyage","identityEstablished"]:
            self.assertIs(doc[name],False)

    def test_geography(self):
        path = e.ROOT/"spatial/phase2/attica"
        data = json.loads(e.GEO.read_bytes())["features"]
        exported = json.loads((path/"map-handoff.geojson").read_bytes())["features"]
        self.assertEqual(data,exported)
        marks = ET.parse(path/"map-handoff.kml").findall(".//{*}Placemark")
        src = {r["id"]:r for r in data}
        self.assertEqual(set(src),{r.get("id") for r in marks})
        self.assertEqual(len(marks),23)
        for mark in marks:
            item = src[mark.get("id")]
            x,y = item["geometry"]["coordinates"]
            props = item["properties"]
            if mark.get("id") not in {"gadir","samos"}:
                self.assertIn(props["sourceUrl"],{f["url"] for f in self.data["files"].values()})
            self.assertFalse(props["fieldwork_authorized"])
            self.assertEqual(props["sensitivity"],"public")
            url = f"https://www.google.com/maps/search/?api=1&query={y:.6f}%2C{x:.6f}"
            self.assertEqual(props["googleMapsLink"],url)
            self.assertIn(url,unescape(mark.findtext("{*}description")))
            self.assertEqual([round(x,8),round(y,8),0],list(map(float,mark.findtext("{*}Point/{*}coordinates").split(","))))


if __name__=="__main__":
    unittest.main()
