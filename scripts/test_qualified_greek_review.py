from __future__ import annotations

import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_qualified_greek_review as review_validator


PACKETS = ROOT / "research/phase2/qualified-greek-review-packets.json"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    value.update(path.read_bytes())
    return value.hexdigest()


def valid_review() -> dict:
    packets = json.loads(PACKETS.read_text(encoding="utf-8"))
    packet_reviews = []
    for packet in packets["packets"]:
        occurrences = [
            {
                "mentionId": occurrence["mentionId"],
                "sourceSpan": occurrence["sourceSpan"],
                "stableLexemeId": f"LEX-{packet['packetId'][2:10]}-{occurrence['mentionId']}",
                "lemma": occurrence["surface"],
                "morphology": "fixture-only",
                "decision": "uncertain",
            }
            for occurrence in packet["occurrences"]
        ]
        packet_reviews.append(
            {
                "packetId": packet["packetId"],
                "identitySpans": [],
                "occurrences": occurrences,
                "residues": [],
                "morphologySufficient": "uncertain",
                "recognizability": "moderate",
                "decision": "uncertain",
                "notes": "Mechanical fixture only; no philological judgment is asserted.",
            }
        )
    return {
        "schemaVersion": "1.0.0",
        "reviewerId": "fixture-reviewer",
        "qualification": "Test fixture, not a qualified human reviewer.",
        "independence": {
            "hiddenCrosswalkSeen": False,
            "scoreKeySeen": False,
            "expectedAnswersSeen": False,
            "willLaterCode": False,
            "repositorySearched": False,
            "priorPassageFamiliarity": "fixture-only",
        },
        "inputs": {
            "witnessFreezeSha256": "b8fabc668ebc64b351660f94e34eb8422e681bf061949391b4abd176059bbbeb",
            "protocolSha256": "648b587e1f5e7f002923fad3d3fb60ac8c55e5df8abf8f696b48ad88b765f94c",
            "packetAssemblySha256": "9db1305b50ab5e5110c13f8c0794e8aeb88e5d569403557f19d1ca71980be505",
            "responseContractSha256": "580b2355f4882be6da1f5152d2b413bca889ceeba5dfeea875383e7e2a46b72c",
            "reviewOccurrenceFileSha256": digest(PACKETS),
        },
        "packetReviews": packet_reviews,
        "overallDecision": "uncertain",
        "attestation": "Mechanical test fixture; this is not a human attestation.",
    }


class QualifiedGreekReviewValidationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.packet_file = json.loads(PACKETS.read_text(encoding="utf-8"))

    def test_complete_fixture_passes(self) -> None:
        self.assertEqual(
            review_validator.validate(valid_review(), self.packet_file, PACKETS), []
        )

    def test_quote_tamper_fails(self) -> None:
        review = valid_review()
        review["packetReviews"][0]["occurrences"][0]["sourceSpan"]["quote"] += "x"
        issues = review_validator.validate(review, self.packet_file, PACKETS)
        self.assertTrue(any("quote does not equal" in issue for issue in issues))

    def test_duplicate_packet_fails(self) -> None:
        review = valid_review()
        review["packetReviews"][-1] = copy.deepcopy(review["packetReviews"][0])
        issues = review_validator.validate(review, self.packet_file, PACKETS)
        self.assertTrue(any("duplicate packetId" in issue for issue in issues))
        self.assertTrue(any("inventory does not match" in issue for issue in issues))

    def test_packet_file_hash_tamper_fails(self) -> None:
        review = valid_review()
        review["inputs"]["reviewOccurrenceFileSha256"] = "0" * 64
        issues = review_validator.validate(review, self.packet_file, PACKETS)
        self.assertTrue(any("review packet file" in issue for issue in issues))


if __name__ == "__main__":
    unittest.main()
