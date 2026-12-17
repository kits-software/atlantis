"""Replay pinned literary evidence for the Samian voyage and Tartessos."""
from __future__ import annotations

import argparse
import json
from xml.etree import ElementTree as ET

from kerne_text import REV, body, section, tokens
from water_text import CORPUS, PHASE, ROOT, canonical, git_text, reading, witness

OUT = PHASE / "samos-text.json"


def passage(doc, book, chapter, number=None):
    parts = (("book", book), ("chapter", chapter))
    if number is not None:
        parts += (("section", number),)
    return body(section(doc, *parts))


def limited_reading(text, summary, anchors, *absent_prefixes):
    if any(token.startswith(absent_prefixes) for token in tokens(text)):
        raise ValueError(f"Review text for the purportedly absent forms: {absent_prefixes}")
    return {**reading(text, summary, anchors), "absentTokenPrefixes": list(absent_prefixes)}


def herodotus():
    path, raw = canonical("tlg0016.tlg001")
    doc = ET.fromstring(raw)

    def chapter(number, subsection=None):
        return passage(doc, 4, number, subsection)

    return witness("A. D. Godley, Herodotus, 1920–1925", REV, path, raw, {
        "4.151": reading(chapter(151),
            "After a reported seven-year drought on Thera, the Therans consult the Pythia and seek someone who knows "
            "Libya. At Itanos they find Korobios, a purple fisher who says winds carried him to Libya and Plataia. "
            "He guides a Theran reconnaissance to the island; the scouts leave him provisions and return to Thera.",
            ["ἑπτὰ δὲ ἐτέων μετὰ ταῦτα οὐκ ὗε τὴν Θήρην", "τὴν ἐς Λιβύην ἀποικίην", "ἐς Ἴτανον πόλιν",
             "ἀνδρὶ πορφυρέι τῷ οὕνομα ἦν Κορώβιος", "ὑπʼ ἀνέμων ἀπενειχθεὶς", "ἐς Πλατέαν νῆσον",
             "ἔπλεον κατάσκοποι", "σιτία καταλιπόντες", "ἀπαγγελέοντες Θηραίοισι"]),
        "4.152.1–2": reading(chapter(152, 1) + " " + chapter(152, 2),
            "When Korobios runs out of supplies, an Egypt-bound Samian ship under Kolaios is blown to Plataia. "
            "The Samians give him a year's provisions. On leaving, they again aim for Egypt, but an easterly wind "
            "carries them through the Pillars of Heracles to Tartessos; the narrative calls it divine guidance. "
            "These clauses give no absolute voyage date and report no Egyptian landfall for this ship.",
            ["τὸν Κορώβιον ἐπέλιπε τὰ πάντα", "νηῦς Σαμίη", "τῆς ναύκληρος ἦν Κωλαῖος",
             "πλέουσα ἐπʼ Αἰγύπτου ἀπηνείχθη ἐς τὴν Πλατέαν", "σιτία οἱ ἐνιαυτοῦ καταλείπουσι",
             "γλιχόμενοι Αἰγύπτου", "ἀπηλιώτῃ ἀνέμῳ", "Ἡρακλέας στήλας διεκπερήσαντες",
             "ἀπίκοντο ἐς Ταρτησσόν", "θείῃ πομπῇ χρεώμενοι"]),
        "4.152.3": reading(chapter(152, 3),
            "Herodotus calls Tartessos an untapped trading place at that time. The returning Samians make the greatest "
            "profit from cargoes among Greeks known to him, except for Sostratos, son of Laodamas, of Aegina. "
            "The cargo is not named; the comparison does not place Sostratos on this voyage.",
            ["τὸ δὲ ἐμπόριον τοῦτο ἦν ἀκήρατον", "ἀπονοστήσαντες οὗτοι ὀπίσω", "τῶν ἡμεῖς ἀτρεκείην ἴδμεν",
             "ἐκ φορτίων ἐκέρδησαν", "μετά γε Σώστρατον τὸν Λαοδάμαντος Αἰγινήτην"]),
        "4.152.4": limited_reading(chapter(152, 4),
            "The Samians (plural), not Kolaios named as a sole donor, set aside a tithe of the profit, six talents. "
            "They make and dedicate an Argive-style bronze cauldron with projecting griffin heads at the Heraion, "
            "on three kneeling bronze figures seven cubits high. The six talents are the tithe, not a stated weight "
            "of the vessel or its supports; the material's provenance is not stated.",
            ["οἱ δὲ Σάμιοι", "τὴν δεκάτην τῶν ἐπικερδίων ἐξελόντες ἓξ τάλαντα",
             "χαλκήιον κρητῆρος Ἀργολικοῦ τρόπον", "γρυπῶν κεφαλαὶ πρόκροσσοί", "ἀνέθηκαν ἐς τὸ Ἥραιον",
             "τρεῖς χαλκέους κολοσσοὺς ἑπταπήχεας", "τοῖσι γούνασι ἐρηρεισμένους"], "κωλαι"),
        "4.152.5": reading(chapter(152, 5),
            "The narrator attributes the beginnings of friendship of Cyrenaeans and Therans with the Samians "
            "to this incident. The group names are not an independent foundation date.",
            ["Κυρηναίοισι δὲ καὶ Θηραίοισι ἐς Σαμίους", "ἀπὸ τούτου τοῦ ἔργου πρῶτα φιλίαι"]),
        "4.153": reading(chapter(153),
            "The Theran scouts return; the Therans choose settlers by lot and send Battus as leader and king "
            "in two fifty-oared ships to Plataia.",
            ["τὸν Κορώβιον λιπόντες ἐν τῇ νήσῳ", "ἀπήγγελλον", "πάλῳ λαγχάνοντα",
             "ἡγεμόνα καὶ βασιλέα Βάττον", "δύο πεντηκοντέρους ἐς τὴν Πλατέαν"]),
        "4.154": reading(chapter(154),
            "Herodotus attributes the preceding account to the Therans. He presents agreement on the rest but "
            "explicitly introduces a divergent Cyrenaean account of Battus, beginning with Etearchus and Phronime in Crete. "
            "The two named traditions are not two attestations of the Tartessos voyage.",
            ["ταῦτα δὲ Θηραῖοι λέγουσι", "συμφέρονται ἤδη Θηραῖοι Κυρηναίοισι",
             "τὰ περὶ Βάττον οὐδαμῶς ὁμολογέουσι Θηραίοισι", "τῆς Κρήτης Ὀαξὸς", "Ἐτέαρχος βασιλεύς",
             "τῇ οὔνομα ἦν Φρονίμη", "Θεμίσων ἀνὴρ Θηραῖος ἔμπορος", "ἀνασπάσας δὲ ἀπίκετο ἐς τὴν Θήρην"]),
        "4.156": reading(chapter(156),
            "The Pythia tells the Therans to found Cyrene with Battus. The expedition tries to return; the Therans "
            "refuse them landfall. They then settle the island off Libya. The pinned running text spells it Blatea "
            "here while explicitly referring back to the earlier Plataia, not introducing a second island.",
            ["ἔπεμπον ἐς Δελφοὺς", "συγκτίζουσι Βάττῳ Κυρήνην τῆς Λιβύης", "δύο πεντηκοντέροισι",
             "ὀπίσω ἀπαλλάσσοντο ἐς τὴν Θήρην", "οὐκ ἔων τῇ γῇ προσίσχειν",
             "ἔκτισαν νῆσον ἐπὶ Λιβύῃ κειμένην", "ὡς καὶ πρότερον εἰρέθη", "ἐστὶ Βλατέα"]),
        "4.157": reading(chapter(157),
            "After two years on the island, the settlers consult Delphi, then settle Aziris on the Libyan mainland "
            "opposite the island. Ravines enclose the place, and a river runs by one side.",
            ["ταύτην οἰκέοντες δύο ἔτεα", "ἀπέπλεον ἐς Δελφούς", "πρὶν δὴ ἀπίκωνται ἐς αὐτὴν Λιβύην",
             "ἔκτισαν αὐτῆς τῆς Λιβύης χῶρον ἀντίον τῆς νήσου", "ἦν Ἄζιρις", "ποταμὸς τὰ ἐπὶ θάτερα παραρρέει"]),
        "4.158": reading(chapter(158),
            "After six years at Aziris, the Libyans persuade the settlers to leave in the seventh year and lead them "
            "west past Irasa to the so-called spring of Apollo. Two years on the island plus six at Aziris with a move "
            "in the seventh Aziris year is not nine full years, and does not date the earlier Samian voyage.",
            ["τοῦτον οἴκεον τὸν χῶρον ἓξ ἔτεα", "ἑβδόμῳ δὲ σφέας ἔτει", "οἱ Λίβυες", "ἀνέγνωσαν ἐκλιπεῖν",
             "πρὸς ἑσπέρην", "νυκτὸς παρῆγον", "Ἴρασα", "κρήνην λεγομένην εἶναι Ἀπόλλωνος"]),
        "2.182": reading(passage(doc, 2, 182),
            "Amasis dedicates two wooden images of himself to Hera on Samos, reported behind the doors of the great "
            "temple in Herodotus's time. Herodotus gives guest-friendship with Polycrates as the reason. "
            "This is a distinct Egyptian dedication, not evidence that the ship under Kolaios reached Egypt.",
            ["ἀνέθηκε δὲ καὶ ἀναθήματα ὁ Ἄμασις", "ἐς Σάμον τῇ Ἥρῃ", "εἰκόνας ἑωυτοῦ διφασίας ξυλίνας",
             "ἐν τῷ νηῷ τῷ μεγάλῳ", "τὸ μέχρι ἐμεῦ", "ὄπισθε τῶν θυρέων", "κατὰ ξεινίην",
             "Πολυκράτεος τοῦ Αἰάκεος"]),
    })


