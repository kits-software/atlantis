"""Replay source bindings, object crosswalks, and incompatible dating conventions."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
INPUT = PHASE / "huelva-inputs.json"
CACHE = ROOT / "sources/cache/open-data/huelva"
GREEK = ROOT / "sources/cache/perseus-canonical-greekLit"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_files(data):
    files = {f["file"]: f["sha256"] for f in data["retained"]}
    if set(files) != {"ceramiques-jonies.pdf", "lario.pdf", "ruiz.pdf", "dai.pdf"} or len(data["retained"]) != 4:
        raise ValueError("Unexpected or duplicate local source")
    for name, expected in files.items():
        if digest(CACHE / name) != expected:
            raise ValueError(f"Check source bytes: {name}")
    chapter = data["chapter"]
    if (chapter["printed"] != [177, 188] or chapter["scan"] != [179, 190]
            or set(chapter["claimsByPage"]) != {str(p) for p in range(177, 189)}):
        raise ValueError("Review scan-to-print mapping")


def greek_anchors(meta):
    path = (GREEK / meta["file"]).resolve()
    if not path.is_relative_to(GREEK.resolve()) or digest(path) != meta["sha256"]:
        raise ValueError("Unexpected Greek edition")
    root = ET.parse(path).getroot()
    checks = {}
    for address, terms in meta["sections"].items():
        if not re.fullmatch(r"[1-9]\d*\.[1-9]\d*\.[1-9]\d*", address) or not terms:
            raise ValueError(f"Invalid address: {address}")
        query = "." + "".join(f"//{{*}}div[@subtype='{kind}'][@n='{number}']"
                              for kind, number in zip(("book", "chapter", "section"), address.split(".")))
        found = root.findall(query)
        if len(found) != 1:
            raise ValueError(f"Ambiguous passage: {address}")
        text = unicodedata.normalize("NFC", " ".join("".join(found[0].itertext()).split()))
        if not all(isinstance(t, str) and t.strip() and t in text for t in terms):
            raise ValueError(f"Check Greek anchor: {address}")
        checks[address] = hashlib.sha256(text.encode()).hexdigest()
    return checks


def table_text(name, start, end):
    return subprocess.check_output(["pdftotext", "-layout", "-f", str(start), "-l", str(end),
                                    str(CACHE / name), "-"], encoding="utf-8")


def match_tables(data):
    tables = data["tables"]
    if set(tables) != {"geom", "lario", "morales", "basal", "qi"}:
        raise ValueError("Incomplete publication roster")
    for rows in tables.values():
        for code, values in rows.items():
            if not re.fullmatch(r"V[RHT]-\d+", code) or len(values) != 2 or not all(
                    type(v) is int and v > 0 for v in values):
                raise ValueError("Invalid reported age or error")
    if set(tables["geom"]) != set(tables["morales"]) or len(tables["geom"]) != 6:
        raise ValueError("Do not drop unmatched or inconvenient rows")
    if set(tables["basal"]) != {"VR-3", "VR-17"} or len(tables["lario"]) != 4 or set(tables["qi"]) != {"VR-3"}:
        raise ValueError("Incomplete comparison records")
    if any(tables["geom"].get(k) != v for k, v in tables["lario"].items()):
        raise ValueError("Lario and Geomorphology reported ages diverge; review")
    for key, name, first, last in [("lario", "lario.pdf", 3, 3), ("geom", "ruiz.pdf", 33, 34)]:
        text = table_text(name, first, last)
        for code, (age, error) in tables[key].items():
            lines = [line for line in text.splitlines() if re.search(rf"\b{code}\b", line)]
            if len(lines) != 1 or not re.search(rf"\b{age}\s+[+±]?\s*{error}\b", lines[0]):
                raise ValueError(f"Verify {key} {code} transcription")
            if code == "VR-3":
                cal = data["vr3ReportedCalBP"][key]
                token = str(cal["point"]) if key == "lario" else "-".join(map(str, cal["twoSigma"]))
                if token not in lines[0]:
                    raise ValueError(f"Verify {key} VR-3 calibration")


def deltas(tables, field):
    return {code: {"ageDelta": age - tables["geom"][code][0],
                   "sameQuotedError": error == tables["geom"][code][1]}
            for code, (age, error) in tables[field].items()}


def age_screen(bounds, screen):
    if any(not isinstance(pair, list) or len(pair) != 2 or any(type(v) is not int for v in pair)
           for pair in [bounds, screen]):
        raise ValueError("Expected integer year pairs")
    if not 1950 < bounds[0] < bounds[1] or not screen[0] > screen[1] > 0:
        raise ValueError("Expected an ascending cal BP interval and an older-to-younger BCE window")
    # Use the literature's approximate cal BP minus 1950 convention, not a calendar conversion.
    old, young = [v - 1950 for v in reversed(bounds)]
    return {"approxBCE": [old, young], "overlapsWindow": max(young, screen[1]) <= min(old, screen[0])}


def same_fragment(rows):
    if len(rows) != 2 or {row["cig"] for row in rows} != {218, 12379}:
        raise ValueError("Expected both CIG files")
    def key(row):
        match = re.fullmatch(r"A/DJ\s*0*([1-9]\d*)", row["domus"])
        if not match or not row["object"] or not row["figure"] or row["wallUnit"] is not None:
            raise ValueError("Recheck museum identifiers or changed unit information")
        return row["object"], match.group(1), row["figure"]
    if key(rows[0]) != key(rows[1]):
        raise ValueError("Cannot resolve through all three identifiers")
    return {"catalogueEntries": 2, "distinctObjects": 1,
            "contextConflict": rows[0]["context"] != rows[1]["context"],
            "dateConflict": rows[0]["bce"] != rows[1]["bce"], "sealedContact": None}


def extract():
    data = json.loads(INPUT.read_text())
    verify_files(data)
    match_tables(data)
    counts = data["site28"]["contextCounts"]
    if counts != {"57": 5, "231": 0, "1215": 8} or sum(counts.values()) != data["site28"]["reported"]:
        raise ValueError("Check catalogue subset definitions")
    return {
        "inputSha256": digest(INPUT),
        "reviewedPrintedPages": list(range(177, 189)),
        "site28RecordsNotObjects": sum(counts.values()),
        "fig12": same_fragment(data["attic"]),
        "deltaRelativeToGeomorphology14CBP": {
            name: deltas(data["tables"], name) for name in ("morales", "basal")
        },
        "vr3TwoSigmaOnly": {name: age_screen(v["twoSigma"], data["screenBCE"])
                            for name, v in data["vr3ReportedCalBP"].items() if "twoSigma" in v},
        "sameAssay": None, "sameUrbanEvent": None,
        "greekSectionSha256": greek_anchors(data["greek"]),
        "limits": "Transcription checks and printed-range arithmetic, not recalibration, event matching or semantic proof."
    }


if __name__ == "__main__":
    result = extract()
    (PHASE / "huelva-check.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print("Verified", len(result["greekSectionSha256"]), "passages;", result["vr3TwoSigmaOnly"])
