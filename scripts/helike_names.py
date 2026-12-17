"""Replay a bounded concordance for the Achaean names Helike and Boura."""
from __future__ import annotations

from collections import Counter
import json
import re
from xml.etree import ElementTree as ET

import passage_greek as passage


OUT = passage.PHASE / "helike-names.json"
TOKEN = re.compile(r"[α-ω]+")
FORMS = {
    "helike": ("ελικη", "ελικησ", "ελικην"),
    "helike-alpha-sensitivity": ("ελικα", "ελικασ", "ελικαν", "ελικ"),
    "boura": ("βουρα", "βουρασ", "βουραν"),
    "boura-eta-sensitivity": ("βουρη", "βουρησ", "βουρην"),
    "boura-lookalike-sensitivity": ("βυρα", "βυρασ", "βυραν", "βωρα", "βωρασ", "βωραν", "βωρου", "βωρω"),
    "helikon-lookalike": ("ελικων", "ελικωνοσ", "ελικωνι", "ελικωνα"),
    "other-place-lookalike": ("ελικρανον",),
}
PREFIX_PROBES = {"helikonios-shaped": "ελικωνι", "boura-ethnic-shaped": "βουρι"}
DISCOVERY_PREFIXES = ("ελικ", "βουρ", "βυρ", "βωρ")
EXACT_PROBES = {form: probe for probe, forms in FORMS.items() for form in forms}
TARGET_CLASSES = ("achaean-helike", "achaean-boura")
CLASSES = (*TARGET_CLASSES, "other-helike", "constellation", "poseidon-epithet",
           "boura-demonym", "mount-helikon", "helikon-derived", "other-place-name",
           "helikon-invocation", "personal-name", "common-word", "unresolved")

