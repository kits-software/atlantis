import json
import unittest
from xml.etree import ElementTree as ET

import helike_names as names


class HelikeNameTests(unittest.TestCase):
    def test_pinned_name_and_epithet_controls(self):
        report = json.loads(names.OUT.read_text(encoding="utf-8"))
        hits = report["hits"]
        explicit = {(r[0].split(".perseus-")[0], r[1], r[3], r[6])
                    for r in hits if r[6] in names.TARGET_CLASSES}
        self.assertEqual(explicit, {
            ("tlg0012.tlg001", "2.575", "Ἑλίκην", "achaean-helike"),
            ("tlg0012.tlg001", "8.203", "Ἑλίκην", "achaean-helike"),
            ("tlg0016.tlg001", "1.145.1", "Ἑλίκη", "achaean-helike"),
            ("tlg0016.tlg001", "1.145.1", "Βοῦρα", "achaean-boura"),
            ("tlg0543.tlg001", "2.41.7", "Ἑλίκης", "achaean-helike"),
            ("tlg0543.tlg001", "2.41.8", "Βοῦρα", "achaean-boura"),
            ("tlg0543.tlg001", "2.41.14", "Βούρᾳ", "achaean-boura"),
        })
        self.assertEqual({(r[1], r[3]) for r in hits if r[6] == "poseidon-epithet"},
                         {("20.404", "Ἑλικώνιον"), ("1.148.1", "Ἑλικωνίῳ")})
        self.assertEqual({(r[1], r[3]) for r in hits if r[6] == "other-helike"},
                         {("381", "Ἑλίκη"), ("475", "Ἑλίκην")})
        self.assertIn(("2.41.13", "Βούριοι", "boura-demonym"),
                      {(r[1], r[3], r[6]) for r in hits})
        self.assertEqual(len([r for r in hits if r[6] == "unresolved"]), 0)

    def test_comparator_denominator_and_negative_controls(self):
        report = json.loads(names.OUT.read_text(encoding="utf-8"))
        self.assertEqual(report["comparator"]["editionCount"], 255)
        self.assertEqual(report["comparator"]["tokens"], 2629309)
        self.assertEqual(report["counts"]["explicitTownNameTokens"], 7)
        self.assertEqual(report["counts"]["candidateTokens"], len(report["hits"]))
        self.assertEqual(len(report["hits"]), sum(report["counts"]["byClassification"].values()))
        for key, editions in [("Platonic files", 36), ("Timaeus", 1), ("Critias", 1),
                              ("Hellenica", 1), ("Xenophon", 14), ("Odyssey", 1)]:
            scope = report["coverage"][key]
            self.assertEqual(scope["editionCount"], editions)
            self.assertEqual(scope["explicitHelike"] + scope["explicitBoura"], 0)
        self.assertEqual({(r[1], r[3], r[6]) for r in report["hits"] if r[0].startswith("tlg0059.")},
                         {("39a", "ἕλικα", "common-word"), ("360c", "Ἑλίκων", "personal-name")})
        self.assertEqual({r[1] for r in report["hits"] if r[0].startswith("tlg0032.tlg001.")},
                         {"4.3.16", "4.3.17", "4.3.18", "4.3.19"})
        self.assertNotIn(report["laterStraboSpotChecksOutsideComparator"]["edition"],
                         {r[0] for r in report["hits"]})

    def test_source_spelling_citations_and_note_exclusion(self):
        node = ET.fromstring(
            '<text xmlns="http://www.tei-c.org/ns/1.0"><body>'
            '<div subtype="Book" n="2"><l n="3">Βοῦρα <note>Βοῦρα</note>'
            '<bibl>Ἑλίκην</bibl> Βούρᾳ <hi>Ἑλίκην</hi></l></div>'
            '<div subtype="epigram" n="6"><l n="2">Ἑλικῶνος</l></div>'
            '</body></text>'
        )
        words, refs = names.read_text(node)
        self.assertEqual(words, ["βουρα", "βουρα", "ελικην", "ελικωνοσ"])
        self.assertEqual(refs, ["2.3", "2.3", "2.3", "6.2"])
        self.assertEqual(names.printed_forms(node, words, iter(range(len(words)))),
                         {0: "Βοῦρα", 1: "Βούρᾳ", 2: "Ἑλίκην", 3: "Ἑλικῶνος"})
        with self.assertRaises(ValueError):
            names.read_text(ET.fromstring("<text/>"))
        with self.assertRaises(ValueError):
            names.printed_forms(node, ["βουραν"], iter([0]))

    def test_same_spelling_does_not_assign_the_constellation_to_achaea(self):
        # A constructed same-spelling control, not a quoted passage.
        greek = names.passage.greek.normalize_greek
        word = greek("Ἑλίκη")
        self.assertEqual(names.probe_for(word), "helike")
        self.assertEqual(names.classify(names.review_index(), ("synthetic", "1", word))[0], "unresolved")
        self.assertNotIn("constellation", names.TARGET_CLASSES)
        self.assertIsNone(names.probe_for(greek("ἑλίκωπες")))
        self.assertEqual(names.probe_for(greek("Ἑλικῶνι")), "helikon-lookalike")
        self.assertEqual(names.probe_for(greek("Ἑλικωνίῳ")), "helikonios-shaped")

    def test_frozen_local_replay(self):
        if not (names.passage.greek.DEFAULT_CORPUS.is_dir() and names.passage.CACHE.is_dir()):
            self.skipTest("pinned local Greek TEI cache required")
        regenerated = names.render(names.build())
        self.assertEqual(regenerated, names.OUT.read_text(encoding="utf-8"))
