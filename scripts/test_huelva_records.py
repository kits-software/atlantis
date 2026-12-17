"""Exercise source boundaries and keep aliases and calendar conventions apart."""
from __future__ import annotations

import copy
import json
import unittest

import huelva_records as h


class HuelvaRecords(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(h.INPUT.read_text())

    def test_published_replay(self):
        saved = json.loads((h.PHASE / "huelva-check.json").read_text())
        self.assertEqual(h.extract(), saved)
        self.assertEqual(len(saved["greekSectionSha256"]), 13)
        self.assertEqual(saved["site28RecordsNotObjects"], 13)
        self.assertIsNone(saved["sameUrbanEvent"])
        self.assertIsNone(saved["sameAssay"])

    def test_resolve_only_on_all_identifiers(self):
        rows = self.data["attic"]
        self.assertEqual(h.same_fragment(rows), {
            "catalogueEntries": 2, "distinctObjects": 1, "dateConflict": True,
            "contextConflict": True, "sealedContact": None,
        })
        for key, bad in [("domus", "A/DJ7128"), ("object", "EAUH/98-5/502"),
                         ("figure", "Osuna 184 fig.11"), ("wallUnit", 311)]:
            with self.subTest(field=key), self.assertRaises(ValueError):
                h.same_fragment([rows[0], dict(rows[1], **{key: bad})])

    def test_all_rows_retained(self):
        tables = self.data["tables"]
        comparison = h.deltas(tables, "morales")
        self.assertEqual({k: v["ageDelta"] for k, v in comparison.items()},
                         {"VT-15": 400, "VR-3": 0, "VH-5": 0, "VT-8": 400, "VT-14": 400, "VR-17": 0})
        self.assertEqual([k for k, v in comparison.items() if not v["sameQuotedError"]], ["VT-14"])
        self.assertEqual(h.deltas(tables, "basal"),
                         {k: {"ageDelta": 400, "sameQuotedError": True} for k in ("VR-3", "VR-17")})
        tables["morales"].pop("VT-14")
        with self.assertRaises(ValueError):
            h.match_tables(self.data)

    def test_mutated_source_or_table_fails(self):
        for value in (True, 3900, -1):
            data = copy.deepcopy(self.data)
            data["tables"]["geom"]["VR-17"][0] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                h.match_tables(data)
        self.data["retained"][0]["file"] = "../ceramiques-jonies.pdf"
        with self.assertRaises(ValueError):
            h.verify_files(self.data)

    def test_screen_is_not_calibration(self):
        self.assertEqual(h.age_screen([2430, 3070], [700, 500]),
                         {"approxBCE": [1120, 480], "overlapsWindow": True})
        self.assertFalse(h.age_screen([2940, 3540], [700, 500])["overlapsWindow"])
        for bounds in ([3070, 2430], [3090], [2990, False], [2795, 2795], [300, 600]):
            with self.subTest(bounds=bounds), self.assertRaises(ValueError):
                h.age_screen(bounds, [700, 500])

    def test_wrong_greek_anchor_fails(self):
        self.data["greek"]["sections"]["4.152.2"] = ["Ἀργανθώνιος"]
        with self.assertRaisesRegex(ValueError, "4.152.2"):
            h.greek_anchors(self.data["greek"])
