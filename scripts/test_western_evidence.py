import hashlib
import json
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import audit_western_names as western
import verify_hinojos_archive as hinojos


TEI = "http://www.tei-c.org/ns/1.0"


def certificate_sample(lab, label="S6 (500 cm)", measured=3990, conventional=4370):
    return (
        f"Beta - {lab}    {measured} +/- 45 BP    −1.8 o/oo    {conventional} +/- 40 BP\n"
        f"SAMPLE : Hinojos Project: {label}\n"
        "ANALYSIS : AMS-Standard delivery\n"
        "MATERIAL/PRETREATMENT : (shell) acid etch\n"
    )


class WesternNameTests(unittest.TestCase):
    def test_accent_insensitive_name_matches_keep_token_positions(self):
        self.assertEqual(
            western.hits("προἌτλας Ἄτλας–Γαδείρων, Εὔμηλος."),
            [[1, "atlas", "ατλασ"], [1, "gadeira", "γαδειρων"], [2, "eumelos", "ευμηλοσ"]],
        )

    def test_span_uses_the_shortest_inclusive_interval(self):
        items = [
            [1, "atlas", "ατλασ"],
            [11, "eumelos", "ευμηλοσ"],
            [15, "gadeira", "γαδειρα"],
            [15, "atlas", "ατλασ"],
            [18, "eumelos", "ευμηλοσ"],
        ]
        self.assertEqual(western.span(items, {"atlas", "gadeira"}), 1)
        self.assertEqual(western.span(items, set(western.PATTERNS)), 4)
        self.assertIsNone(western.span(items[:1], {"atlas", "gadeira"}))

    def test_papyrus_reading_excludes_supplied_and_uncertain_names(self):
        column = ET.fromstring(f"""<ab xmlns="{TEI}"><lb n="1"/>Ποσει<lb n="2" break="no"/>δέων
            <supplied>Γάδειρα</supplied> Ἄτ<gap/>λας
            <choice><reg>Ἄτλας</reg><orig>Λύκος</orig></choice>
            <unclear>Εὔμηλος</unclear><note>Γάδειρα</note></ab>""")
        reading = western.papyrus_reading(column)
        self.assertEqual(" ".join(reading.split()), "Ποσειδέων […] Ἄτ […] λας Λύκος […]")
        self.assertEqual(western.hits(reading), [])

    def test_restored_labels_follow_line_boundaries_and_extant_text(self):
        column = ET.fromstring(f"""<ab xmlns="{TEI}">
            <lb n="4"/>  <supplied>Ἄτλας</supplied><gap/>
            <lb n="4"/><gap unit="line"/>
            <lb n="8"/><supplied>Γαδ</supplied>ειρα
            <lb n="12"/><note><supplied>Γάδειρα</supplied></note><gap/>
            <lb n="15"/><hi><supplied>Εὔμηλος</supplied></hi>
            <lb n="29"/><supplied/>
            <lb n="37"/><supplied>Γάδειρα</supplied>
        </ab>""")
        self.assertEqual(western.supplied_only_line_labels(column), ["4", "15", "37"])

    def test_changed_witness_fails_the_source_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            witness = Path(directory) / "witness.xml"
            pinned = b"<text>pinned</text>"
            digest = hashlib.sha256(pinned).hexdigest()
            witness.write_bytes(pinned)
            self.assertEqual(western.verified(witness, digest), pinned)
            witness.write_bytes(b"<text>edited</text>")
            with self.assertRaisesRegex(ValueError, "Source digest mismatch: witness.xml"):
                western.verified(witness, digest)

    def test_edited_greek_work_fails_before_edition_parsing(self):
        with tempfile.TemporaryDirectory() as directory:
            corpus = Path(directory)
            work = corpus / "work.xml"
            work.write_bytes(b"<text>edited</text>")
            pinned = b"<text>pinned</text>"
            blob = hashlib.sha1(f"blob {len(pinned)}\0".encode() + pinned).hexdigest()
            baseline = corpus / "baseline.json"
            baseline.write_text(json.dumps({"corpus": {"commit": "pinned", "work_count": 1}}))
            with (
                patch.object(western.greek, "DEFAULT_CORPUS", corpus),
                patch.object(western.greek, "DEFAULT_OUTPUT", baseline),
                patch.object(western.greek, "corpus_commit", return_value="pinned"),
                patch.object(western.greek, "greek_files", return_value=[("author", work)]),
                patch.object(western.subprocess, "check_output", return_value=f"100644 blob {blob}\twork.xml\n"),
                patch.object(western.greek, "title_and_text") as parse_edition,
            ):
                with self.assertRaisesRegex(ValueError, "Edition drift: work.xml"):
                    western.scan()
                parse_edition.assert_not_called()


