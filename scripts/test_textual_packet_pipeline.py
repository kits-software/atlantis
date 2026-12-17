from __future__ import annotations

import re
import unittest
import xml.etree.ElementTree as ET

import freeze_textual_witnesses as witnesses
import generate_masked_textual_packets as packets


TEI = "http://www.tei-c.org/ns/1.0"


class TextualPacketPipelineTests(unittest.TestCase):
    def test_choice_emits_one_preferred_branch(self) -> None:
        node = ET.fromstring(
            f"""<p xmlns="{TEI}">alpha
            <choice><sic>wrong</sic><corr>right</corr></choice> omega
            <del>deleted</del><gap/> end</p>"""
        )
        value = witnesses.node_text(node)
        self.assertEqual(value, "alpha right omega ⟦TEXTUAL_LACUNA⟧ end")
        self.assertNotIn("wrong", value)
        self.assertNotIn("deleted", value)

    def test_automatic_mentions_never_assert_coreference(self) -> None:
        masked, entities, mask_map = packets.mask_text(
            "Ἀθήνη Ἀθήνη ΚΡΙ λόγος"
        )
        pairs = re.findall(r"⟦(M\d{4});(L\d{4})⟧", masked)
        self.assertEqual(len(pairs), 2)
        self.assertEqual(len({mention for mention, _ in pairs}), 2)
        self.assertEqual(len({alias for _, alias in pairs}), 2)
        self.assertIn("⟦TURN_BOUNDARY⟧", masked)
        self.assertEqual(set(mask_map), {entity["localId"] for entity in entities})

    def test_bundle_sort_uses_source_selector_not_freeze_order(self) -> None:
        later = {
            "workId": "odyssey",
            "selector": {
                "kind": "line-range",
                "containerSubtype": "book",
                "containerN": 24,
                "start": 400,
                "end": 410,
            },
        }
        earlier = {
            "workId": "odyssey",
            "selector": {
                "kind": "line-range",
                "containerSubtype": "book",
                "containerN": 1,
                "start": 10,
                "end": 20,
            },
        }
        self.assertEqual(
            sorted([later, earlier], key=packets.selector_order),
            [earlier, later],
        )


if __name__ == "__main__":
    unittest.main()
