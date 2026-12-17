from __future__ import annotations

import copy
import itertools
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_qualified_akkadian_review as validator


def qualification() -> dict[str, str]:
    return {
        "training": "Doctoral training in Akkadian language and cuneiform philology.",
        "akkadianCompetence": "Advanced reading competence across Neo-Assyrian edited texts.",
        "neoAssyrianExperience": "Substantive research experience with Neo-Assyrian royal inscriptions.",
        "textualCriticismExperience": "Experience distinguishing compositions, recensions, and physical exemplars.",
        "editorialConflicts": "No known conflict with the reviewed editorial project.",
    }


def recognition() -> dict[str, str]:
    return {
        "level": "not_recognized",
        "firstRecognitionPoint": "No recognition during this locked stage.",
        "basis": "The excerpt was reviewed under its opaque packet identifier.",
    }


def analysis() -> dict[str, object]:
    return {
        "grammaticalAgents": ["speaker"],
        "patients": ["object"],
        "places": [],
        "proximateMechanisms": ["indeterminate"],
        "intentionality": "indeterminate",
        "physicality": "indeterminate",
        "divineCausalFrame": "indeterminate",
        "waterRole": "indeterminate",
        "historicalRealityStatus": "not_adjudicable_from_rhetoric",
        "eventSequence": ["One grammatically bounded action is asserted."],
        "confidence": "moderate",
        "basis": "The classification is limited to the supplied source-language surface and damage signals.",
    }


def source_response() -> dict[str, object]:
    packets = json.loads(validator.SOURCE.read_text(encoding="utf-8"))["packets"]
    reviews = []
    for packet in packets:
        line = packet["sourceLines"][0]
        reviews.append(
            {
                "packetId": packet["packetId"],
                "decision": "reviewed",
                "recognition": recognition(),
                "abstentionReason": "",
                "clauses": [
                    {
                        "clauseId": "C01",
                        "evidenceLineIds": [line["lineId"]],
                        "sourceQuote": line["transliteration"],
                        "translation": "Independent test translation of the supplied clause.",
                        "materialLemmataAndMorphology": ["test lemma with parsed morphology"],
                        "restorationMaterial": "uncertain",
                        "notes": "Fixture only; this is not a philological judgment.",
                    }
                ],
                "linguisticAnalysis": analysis(),
                "sourceState": "indeterminate",
                "compositeEditionRisk": "indeterminate",
                "notes": "Mechanical positive fixture only.",
            }
        )
    return {
        "schemaVersion": "1.0.0",
        "stage": "source_linguistic",
        "reviewerId": "reviewer_fixture",
        "qualification": qualification(),
        "independence": {
            "laterFilesSeen": False,
            "expectedAnswersSeen": False,
            "priorAuditInterpretationSeen": False,
            "repositorySearched": False,
            "qidOrExcerptSearched": False,
            "willRunLaterRelationSearch": False,
            "externalResourcesConsulted": ["A declared standard lexicon"],
        },
        "inputs": {"sourceOnlyPacketFileSha256": validator.digest(validator.SOURCE)},
        "packetReviews": reviews,
        "completedAt": "2026-08-23T10:00:00Z",
        "attestation": "I attest that this fixture follows the source-only response contract.",
    }


def pair_review(source_a: str, source_b: str) -> dict[str, object]:
    return {
        "packetIdA": source_a,
        "packetIdB": source_b,
        "samePolityPlace": "uncertain",
        "chronology": "uncertain",
        "actors": "uncertain",
        "eventSequence": "uncertain",
        "physicalMechanism": "uncertain",
        "compositionHistory": "uncertain",
        "exemplarRelation": "uncertain",
        "historicalEventRelation": "indeterminate",
        "literaryRelation": "indeterminate",
        "directionality": "indeterminate",
        "independentOriginStatus": "indeterminate",
        "evidence": "The fixture intentionally makes no historical or textual-lineage judgment.",
        "alternatives": ["Further specialist evidence is required."],
    }


