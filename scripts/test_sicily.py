"""Falsification controls: morphology, accidental joins, damaged sources, relative ages."""
import json
import unittest
from xml.etree import ElementTree as ET

import athens_screen as city
import sicily_evidence as evidence
import sicily_screen as first
import sicily_sensitivity as more


class SicilyControlTests(unittest.TestCase):
    def test_pinned_search_replay(self):
        for run, path in [(first.run, first.REPORT), (more.run, more.OUT), (city.run, city.OUT),
                          (evidence.run, evidence.OUT)]:
            with self.subTest(path=path):
                self.assertEqual(run(), json.loads(path.read_text()))

    def test_notes_and_homographic_form(self):
        fragment = ET.fromstring('<text><div subtype="section" n="3">ἵνα <note>σωφρονισθέντες</note>'
                                 'σεσωφρονίσθαι· <bibl>σωφρονισθῶμεν</bibl> Ῥώμην</div></text>')
        words, refs = first.read(fragment)
        self.assertEqual(words, ["ινα", "σεσωφρονισθαι", "ρωμην"])
        self.assertEqual(refs, ["3"] * 3)
        self.assertEqual(first.scan(words, refs, json.loads(first.CONFIG.read_text())), [])
        extended = more.sensitivity(words, refs, json.loads(more.CONFIG.read_text()))
        self.assertTrue(extended[0][4])

    def test_spans_are_not_independent_or_a_chronology(self):
        log = json.loads(city.OUT.read_text())
        self.assertEqual(log["counts"]["virtue+force"], [3, 6, 18, 32, 60])
        rows = log["full"]
        self.assertEqual([r[3] - r[2] + 1 for r in rows], [87, 21, 43])
        self.assertEqual(len({r[1] for r in rows}), 2)
        self.assertTrue(rows[0][2] < rows[1][2] < rows[0][3] < rows[1][3])
        self.assertEqual(rows[1][-1][-2:], ["ρωμη", "αρετη"])
        self.assertEqual(rows[2][-1][-3:-1], ["αρετη", "ρωμη"])

    def test_editorial_note_is_not_an_inscribed_claim(self):
        meta = json.loads(evidence.CONFIG.read_text())
        pages = evidence.snapshots(meta)
        pages["stele"] = "Arginousai " + pages["stele"]
        with self.assertRaisesRegex(ValueError, "commentary"):
            evidence.documents(pages)

    def test_no_fill_date_from_older_wood(self):
        core = json.loads(evidence.CONFIG.read_text())["core"]
        table = evidence.page("kane", 55)
        self.assertIsNone(evidence.bad_one(core, table)["battleOrClosureYear"])
        for bad in (dict(core, eventYear=-406), dict(core, fillBoundaryCm=165)):
            with self.assertRaises(ValueError):
                evidence.bad_one(bad, table)
        with self.assertRaises(ValueError):
            evidence.bad_one(core, table.replace("31261", "31263"))


if __name__ == "__main__":
    unittest.main()
