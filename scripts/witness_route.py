"""Bind the catalogue cross-reference and separate internal Platonic controls to the source files."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

import freeze_plato_target as target

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
CACHE = ROOT / "sources/cache/open-data/witness-route"
INPUT = PHASE / "witness-inputs.json"
OUT = PHASE / "witness-check.json"


def pdf(name, start, end):
    text = subprocess.check_output(["pdftotext", "-q", "-layout", "-f", str(start), "-l", str(end),
                                    str(CACHE / name), "-"], encoding="utf-8")
    return " ".join(unicodedata.normalize("NFC", text).replace("\xad", "").split())


def verify_inputs(data):
    names = {"aaa-sumario-2003.pdf", "cig13518.pdf", "gonz.pdf", "palacios-9-2005.pdf",
             "toscano-2016-b.pdf", "uhu.pdf"}
    if set(data["files"]) != names:
        raise ValueError("Check source roster")
    for name in names:
        if target.file_digest(CACHE / name) != data["files"][name]:
            raise ValueError(f"Check source bytes: {name}")
    for name, first, last, words in [
        ("aaa-sumario-2003.pdf", 44, 44, ["C/ Palacios nº 7", "Elena Castilla Reyes"]),
        ("gonz.pdf", 6, 6, ["Kerschner", "670 and 610", "photograph"]),
        ("toscano-2016-b.pdf", 414, 416, ["Calle Palacios 7 (2004)", "10.148", "reocupan varias veces"]),
        ("uhu.pdf", 90, 92, ["Saltés", "UE 407", "siglos VII al V"]),
    ]:
        page = pdf(name, first, last)
        if not all(token in page for token in words):
            raise ValueError(f"Revisit anchors in {name}")


def crosswalk(early, key, page, nine):
    if (early["figure3"][0] != key["field"] or early["inventory"] != key["inventory"]
            or not re.fullmatch(r"P/04/II/121/2003", key["field"])
            or key["inventory"] != "A/DJ 8108/1"):
        raise ValueError("Check drawing, campaign and published inventory")
    # Require both exact identifiers in the same catalogue caption, not an occurrence anywhere on the page.
    caption = f'Huelva. C/Palacio 7. MH {key["field"]}. IG. {key["inventory"]}'
    dates = " - ".join(map(str, key["cigYearsBCE"]))
    if (page.count(caption) != 1 or f"Cronología: {dates}" not in page
            or not all(s in page for s in ["Ficha CIG 13518", "Contexto: Indeterminado", "A2 de Villard-Vallet",
                                           "RHO, ALFA, KAPPA, LAMBDA, EPSILON, OMICRON, SIGMA, ETA, MI, IOTA"])):
        raise ValueError("Check accession alignment or changed context")
    collision = key["negativeControl"]
    if (collision != {"parcel": 9, "year": 2005, "unit": 121, "associatedWall": 122}
            or not re.search(r"FASE XVI .*?118 y 121.*?muro UE 122.*?FASE XVII", nine)):
        raise ValueError("Wrong adjacent parcel control")
    if key["fieldMatrix"] is not None or key["marineAssociation"] is not None:
        raise ValueError("A new contextual claim requires the original field matrix and section")
    return {"linkScope": "published caption only", "field": key["field"], "inventory": key["inventory"],
            "catalogueContext": "Indeterminado", "sameNumberInDifferentCampaign": collision["unit"],
            "fieldMatrix": None, "directMarineAssociation": None}


def internal(meta):
    if meta["commit"] != target.COMMIT or set(meta["checks"]) != {"004", "008", "034"}:
        raise ValueError("Wrong text selection")
    checks = {}
    for number, readings in meta["checks"].items():
        name = f"tlg0059.tlg{number}.perseus-grc2.xml"
        path = CACHE / name
        rel = f"data/tlg0059/tlg{number}/{name}"
        entry = subprocess.check_output(["git", "-C", str(target.CORPUS), "ls-tree", "-r", target.COMMIT, "--", rel],
                                        encoding="utf-8").split()
        raw = path.read_bytes()
        if len(entry) != 4 or entry[2] != hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest():
            raise ValueError(f"Verify Plato source {name}")
        sections = target.section_texts(path)
        matches = {}
        for address, terms in readings.items():
            text = sections[address]
            if not terms or not all(isinstance(t, str) and t.strip() and t in text for t in terms):
                raise ValueError(f"Check {name} at {address}")
            matches[address] = target.normalized_digest(text)
        checks[number] = {"path": rel, "sha256": target.file_digest(path), "sections": matches}
    return checks


def extract():
    data = json.loads(INPUT.read_text())
    verify_inputs(data)
    early = json.loads((PHASE / "port-inputs.json").read_text())["urban"]["palacio"]
    return {"inputSha256": target.file_digest(INPUT),
            "portInputsSha256": target.file_digest(PHASE / "port-inputs.json"),
            "catalogue": crosswalk(early, data["palacio"], pdf("cig13518.pdf", 1, 1),
                                   pdf("palacios-9-2005.pdf", 13, 13)),
            "otherDialogues": internal(data["plato"]),
            "scope": "Source anchors and record identity only; not a new ancient testimony or an event date."}


if __name__ == "__main__":
    result = extract()
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(result["catalogue"])
