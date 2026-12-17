"""Replay selected Tyre passages, context changes and dated material, not textual dependence."""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
import re
import subprocess
import unicodedata
from xml.etree import ElementTree as ET

import freeze_plato_target as target
import huelva_records as earlier

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
CACHE = ROOT / "sources/cache/open-data/tyre"
INPUT = PHASE / "tyre-inputs.json"
OUT = PHASE / "tyre-check.json"
BOOKS = {"Ezek": 1273, "Isa": 1291, "Jer": 1364}
GREEK = {"herodotus": "0016.001", "euripides": "0006.015", "isocrates": "0010.015"}


def greekfile(key):
    author, work = GREEK[key].split(".")
    return earlier.GREEK / f"data/tlg{author}/tlg{work}/tlg{author}.tlg{work}.perseus-grc2.xml"


def verify(meta):
    roster = [CACHE / name for name in (
        "Ezek.xml", "Jer.xml", "Isa.xml", "treaty.html", "siege.html", "ez26.html", "ez27.html", "ez28.html",
        "jer28.html", "aubet-camp2018.pdf", "boschloos-tyre.pdf", "marriner-synthesis-2008.pdf",
        "brocard-2024.pdf", "castellvi-2007.pdf", "aland-repertorium-preview.pdf", "lee-mapping-judah.pdf",
        "bne-2025-exhibit.pdf", "philistus.html", "dion.html")]
    roster.extend(greekfile(name) for name in GREEK)
    if {p.name for p in roster} != set(meta["files"]):
        raise ValueError("Check Tyre source roster")
    for path in roster:
        if target.file_digest(path) != meta["files"][path.name]["sha256"]:
            raise ValueError(f"Different source edition: {path.name}")
    for name, page, words in meta["sections"]:
        if name not in meta["files"] or not name.endswith(".pdf") or type(page) is not int or page < 1:
            raise ValueError("Invalid page reference")
        raw = subprocess.check_output(["pdftotext", "-q", "-layout", "-f", str(page), "-l", str(page),
                                       str(CACHE / name), "-"], encoding="utf-8")
        check(" ".join(raw.split()), name, words)


def check(line, label, *terms):
    if not terms or not all(t and t in line for t in terms):
        raise ValueError(f"Revisit reading: {label}")
    return hashlib.sha256(line.encode()).hexdigest()


def hebrew():
    stats, occurrences, verses = {}, [], {}
    for book, expected in BOOKS.items():
        doc = ET.parse(CACHE / f"{book}.xml")
        units = doc.findall(".//{*}verse")
        if len(units) != expected:
            raise ValueError("Recheck book count")
        primary = notes = 0
        for verse in units:
            label = verse.get("osisID", "")
            if not re.fullmatch(rf"{book}\.\d+\.\d+", label) or label in verses:
                raise ValueError("Invalid or repeated verse")
            words = verse.findall("{*}w")
            primary += len(words)
            line = []
            for token in verse.findall(".//{*}w"):
                letters = re.sub("[^א-ת]", "", "".join(token.itertext()))
                lemma = set(token.get("lemma", "").split("/")) & {"8658", "8659"}
                if token not in words:
                    notes += 1
                    if lemma or "תרשיש" in letters:
                        raise ValueError("Collate alternative reading before counting")
                    continue
                line.append(letters)
                if ("תרשיש" in letters) != bool(lemma) or len(lemma) > 1:
                    raise ValueError("Spelling and lemma disagree")
                if lemma:
                    occurrences.append([label, token.get("id"), lemma.pop()])
            verses[label] = " ".join(line)
        stats[book] = dict(verses=expected, mainWords=primary, nestedWordsCheckedSeparately=notes)
    anchors = {
        "Ezek.26.2": ["צר על ירושלם"], "Ezek.26.3": ["גוים רבים", "כהעלות הים"],
        "Ezek.26.7": ["אל צר נבוכדראצר"], "Ezek.26.12": ["בתוך מים ישימו"],
        "Ezek.26.19": ["תהום", "וכסוך המים הרבים"], "Ezek.26.20": ["יורדי בור"],
        "Ezek.26.21": ["בלהות", "תמצאי עוד לעולם"], "Ezek.27.2": ["על צר קינה"],
        "Ezek.27.12": ["תרשיש סחרתך", "בכסף ברזל בדיל ועופרת"], "Ezek.27.25": ["אניות תרשיש"],
        "Ezek.27.26": ["רוח הקדים שברך"], "Ezek.27.32": ["מי כצור"], "Ezek.27.34": ["במעמקי מים"],
        "Ezek.28.2": ["לנגיד צר", "אדם ולא אל"], "Ezek.28.12": ["מלך צור"],
        "Ezek.28.13": ["כל אבן יקרה", "תרשיש שהם"], "Ezek.28.18": ["אש", "לאפר"],
        "Ezek.29.17": ["בעשרים ושבע שנה"], "Ezek.29.18": ["אל צר", "ושכר לא היה"],
        "Ezek.29.19": ["ארץ מצרים"], "Jer.51.42": ["עלה על בבל הים", "גליו נכסתה"]}
    refrain = [key for key, line in verses.items() if line.endswith("בלהות היית ואינך עד עולם")]
    return {"books": stats, "spellingOrLemma": occurrences, "sameClosingWords": refrain,
            "anchorHashes": {k: check(verses[k], k, *v) for k, v in anchors.items()}}