class HinojosCertificateTests(unittest.TestCase):
    def test_measured_and_conventional_ages_keep_their_own_uncertainties(self):
        self.assertEqual(
            hinojos.parse(certificate_sample(287646), [287646]),
            {"287646": {"core": "S6", "depthCm": [500, 500], "material": "shell",
                        "measuredBP": [3990, 45], "delta13C": -1.8, "conventionalBP": [4370, 40]}},
        )

    def test_duplicate_lab_id_cannot_be_counted_twice(self):
        row = certificate_sample(287646)
        with self.assertRaisesRegex(ValueError, "duplicate 287646"):
            hinojos.parse(row + row, [287646])

    def test_missing_and_substituted_lab_ids_fail_inventory(self):
        row = certificate_sample(287646)
        for text in (row, row + certificate_sample(287648)):
            with self.subTest(text=text):
                with self.assertRaisesRegex(ValueError, "Unexpected certificate inventory"):
                    hinojos.parse(text, [287646, 287647])


class HinojosReconciliationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.phase = Path(directory.name)
        self.cache = self.phase / "certificates"
        self.cache.mkdir()
        reports = {
            ("oct.pdf", 2, 4): "".join(
                certificate_sample(lab, "S11 1100-1200 cm", 4450, 4860)
                for lab in range(284999, 285009)
            ),
            ("nov.pdf", 1, 1): "S6 (500 cm)",
            ("nov.pdf", 2, 2): "".join(
                certificate_sample(lab) for lab in range(287645, 287648)
            ) + certificate_sample(287648, "S11 1100-1200 cm", 6110, 6530),
            ("beta10.pdf", 2, 2): (
                certificate_sample(288897, "S1 (550-600 cm)")
                + certificate_sample(288898, "S1 (980-1020 cm)")
            ),
        }
        sources = {}
        for name in ("oct.pdf", "nov.pdf", "beta10.pdf"):
            fixture = f"%PDF-1.4\n{name}\n".encode()
            (self.cache / name).write_bytes(fixture)
            sources[name] = {"sha256": hashlib.sha256(fixture).hexdigest()}
        self.record = {
            "files": sources,
            "otherFilesInParentDirectory": {},
            "s6": {
                "labCore": "S6", "labDepthCm": 500, "labReportedAgeBP": 4370, "sigma": 40,
                "publishedDepthCm": 50, "boreholeBoxesCm": [[0, 470], [470, 770]],
            },
            "s11": {
                "twoBetaAssays": ["B-285007", "B-287648"], "certificateBinCm": [1100, 1200],
                "publishedEventBedCm": [1150, 1200],
            },
            "s1": {"reportDate": "2010-12-06", "paperCollectionMonth": "2016-07"},
        }
        self.write_record()
        for binding in (patch.object(hinojos, "PHASE", self.phase), patch.object(hinojos, "CACHE", self.cache)):
            binding.start()
            self.addCleanup(binding.stop)
        extraction = patch.object(hinojos, "extract", side_effect=lambda *key: reports[key])
        self.extract = extraction.start()
        self.addCleanup(extraction.stop)

    def write_record(self):
        (self.phase / "hinojos-csic-records.json").write_text(json.dumps(self.record))

    def test_lab_labels_are_not_replaced_with_paper_contexts(self):
        result = hinojos.reconcile()
        self.assertEqual(len(result["assays"]), 16)
        self.assertEqual(result["assays"]["287646"]["depthCm"], [500, 500])
        self.assertEqual(result["s6DepthDifferenceCm"], 450)
        self.assertEqual(result["s6LabBoxIfLiteral"], 2)
        self.assertEqual(result["s6PaperBoxIfSameCore"], 1)
        for lab in ("285007", "287648"):
            self.assertEqual(result["assays"][lab]["depthCm"], [1100, 1200])
        self.assertEqual(result["s11WithinBinDifference14CYr"], 1670)
        self.assertTrue(result["s1BetaPredatesReportedDrilling"])

    def test_measurement_cannot_substitute_for_conventional_age(self):
        self.record["s6"]["labReportedAgeBP"] = 3990
        self.write_record()
        with self.assertRaisesRegex(ValueError, "S6 certificate and record disagree"):
            hinojos.reconcile()

    def test_box_boundary_does_not_assign_a_context(self):
        self.record["s6"]["publishedDepthCm"] = 470
        self.write_record()
        with self.assertRaisesRegex(ValueError, "Depth ambiguous at box boundary"):
            hinojos.reconcile()

    def test_drifted_pdf_is_rejected_before_text_extraction(self):
        (self.cache / "nov.pdf").write_bytes(b"%PDF-1.4\nrevised\n")
        with self.assertRaisesRegex(ValueError, "Verify source identity before use: nov.pdf"):
            hinojos.reconcile()
        self.extract.assert_not_called()


if __name__ == "__main__":
    unittest.main()