def pausanias():
    path, raw = canonical("tlg0525.tlg001")
    doc = ET.fromstring(raw)

    def part(number):
        return passage(doc, 6, 19, number)

    return witness("Friedrich Spiro, Pausaniae Graeciae Descriptio, 1903", REV, path, raw, {
        "6.19.1": reading(part(1),
            "In the Altis at Olympia, the Sicyonian treasury stands among the treasuries north of the Heraion. "
            "Pausanias names it as Myron's dedication. This Heraion is not the Samian sanctuary.",
            ["ἐν τῇ Ἄλτει πρὸς ἄρκτον τοῦ Ἡραίου", "εἰσιν οἱ θησαυροί",
             "ἐν Ὀλυμπίᾳ Σικυωνίων καλούμενος", "Μύρωνος δὲ ἀνάθημα"]),
        "6.19.2": reading(part(2),
            "Myron builds the treasury after winning the chariot race at the 33rd Olympiad. Pausanias says he saw "
            "its two chambers (Doric and Ionian) made of bronze, but he does not know whether the metal was from "
            "Tartessos, as the Eleans report. The Olympiad dates the victory, not the metal, voyage or river mouths.",
            ["ὁ Μύρων νικήσας ἅρματι τὴν τρίτην καὶ τριακοστὴν Ὀλυμπιάδα", "θαλάμους δύο ἐποίησε",
             "τὸν μὲν Δώριον", "ἐργασίας τῆς Ἰώνων", "χαλκοῦ μὲν δὴ αὐτοὺς ἑώρων εἰργασμένους",
             "Ταρτήσσιος χαλκὸς λόγῳ τῷ Ἠλείων", "οὐκ οἶδα"]),
        "6.19.3": reading(part(3),
            "Pausanias reports an Iberian river reaching the sea by two mouths and a same-named town between them. "
            "Later people called the river Baetis; some say the Iberian town Carpia was earlier called Tartessos. "
            "These are attributed geographical traditions, not a dated observation of the estuary.",
            ["Ταρτήσσιον δὲ εἶναι ποταμὸν ἐν χώρᾳ τῇ Ἰβήρων λέγουσι",
             "στόμασιν ἐς θάλασσαν κατερχόμενον δυσὶ", "ὁμώνυμον αὐτῷ πόλιν",
             "ἐν μέσῳ τοῦ ποταμοῦ τῶν ἐκβολῶν", "Βαῖτιν ὠνόμασαν οἱ ὕστερον",
             "Καρπίαν Ἰβήρων πόλιν καλεῖσθαι νομίζουσι τὰ ἀρχαιότερα Ταρτησσόν"]),
        "6.19.4": limited_reading(part(4),
            "The inscriptions Pausanias reports on the smaller chamber give a bronze weight of 500 talents and "
            "name Myron and the Sicyonian people as dedicators. This is a reported inscription, not a weighing or "
            "an inscription naming Tartessos as the source of the metal.",
            ["ἐπιγράμματα ἐπὶ τῷ ἐλάσσονί", "ἐς μὲν τοῦ χαλκοῦ τὸν σταθμόν",
             "πεντακόσια εἴη τάλαντα", "ἐς δὲ τοὺς ἀναθέντας", "Μύρωνα εἶναι καὶ τὸν Σικυωνίων δῆμον"], "ταρτησ"),
    })


