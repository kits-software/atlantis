"""Pin episode subjects, distinguish editorial notes, and bound the sediment constraint."""
from __future__ import annotations

import json
import re
import subprocess
from collections import Counter
from decimal import Decimal
from xml.etree import ElementTree as ET

from huelva_records import greek_anchors
from sicily_screen import CACHE, PHASE, ROOT, greek, inventory, target
from tyre_control import check, flat

CONFIG = PHASE / "sicily-inputs.json"
OUT = PHASE / "sicily-check.json"


def snapshots(data):
    files = data["files"]
    names = {x + ".html" for x in ["pliny1", "pliny2", "pliny4", "per", "stele", "strabo", "diod"]}
    names.update(x + ".pdf" for x in ["voza2017", "mirisola2015", "barbano", "mezq", "kane", "sy-drama",
                                      "rackham", "roller", "proclus-taylor-vol-1", "steinbock"])
    if set(files) != names:
        raise ValueError("Check snapshot inventory")
    for filename, record in files.items():
        if target.file_digest(CACHE / filename) != record["sha256"]:
            raise ValueError(f"Different source edition: {filename}")
    for base, number, words in data["pageChecks"]:
        check(page(base, number), f"{base}:{number}", words)
    return {f[:-5]: (CACHE / f).read_text() for f in files if f.endswith(".html")}


def page(base, number):
    if not re.fullmatch("[a-z0-9-]+", base) or type(number) is not int or number < 1:
        raise ValueError("Bad locator")
    data = subprocess.check_output(["pdftotext", "-q", "-layout", "-f", str(number), "-l", str(number),
                                    str(CACHE / (base + ".pdf")), "-"], encoding="utf-8")
    return " ".join(data.split())


def documents(pages):
    text, separator, notes = pages["stele"].partition('<div class="ins_notes">')
    if not separator or "Arginousai" in flat(text):
        raise ValueError("Check stone/commentary boundary")
    p4 = pages["pliny4"]
    return {
        "Diodorus 13.97": check(flat(pages["diod"].split('NAME="97.1">')[1].split('NAME="97.4">')[0]),
                                 "Diodorus", "sixty ships", "eighty triremes", "ten additional triremes",
                                 "one hundred and fifty ships in all", "Arginusae Islands"),
        "Diodorus 13.100": check(flat(pages["diod"].split('NAME="100.2">')[1].split('NAME="100.5">')[0]),
                                  "Diodorus", "great storm arose", "nor picked up the dead"),
        "Strabo 13.2.2": check(flat(pages["strabo"]), "Kane", "three small islands lying near the mainland"),
        "IG I3 375 translation": check(flat(text), "accounts", "Perikles of Cholargos", "fodder"),
        "IG I3 375 note": check(flat(notes), "editor", "son of Pericles and Aspasia", "Arginousai"),
        "Pericles 37": check(flat(pages["per"]), "Plutarch", "his illegitimate son", "Arginusae islands"),
        "index": check(flat(pages["pliny1"]), "authors", "Philistide Mallote"),
        "4.58": check(flat(p4.split('NAME="58">')[1].split('NAME="59">')[0]), "Crete",
                      "Creta", "Philistides Mallotes"),
        "4.120": check(flat(p4.split('NAME="120">')[1].split('NAME="121">')[0]), "Gades",
                       "altera insula est", "prius oppidum Gadium fuit", "Philistide Erythea", "nostri Tarteson"),
        "2.205–206": check(flat(pages["pliny2"]), "Atlantic", "Atlanticum mare est, si Platoni credimus",
                            "in Sicilia dimidiam Tyndarida urbem")}