# One spelling can mean several things. Review is keyed to the edition's locus
# and normalized form, and every reviewed key must resolve exactly once.
REVIEW_GROUPS = (
    ("achaean-helike", "tlg0012.tlg001", "ελικην", ("2.575",),
     "Aigialos and nearby Achaean names in the Catalogue of Ships."),
    ("achaean-helike", "tlg0012.tlg001", "ελικην", ("8.203",),
     "Helike and Aegae receive gifts for Poseidon."),
    ("poseidon-epithet", "tlg0012.tlg001", "ελικωνιον", ("20.404",),
     "The title of the lord in a bull-sacrifice simile, not a town name."),
    ("achaean-helike", "tlg0016.tlg001", "ελικη", ("1.145.1",),
     "Listed among Achaean districts; refuge of the defeated Ionians."),
    ("achaean-boura", "tlg0016.tlg001", "βουρα", ("1.145.1",),
     "Listed immediately before Helike among the Achaean districts."),
    ("poseidon-epithet", "tlg0016.tlg001", "ελικωνιω", ("1.148.1",),
     "Qualifies Poseidon at the Panionion on Mycale, not a town name."),
    ("other-helike", "tlg0020.tlg003", "ελικη", ("381",),
     "Named with Iolcus and Arne; compare Strabo's distinct Thessalian Helike."),
    ("other-helike", "tlg0020.tlg003", "ελικην", ("475",),
     "Named near Trachis with Iolcus and Arne; same setting as Shield 381."),
    ("achaean-helike", "tlg0543.tlg001", "ελικησ", ("2.41.7",),
     "Explicitly swallowed by the sea before Leuctra in this later account."),
    ("achaean-boura", "tlg0543.tlg001", "βουρα", ("2.41.8",),
     "Nominative in the list of Achaean cities."),
    ("achaean-boura", "tlg0543.tlg001", "βουρα", ("2.41.14",),
     "Dative after ἐν; location of the ruler, not a catastrophe statement."),
    ("boura-demonym", "tlg0543.tlg001", "βουριοι", ("2.41.13",),
     "Inhabitants kill their tyrant; an ethnic plural, not the town lexeme."),
    ("common-word", "tlg0059.tlg031", "ελικα", ("39a",),
     "Accusative of ἕλιξ: the spiral motion of the circles."),
    ("personal-name", "tlg0059.tlg036", "ελικων", ("360c",),
     "The letter introduces a man named Helikon from Cyzicus."),
    ("mount-helikon", "tlg0032.tlg001", "ελικωνα", ("4.3.17", "4.3.19"),
     "The retreat toward Mount Helikon during the battle at Coronea."),
    ("mount-helikon", "tlg0032.tlg001", "ελικωνι", ("4.3.18",),
     "Mount Helikon in the same battle narrative."),
    ("mount-helikon", "tlg0032.tlg001", "ελικωνοσ", ("4.3.16",),
     "Mount Helikon in the same battle narrative."),
    ("mount-helikon", "tlg0032.tlg009", "ελικωνα", ("2.11", "2.12"),
     "The retreat toward Mount Helikon during the battle at Coronea."),
    ("mount-helikon", "tlg0032.tlg009", "ελικωνι", ("2.11",),
     "Mount Helikon in the same battle narrative."),
    ("mount-helikon", "tlg0032.tlg009", "ελικωνοσ", ("2.9",),
     "Mount Helikon in the same battle narrative."),
    ("mount-helikon", "tlg0006.tlg009", "ελικων", ("240",),
     "Mountain alongside Parnassus in the chorus's appeal."),
    ("mount-helikon", "tlg0020.tlg001", "ελικωνι", ("7",),
     "The mountain where the Muses dance."),
    ("mount-helikon", "tlg0020.tlg001", "ελικωνοσ", ("2", "23"),
     "The Muses' mountain named in the proem."),
    ("mount-helikon", "tlg0020.tlg002", "ελικωνοσ", ("639",),
     "Helikon beside Ascra."),
    ("helikon-invocation", "tlg0012.tlg003", "ελικωνοσ", ("6.2",),
     "A genitive of Helikon in an invocation of Poseidon, not the lexeme Helike. Referent not adjudicated."),
    ("helikon-derived", "tlg0006.tlg009", "ελικωνιαδων", ("791",),
     "Used of the Muses of Helikon."),
    ("helikon-derived", "tlg0011.tlg004", "ελικωνιδων", ("1107",),
     "Used of nymphs of Helikon."),
    ("helikon-derived", "tlg0020.tlg001", "ελικωνιαδων", ("1",),
     "Used of the Muses of Helikon."),
    ("helikon-derived", "tlg0020.tlg002", "ελικωνιαδεσσ", ("658",),
     "Used of the Muses of Helikon."),
    ("helikon-derived", "tlg0033.tlg004", "ελικωνιαδων", ("2.34",),
     "Names the Muses of Helikon."),
    ("helikon-derived", "tlg0033.tlg004", "ελικωνιαι", ("8.57",),
     "Describes the maidens of Helikon who sing the lament."),
    ("other-place-name", "tlg0543.tlg001", "ελικρανον", ("2.6.2",),
     "Helikranon, reached on campaign against the Illyrians, not Helike."),
    ("personal-name", "tlg0012.tlg001", "βωρου", ("5.44",),
     "Boros, father of Phaistos."),
    ("personal-name", "tlg0012.tlg001", "βωρω", ("16.177",),
     "Boros, son of Perieres."),
    ("common-word", "tlg0006.tlg009", "ελικ", ("399",),
     "Elided common form describing the serpent guarding the apples."),
    ("common-word", "tlg0006.tlg014", "ελικα", ("180",),
     "Vegetation by the water in the chorus's scene."),
    ("common-word", "tlg0006.tlg014", "ελικων", ("1331",),
     "Foliage for grazing flocks."),
    ("common-word", "tlg0006.tlg017", "ελικα", ("1170",),
     "A newly cut, curling growth from the mountains."),
    ("common-word", "tlg0012.tlg001", "ελικασ", ("9.466", "18.524", "21.448", "23.166"),
     "Describes cattle."),
    ("common-word", "tlg0012.tlg001", "ελικασ", ("18.401",),
     "Spiral ornaments among the smith's works."),
    ("common-word", "tlg0012.tlg002", "ελικασ", ("1.92", "4.320", "9.46", "11.289", "12.136", "24.66"),
     "Describes cattle."),
    ("common-word", "tlg0012.tlg002", "ελικων", ("22.292",),
     "Describes cattle."),
    ("common-word", "tlg0020.tlg002", "ελικασ", ("452", "795"),
     "Describes cattle."),
)

COVERAGE = {
    "Homeric files": ("tlg0012", 3),
    "Herodotus": ("tlg0016", 1),
    "Xenophon": ("tlg0032", 14),
    "Platonic files": ("tlg0059", 36),
    "Polybius": ("tlg0543", 1),
    "Iliad": ("tlg0012.tlg001", 1),
    "Odyssey": ("tlg0012.tlg002", 1),
    "Histories (Herodotus)": ("tlg0016.tlg001", 1),
    "Shield of Heracles": ("tlg0020.tlg003", 1),
    "Hellenica": ("tlg0032.tlg001", 1),
    "Timaeus": ("tlg0059.tlg031", 1),
    "Critias": ("tlg0059.tlg032", 1),
    "Histories (Polybius)": ("tlg0543.tlg001", 1),
}


def title_id(path):
    return path.name.split(".perseus-")[0]


