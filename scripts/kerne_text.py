"""Pin western island readings, including variant numerals and their referents."""
from __future__ import annotations

from hashlib import sha256
from html import unescape
import json
import re
import subprocess
import unicodedata
from xml.etree import ElementTree as ET

from gades_evidence import CACHE as GADES, CORPUS, strabo
from helike_event import encode
from kerne_routes import CACHE, PHASE, config

REV = "91595f89e15b4d3000cd93efcf8990720c8be2b9"
OUT = PHASE / "kerne-readings.json"
FILES = {"hanno.xml", "scylax.xml", "mayhoff.xml", "diod.html", "palae.html", "poly.html",
         "pliny6.html", "plinyen.html", "muller.pdf", "schoff.pdf", "mare.pdf", "cnr.pdf"}


def tokens(text):
    basic = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9α-ω]+", basic.replace("ς", "σ"))


def check(text, phrases):
    whole = " " + " ".join(tokens(text)) + " "
    offsets = []
    end = 0
    for anchor in phrases:
        string = " ".join(tokens(anchor))
        n = whole.find(" "+string+" ", end)
        if not string or n < 0:
            raise ValueError(f"Check section and order at {anchor}")
        offsets.append(len(whole[:n].split()))
        end = n+1+len(string)
    return {"anchors": phrases, "startTokens0": offsets, "textSha256": sha256(whole.strip().encode()).hexdigest()}


def load_files(files):
    if set(files) != FILES:
        raise ValueError("Check file list")
    result = {}
    for key in sorted(files):
        raw = (CACHE/key).read_bytes()
        if sha256(raw).hexdigest() != files[key]["sha256"]:
            raise ValueError(f"Unverified edition {key}")
        if key.endswith(".xml"):
            result[key] = ET.fromstring(raw).find(".//{*}text")
        if key.endswith(".html"):
            result[key] = raw.decode("iso-8859-1" if key == "plinyen.html" else "utf-8")
    return result


def section(node, *parts):
    for typ, n in parts:
        hits = node.findall(f".//{{*}}div[@subtype='{typ}'][@n='{n}']")
        if len(hits) != 1:
            raise ValueError(f"{typ} {n}: {len(hits)} sections")
        node = hits[0]
    return node


def sections(node):
    # Read running text only. Keep the two-day variant in the apparatus
    # separate or it would be silently attached to the main reading.
    output = {"start": []}
    current = "start"

    def visit(elem):
        nonlocal current
        tag = elem.tag.rsplit("}", 1)[-1]
        if tag in {"note", "del", "bibl", "fw"}:
            return
        if tag == "milestone" and elem.get("unit") == "section":
            current = elem.get("n")
            if current in output:
                raise ValueError(f"Duplicate milestone {current}")
            output[current] = []
        output[current].append(elem.text or "")
        for child in elem:
            visit(child)
            output[current].append(child.tail or "")
        if tag in {"p", "div"}:
            output[current].append(" ")
    visit(node)
    return {key: "".join(vals).strip() for key, vals in output.items()}


def body(node):
    return " ".join(sections(node).values())


def span(raw, start, stop):
    left, right = f'NAME="{start}"', f'NAME="{stop}"'
    if raw.count(left) != 1 or raw.count(right) != 1 or raw.index(left) >= raw.index(right):
        raise ValueError(f"Recheck HTML section {start}")
    return plain(raw.split(left)[1].split(right)[0])


def plain(raw):
    return unescape(re.sub(r"<[^>]*>", " ", raw))


def pliny(doc):
    p = doc["mayhoff.xml"]
    book = lambda n: section(p, ("book", n))
    s = sections(book(6))
    apparatus = [" ".join("".join(n.itertext()).split()) for n in book(6).findall(".//{*}note")]
    variants = [a for a in apparatus if a.startswith("V Rad.") and "quinque" in a and "II" in a]
    if len(variants) != 1:
        raise ValueError("Check day-count variants")
    v = doc["pliny6.html"]
    short = span(v, "199", "200")
    if "hesperu ceras" in " ".join(tokens(short)):
        raise ValueError("Online Latin now includes the promontory; revisit omitted clause")
    return {
        "2.205": check(body(section(book(2), ("chapter", 90))), ["Atlanticum", "si Platoni credimus"]),
        "5.10": check(sections(book(5))["10"], ["Theon Ochema", "Hesperu", "dierum ac noctium decem",
                                                "in medio eo spatio Atlantem"]),
        "6.197": check(s["197"], ["Theon Ochema", "quadridui", "Hesperu Ceras"]),
        "6.198": check(s["198"], ["sinum Persicum Cerne"]),
        "6.199": check(s["199"], ["Ephorus", "Polybius", "stadia VIII", "Cernen", "Nepos", "circuitu II",
                                  "alia insula", "Atlantis appellata", "ab ea V dierum", "Hesperu Ceras"]),
        "6.199apparatus": variants[0],
        "6.200": check(s["200"], ["Gorgades", "in eas Hanno"]),
        "6.201": check(s["201"], ["incerta", "praenavigatione Atlantis dierum XL"]),
        "6.199short": check(short, ["alia insula", "Atlantis appellata", "ad Aethiopas inde primum"]),
        "Rackham": check(plain(doc["plinyen.html"]), ["itself also called Atlantis", "two days", "past Mount Atlas"]),
        "PolybiusExcerpt": check(plain(doc["poly.html"]), ["Cerne is an island", "Atlas", "8 miles distant"]),
    }


