"""Replay the Egyptian and Samian wind readings in the pinned Greek editions."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from string import ascii_uppercase
from xml.etree import ElementTree as ET

from kerne_text import REV, body, section, tokens
from water_text import PHASE, ROOT, canonical, reading, verse_text, witness

OUT = PHASE / "delta-words.json"
LAST_CHAPTER = (216, 182, 160, 205, 126, 140, 239, 144, 122)
LETTERED = {
    2: {121: "ABCDEF"}, 5: {92: "ABCDEFG"}, 6: {86: "ABCD"},
    7: {8: "ABCD", 9: "ABC", 10: "ABCDEFGH", 16: "ABC"},
    8: {60: "ABC", 68: "ABC", 140: "AB"}, 9: {7: "AB"},
}
REPLACED_BASES = {8: {140}}
DELETED_DIVISION = "6.122"
PHRASES = {"plural": "οὐ γὰρ ἀνίει τὰ πνεύματα", "singular": "οὐ γὰρ ἀνίει τὸ πνεῦμα"}
RELEASE = ("ανιει", "ανιησι", "ανιεσ", "ανιεμ")
WIND = ("πνευμ", "ανεμ")
WINDOWS = {"within10": 10, "within20": 20, "wholeChapter": None}
CHAPTER = "{*}div[@subtype='chapter']"


def division_labels(book, number):
    base = [] if number in REPLACED_BASES.get(book, ()) else [str(number)]
    return base + [f"{number}{suffix}" for suffix in LETTERED.get(book, {}).get(number, "")]


def require_labels(nodes, expected, scope):
    labels = [node.get("n") for node in nodes]
    if labels == expected:
        return
    counts = Counter(labels)
    missing = [label for label in expected if label not in counts]
    unexpected = [label for label in counts if label not in expected]
    repeated = [label for label, count in counts.items() if count > 1]
    if missing or unexpected or repeated:
        raise ValueError(f"{scope}: missing {missing[:8]}, unexpected {unexpected[:8]}, repeated {repeated[:8]}")
    raise ValueError(f"{scope}: out-of-order labels")


def load_chapters(doc):
    books = doc.findall(".//{*}div[@subtype='book']")
    require_labels(books, [str(n) for n in range(1, len(LAST_CHAPTER) + 1)], "Herodotus books")
    divisions = {}
    for book, (node, last) in enumerate(zip(books, LAST_CHAPTER), start=1):
        expected = [label for number in range(1, last + 1) for label in division_labels(book, number)]
        entries = node.findall(f".//{CHAPTER}")
        require_labels(entries, expected, f"Herodotus book {book}")
        if entries != list(node):
            raise ValueError(f"Herodotus book {book}: chapters must be all the direct children")
        divisions[book] = {}
        for label, entry in zip(expected, entries):
            words = tokens(body(entry))
            ref = f"{book}.{label}"
            if ref == DELETED_DIVISION:
                deleted = [token for item in entry.findall(".//{*}del") for token in tokens("".join(item.itertext()))]
                if words or not deleted:
                    raise ValueError(f"Herodotus {ref}: expected only text marked as deleted")
            elif not words:
                raise ValueError(f"Herodotus {ref}: empty running text")
            divisions[book][label] = words
    if len(doc.findall(f".//{CHAPTER}")) != sum(map(len, divisions.values())):
        raise ValueError("Herodotus: chapter outside an expected book")
    return divisions


def exact_offsets(words, phrase):
    size = len(phrase)
    assert size
    return [start for start in range(len(words) - size + 1) if words[start:start + size] == phrase]


def prefix_pairs(words):
    release = [(i, word) for i, word in enumerate(words) if word.startswith(RELEASE)]
    wind = [(i, word) for i, word in enumerate(words) if word.startswith(WIND)]
    return [
        {"releaseToken0": i, "releaseToken": verb, "windToken0": j, "windToken": noun, "distance": abs(i - j)}
        for i, verb in release for j, noun in wind
    ]


def counts(denominators, exact, proximity):
    return {
        **denominators,
        "exactOccurrences": {name: sum(hit["form"] == name for hit in exact) for name in PHRASES},
        "proximity": {name: window_counts(proximity, limit) for name, limit in WINDOWS.items()},
    }


def window_counts(proximity, limit):
    in_range = [sum(limit is None or pair["distance"] <= limit for pair in hit["pairs"]) for hit in proximity]
    return {"chapters": sum(n > 0 for n in in_range), "pairs": sum(in_range)}


def scan(divisions):
    patterns = {name: tokens(phrase) for name, phrase in PHRASES.items()}
    exact, proximity, books = [], [], {}
    grouped, grouped_hits = 0, []
    for book, chapters in divisions.items():
        book_exact, book_proximity = [], []
        for label, words in chapters.items():
            ref = f"{book}.{label}"
            for name, pattern in patterns.items():
                book_exact.extend({"chapter": ref, "form": name, "startToken0": i}
                                  for i in exact_offsets(words, pattern))
            pairs = prefix_pairs(words)
            if pairs:
                book_proximity.append({"chapter": ref, "pairs": pairs})
        for number in LETTERED.get(book, {}):
            grouped += 1
            words = [word for label in division_labels(book, number) for word in chapters[label]]
            if prefix_pairs(words):
                grouped_hits.append(f"{book}.{number}")
        books[str(book)] = counts({
            "chapterDivisions": len(chapters), "numberedChapterGroups": len({label.rstrip(ascii_uppercase) for label in chapters}),
            "runningTextChapterDivisions": sum(bool(words) for words in chapters.values()),
            "tokens": sum(map(len, chapters.values())),
        }, book_exact, book_proximity)
        exact.extend(book_exact)
        proximity.extend(book_proximity)
    denominators = {key: sum(item[key] for item in books.values()) for key in (
        "chapterDivisions", "numberedChapterGroups", "runningTextChapterDivisions", "tokens",
    )}
    return {
        "books": books, "total": counts(denominators, exact, proximity),
        "exactHits": exact, "proximityHits": proximity,
        "letteredGroupingSensitivity": {"groupsExamined": grouped, "groupsWithBothPrefixFamilies": grouped_hits},
    }


def herodotus_readings(doc):
    def passage(book, chapter, summary, anchors, part=None):
        parts = [("book", book), ("chapter", chapter)]
        if part is not None:
            parts.append(("section", part))
        return reading(body(section(doc, *parts)), summary, anchors)

    return {
        "1.29": passage(1, 29,
            "Solon gave Athens laws and sailed away for ten years. Amasis is named in the next chapter, not here.",
            ["Σόλων ἀνὴρ Ἀθηναῖος", "νόμους κελεύσασι ποιήσας", "ἀπεδήμησε ἔτεα δέκα", "θεωρίης πρόφασιν ἐκπλώσας"]),
        "1.30.1": passage(1, 30,
            "Herodotus puts Solon with Amasis in Egypt and with Croesus in Sardis. He names no Egyptian city or informant.",
            ["ὁ Σόλων", "ἐς Αἴγυπτον ἀπίκετο παρὰ Ἄμασιν", "ἐς Σάρδις παρὰ Κροῖσον"], part=1),
        "2.28": passage(2, 28,
            "The scribe of Athena's sacred funds at Sais claimed to know the Nile's sources. Herodotus says he seemed to be joking.",
            ["τοῦ δὲ Νείλου τὰς πηγὰς", "ἐν Σάι πόλι", "ὁ γραμματιστὴς τῶν ἱρῶν χρημάτων τῆς Ἀθηναίης",
             "ἔμοιγε παίζειν ἐδόκεε"]),
        "2.113": passage(2, 113,
            "Priests tell Herodotus that persistent winds carried Alexander (Paris) and Helen to Egypt's Canopic mouth. "
            "The guard of that mouth is a man named Thonis.",
            ["ἔλεγον δέ μοι οἱ ἱρέες ἱστορέοντι", "Ἀλέξανδρον ἁρπάσαντα Ἑλένην", PHRASES["plural"],
             "Κανωβικὸν καλεύμενον στόμα τοῦ Νείλου", "τὸν στόματος τούτου φύλακον", "τῷ οὔνομα ἦν Θῶνις"]),
        "2.114": passage(2, 114,
            "Thonis sends a message to Proteus in Memphis. Proteus replies with an order.",
            ["ὁ Θῶνις πέμπει", "ἐς Μέμφιν παρὰ Πρωτέα", "ἀγγελίην λέγουσαν", "ὁ Πρωτεὺς λέγοντα τάδε"]),
        "2.115": passage(2, 115,
            "Thonis seizes Alexander and detains his ships; he brings him, Helen and the goods to Memphis. Proteus keeps Helen and the goods.",
            ["ὁ Θῶνις συλλαμβάνει τὸν Ἀλέξανδρον", "τὰς νέας αὐτοῦ κατίσχει", "ἀνήγαγε ἐς Μέμφιν",
             "ὁ Πρωτεύς", "γυναῖκα μὲν ταύτην καὶ τὰ χρήματα", "τῷ Ἕλληνι ξείνῳ φυλάξω"]),
        "2.118": passage(2, 118,
            "The priests claim knowledge from Menelaus himself. In their account the Trojans say Helen and the goods "
            "are in Egypt, and the Greeks later send Menelaus to Proteus.",
            ["ἱστορίῃσι φάμενοι εἰδέναι παρʼ αὐτοῦ Μενέλεω", "μὴ μὲν ἔχειν Ἑλένην", "εἶναι αὐτὰ πάντα ἐν Αἰγύπτῳ",
             "αὐτὸν Μενέλεων ἀποστέλλουσι παρὰ Πρωτέα"]),
        "2.177": passage(2, 177,
            "Amasis institutes an annual declaration of livelihood. Herodotus says Solon took that law from Egypt for Athens.",
            ["Ἄμασις ἐστὶ ὁ καταστήσας", "ἀποδεικνύναι ἔτεος ἑκάστου", "ὅθεν βιοῦται", "Σόλων δὲ ὁ Ἀθηναῖος",
             "λαβὼν ἐξ Αἰγύπτου τοῦτον τὸν νόμον Ἀθηναίοισι ἔθετο"]),
        "2.178": passage(2, 178,
            "Amasis grants Naucratis to be settled by Greeks and grants places for altars and precincts to visiting traders.",
            ["φιλέλλην δὲ γενόμενος ὁ Ἄμασις", "ἔδωκε Ναύκρατιν πόλιν ἐνοικῆσαι", "ναυτιλλομένοισι ἔδωκε χώρους",
             "βωμοὺς καὶ τεμένεα θεοῖσι"]),
        "2.179": passage(2, 179,
            "Naucratis was formerly Egypt's only trading port in this account. Ships arriving at another Nile mouth had to swear it "
            "was unintentional and sail to the Canopic mouth; if contrary winds blocked them, they took the cargo by barge around the Delta.",
            ["μούνη Ναύκρατις ἐμπόριον", "χρῆν ὀμόσαι μὴ μὲν ἑκόντα ἐλθεῖν", "τῇ νηὶ αὐτῇ πλέειν ἐς τὸ Κανωβικόν",
             "πρὸς ἀνέμους ἀντίους πλέειν", "τὰ φορτία ἔδεε περιάγειν ἐν βάρισι περὶ τὸ Δέλτα"]),
        "4.152": passage(4, 152,
            "Kolaios is the captain of a Samian ship aiming for Egypt. On leaving the island, the Samians are driven by a persistent east wind "
            "through Heracles' Pillars to Tartessus. The account frames this as divine guidance.",
            ["τῆς ναύκληρος ἦν Κωλαῖος", "γλιχόμενοι Αἰγύπτου ἔπλεον", "ἀπηλιώτῃ ἀνέμῳ", PHRASES["singular"],
             "Ἡρακλέας στήλας διεκπερήσαντες", "ἀπίκοντο ἐς Ταρτησσόν", "θείῃ πομπῇ χρεώμενοι"]),
    }


def build():
    hdt_path, hdt = canonical("tlg0016.tlg001")
    doc = ET.fromstring(hdt)
    coverage = scan(load_chapters(doc))
    od_path, od = canonical("tlg0012.tlg002")
    od_reading = reading(verse_text(ET.fromstring(od), "book", 4, 225, 230),
        "The poem names Egyptian Polydamna, wife of Thon, as the source of Helen's drugs. "
        "The verses give Thon no office and do not identify him with the guard Thonis or name the Canopic mouth.",
        ["Διὸς θυγάτηρ ἔχε φάρμακα", "Πολύδαμνα πόρεν", "Θῶνος παράκοιτις Αἰγυπτίη"])
    return {
        "schemaVersion": 1,
        "sensitivity": "public",
        "witnesses": {
            "Herodotus": witness("A. D. Godley, Herodotus, 1920–1925", REV, hdt_path, hdt, herodotus_readings(doc)),
            "Odyssey": witness("A. T. Murray, The Odyssey, 1919", REV, od_path, od, {"4.225–230": od_reading}),
        },
        "search": {
            "normalization": "Running-text tokens fold case, combining accents and final sigma. "
                             "The extractor omits notes, deletions, bibliographies and running headers.",
            "chapterUnit": "One TEI chapter division; lettered divisions are separate. No matches cross these boundaries.",
            "numberingException": "There is no unsuffixed 8.140 in this edition; 8.140A and 8.140B are both included.",
            "runningTextException": "6.122 has only text marked deleted. Its division counts toward coverage, "
                                    "but it supplies no running-text tokens.",
            "exactPhrases": PHRASES,
            "exactRule": "Match consecutive normalized tokens in the supplied order.",
            "prefixes": {"release": RELEASE, "wind": WIND},
            "proximityRule": "Count every prefix-token pair within a division, in either order. Distance is the absolute "
                             "difference of zero-based token indices; adjacent tokens have distance 1.",
            "maximumDistanceByWindow": WINDOWS,
            "letteredGroupingRule": "Join each numbered group with lettered divisions and test co-presence of both prefixes. "
                                    "Co-presence is required for any added match across a lettered boundary.",
        },
        "coverage": coverage,
        "limits": [
            "Two textual uses of nearly the same wind wording in one author do not provide two independent witnesses. "
            "The wording does not establish a common source, historical voyages, or a route to Atlantis.",
            "Proximity is a literal prefix screen, not lemmatization or a census of wind and voyage language. "
            "These denominators refer only to this pinned Godley edition, not other editions or authors.",
            "The Solon visit, the Sais scribe and the Thonis/Proteus story are separate passages. These checks do not "
            "establish a Sais meeting, a shared informant, or a place-name identification.",
        ],
    }


def render():
    return json.dumps(build(), ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the local replay without writing")
    args = parser.parse_args()
    report = render().encode("utf-8")
    if args.check:
        if not OUT.is_file() or OUT.read_bytes() != report:
            raise SystemExit(f"Delta words replay drift: {OUT.relative_to(ROOT)}")
    else:
        OUT.write_bytes(report)
    print(f"Delta words {'checked' if args.check else 'saved'}: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