def flat(markup):
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", markup)).split())


def lxx():
    readings = {
        "ez26": {19: ["ἄβυσσον", "ὕδωρ πολύ"], 20: ["βόθρον"]},
        "ez27": {12: ["Καρχηδόνιοι", "χρυσίον"], 25: ["Καρχηδόνιοι ἔμποροί σου"],
                 26: ["πνεῦμα τοῦ νότου", "συνέτριψέν σε"], 34: ["συνετρίβης ἐν θαλάσσῃ"]},
        "ez28": {19: ["ἀπώλεια ἐγένου"]},
        "jer28": {42: ["Βαβυλῶνα ἡ θάλασσα", "κατεκαλύφθη"]}}
    hashes = {}
    for key, verses in readings.items():
        page = (CACHE / f"{key}.html").read_text()
        for v, words in verses.items():
            label = f"{key}:{v}"
            articles = re.findall(fr'<article class="verse" id="v{v}">(.*?)</article>', page, re.S)
            greek = re.findall(r'<div class="original" lang="grc">(.*?)</div>', articles[0], re.S) if len(articles) == 1 else []
            if len(greek) != 1:
                raise ValueError(f"Check edition markup at {label}")
            hashes[label] = check(flat(greek[0]), label, *words)
    return hashes


def bounded(body, first, last, *words):
    if body.count(first) != 1 or body.count(last) != 1 or body.index(last) <= body.index(first):
        raise ValueError("Section bounds changed")
    return check(body[body.index(first):body.index(last)], first, *words)


def episodes(treaty, siege):
    return {
        "P336126.iii15-17": bounded(treaty, "(iii 15)", "(iii 18)", "shipwrecked", "people of Tyre"),
        "P336126.iii18-21": bounded(treaty, "(iii 18)", "(iii 22)", "ports of trade", "Akko"),
        "P336126.iv10-13": bounded(treaty, "(iv 10)", "(iv 14)", "evil wind", "your ships", "sink them in the sea"),
        "P336126.iv14": check(treaty[treaty.index("(iv 14)"):][:380], "iv 14", "your land", "deportation"),
        "Q003702.ii38-62": bounded(siege, "(ii 38)", "(ii 63)", "third campaign", "Tyre who resides in the middle",
                                    "outposts", "I opened ( all of ) his routes", "payment"),
        "Q003702.vi10-41": bounded(siege, "(vi 10)", "(vi 42)", "eighth campaign", "Gambulu", "Ša-pī-Bēl",
                                    "between rivers", "(vi 36)", "dissolved ( it ) with water")}