def greek(doc):
    rel = "data/tlg0016/tlg001/tlg0016.tlg001.perseus-grc2.xml"
    raw = (CORPUS/rel).read_bytes()
    blob = subprocess.check_output(["git", "-C", str(CORPUS), "hash-object", rel], text=True).strip()
    if blob != subprocess.check_output(["git", "-C", str(CORPUS), "rev-parse", REV+":"+rel], text=True).strip():
        raise ValueError("Check Herodotus edition")
    hd = section(ET.fromstring(raw), ("book", 4))
    entry = strabo(REV)["grc2"]
    st = section(ET.parse(GADES / entry["name"]), ("book", 1), ("chapter", 3), ("section", 2))
    h = lambda n: body(section(doc["hanno.xml"], ("paragraph", n)))
    s = lambda n: body(section(doc["scylax.xml"], ("section", n)))
    t = lambda n: body(section(hd, ("chapter", n)))
    d = doc["diod.html"]
    return {
        "HerodotusBlob": blob, "StraboSha256": entry["sha256"],
        "Herodotus4.86": check(t(86), ["μακρημεριη", "επτακισμυριας", "εξακισμυριας"]),
        "Herodotus4.194": check(t(194), ["Γυζαντες"]),
        "Herodotus4.195": check(t(195), ["κατα τουτους", "Κυραυιν", "διηκοσιων σταδιων", "διαβατον"]),
        "Herodotus4.196": check(t(196), ["λεγουσι δε και ταδε", "εξω Ηρακλεων στηλεων"]),
        "Strabo1.3.2": check(body(st), ["Κερνην τε νησον", "μηδαμου νυνι δεικνυμενους"]),
        "Hanno2-6": check(" ".join(h(i) for i in range(2, 7)),
                          ["Θυμιατηριον", "Σολοεντα", "Ποσειδωνος", "λιμνην", "Λιξον"]),
        "Hanno8": check(h(8), ["δυο ημερας", "ημερας δρομον", "κυκλον", "σταδιων πεντε",
                               "Κερνην", "κατ ευθυ", "Καρχηδονος επι Στηλας", "επι Κερνην"]),
        "Hanno10-11": check(h(10)+" "+h(11), ["εις Κερνην", "δωδεκα ημερας"]),
        "Hanno14-16": check(" ".join(h(i) for i in range(14, 17)), ["ημερας πεντε", "Εσπερου Κερας",
                                                                     "τετταρας", "θεων οχημα"]),
        "Skylax69": check(s(69), ["νυκτες αντι τουτων ημερας", "φ σταδιων", "ημεραιον"]),
        "Skylax110": check(s(110), ["συρτιδι", "Τριτωνις", "λιμνη"]),
        "Skylax111": check(s(111), ["καρχηδονος", "ημερων επτα και νυκτων επτα", "του λογισμου"]),
        "Skylax112": check(s(112), ["Λιξος", "Θυμιατηρια", "Σολοεντα", "Κερνη", "ημερων δυο",
                                     "ημερων τριων", "ημερων επτα", "ημερων δωδεκα", "επεκεινα",
                                     "πηλον και φυκος", "σκηνας", "ηπειρον"]),
        "Palaephatus31": check(plain(doc["palae.html"]), ["Κερναιοι", "νησον την Κερνην",
                                                          "Αννονα ποταμον", "κατ ευθυ Καρχηδονος"]),
        "Diodorus3.53": check(span(d, "53.4", "54.1"), ["Εσπεραν", "Τριτωνιδι λιμνη", "Χερρονησον"]),
        "Diodorus3.54": check(span(d, "54.4", "54.6"), ["Ατλαντιων χωραν", "Κερνην",
                    "κατασκαψαι την πολιν", "αντι της κατασκαφεισης", "ομωνυμον"]),
        "Diodorus3.55": check(span(d, "55.3", "55.4"), ["Τριτωνιδα λιμνην", "σεισμων",
                                                        "αφανισθηναι", "ωκεανον"]),
        "Diodorus3.60": check(span(d, "60.1", "60.5"), ["υιους του Ουρανου", "Ατλαντα και Κρονον",
                                                        "λαους Ατλαντιους", "θυγατερας επτα"]),
    }


def build():
    meta, _, digest = config()
    doc = load_files(meta["files"])
    return {"inputSha256": digest, "perseusCommit": REV, "Greek": greek(doc), "Latin": pliny(doc),
            "limits": "Ordered anchor checks only, accents folded. Apparatus not body. Source scans checked "
                      "visually, not inferred from OCR. The controls do not establish historicity or independence."}


if __name__ == "__main__":
    OUT.write_text(encode(build())+"\n", encoding="utf-8")