def inventory():
    if passage.target.file_digest(passage.panel.CONFIG) != passage.panel.FROZEN:
        raise ValueError("Check Greek comparator config")
    groups, trees = passage.panel.first.inventory()
    settings = json.loads(passage.panel.CONFIG.read_text(encoding="utf-8"))
    groups["extension"], extension = passage.panel.extra(groups, trees["comparison"]["commit"], settings)
    baseline = json.loads(passage.OUT.read_text(encoding="utf-8"))
    paths = [p for paths in groups.values() for p in paths]
    if (len(paths) != 255 or len({title_id(p) for p in paths}) != len(paths)
            or baseline["tree"] != trees or baseline["extraTree"] != extension):
        raise ValueError("Different Greek comparator inventory from passage-greek")
    return groups, trees, extension, baseline["panels"]


def get_text(path):
    node = ET.parse(path).find(".//tei:text", passage.greek.TEI)
    if node is None:
        raise ValueError(f"Missing Greek TEI text: {path.name}")
    return node


def read_text(node):
    # Preserve book and epigram numbers without changing the token stream.
    for source, reader in (("Book", "book"), ("epigram", "poem")):
        for division in node.findall(f'.//tei:div[@subtype="{source}"]', passage.greek.TEI):
            division.set("subtype", reader)
    words, refs = passage.read(node)
    if not words or len(words) != len(refs):
        raise ValueError("Empty or misaligned Greek TEI text")
    return words, refs


def fragments(node):
    if node.tag.rsplit("}", 1)[-1] in {"note", "bibl"}:
        return
    if node.text:
        yield node.text
    for child in node:
        yield from fragments(child)
        if child.tail:
            yield child.tail


def source_offsets(fragment, normalized):
    # An iota subscript disappears during normalization. Keep an index
    # back to each original character so Βούρᾳ and Βοῦρα stay distinguishable.
    offsets, pieces = [], []
    for i, char in enumerate(fragment):
        piece = passage.greek.normalize_greek(char)
        offsets.extend([i] * len(piece))
        pieces.append(piece)
    if "".join(pieces) != normalized:
        raise ValueError("Cannot map Greek token to printed form")
    return [*offsets, len(fragment)]


def printed_forms(node, tokens, indices):
    wanted = iter(indices)
    index = next(wanted, None)
    if index is None:
        return {}
    offset, result = 0, {}
    for fragment in fragments(node):
        normalized = passage.greek.normalize_greek(fragment)
        matches = list(TOKEN.finditer(normalized))
        end = offset + len(matches)
        if index < end:
            offsets = source_offsets(fragment, normalized)
            while index is not None and index < end:
                match = matches[index - offset]
                if match[0] != tokens[index]:
                    raise ValueError("Greek reader and source offsets disagree")
                surface = fragment[offsets[match.start()]:offsets[match.end()]]
                if passage.greek.normalize_greek(surface) != tokens[index]:
                    raise ValueError(f"Incorrect source token boundary: {surface!r}")
                result[index] = surface
                index = next(wanted, None)
            if index is None:
                return result
        offset = end
    raise ValueError("Missing printed form")


def probe_for(word):
    if word in EXACT_PROBES:
        return EXACT_PROBES[word]
    for probe, prefix in PREFIX_PROBES.items():
        if word.startswith(prefix):
            return probe
    return None


def review_index():
    reviews = {}
    for label, work, word, loci, reason in REVIEW_GROUPS:
        if label not in CLASSES or probe_for(word) is None:
            raise ValueError(f"Invalid concordance review: {(work, word, label)}")
        for loc in loci:
            key = work, loc, word
            if key in reviews:
                raise ValueError(f"Repeated concordance review: {key}")
            reviews[key] = label, reason
    return reviews


def classify(reviews, key):
    return reviews.get(key, ("unresolved", "No contextual classification for this occurrence."))


def later_control(revision):
    # This edition is already verified for passage_greek. It is not a
    # member of its 255-file panel and these spot checks never enter totals.
    entry = passage.strabo(revision)["grc2"]
    path = passage.CACHE.parent / "gades" / entry["name"]
    words, refs = read_text(get_text(path))
    anchors = {
        "8.7.2": ["ησιοδοσ δε και αλλησ ελικησ μεμνηται θετταλικησ"],
        "8.7.4": ["τεταρτη βουρα μετ αυτην ελικη"],
    }
    return {
        "edition": path.name, "sha256": entry["sha256"],
        "checkedSections": passage.inspect(words, refs, anchors),
        "notes": {
            "8.7.2": "Strabo expressly distinguishes a Thessalian Helike in Hesiod.",
            "8.7.4": "Strabo lists the Achaean Boura and Helike, separately from that homonym.",
        },
    }


