"""Verify attribution boundaries against the Latin poem, two planning notices and parallel sources."""
from __future__ import annotations

import hashlib
import html
import json
from pathlib import Path
import re
import subprocess
import unicodedata
import xml.etree.ElementTree as ET

from tyre_control import flat

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT/"research/phase2"
CACHE = ROOT/"sources/cache/open-data/passages"
INPUT = PHASE/"passage-inputs.json"
OUTPUT = PHASE/"passage-check.json"
ANCHORS = {
    85: "gadir", 117: "himilco", 124: "retinere puppim", 192: "immundo luto",
    210: "pinguescit luto", 267: "gadir", 272: "ruinarum agger", 273: "nos hic",
    327: "strauisse", 337: "amphipolis", 350: "atheniensis dicit euctemon",
    353: "insulas duas", 355: "stadia triginta", 363: "tradit tenue", 364: "nauigia onusta",
    365: "litoris lutum", 367: "lunae insulam", 368: "eximere", 369: "leuique cymba",
    372: "damastus", 378: "fundo rates", 383: "himilco", 385: "flabra", 407: "harenas",
    409: "uligine", 412: "himilco", 414: "punicorum annalibus", 416: "recursus",
    469: "sicani", 465: "destitutus", 476: "hemeroscopium", 478: "stagno madet",
    529: "prioris urbis", 593: "ruinarum aggeres", 704: "massilia"
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def avienus(raw):
    # The Schulten edition has 469 before 465; the other 712 labels retain their relative order.
    entries = re.findall(r'(?:<p class="c_n">(\d+)</p>)?<p class="(?:vv|c_v)">(.*?)</p>', raw)
    labels = [*range(1, 465), 469, *range(465, 469), *range(470, 714)]
    if len(entries) != len(labels):
        raise ValueError("Check line delimiters and lacunae")
    lines = {}
    for number, (mark, content) in zip(labels, entries, strict=True):
        if mark != (str(number) if number % 5 == 0 or number == 469 else ""):
            raise ValueError(f"Printed verse anchor changed near {number}")
        # Remove markup before unescaping editorial supplements; keep the letters as edited.
        verse = html.unescape(re.sub("<[^>]+>", "", content)).replace("<", "").replace(">", "")
        lines[number] = " ".join(verse.lower().split())
        if number in ANCHORS and ANCHORS[number] not in lines[number]:
            raise ValueError(f"Reinspect verse {number}")
    return lines


def poem_indices(lines):
    probes = ("himilco", "euctemon", "gadir", "lutum", "luto", "uligine", "ruinarum", "madet", "nunc")
    hits = {q: [n for n, line in lines.items() if q in re.findall("[a-z]+", line)] for q in probes}
    mud = sorted(n for q in ("luto", "lutum", "uligine") for n in hits[q])
    distance = {name: [[n, min(abs(n-m) for m in mud)] for n in hits[name]]
                for name in ("gadir", "ruinarum", "himilco", "euctemon")}
    windows = {}
    for width in (10, 25, 50, 100, 150):
        adjacent = {name: [[i, m] for i in hits[name] for m in mud if abs(m-i) <= width]
                    for name in ("gadir", "ruinarum", "himilco", "euctemon")}
        windows[str(width)] = {k: v for k, v in adjacent.items() if v}
    return {"edition": "Schulten 1955 as displayed by MQDQ", "lineSlots": len(lines),
            "labelSequenceNearTransposition": list(lines)[463:470],
            "checkedLineHashes": {n: hashlib.sha256(lines[n].encode()).hexdigest() for n in ANCHORS},
            "hitsByLineNotCount": hits, "mudLexemesOnly": mud, "lineToNearestMudDistance": distance,
            "pairsByMaxLabelDifference": windows,
            "limit": "Post-selection. Verse distances between explicit spellings do not establish attribution, geography or absence of paraphrase."}


def notice(text, step):
    cues = {"initial": ("9deagostode2002", "13a", "inicialmente", "9978"),
            "final": ("5dediciembrede2002", "10", "definitivamente", "115")}
    date, point, status, item = cues[step]
    simplified = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    normalized = re.sub("[^a-z0-9]", "", simplified.lower())
    start = normalized.index(date)
    block = normalized[start:start+730]
    # Do not let a number in an unrelated neighbouring announcement satisfy the address match.
    if not re.search(f"punto{point}[^0-9]{{0,62}}aprobar{status}elestudiodedetalledelasfincassitasencalle"
                     r"desamparadosno?6y8ycallearbolino?31(?!\d)", block) or not re.search(
                         f"no?{item}(?![0-9])", block):
        raise ValueError("Check decision, item number or street group")
    return {"stage": step, "date": date, "point": point, "notice": int(item),
            "planningAddresses": ["Desamparados 6", "Desamparados 8", "Arbolí 31"],
            "boreholeId": None, "ceramicAge": None}


def bind(label, value, *phrases):
    if any(v not in value for v in phrases):
        raise ValueError(f"Reinspect {label}")
    return hashlib.sha256(value.encode()).hexdigest()


def royal_title(markup):
    royal = re.findall(r'<div class="ig-line-l"><span class="ig-text-no">1</span>(.*?)</div>', markup)
    if len(royal) != 1:
        raise ValueError("Check Samian line numbering")
    title = royal[0]
    restored = re.findall(r'<span class="ig-supplied">([^<]+)</span>', title)
    preserved = re.sub(r'<span class="ig-supplied">[^<]+</span>', " ", title)
    if (len(restored) != 1 or "Αἰγ" not in restored[0] or "Αἰγ" in preserved
            or "Ἰναρως" not in preserved or "βασιλεὺς" not in preserved):
        raise ValueError("Check editorial brackets before inferring Inaros's title")
    return title


def build():
    meta = json.loads(INPUT.read_text())
    if len(meta["files"]) != 17:
        raise ValueError("Check snapshot list")
    for name, info in meta["files"].items():
        if Path(name).name != name or digest(CACHE/name) != info["sha256"]:
            raise ValueError(f"Check file {name}")
    texts = {f: (CACHE/f).read_text() for f in meta["files"] if f.endswith(".html")}
    poem = poem_indices(avienus(texts["schulten-1955-mqdq.html"]))
    other = json.loads((PHASE/"sicily-inputs.json").read_text())["files"]
    for name in ("pliny2.html", "pliny4.html"):
        path = CACHE.parent/"syracuse"/name
        if digest(path) != other[name]["sha256"]:
            raise ValueError("Check Pliny")
        texts[name] = path.read_text()

    def segment(f, start, end):
        value = texts[f+".html"].split('NAME="'+start+'">', 1)[1]
        if 'NAME="'+end+'">' not in value:
            raise ValueError("Missing end marker")
        return flat(value.split('NAME="'+end+'">', 1)[0])

    scymnus = ET.parse(CACHE/"pseudo-scymnus-muller-first1k.xml")
    verses = []
    for i in range(139, 152):
        line, = scymnus.findall(f'.//{{*}}l[@n="{i}"]')
        verses.append(" ".join("".join(line.itertext()).split()))
    title = royal_title(texts["ig468.html"])
    checks = {
        "ig468Line1": hashlib.sha256(title.encode()).hexdigest(),
        "scymnus139to151": bind("islets", " ".join(verses), "ἑκατὸν εἴκοσιν", "τριάκοντα σχεδόν", "Μαινάκη"),
        "pliny2.169": bind("mission", segment("pliny2", "169", "170"), "Hanno", "Gadibus",
                             "Europae noscenda missus eodem tempore Himilco"),
        "pliny4.53": bind("rock", segment("pliny4", "53", "54"), "Ulixis navem", "simili specie fabula"),
        "diodorus4.18": bind("strait", segment("diod4", "18.4", "18.6"),
                               "narrowed the passage", "great sea-monsters", "by opening the passage"),
        "diodorus11.77": bind("Egypt", segment("diod11", "77.1", "77.6"),
                                "Prosopitis", "by means of canals", "set fire to them", "made a truce"),
        "ctesiasExcerpt": bind("stronghold", flat(texts["ctesias.html"]), "Byblos , an Egyptian stronghold",
                               "6000 and more in number"),
        "louvre": bind("accession", flat(texts["louvre.html"]), "MR 1060 ; N 1690 ; Ma 863",
                        "Erechthéide", "en Egypte"),
        "translation": bind("inscription", flat(texts["attic.html"]), "Louvre Ma 863",
                             "in the same year", "Cyprus", "Egypt", "Phoenicia", "Halieis", "Megara")
    }
    decisions = []
    for key, name, first, last in [("initial", "inicial-2002", 15, 16), ("final", "definitiva-2003", 2, 2)]:
        path = CACHE/f"desamparados-bop-{name}.pdf"
        decisions.append(notice(subprocess.check_output(
            ["pdftotext", "-raw", "-q", "-f", str(first), "-l", str(last), str(path), "-"],
            encoding="utf-8"), key))
    return {"inputSha256": digest(INPUT), "poem": poem, "verifiedPassages": checks, "municipal": decisions,
            "samianLine1": {"nameAndKingOutsideGap": True, "egyptStemSupplied": True},
            "limits": "Planning identity does not establish a drilling or date. Text matches do not establish an event."}


if __name__ == "__main__":
    result = build()
    body = json.dumps(result, indent=2, ensure_ascii=False)
    body = re.sub(r"\[[\d,\s]+\]", lambda m: json.dumps(json.loads(m[0])), body)
    OUTPUT.write_text(body+"\n", encoding="utf-8")
