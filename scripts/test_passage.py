"""Distinguish direction, attribution, textual restoration and physical events."""
import json
import unittest

import passage_evidence as p
import passage_greek as g


class PassageTests(unittest.TestCase):
    def test_title_does_not_promote_editorial_letters(self):
        text = ('<div class="ig-line-l"><span class="ig-text-no">1</span>Ἰναρως Ψαμμητιχ'
                '<span class="ig-supplied">[ο ὁ τῆς Αἰγύπτ]</span>ο βασιλεὺς</div>')
        self.assertIn("ig-supplied", p.royal_title(text))
        for bad in (text.replace("ig-supplied", "preserved"), text.replace("Ἰναρως", ""),
                    text.replace("βασιλεὺς", ""), text+text):
            with self.assertRaises(ValueError):
                p.royal_title(bad)

    def test_missing_verse_and_reordered_printed_labels(self):
        if not (p.CACHE/"schulten-1955-mqdq.html").is_file():
            self.skipTest("local text required")
        raw = (p.CACHE/"schulten-1955-mqdq.html").read_text()
        lines = p.avienus(raw)
        self.assertEqual(list(lines)[463:470], [464, 469, 465, 466, 467, 468, 470])
        for bad in (raw.replace('c_n">469', 'c_n">465'), raw.replace('c_v"', 'missing"', 1)):
            with self.assertRaises(ValueError):
                p.avienus(bad)
        result = p.poem_indices(lines)
        self.assertEqual(result["mudLexemesOnly"], [192, 210, 365, 409])
        self.assertNotIn("gadir", result["pairsByMaxLabelDifference"]["50"])
        self.assertEqual(len(result["pairsByMaxLabelDifference"]["100"]["gadir"]), 6)

    def test_planning_site_is_not_an_assay(self):
        text = ("5 de diciembre de 2002, al punto 10º, adoptó el siguiente acuerdo: Aprobar definitivamente "
                "el Estudio de Detalle de las fincas sitas en calle DESAMPARADOS Nº 6 y 8 y calle ARBOLÍ Nº 31, Nº 115")
        out = p.notice(text, "final")
        self.assertIsNone(out["boreholeId"])
        self.assertIsNone(out["ceramicAge"])
        for bad in (text.replace("31", "310"), text.replace("115", "1150"), text.replace("8 y", "17 y")):
            with self.assertRaises(ValueError):
                p.notice(bad, "final")

    def test_speakers_and_sections(self):
        w = ["α", "β", "γ"]
        self.assertEqual(g.search(w, ["1", "2", "2"], {"x":"α β"}), [["x", 0, "1", "2"]])
        with self.assertRaises(ValueError):
            g.inspect(w, ["1","2","2"], {"1":["α β"]})
        with self.assertRaises(ValueError):
            g.search(w, ["1","2"], {"x":"γ"})

    def test_three_defeats_one_writer(self):
        report = json.loads(g.OUT.read_text())
        self.assertEqual([x[3] for x in report["found"] if x[1] == "few"], ["1.110.1", "3.112.8", "7.87.6"])
        self.assertEqual([x[1] for x in report["atalanteStem"]], ["2.32.1", "2.100.3", "3.89.3", "5.18.7"])
        audit = json.loads((p.PHASE/"passage-audit.json").read_text())
        by_id = {r["claimId"]: r for r in audit["claimResults"]}
        self.assertEqual(by_id["expedition"]["directKeyedFamilyCount"], 2)
        self.assertEqual(by_id["parcel"]["originFamilyCount"], 1)
        self.assertEqual(by_id["drill"]["declaredState"], "unknown")
        self.assertEqual(by_id["identity"]["declaredState"], "not-supported")

    def test_replay(self):
        if not (p.CACHE/"ig468.html").is_file():
            self.skipTest("pinned local sources required")
        self.assertEqual(json.loads(json.dumps(p.build())), json.loads(p.OUTPUT.read_text()))