def build():
    groups, trees, extension, baseline = inventory()
    reviews = review_index()
    reviewed = Counter()
    matches, panels, files = [], {}, {}
    other_stem_forms = Counter()
    for panel, paths in groups.items():
        word_count = 0
        for path in paths:
            work = title_id(path)
            node = get_text(path)
            words, refs = read_text(node)
            word_count += len(words)
            found = []
            for i, word in enumerate(words):
                if word.startswith(DISCOVERY_PREFIXES):
                    probe = probe_for(word)
                    if probe is None:
                        other_stem_forms[word] += 1
                    else:
                        found.append((i, probe))
            surfaces = printed_forms(node, words, (i for i, _ in found))
            counts = Counter()
            for i, probe in found:
                key = work, refs[i], words[i]
                if refs[i] == "?":
                    raise ValueError(f"Missing citation for name candidate: {key}")
                label, reason = classify(reviews, key)
                if key in reviews:
                    reviewed[key] += 1
                counts[label] += 1
                matches.append([path.name, refs[i], i, surfaces[i], words[i], probe, label, reason])
            files[work] = (len(words), counts)
        panels[panel] = [len(paths), word_count]
    if panels != baseline:
        raise ValueError("The token denominator disagrees with passage-greek")
    if reviewed != Counter(reviews.keys()):
        raise ValueError("Contextual review keys are missing or ambiguous")
    outside = {"Diodorus Siculus": "tlg0060", "Strabo": "tlg0099", "Pausanias": "tlg0525"}
    if {work.split(".")[0] for work in files} & set(outside.values()):
        raise ValueError("Check claimed comparator exclusions")
    coverage = {}
    for name, (identifier, expected) in COVERAGE.items():
        included = [row for work, row in files.items() if work == identifier or work.startswith(identifier + ".")]
        if len(included) != expected:
            raise ValueError(f"Incomplete coverage for {name}")
        counts = sum((counts for _, counts in included), Counter())
        coverage[name] = {
            "editionCount": len(included), "tokens": sum(n for n, _ in included),
            "explicitHelike": counts[TARGET_CLASSES[0]], "explicitBoura": counts[TARGET_CLASSES[1]],
            "otherCandidateTokens": sum(n for label, n in counts.items() if label not in TARGET_CLASSES),
        }
    totals = Counter(row[6] for row in matches)
    return {
        "comparator": {"tree": trees, "extraTree": extension, "panels": panels, "editionCount": len(files),
                       "tokens": sum(words for words, _ in files.values())},
        "method": {
            "reader": "passage_greek / sicily_screen.read; Greek alphabet tokens, case/diacritics/iota subscript folded, "
                      "final sigma unified, notes/bibliographies skipped. Iliad Book and Homeric Epigrams divisions "
                      "mapped to the reader's book and poem subtypes for citations.",
            "matching": "Exact normalized forms plus listed exploratory prefixes; only context-reviewed Achaean "
                        "town names count. Alpha/eta/lookalike forms are sensitivity probes, not attested variants by fiat.",
            "normalizationCollision": "After accent and iota-subscript removal ελικη may include a dative, and "
                                      "βουρα includes both Βοῦρα and Βούρᾳ. Epithet, ethnic, other places, common "
                                      "words, persons and the constellation homonym do not count as Achaean town names.",
            "scope": "A literal token check in these editions, not a lemmatized or exhaustive ancient-text survey. "
                     "It does not test unnamed allusions, lost testimony, borrowing or witness independence. "
                     "The Platonic and Homeric files are edition groupings, not assertions of authorship.",
        },
        "exactProbes": FORMS, "prefixProbes": PREFIX_PROBES,
        "exploratoryPrefixes": DISCOVERY_PREFIXES,
        "outsideProbeForms": dict(sorted(other_stem_forms.items())),
        "outsideComparator": outside,
        "coverage": coverage,
        "counts": {"candidateTokens": len(matches), "explicitTownNameTokens": sum(totals[k] for k in TARGET_CLASSES),
                   "byClassification": {label: totals[label] for label in CLASSES}},
        "reviewFields": ["edition", "locus", "tokenIndex0", "printedForm", "normalizedForm", "probe",
                         "classification", "contextualRationale"],
        "hits": matches,
        "laterStraboSpotChecksOutsideComparator": later_control(trees["comparison"]["commit"]),
    }


def render(report):
    summary = {k: v for k, v in report.items() if k != "hits"}
    header = json.dumps(summary, ensure_ascii=False, indent=2).removesuffix("\n}")
    rows = ",\n".join("    " + json.dumps(row, ensure_ascii=False) for row in report["hits"])
    return header + ',\n  "hits": [\n' + rows + "\n  ]\n}\n"


if __name__ == "__main__":
    report = build()
    OUT.write_text(render(report), encoding="utf-8")
    print(report["counts"])