def greek(meta):
    name = greekfile("herodotus")
    h = earlier.greek_anchors({"file": str(name.relative_to(earlier.GREEK)), "sha256": meta["files"][name.name]["sha256"],
                               "sections": meta["herodotus"]})
    for author, tags in [("euripides", {"202": "Τύριον", "204": "Φοινίσσας ἀπὸ νάσου",
                                        "638": "Κάδμος", "639": "Τύριος"}),
                         ("isocrates", {"62": "Τύρον δὲ κατὰ κράτος εἷλε"})]:
        xml = ET.parse(greekfile(author))
        tag = "l" if author == "euripides" else "div[@subtype='section']"
        for key, words in tags.items():
            nodes = xml.findall(f".//{{*}}{tag}[@n='{key}']")
            if len(nodes) != 1:
                raise ValueError("Ambiguous Greek section")
            line = unicodedata.normalize("NFC", " ".join("".join(nodes[0].itertext()).split()))
            h[author + ":" + key] = check(line, key, words)
    freeze = json.loads((PHASE / "plato-target-freeze.json").read_text())
    for work, start, end, anchors in [
        ("timaeus", "25b", "25d", ["μάχιμον", "Ἀτλαντὶς νῆσος", "ἠφανίσθη"]),
        ("critias", "108e", "109a", ["ἔξω", "σεισμῶν δῦσαν", "ἄπορον πηλὸν"]),
        ("critias", "114a", "114b", ["Γαδειρικῆς", "Γάδειρον"]),
        ("critias", "121b", "121c", ["Ζεὺς", "εἶπεν"])]:
        edition, = [e for item in freeze["works"] if item["work"] == work for e in item["editions"] if e["language"] == "greek"]
        path = target.CORPUS / target.WORKS[work]["files"]["greek"]
        if edition["fileSha256"] != target.file_digest(path):
            raise ValueError("Plato edition mismatch")
        passage = target.extract_range(target.section_texts(path), start, end)[1]
        h[work + ":" + start] = check(passage, work, *anchors)
    return h


def later():
    # Keep an indirect attribution and a biographer's separate political anecdote apart.
    fragments, life = (flat((CACHE / f"{n}.html").read_text()) for n in ("philistus", "dion"))
    position = fragments.index("Ezoro et Carchedone Tyriis")
    letter = life.index("letter Dionysius read to Philistus")
    return {
        "Muller50": check(fragments[position-360:position+30], "FHG 50", "PHILISTI FRAGMENTA 50.",
                          "Καρχηδόνα φησὶ Φίλιστος", "Καρχηδόνος τῶν Τυρίων"),
        "Dion11": check(life, "Dion 11", "counterpoise to Plato"),
        "Dion14": check(life[letter-400:letter+120], "Dion 14", "Carthaginian officials", "according to Timaeus")}


def sediments(row):
    labels = row["labelsBPandCalBCE"]
    if (row["id"] != "TXXIV" or row["unit"] != "B" or row["eventAttribution"] is not None
            or labels != [[2390, 35, 740, 390], [2465, 30, 760, 410], [2440, 30, 760, 400]]):
        raise ValueError("Check transcription and depositional interpretation against figure 16")
    return {"core": row["id"], "unit": row["unit"], "datedMaterialLabels": len(labels),
            "commonEnvelopeCalBCE": [min(v[2] for v in labels), max(v[3] for v in labels)],
            "coevalDepositionEstablished": False, "cityLossDate": None}


def extract():
    meta = json.loads(INPUT.read_text())
    verify(meta)
    return {
        "inputSha256": target.file_digest(INPUT), "mode": "exploratory control, no independence or timing score",
        "hebrew": hebrew(), "readingEditionHashes": lxx(), "perseusHashes": greek(meta),
        "episodeHashes": episodes(*(flat((CACHE / f"{n}.html").read_text()) for n in ("treaty", "siege"))),
        "laterWitnessHashes": later(), "physical": sediments(meta["tyreCore"])}


if __name__ == "__main__":
    result = extract()
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Checked {len(result['hebrew']['spellingOrLemma'])} forms and {len(result['episodeHashes'])} episode anchors")