def philistus(pattern):
    meta = json.loads((PHASE / "tyre-inputs.json").read_text())
    path = CACHE.parent / "tyre/philistus.html"
    if target.file_digest(path) != meta["files"]["philistus.html"]["sha256"]:
        raise ValueError("Check Müller edition")
    nodes = re.findall(r'<fr_t id="([^"]+)">(.*?)</fr_t>', path.read_text(), re.S)
    offsets, selected = Counter(), []
    for key, raw in nodes:
        n = int(key.split(":")[-1])
        offsets[n] += 1
        body = flat(raw)
        if not body or not key.startswith("urn:lofts:fhg.1.philistus."):
            raise ValueError("Check text-bearing row")
        terms = re.findall(r"\b" + pattern, greek.normalize_greek(body))
        if terms:
            selected.append([n, offsets[n], terms])
    if len(nodes) != 71 or set(offsets) != set(range(1, 65)):
        raise ValueError("Check Philistus numbering before interpretation")
    return {"textRows": len(nodes), "numbers": len(offsets), "matched": selected,
            "multiRows": sorted(k for k, count in offsets.items() if count > 1)}


def passages(meta):
    groups, _ = inventory()
    files = {path.name[:14]: path for group in groups.values() for path in group}
    checked, speeches = {}, {}
    for key, prefix in [("thuc", "tlg0003.tlg001"), ("xen", "tlg0032.tlg001")]:
        path = files[prefix]
        checked[key] = greek_anchors({"file": str(path.relative_to(greek.DEFAULT_CORPUS)),
                                      "sha256": target.file_digest(path), "sections": meta[key]})
    for key, sections in meta["plato"].items():
        path = files["tlg0059.tlg" + key]
        source = target.section_texts(path)
        checked[key] = {ref: check(source[ref], ref, *terms) for ref, terms in sections.items()}
        if key in {"031", "032"}:
            turns = ET.parse(path).findall(".//{*}said[@who='#Ἑρμοκράτης']")
            if len(turns) != 1:
                raise ValueError("Check speaker assignments")
            words = " ".join("".join(turns[0].itertext()).split())
            check(words, key, "λέγε, ὦ Κριτία" if key == "031" else "τρόπαιον ἔστησαν")
            speeches[key] = len(turns)
    lys = ET.parse(files["tlg0540.tlg033"]).find(".//{*}div[@subtype='section'][@n='5']")
    pin = ET.parse(files["tlg0033.tlg002"]).findall(".//{*}l")
    lines = " ".join("".join(n.itertext()) for n in pin if n.get("{http://www.w3.org/XML/1998/namespace}base",
                     "").endswith(":1") and 71 <= int(n.get("n", "0")) <= 80)
    checked["Lysias 33.5"] = check(" ".join(lys.itertext()), "Lysias", "βασιλεὺς", "τύραννος τῆς Σικελίας")
    checked["Pythian 1"] = check(lines, "Pindar", "Κύμας", "Σαλαμῖνος", "Κιθαιρῶνος", "Ἱμέρα")
    return checked, speeches


def bad_one(core, table):
    bound = core["fillBoundaryCm"]
    if core["id"] != "Bad 1" or bound != 155 or core["eventYear"] is not None or len(core["samples"]) != 5:
        raise ValueError("Check published stratigraphic interpretation")
    offsets = []
    for depth, lab, age, uncertainty, old, young in core["samples"]:
        left = table.split(f"Bad 1/{depth} ")[-1].split("Bad 1/")[0]
        if (f"Bad 1/{depth} " not in table or not left.startswith(f"UBA {lab} ") or
                f"{age}±{uncertainty}" not in left.replace(" ", "") or f"{old}-{young}" not in left or
                str(Decimal(depth).scaleb(-2)).replace(".", ",") not in left):
            raise ValueError(f"Check Table 1 row: {lab}")
        offsets.append(depth - bound)
    if offsets != [10, 15, 21, 40, 88]:
        raise ValueError("Unexpected age position relative to fill")
    return {"sampleCmBelowBoundary": offsets, "datedFillContacts": 0, "battleOrClosureYear": None}


def run():
    data = json.loads(CONFIG.read_text())
    pages = snapshots(data)
    checks, speakers = passages(data)
    return {"inputSha256": target.file_digest(CONFIG), "passageHashes": checks, "hermocratesTurns": speakers,
            "fragments": philistus(data["fragmentPattern"]), "witnessChecks": documents(pages),
            "core": bad_one(data["core"], page("kane", 55))}


if __name__ == "__main__":
    result = run()
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
