from __future__ import annotations

import copy
import json
import unittest

import validate_textual_coder_output as validator


def span(text: str, start: int, end: int) -> dict[str, object]:
    return {"start": start, "end": end, "quote": text[start:end]}


def common_response(
    contract: dict[str, object], packet: dict[str, object]
) -> dict[str, object]:
    return {
        "schemaVersion": "1.0.0",
        "contractId": contract["contractId"],
        "ontologyHash": packet["ontologyHash"],
        "packetId": packet["packetId"],
        "maskedTextSha256": packet["maskedTextSha256"],
        "pass": packet["pass"],
        "decision": "coded",
        "abstentionReason": None,
        "confidence": 0.5,
        "languageArm": "greek_only",
        "recognitionDiagnostics": {
            "priorExposure": False,
            "authorGuess": "unknown",
            "workGuess": "unknown",
            "exactUnitGuess": "unknown",
            "roleGuess": "unknown",
            "bundleGuess": "unknown",
            "sourceGuessConfidence": 0,
            "recognitionChannels": ["none"],
        },
    }


class TextualCoderOutputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.contract = json.loads(validator.CONTRACT_PATH.read_text(encoding="utf-8"))
        cls.packets = json.loads(validator.PACKETS_PATH.read_text(encoding="utf-8"))

    def packet_with_mentions(self, coding_pass: str, minimum: int) -> dict[str, object]:
        return next(
            packet
            for packet in self.packets["passes"][coding_pass]
            if len(packet["entities"]) >= minimum
        )

    def relation_response(self) -> dict[str, object]:
        packet = self.packet_with_mentions("relation", 2)
        text = packet["maskedText"]
        first = text.index("⟦")
        first_end = text.index("⟧", first) + 1
        second = text.index("⟦", first_end)
        second_end = text.index("⟧", second) + 1
        response = common_response(self.contract, packet)
        response["annotations"] = [
            {
                "relationId": "R0001",
                "predicateId": packet["candidatePredicateIds"][0],
                "subject": {
                    "mentionIds": [packet["entities"][0]["localId"]],
                    "evidenceSpans": [span(text, first, first_end)],
                },
                "object": {
                    "mentionIds": [packet["entities"][1]["localId"]],
                    "evidenceSpans": [span(text, second, second_end)],
                },
                "status": {
                    "expression": "asserted",
                    "modality": "state",
                    "reportMode": "speaker_assertion",
                    "historicalTruth": "unassessed",
                },
                "evidenceSpans": [span(text, first, second_end)],
            }
        ]
        return response

    def coreference_response(self) -> dict[str, object]:
        packet = self.packet_with_mentions("coreference", 2)
        text = packet["maskedText"]
        first = text.index("⟦")
        second_end = text.index("⟧", text.index("⟦", first + 1)) + 1
        response = common_response(self.contract, packet)
        response["clusters"] = [
            {
                "clusterId": "C0001",
                "mentionIds": [
                    packet["entities"][0]["localId"],
                    packet["entities"][1]["localId"],
                ],
                "evidenceSpans": [span(text, first, second_end)],
            }
        ]
        return response

    def temporal_response(self) -> dict[str, object]:
        packet = self.packets["passes"]["temporal_causal"][0]
        text = packet["maskedText"]
        response = common_response(self.contract, packet)
        response["events"] = [
            {"eventId": "E0001", "mentionIds": [], "evidenceSpans": [span(text, 0, 1)]},
            {"eventId": "E0002", "mentionIds": [], "evidenceSpans": [span(text, 1, 2)]},
        ]
        response["edges"] = [
            {
                "edgeId": "EEDGE0001",
                "sourceEventId": "E0001",
                "targetEventId": "E0002",
                "relationClass": "temporal",
                "label": "before",
                "status": {
                    "expression": "asserted",
                    "modality": "state",
                    "reportMode": "speaker_assertion",
                    "historicalTruth": "unassessed",
                },
                "evidenceSpans": [span(text, 0, 2)],
            }
        ]
        return response

    def test_positive_fixtures_cover_all_three_passes(self) -> None:
        for response in (
            self.relation_response(),
            self.coreference_response(),
            self.temporal_response(),
        ):
            result = validator.validate_response(response, self.contract, self.packets)
            self.assertEqual(result["status"], "pass")

    def test_quote_must_match_nfc_code_point_slice(self) -> None:
        response = self.relation_response()
        response["annotations"][0]["evidenceSpans"][0]["quote"] = "wrong"
        with self.assertRaisesRegex(validator.ResponseValidationError, "does not equal"):
            validator.validate_response(response, self.contract, self.packets)

    def test_unknown_mentions_and_cross_class_edges_fail(self) -> None:
        relation = self.relation_response()
        relation["annotations"][0]["subject"]["mentionIds"] = ["M9999"]
        with self.assertRaisesRegex(validator.ResponseValidationError, "unknown packet"):
            validator.validate_response(relation, self.contract, self.packets)
        temporal = self.temporal_response()
        temporal["edges"][0]["label"] = "explicit_cause"
        with self.assertRaisesRegex(validator.ResponseValidationError, "not valid for temporal"):
            validator.validate_response(temporal, self.contract, self.packets)

    def test_abstention_requires_reason_and_empty_payload(self) -> None:
        response = self.coreference_response()
        response["decision"] = "abstain"
        response["abstentionReason"] = "grammar is insufficient"
        with self.assertRaisesRegex(validator.ResponseValidationError, "empty pass payload"):
            validator.validate_response(response, self.contract, self.packets)
        response["clusters"] = []
        self.assertEqual(
            validator.validate_response(response, self.contract, self.packets)["status"],
            "pass",
        )

    def test_extra_fields_fail_closed(self) -> None:
        response = copy.deepcopy(self.relation_response())
        response["sourceTitle"] = "leak"
        with self.assertRaisesRegex(validator.ResponseValidationError, "extra"):
            validator.validate_response(response, self.contract, self.packets)

    def test_public_recognition_choices_are_opaque(self) -> None:
        serialized = json.dumps(self.contract, ensure_ascii=False)
        for leaked_label in (
            "AF-HOMER",
            "AF-HERODOTUS",
            "odyssey",
            "thucydides",
            "persians",
        ):
            self.assertNotIn(leaked_label, serialized)
        choices = self.contract["passSchemas"]["relation"]["properties"][
            "recognitionDiagnostics"
        ]["properties"]
        self.assertTrue(
            all(
                value.startswith("AUTHOR-") or value in {"other", "unknown"}
                for value in choices["authorGuess"]["enum"]
            )
        )
        self.assertTrue(
            all(
                value.startswith("WORK-") or value in {"other", "unknown"}
                for value in choices["workGuess"]["enum"]
            )
        )


if __name__ == "__main__":
    unittest.main()
