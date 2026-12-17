import json
import unittest
from xml.etree import ElementTree as ET

import delta_words as delta


class DeltaWordsTests(unittest.TestCase):
    def test_exact_phrase_requires_whole_consecutive_tokens_in_order(self):
        plural = delta.tokens(delta.PHRASES["plural"])
        singular = delta.tokens(delta.PHRASES["singular"])
        words = delta.tokens("πρῶτον ΟΥ ΓᾺΡ ἈΝΊΕΙ, ΤᾺ ΠΝΕΎΜΑΤΑ.")
        self.assertEqual(delta.exact_offsets(words, plural), [1])
        self.assertEqual(delta.exact_offsets(words, singular), [])
        for near_miss in ("γὰρ οὐ ἀνίει τὰ πνεύματα", "οὐ γὰρ ἀνίει γε τὰ πνεύματα", "οὐ γὰρ ἀνίει τὰ πνεύματάγε"):
            with self.subTest(near_miss=near_miss):
                self.assertEqual(delta.exact_offsets(delta.tokens(near_miss), plural), [])

    def test_prefix_pairs_accept_both_orders_and_enforce_distances(self):
        first = ["ανεμοι", *["φησι"] * 9, "ανιησι", *["φησι"] * 10, "πνευμα"]
        second = ["ανιεσθαι", *["φησι"] * 19, "πνευματα", "ανεμοσ"]
        found = delta.scan({1: {"1": first, "2": second}})
        self.assertEqual(found["total"]["proximity"], {
            "within10": {"chapters": 1, "pairs": 1},
            "within20": {"chapters": 2, "pairs": 3},
            "wholeChapter": {"chapters": 2, "pairs": 4},
        })
        self.assertEqual([(p["releaseToken0"], p["windToken0"]) for p in found["proximityHits"][0]["pairs"]],
                         [(10, 0), (10, 21)])
        self.assertEqual(len(delta.prefix_pairs(["ανιεμεν", "πνευματα"])), 1)
        self.assertEqual(delta.prefix_pairs(["προανιει", "ανιεμεν", "καταπνευμα"]), [])

    def test_no_matching_across_divisions_or_in_editorial_text(self):
        first = ET.fromstring("<div>οὐ γὰρ <note>πνεύματα</note>ἀνίει τὰ</div>")
        second = ET.fromstring("<div>πνεύματα<del>οὐ γὰρ ἀνίει τὸ πνεῦμα</del></div>")
        chapters = {"1": delta.tokens(delta.body(first)), "2": delta.tokens(delta.body(second))}
        result = delta.scan({1: chapters})
        self.assertEqual(result["total"]["tokens"], 5)
        self.assertEqual(result["exactHits"], [])
        self.assertEqual(result["proximityHits"], [])

    def test_rejects_a_missing_book(self):
        _, raw = delta.canonical("tlg0016.tlg001")
        doc = ET.fromstring(raw)
        edition = doc.find(".//{*}body/{*}div")
        edition.remove(edition[-1])
        with self.assertRaisesRegex(ValueError, r"Herodotus books: missing \['9'\]"):
            delta.load_chapters(doc)

    def test_rejects_chapter_label_drift(self):
        _, raw = delta.canonical("tlg0016.tlg001")
        for labels, failure in ((["1", "1"], r"missing \['2'\].*repeated \['1'\]"),
                                (["2", "1"], "out-of-order"), (["1", "bad"], r".*unexpected \['bad'\]")):
            with self.subTest(labels=labels):
                doc = ET.fromstring(raw)
                book = delta.section(doc, ("book", 1))
                for node, label in zip(book, labels):
                    node.set("n", label)
                with self.assertRaisesRegex(ValueError, f"Herodotus book 1: {failure}"):
                    delta.load_chapters(doc)

    def test_rejects_unexpected_empty_text_or_restored_deleted_text(self):
        _, raw = delta.canonical("tlg0016.tlg001")
        for book, ch, replacement, failure in ((1, 1, None, "empty running text"),
                                               (6, 122, "πνεῦμα", "expected only text marked as deleted")):
            with self.subTest(book=book, chapter=ch):
                doc = ET.fromstring(raw)
                node = delta.section(doc, ("book", book), ("chapter", ch))
                node[:] = []
                node.text = replacement
                with self.assertRaisesRegex(ValueError, failure):
                    delta.load_chapters(doc)

    def test_pinned_replay(self):
        rendered = delta.render().encode("utf-8")
        self.assertEqual(rendered, delta.OUT.read_bytes())
        report = json.loads(rendered)
        coverage = report["coverage"]
        self.assertEqual(list(coverage["books"]), list("123456789"))
        self.assertEqual([(rows["chapterDivisions"], rows["runningTextChapterDivisions"], rows["tokens"])
                          for rows in coverage["books"].values()], [
            (216, 216, 29027), (188, 188, 24637), (160, 160, 21123), (205, 205, 22388), (133, 133, 14785),
            (144, 143, 15505), (257, 257, 26696), (151, 151, 15764), (124, 124, 14795),
        ])
        self.assertEqual(coverage["total"], {
            "chapterDivisions": 1578, "numberedChapterGroups": 1534, "runningTextChapterDivisions": 1577,
            "tokens": 184720, "exactOccurrences": {"plural": 1, "singular": 1},
            "proximity": {key: {"chapters": 2, "pairs": 4} for key in delta.WINDOWS},
        })
        self.assertEqual(coverage["exactHits"], [
            {"chapter": "2.113", "form": "plural", "startToken0": 36},
            {"chapter": "4.152", "form": "singular", "startToken0": 57},
        ])
        self.assertEqual({row["chapter"]: [pair["distance"] for pair in row["pairs"]]
                          for row in coverage["proximityHits"]}, {"2.113": [10, 2], "4.152": [4, 2]})
        self.assertEqual(coverage["letteredGroupingSensitivity"], {"groupsExamined": 11, "groupsWithBothPrefixFamilies": []})
        hdt = report["witnesses"]["Herodotus"]
        self.assertEqual(hdt["fileSha256"], "03836a4c33ad93a72391bac4bb945137752fefd2a3ae2e954b631f1ee1f39ada")
        self.assertEqual(list(hdt["checks"]), [
            "1.29", "1.30.1", "2.28", "2.113", "2.114", "2.115", "2.118", "2.177", "2.178", "2.179", "4.152",
        ])
        od = report["witnesses"]["Odyssey"]
        self.assertEqual(od["fileSha256"], "184fa4fc598f0cd9d2964b17eaabe36bd9c61d44c2eae264c4b016feacf28530")
        self.assertEqual(list(od["checks"]), ["4.225–230"])


if __name__ == "__main__":
    unittest.main()
