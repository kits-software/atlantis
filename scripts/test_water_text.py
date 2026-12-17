import json
import unittest
from xml.etree import ElementTree as ET

import water_text as water


class WaterTextTests(unittest.TestCase):
    def test_pinned_replay(self):
        result = water.render()
        self.assertEqual(result, water.OUT.read_text(encoding="utf-8"))
        witnesses = json.loads(result)["text"]
        self.assertEqual({name: len(item["checks"]) for name, item in witnesses.items()},
                         {"Critias": 8, "Iliad": 1, "Odyssey": 1, "Herodotus": 1, "Strabo": 2})

    def test_out_of_passage_anchor_does_not_count(self):
        poem = ET.fromstring(
            '<TEI xmlns="http://www.tei-c.org/ns/1.0"><div subtype="Book" n="22">'
            '<l n="147">πηγαὶ <note>ψυχρῇ</note></l><l n="148">δοιαὶ</l>'
            '<l n="149">ψυχρῇ</l></div></TEI>'
        )
        excerpt = water.verse_text(poem, "Book", 22, 147, 148)
        self.assertEqual(water.check(excerpt, ["πηγαὶ δοιαὶ"])["startTokens0"], [0])
        with self.assertRaisesRegex(ValueError, "Check section and order at ψυχρῇ"):
            water.check(excerpt, ["πηγαὶ δοιαὶ", "ψυχρῇ"])

    def test_span_arithmetic_and_signed_margins(self):
        geometry = water.scale()
        self.assertEqual(geometry["spansStades"], {
            "landToLandDiameter": 21, "wholeRingFootprintDiameter": 27,
            "concentricWallSpan": 127, "radialSeaToCenter": 63.5,
        })
        self.assertEqual(geometry["comparisonWidthsKm"], [1.2, 2.2, 2.5])
        self.assertEqual([row["metresPerStade"] for row in geometry["scenarios"]], [157.5, 177, 185, 210])
        row = geometry["scenarios"][2]
        self.assertEqual(row["marginKmBySpan"]["landToLandDiameter"], [2.685, 1.685, 1.385])
        self.assertEqual(row["seaChannel"], {"lengthKm": 9.25, "widthMetres": 92.5, "depthMetres": 30.833333})


if __name__ == "__main__":
    unittest.main()