class QualifiedAkkadianReviewTest(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.temp = Path(self.directory.name)
        self.source = source_response()
        self.source_path = self.temp / "source.json"
        self.source_path.write_text(json.dumps(self.source) + "\n", encoding="utf-8")

    def tearDown(self) -> None:
        self.directory.cleanup()

    def test_frozen_artifacts_pass(self) -> None:
        self.assertEqual([], validator.validate_artifacts())

    def test_source_response_passes(self) -> None:
        self.assertEqual([], validator.validate_review(self.source, None))

    def test_source_hash_and_quote_tampering_fail(self) -> None:
        changed = copy.deepcopy(self.source)
        changed["inputs"]["sourceOnlyPacketFileSha256"] = "0" * 64
        changed["packetReviews"][0]["clauses"][0]["sourceQuote"] = "not in the packet"
        issues = validator.validate_review(changed, None)
        self.assertTrue(any("hash mismatch" in issue for issue in issues))
        self.assertTrue(any("quote is not in evidence lines" in issue for issue in issues))

    def translation_response(self) -> dict[str, object]:
        packets = json.loads(validator.TRANSLATION.read_text(encoding="utf-8"))["packets"]
        return {
            "schemaVersion": "1.0.0",
            "stage": "translation_comparison",
            "reviewerId": "reviewer_fixture",
            "qualification": qualification(),
            "inputs": {
                "translationPacketFileSha256": validator.digest(validator.TRANSLATION),
                "ownSourceResponseSha256": validator.digest(self.source_path),
            },
            "sourceLockRecord": {
                "responseSha256s": [validator.digest(self.source_path), "1" * 64],
                "lockedAt": "2026-08-23T10:01:00Z",
                "nextFileReleasedAt": "2026-08-23T10:02:00Z",
            },
            "packetReviews": [
                {
                    "packetId": packet["packetId"],
                    "recognition": recognition(),
                    "fidelity": "indeterminate",
                    "differences": [],
                    "revisesLockedSourceJudgment": False,
                    "revisionExplanation": "",
                    "notes": "Mechanical positive fixture only.",
                }
                for packet in packets
            ],
            "completedAt": "2026-08-23T11:00:00Z",
            "attestation": "I attest that the source response was locked before translation release.",
        }

    def test_translation_lock_passes_and_timestamp_reversal_fails(self) -> None:
        response = self.translation_response()
        self.assertEqual([], validator.validate_review(response, self.source_path))
        response["sourceLockRecord"]["nextFileReleasedAt"] = "2026-08-23T09:00:00Z"
        issues = validator.validate_review(response, self.source_path)
        self.assertTrue(any("timestamps are out of order" in issue for issue in issues))

    def lineage_response(self, translation_path: Path) -> dict[str, object]:
        packet_ids = sorted(json.loads(validator.LINEAGE.read_text(encoding="utf-8"))["cards"][index]["packetId"] for index in range(6))
        controls = json.loads(validator.LINEAGE.read_text(encoding="utf-8"))["controlPairs"]
        response = {
            "schemaVersion": "1.0.0",
            "stage": "lineage",
            "reviewerId": "reviewer_fixture",
            "qualification": qualification(),
            "inputs": {
                "lineageCardFileSha256": validator.digest(validator.LINEAGE),
                "ownTranslationResponseSha256": validator.digest(translation_path),
            },
            "translationLockRecord": {
                "responseSha256s": [validator.digest(translation_path), "2" * 64],
                "lockedAt": "2026-08-23T11:01:00Z",
                "nextFileReleasedAt": "2026-08-23T11:02:00Z",
            },
            "lineageReviews": [
                {
                    "packetId": packet_id,
                    "editedUnit": "indeterminate",
                    "physicalExemplarAssessment": "Requires qualified specialist adjudication.",
                    "compositionDateAssessment": "Indeterminate in this fixture.",
                    "objectDateAssessment": "Indeterminate in this fixture.",
                    "eventDateAssessment": "Indeterminate in this fixture.",
                    "readingsDependentOnReconstruction": [],
                    "modernEditorialLineage": "Not adjudicated by the mechanical fixture.",
                    "independenceRisks": ["One ORACC distribution lineage"],
                    "confidence": "low",
                    "basis": "The fixture validates fields and inventory without making a lineage claim.",
                }
                for packet_id in packet_ids
            ],
            "pairwiseReviews": [pair_review(a, b) for a, b in itertools.combinations(packet_ids, 2)],
            "controlReviews": [
                {
                    "controlId": control["controlId"],
                    "assessment": pair_review(
                        control["sourceA"]["oraccTextId"], control["sourceB"]["oraccTextId"]
                    ),
                }
                for control in controls
            ],
            "overallAssessment": {
                "safeClaims": [],
                "unsafeClaims": ["No substantive claim is supported by a mechanical fixture."],
                "unresolvedDisagreements": ["Human review has not occurred."],
            },
            "completedAt": "2026-08-23T12:00:00Z",
            "attestation": "I attest that this is a structural fixture and not a specialist review result.",
        }
        return response

    def test_lineage_inventory_passes_and_missing_pair_fails(self) -> None:
        translation = self.translation_response()
        translation_path = self.temp / "translation.json"
        translation_path.write_text(json.dumps(translation) + "\n", encoding="utf-8")
        response = self.lineage_response(translation_path)
        self.assertEqual([], validator.validate_review(response, translation_path))
        response["pairwiseReviews"].pop()
        issues = validator.validate_review(response, translation_path)
        self.assertTrue(any("15 unordered packet pairs" in issue for issue in issues))


if __name__ == "__main__":
    unittest.main()
