"""Regression checks for the published age, survey, and excavation denominators."""
from __future__ import annotations

import copy
import json
import unittest
from xml.etree import ElementTree

import estuary_context as context
import pradillo_dates as ep


class PradilloTests(unittest.TestCase):
    def setUp(self):
        self.table = ep.read_table()

    def test_denominator_and_reversals_within_holes(self):
        saved = json.loads(ep.OUTPUT.read_text())
        self.assertEqual(ep.audit(self.table), saved)
        self.assertEqual(saved["totals"], {"labRows": 46, "numeric": 45, "adjacentDated": 41,
                                           "medianReversals": 22, "disjointReversals": 20})
        for name, result in saved["cores"].items():
            seq = [row for row in self.table["cores"].get(name, []) if row[2] is not None]
            descending = [(prev[0], row[0]) for prev, row in zip(seq, seq[1:]) if prev[5] > row[5]]
            self.assertEqual([tuple(p["labsShallowDeep"]) for p in result["pairs"]], descending)
        self.assertEqual(saved["cores"]["EP-II-1"]["unusable"], ["MAMS-77430"])

    def test_preserve_raw_counterexample(self):
        evidence = ep.audit(self.table)["proseChecks"]
        matches = evidence["allPrintedRangesIncluding1150BCE"]
        self.assertEqual([(k, v) for k, v in matches.items() if v], [("EP-I-4", ["KIA-56959"])])
        chosen = evidence["unitDAndUnitEAnchorsFromSections3_4And4"]
        self.assertEqual(min(r["olderBoundShortOf1150BCEYr"] for r in chosen), 250)
        self.assertFalse(any(r["inside1150BCE"] for r in chosen))

    def test_tied_intervals_do_not_count_as_disjoint(self):
        a = ep.Assay("a", 1, 1500, 40, "bulk sediment", 1300, 1250, 1350)
        b = ep.Assay("b", 2, 1450, 40, "bulk sediment", 1200, 1150, 1250)
        self.assertEqual(ep.core_summary([a,b])["disjointReversals"], 0)
        self.assertEqual(ep.core_summary([a,b._replace(old=1249)])["disjointReversals"], 1)
        self.assertEqual(ep.core_summary([a,a])["medianReversals"], 0)

    def test_invalid_assay_rows_fail_at_load(self):
        for index, field, value in [(0, 0, "KIA-56852"), (0, 1, -1), (1, 1, 7.22),
                                    (3, 5, True), (2, 6, 2500), (13, 2, 3200), (4, 3, 0)]:
            table = copy.deepcopy(self.table)
            table["cores"]["EP-II-1"][index][field] = value
            with self.subTest(index=index, field=field), self.assertRaises(ValueError):
                ep.checked(table)
        self.table["cores"]["EP-I-4"].pop()
        with self.assertRaisesRegex(ValueError, "Denominator"):
            ep.checked(self.table)

    def test_geojson_summary_and_kml_positions(self):
        control = ep.controls(self.table)
        self.assertEqual(json.loads(ep.POINTS.read_text()), control)
        records = json.loads((ep.DEST / "map-handoff.geojson").read_text())["features"]
        summaries = json.loads((ep.DEST / "map-handoff.manifest.json").read_text())["features"]
        marks = ElementTree.parse(ep.DEST / "map-handoff.kml").findall(".//{*}Placemark")
        self.assertEqual(len(records), 7)
        for src, gis, row, mark in zip(control["features"], records, summaries, marks, strict=True):
            self.assertEqual(gis["id"], src["id"])
            self.assertEqual(row["featureId"], src["id"])
            self.assertEqual(row["geometry"], gis["geometry"])
            self.assertEqual(row["geometry"], src["geometry"])
            self.assertIs(row["fieldwork_authorized"], False)
            self.assertEqual(row["featureRole"], "control")
            self.assertEqual(row["googleMapsLink"], gis["properties"]["googleMapsLink"])
            self.assertEqual(row["googleMapsLink"], src["properties"]["googleMapsLink"])
            self.assertIn(row["googleMapsLink"], (ep.PHASE / "estuary-links.md").read_text())
            xy = mark.find(".//{*}coordinates").text.strip().split(",")
            self.assertEqual(list(map(float, xy[:2])), row["geometry"]["coordinates"])


class FieldChecks(unittest.TestCase):
    def test_raw_counts_and_density_change_direction(self):
        data = context.extract()
        self.assertEqual(data, json.loads((ep.PHASE / "estuary-context.json").read_text()))
        d = data["lebrija"]["fauna"]
        self.assertLess(d["IV"]["totalRemainsNRT"], d["III"]["totalRemainsNRT"])
        self.assertGreater(d["IV"]["fromPrintedInputsNRTperM3"], d["III"]["fromPrintedInputsNRTperM3"])
        self.assertEqual(d["IV"]["totalRemainsNRT"], 41)
        self.assertEqual(d["IV"]["volumeM3"], 1.88)
        self.assertIsNone(data["lebrija"]["layerIV"]["eventDate"])
        self.assertIsNone(data["survey"]["tiesToMT2"])
        self.assertEqual(data["survey"]["sameNameDifferentEntries"], [29, 86])
        self.assertEqual(data["huelva"]["1997authorizedM2"], 24)

    def test_fauna_parser_rejects_duplicate_wrong_split_or_zero_volume(self):
        text = context.pdf_page("fauna.pdf", 14)
        for bad in [text + text, text.replace("1.88", "0.00"), text.replace("160.6", "missing")]:
            with self.assertRaises(ValueError):
                context.fauna(bad)

    def test_register_does_not_follow_out_of_cache_paths_or_drift(self):
        for file in ("../b24.pdf", "sudoc-unimarc.xml"):
            with self.assertRaises(ValueError):
                context.audit_sources({"retained": [{"file":file, "sha256":"0"*64}]})


if __name__ == "__main__":
    unittest.main()
