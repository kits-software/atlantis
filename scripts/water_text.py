"""Replay pinned Greek water passages and a separate Critias scale calculation."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import subprocess
from xml.etree import ElementTree as ET

from freeze_plato_target import COMMIT as PLATO_REV, CORPUS as PLATO_CORPUS, OUTPUT as FREEZE, WORKS
from gades_evidence import CACHE as GADES, CORPUS, PHASE, ROOT, strabo
from kerne_text import REV, body, check, section, sections

OUT = PHASE / "water-text.json"
UNITS = PHASE / "marcellus-inputs.json"


def git_text(repo, revision, path):
    return subprocess.check_output(["git", "-C", str(repo), "show", f"{revision}:{path}"])


def canonical(work):
    path = f"data/{work.replace('.', '/')}/{work}.perseus-grc2.xml"
    return path, git_text(CORPUS, REV, path)


def witness(edition, revision, path, raw, passages):
    return {"edition": edition, "perseusCommit": revision, "path": path,
            "fileSha256": sha256(raw).hexdigest(), "checks": passages}


def reading(text, summary, anchors):
    return {"reading": summary, **check(text, anchors)}


def verse_text(doc, book_tag, book, first, last):
    book_node = section(doc, (book_tag, book))
    expected = [str(n) for n in range(first, last+1)]
    lines = [node for node in book_node.findall(".//{*}l") if node.get("n") in expected]
    if [node.get("n") for node in lines] != expected:
        raise ValueError(f"Missing, repeated or out-of-order verses: {book}.{first}–{last}")
    return " ".join(body(line) for line in lines)


def homer():
    il_path, il = canonical("tlg0012.tlg001")
    od_path, od = canonical("tlg0012.tlg002")
    return {
        "Iliad": witness("D. B. Monro and T. W. Allen, Homeri Opera, 3rd ed., 1908–1920", REV, il_path, il, {
            "22.147–156": reading(verse_text(ET.fromstring(il), "Book", 22, 147, 156),
                "Two Scamander sources: warm water likened to smoking fire, and water like hail or snow in summer. "
                "Nearby stone basins are for washing clothes.",
                ["πηγαὶ δοιαὶ", "Σκαμάνδρου δινήεντος", "ὕδατι λιαρῷ ῥέει", "καπνὸς γίγνεται",
                 "ἑτέρη θέρεϊ προρέει", "χιόνι ψυχρῇ", "πλυνοὶ εὐρέες", "λαΐνεοι", "πλύνεσκον Τρώων"]),
        }),
        "Odyssey": witness("A. T. Murray, The Odyssey, 1919", REV, od_path, od, {
            "7.129–132": reading(verse_text(ET.fromstring(od), "book", 7, 129, 132),
                "Two springs at Alcinous's estate: one waters the garden and the other supplies water for townspeople.",
                ["δύω κρῆναι", "ἀνὰ κῆπον ἅπαντα σκίδναται", "ἡ δʼ ἑτέρωθεν", "ὑδρεύοντο πολῖται",
                 "Ἀλκινόοιο"]),
        }),
    }


def herodotus():
    path, raw = canonical("tlg0016.tlg001")
    text = body(section(ET.fromstring(raw), ("book", 4), ("chapter", 181)))
    return witness("A. D. Godley, Herodotus, 1920–1925", REV, path, raw, {
        "4.181": reading(text,
            "The Ammonians' Spring of the Sun is said to change temperature through the day. "
            "The gardens are watered when it is cold at noon. This is one varying spring, not a hot/cold pair.",
            ["Ἀμμώνιοι", "ἄλλο σφι ὕδωρ κρηναῖον", "ὄρθρον γίνεται χλιαρόν", "μεσαμβρίη", "κάρτα γίνεται ψυχρόν",
             "ἄρδουσι τοὺς κήπους", "ὕδωρ γίνεται χλιαρόν", "μέσας νύκτας", "ζέει ἀμβολάδην",
             "κρήνη καλέεται ἡλίου"]),
    })


def geography():
    item = strabo(REV)["grc2"]
    raw = (GADES / item["name"]).read_bytes()
    if sha256(raw).hexdigest() != item["sha256"]:
        raise ValueError("Strabo cache changed after verification")
    doc = ET.fromstring(raw)

    def passage(b, c, s):
        return body(section(doc, ("book", b), ("chapter", c), ("section", s)))

    return witness("August Meinecke, Strabonis Geographica, 1877", REV, item["name"], raw, {
        "3.5.7": reading(passage(3, 5, 7),
            "At Gades, Polybius reports a drinking source that varies inversely with the tide; Artemidorus objects. "
            "Posidonius names two wells at the temple and a third in town, and relates refill to drawdown and rest.",
            ["Πολύβιος κρήνην ἐν τῷ Ἡρακλείῳ", "ἣν ταῖς παλιρροίαις τῆς θαλάττης ἀντιπαθεῖν",
             "τὰς πλήμας ἐκλείπουσαν", "τὰς ἀμπώτεις πληρουμένην", "Ἀρτεμίδωρος δὲ ἀντειπὼν",
             "Ποσειδώνιος δὲ ψευδῆ λέγων", "δύο φησὶν εἶναι φρέατα ἐν τῷ Ἡρακλείῳ καὶ τρίτον ἐν τῇ πόλει",
             "διαλειπόντων τῆς ὑδρείας πληροῦσθαι πάλιν"]),
        "13.1.43": reading(passage(13, 1, 43),
            "Strabo quotes the Iliad's two sources but says hot waters are not found there in his account and "
            "describes the Scamander's mountain source as one, not two. The quotation is not a second witness to the Iliad detail.",
            ["φησὶν ὁ ποιητής", "πηγαὶ δοιαὶ ἀναΐσσουσι Σκαμάνδρου", "ὕδατι λιαρῷ ῥέει",
             "ἑτέρη θέρεϊ προρέει", "χιόνι ψυχρῇ", "οὔτε γὰρ θερμὰ νῦν ἐν τῷ τόπῳ εὑρίσκεται",
             "ἐν τῷ ὄρει καὶ μία ἀλλʼ οὐ δύο"]),
    })


def critias():
    sealed = FREEZE.read_bytes()
    metadata = json.loads(sealed)
    work, = (w for w in metadata["works"] if w["work"] == "critias")
    edition, = (e for e in work["editions"] if e["language"] == "greek")
    path = WORKS["critias"]["files"]["greek"]
    if metadata["source"]["commit"] != PLATO_REV or edition["path"] != path:
        raise ValueError("Unexpected Critias freeze source or edition")
    raw = git_text(PLATO_CORPUS, PLATO_REV, path)
    if len(raw) != edition["bytes"] or sha256(raw).hexdigest() != edition["fileSha256"]:
        raise ValueError("Critias differs from the frozen Greek edition")
    parts = sections(ET.fromstring(raw).find(".//{*}body"))

    def passage(*labels):
        if [label for label in parts if label in labels] != list(labels):
            raise ValueError(f"Missing or out-of-order Stephanus sections: {labels}")
        return " ".join(parts[label] for label in labels)

    checks = {
        "112c–d": reading(passage("112c", "112d"),
            "Athens has one Acropolis spring, equable in winter and summer. The story attributes its loss to earthquakes.",
            ["κρήνη δʼ ἦν μία", "τῆς νῦν ἀκροπόλεως τόπον", "ἀποσβεσθείσης ὑπὸ τῶν σεισμῶν",
             "ἄφθονον ῥεῦμα", "εὐκρὰς οὖσα πρὸς χειμῶνά τε καὶ θέρος"]),
        "113c": reading(passage("113c"),
            "The low hill is about 50 stades away in this passage, distinct from the sea cut and the wall offset.",
            ["πρὸς θαλάττης μέν", "μέσον πάσης πεδίον ἦν", "σταδίους ὡς πεντήκοντα ἀφεστὸς", "ὄρος βραχὺ"]),
        "113d–e": reading(passage("113d", "113e"),
            "Two land rings and three sea rings alternate. The central island receives two spring waters, one hot and one cold.",
            ["θαλάττης γῆς τε ἐναλλὰξ", "δύο μὲν γῆς θαλάττης δὲ τρεῖς", "ἐν μέσῳ νῆσον",
             "ὕδατα μὲν διττὰ ὑπὸ γῆς ἄνω πηγαῖα", "τὸ μὲν θερμόν", "ψυχρὸν δὲ ἐκ κρήνης ἀπορρέον ἕτερον"]),
        "115d": reading(passage("115d"),
            "A ship channel leads from the sea to the outermost ring: 3 plethra wide, 100 feet deep and 50 stades long.",
            ["διώρυχα μὲν γὰρ ἐκ τῆς θαλάττης", "τρίπλεθρον τὸ πλάτος", "ἑκατὸν δὲ ποδῶν βάθος",
             "μῆκος δὲ πεντήκοντα σταδίων", "τὸν ἐξωτάτω τροχὸν", "ναυσὶν ταῖς μεγίσταις ἱκανὸν εἰσπλεῖν"]),
        "115e–116a": reading(passage("115e", "116a"),
            "From the outside inward: 3 stades of water, 3 of land, 2 of water, 2 of land, 1 of water; "
            "the central island is 5 stades in diameter.",
            ["εἰς ὃν ἡ θάλαττα συνετέτρητο τριστάδιος τὸ πλάτος", "τῆς γῆς ἴσος ἐκείνῳ",
             "ὁ μὲν ὑγρὸς δυοῖν σταδίοιν πλάτος", "ὁ δὲ ξηρὸς ἴσος αὖ πάλιν τῷ πρόσθεν ὑγρῷ",
             "σταδίου δὲ ὁ περὶ αὐτὴν τὴν ἐν μέσῳ νῆσον περιθέων", "πέντε σταδίων τὴν διάμετρον"]),
        "117a–c": reading(passage("117a", "117b", "117c"),
            "Cold and hot springs supply open-air reservoirs and covered winter baths. Facilities are separate for royal, "
            "private, women's and animal use. Outflow reaches Poseidon's grove and the outer rings via conduits along the bridges.",
            ["κρήναις τῇ τοῦ ψυχροῦ καὶ τῇ τοῦ θερμοῦ νάματος", "δεξαμενάς τε αὖ τὰς μὲν ὑπαιθρίους",
             "τὰς δὲ χειμερινὰς τοῖς θερμοῖς λουτροῖς ὑποστέγους", "χωρὶς μὲν βασιλικάς χωρὶς δὲ ἰδιωτικάς",
             "γυναιξὶν ἄλλας", "ἑτέρας ἵπποις καὶ τοῖς ἄλλοις ὑποζυγίοις", "ἀπορρέον ἦγον ἐπὶ τὸ τοῦ Ποσειδῶνος ἄλσος",
             "ἐπὶ τοὺς ἔξω κύκλους διʼ ὀχετῶν κατὰ τὰς γεφύρας ἐπωχέτευον"]),
        "117e": reading(passage("117e"),
            "The circular wall stands 50 stades from the largest ring and harbor all around, closing at the seaward channel mouth.",
            ["ἐν κύκλῳ τεῖχος", "πεντήκοντα σταδίους τοῦ μεγίστου τροχοῦ τε καὶ λιμένος ἀπέχον πανταχῇ",
             "τῆς διώρυχος στόμα τὸ πρὸς θαλάττης"]),
        "118d–e": reading(passage("118d", "118e"),
            "The plain has a drainage ditch and cross-channels. The harvests use winter rainwater and summer canal water.",
            ["ἐκ τῶν ὀρῶν καταβαίνοντα ὑποδεχομένη ῥεύματα", "πρὸς θάλατταν μεθεῖτο ἐκρεῖν",
             "διώρυχες εὐθεῖαι τετμημέναι κατὰ τὸ πεδίον", "δὶς δὴ τοῦ ἐνιαυτοῦ τὴν γῆν ἐκαρποῦντο",
             "χειμῶνος μὲν τοῖς ἐκ Διὸς ὕδασι χρώμενοι", "θέρους", "ἐκ τῶν διωρύχων ἐπάγοντες νάματα"]),
    }
    return {**witness(metadata["editions"]["greek"], PLATO_REV, path, raw, checks),
            "freezePath": FREEZE.relative_to(ROOT).as_posix(), "freezeSha256": sha256(sealed).hexdigest()}


def scale():
    units = UNITS.read_bytes()
    metadata = json.loads(units)
    stades_m = metadata["stadesM"]
    if metadata["caseId"] != "marcellus" or stades_m != [157.5, 177, 185, 210]:
        raise ValueError("Review the Marcellus conversion scenarios")

    center_diameter = 5
    rings = [("sea", 1), ("land", 2), ("sea", 2), ("land", 3), ("sea", 3)]
    channel = {"lengthStades": 50, "widthPlethra": 3, "depthFeet": 100}
    wall_offset = 50
    feet_per_stade, feet_per_plethron = 600, 100
    widths_km = [1.2, 2.2, 2.5]
    footprint = center_diameter + 2 * sum(width for _, width in rings)
    assert rings[-2][0] == "land" and rings[-1][0] == "sea"
    stades = {
        "landToLandDiameter": footprint - 2 * rings[-1][1],
        "wholeRingFootprintDiameter": footprint,
        "concentricWallSpan": footprint + 2 * wall_offset,
        "radialSeaToCenter": footprint / 2 + channel["lengthStades"],
    }
    assert (stades["landToLandDiameter"], footprint, stades["concentricWallSpan"],
            stades["radialSeaToCenter"]) == (21, 27, 127, 63.5)

    scenarios = []
    for metres in stades_m:
        km = {name: round(n * metres / 1000, 6) for name, n in stades.items()}
        foot_m = metres / feet_per_stade
        scenarios.append({"metresPerStade": metres, "spansKm": km,
                          "marginKmBySpan": {name: [round(span - width, 6) for width in widths_km]
                                             for name, span in km.items()},
                          "seaChannel": {"lengthKm": round(channel["lengthStades"] * metres / 1000, 6),
                                         "widthMetres": round(channel["widthPlethra"] * feet_per_plethron * foot_m, 6),
                                         "depthMetres": round(channel["depthFeet"] * foot_m, 6)}})

    return {"inputs": {"115dSeaChannel": channel, "115e–116aCenterDiameterStades": center_diameter,
                       "115e–116aRadialRingsFromCenter": {"columns": ["material", "widthStades"], "rows": rings},
                       "117eWallOffsetStades": wall_offset, "feetPerStade": feet_per_stade,
                       "feetPerPlethron": feet_per_plethron, "stadesSource": UNITS.relative_to(ROOT).as_posix(),
                       "stadesSourceSha256": sha256(units).hexdigest()},
            "scaleAssumptions": "The concentric model measures the wall offset from the outer ring edge; the sea cut "
                                "is treated as straight and radial. Land-to-land spans the outer land ring's far edges "
                                "including the intervening rings, but excludes the outer sea ring. The approximate 113c "
                                "distance is not used. These are unit scenarios, not a selection of the historical stade.",
            "spansStades": stades, "comparisonWidthsKm": widths_km,
            "marginDefinition": "Modeled span minus comparison width, in listed width order. Scalar comparisons only.",
            "scenarios": scenarios}


def build():
    return {
        "schemaVersion": 1,
        "text": {"Critias": critias(), **homer(), "Herodotus": herodotus(), "Strabo": geography()},
        "sensitivity": "public", "geometry": scale(),
        "limits": ["Ordered anchors and token hashes of bounded Greek passages; accents, case and final sigma are folded. "
                   "Editorial notes and apparatus are not evidence here. No variant-edition survey was performed.",
                   "These are textual descriptions, not modern hydraulic or archaeological observations. The checks do not "
                   "test the rarity or independence of motifs, literary borrowing, historical validity or a location match."],
    }


def render():
    return json.dumps(build(), ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the local replay without writing")
    args = parser.parse_args()
    report = render()
    if args.check:
        if OUT.read_text(encoding="utf-8") != report:
            raise SystemExit(f"Water text replay drift: {OUT.relative_to(ROOT)}")
    else:
        OUT.write_text(report, encoding="utf-8")
    print(f"Water text {'checked' if args.check else 'saved'}: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