def geography():
    path, raw = canonical("tlg0099.tlg001")
    doc = ET.fromstring(raw)
    section11 = section(doc, ("book", 3), ("chapter", 2), ("section", 11))
    section14 = section(doc, ("book", 3), ("chapter", 2), ("section", 14))
    quote, = section11.findall(".//{*}q")
    note, = section14.findall(".//{*}note[@resp='Teubner']")
    checks = {
        "3.2.11": reading(body(section11),
            "Strabo frames the Stesichorus quotation with an ancient naming tradition about Baetis/Tartessos "
            "and Erytheia. After the quotation, an anonymous report puts the former city Tartessos between two river "
            "outlets. Eratosthenes calls the district adjoining Calpe Tartessis; Artemidorus challenges his account. "
            "The two outlets and the intervening city are not in the quoted verse.",
            ["οἱ παλαιοὶ καλεῖν τὸν Βαῖτιν Ταρτησσόν", "τὰ δὲ Γάδειρα", "Ἐρύθειαν",
             "Στησίχορον περὶ τοῦ Γηρυόνος βουκόλου", "διότι γεννηθείη", "ἐν κευθμῶνι πέτρας",
             "δυεῖν δὲ οὐσῶν ἐκβολῶν τοῦ ποταμοῦ", "πόλιν ἐν τῷ μεταξὺ χώρῳ κατοικεῖσθαι πρότερον φασίν",
             "Ταρτησσὸν ὁμώνυμον τῷ ποταμῷ", "Ἐρατοσθένης δὲ τὴν συνεχῆ τῇ Κάλπῃ Ταρτησσίδα",
             "Ἀρτεμίδωρος ἀντιλέγων"]),
        "3.2.11 quotation": limited_reading(body(quote),
            "The marked Stesichorus quotation says near opposite famed Erytheia, beside the boundless silver-rooted "
            "springs of the river Tartessos, in a cleft in the rock. It says nothing about two mouths or an intervening city.",
            ["σχεδὸν ἀντιπέρας κλεινᾶς Ἐρυθείας", "Ταρτησσοῦ ποταμοῦ", "παρὰ παγὰς ἀπείρονας ἀργυρορίζους",
             "ἐν κευθμῶνι πέτρας"], "εκβολ", "στομα", "πολι"),
        "3.1.7": limited_reading(passage(doc, 3, 1, 7),
            "Carteia is an old Iberian naval station 40 stades from Calpe. Timosthenes reports its former name "
            "as Heraclea. This passage does not call it Tartessos.",
            ["ἡ Κάλπη", "Καρτηία πόλις ἐν τετταράκοντα σταδίοις", "ναύσταθμόν ποτε γενομένη τῶν Ἰβήρων",
             "Τιμοσθένης", "Ἡράκλειαν ὀνομάζεσθαι τὸ παλαιόν"], "ταρτησ"),
        "3.2.7": limited_reading(passage(doc, 3, 2, 7),
            "The marine-life discussion names Carteia but does not equate it with Tartessos.",
            ["ἐν δὲ Καρτηίᾳ κήρυκας δεκακοτύλους καὶ πορφύρας φασίν"], "ταρτησ"),
        "3.2.14": limited_reading(body(section14),
            "The pinned Meineke Greek running text mentions Tartessos in Anacreon's verse and ends with "
            "Arganthonios. The Carteia equation is in its editorial note, not in this running text.",
            ["Ταρτησσοῦ βασιλεῦσαι", "Ἡρόδοτον", "καλέσαντα Ἀργανθώνιον"], "καρτηι"),
        "3.2.14 editorial note": reading("".join(note.itertext()),
            "At the end of 3.2.14, the Teubner-tagged note includes the Greek clause attributing the Tartessos–Carteia "
            "equation to unnamed people. The note does not make it an identification by Strabo himself.",
            ["post Ἀργανθώνιον", "ἔνιοι δὲ Ταρτησσὸν τὴν νῦν Καρτηίαν προσαγορεύουσι"]),
    }
    return witness("August Meinecke, Strabonis Geographica, 1877", REV, path, raw, checks)


