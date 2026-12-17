"""Break the object join, search logic and source controls rather than testing only file presence."""
from __future__ import annotations

import json
import unittest

import disappearance_screen as vanish
import shoals_screen as shoals
import witness_route as route


class ObjectAndPacketControls(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(route.INPUT.read_text())
        self.early = json.loads((route.PHASE / "port-inputs.json").read_text())["urban"]["palacio"]
        self.page = route.pdf("cig13518.pdf", 1, 1)
        self.nine = route.pdf("palacios-9-2005.pdf", 13, 13)

    def test_compare_with_caption_not_unrelated_digit_hits(self):
        self.assertEqual(route.extract(), json.loads(route.OUT.read_text()))
        for value in ("A/DJ 8108/2", "different caption A/DJ 8108/1", "A/DJ 08108/1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                route.crosswalk(self.early, self.data["palacio"], self.page.replace("A/DJ 8108/1", value), self.nine)

    def test_same_number_other_trench_is_not_a_join(self):
        bad = self.nine.replace("118 y 121", "118 y 120")
        with self.assertRaises(ValueError):
            route.crosswalk(self.early, self.data["palacio"], self.page, bad)
        self.data["palacio"]["fieldMatrix"] = "UE 121"
        with self.assertRaises(ValueError):
            route.crosswalk(self.early, self.data["palacio"], self.page, self.nine)

    def test_changed_internal_text_anchor(self):
        self.data["plato"]["checks"]["004"]["109b"] = ["Ἀτλαντίς"]
        with self.assertRaisesRegex(ValueError, "109b"):
            route.internal(self.data["plato"])


class LexicalControls(unittest.TestCase):
    def test_minimal_ranges_exclude_nested_and_obey_edges(self):
        case = [(i, s, "") for i, s in enumerate("aaabbaca")]
        self.assertEqual(shoals.minimal_spans(case, ["a", "b"], 2), [(2, 3), (4, 5)])
        self.assertEqual(shoals.minimal_spans(case, ["a", "b", "c"], 2), [])
        self.assertEqual(shoals.minimal_spans(case, ["a", "b", "c"], 3), [(4, 6)])

    def test_attic_and_ionic_thalassa_and_real_gap(self):
        config = json.loads(vanish.CONFIG.read_text())
        for phrase in ("νῆσοι ἀφανιζοίατο κατὰ τῆς θαλάσσης.", "νῆσος κατὰ τῆς θαλάττης δῦσα ἠφανίσθη"):
            tokens = shoals.greek.normalize_greek(phrase).split()
            _, rows = vanish.formulas(tokens, config)
            self.assertIn(["katasea+vanish+island", 0, len(tokens)-1], [r[:3] for r in rows])
            tokens.insert(tokens.index("τησ"), "λογοσ")
            _, rows = vanish.formulas(tokens, config)
            self.assertFalse(any("katasea" in r[0] for r in rows))

    def test_whole_roster_replay_and_common_negative(self):
        result = json.loads(shoals.OUT.read_text())
        self.assertEqual(json.loads(json.dumps(shoals.scan())), result)
        self.assertEqual(result["counts"]["all"], [0, 1, 1])
        replay = vanish.scan()
        self.assertEqual(replay, json.loads(vanish.REPORT.read_text()))
        self.assertEqual(replay["tokens"], 891370)
        self.assertEqual(replay["counts"]["sea+vanish+island"], [1, 1, 1, 2, 2])
        self.assertEqual(replay["counts"]["katasea+vanish+island"], [1]*5)
        self.assertEqual([x[2] for x in replay["phraseOnlyReview"]], ["7.6.3", "7.235.2"])
        self.assertTrue(replay["controls"]["timaeus"])
        self.assertEqual(replay["controls"]["critias"], [])
        self.assertEqual([r[4] for r in replay["disappearance"] if r[1] == "sea+vanish+island"],
                         ["4.8.2", "7.6.3"])
        self.assertEqual([r[4] for r in replay["navigationLocators"] if r[1] == "all"], ["7.198.1"])
