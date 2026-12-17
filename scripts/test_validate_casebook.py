from __future__ import annotations

import unittest

from validate_casebook import validate_casebook


class ValidateCasebookTests(unittest.TestCase):
    def test_accepts_public_source_with_explicit_epistemic_role(self) -> None:
        case = {
            "authorization": {"authenticatedPlatforms": []},
            "sources": [
                {
                    "sourceId": "SRC-1",
                    "kind": "primary-measurement",
                    "accessBasis": "public",
                }
            ],
        }

        self.assertEqual(validate_casebook(case), [])

    def test_rejects_duplicate_invalid_and_unauthorized_sources(self) -> None:
        case = {
            "authorization": {"authenticatedPlatforms": ["example"]},
            "sources": [
                {
                    "sourceId": "SRC-1",
                    "kind": "primary-measurement",
                    "accessBasis": "public",
                },
                {
                    "sourceId": "SRC-1",
                    "kind": "rumour",
                    "accessBasis": "user-authorized",
                    "platform": "unapproved",
                },
                {
                    "sourceId": "SRC-3",
                    "kind": "lead-only",
                    "accessBasis": "public",
                    "platform": "instagram",
                },
            ],
        }

        issues = validate_casebook(case)

        self.assertIn("research/case.json: duplicate sourceId SRC-1", issues)
        self.assertIn("research/case.json: sources[1].kind is invalid", issues)
        self.assertIn(
            "research/case.json: sources[1].platform is not authorized", issues
        )
        self.assertIn(
            "research/case.json: sources[2] requires user-authorized access", issues
        )


if __name__ == "__main__":
    unittest.main()