def carteia_comparison(greek_path):
    path = greek_path.removesuffix("grc2.xml") + "eng4.xml"
    raw = git_text(CORPUS, REV, path)
    text = passage(ET.fromstring(raw), 3, 2, 14)
    return witness("H. C. Hamilton and W. Falconer, The Geography of Strabo, 1854–1857", REV, path, raw, {
        "3.2.14": reading(text,
            "The translation's running text attributes a Tartessos–Carteia equation to unnamed writers. "
            "The corresponding Greek clause is in the pinned Meineke editorial note. This placement difference does "
            "not establish the manuscript history or two independent ancient witnesses.",
            ["calls Arganthonius", "Some writers are of opinion that Tartessus is the present Carteia"]),
    })


def build():
    strabo = geography()
    return {
        "schemaVersion": 1,
        "scope": "Bounded readings of the locally pinned witnesses: what the passages report, without verifying "
                 "a voyage, findspot or transmission of a loss story.",
        "text": {"Herodotus": herodotus(), "Pausanias": pausanias(), "Strabo": strabo},
        "editionComparison": {"StraboHamiltonFalconer": carteia_comparison(strabo["path"])},
        "limits": [
            "Citation keys give the book, chapter and, where specified, section. Zero-based offsets and text hashes use "
            "the tokenized running text within each citation; case, accents and final sigma are folded. The quotation "
            "check uses only the marked quotation; editorial notes and deletions are not running text.",
            "Negative checks cover only their cited passage and declared token prefixes. The Strabo comparison concerns "
            "the placement of a clause in two pinned editions, not a manuscript or variant-edition survey.",
            "Do not combine the Herodotean tithe with the Olympian inscription, or link the Samian dedications to a "
            "recovered object from these readings. The texts do not establish an absolute voyage date, cargo identity, "
            "dated navigability, or historical independence of the parallel geographical traditions.",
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
        if OUT.read_bytes() != report:
            raise SystemExit(f"Samos text replay drift: {OUT.relative_to(ROOT)}")
    else:
        OUT.write_bytes(report)
    print(f"Samos text {'checked' if args.check else 'saved'}: {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
