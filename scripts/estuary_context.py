"""Verify independent source bindings and the two different Lebrija denominators."""
from __future__ import annotations

from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unicodedata

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
CACHE = ROOT / "sources/cache/open-data/estuary"
REGISTER = PHASE / "estuary-source-checks.json"


def clean(text):
    return " ".join(unicodedata.normalize("NFC", text)
                    .replace("\xad\n", "").replace("\xad", "").split())


def pdf_page(name, page):
    return subprocess.check_output(["pdftotext", "-q", "-layout", "-f", str(page), "-l", str(page),
                                    str(CACHE / name), "-"], encoding="utf-8")


def audit_sources(register):
    for item in register["retained"]:
        file = Path(item["file"])
        if file.name != item["file"] or file.suffix not in (".pdf", ".xml"):
            raise ValueError(f"Bad cache locator: {file}")
        with (CACHE / file).open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != item["sha256"]:
            raise ValueError(f"Source bytes changed: {file}")


def fauna(page):
    # Published factors in table 4 occasionally differ from a ratio of displayed
    # numbers in table 3. Preserve both, not an assumed correction of either one.
    rows = {}
    for layer in ("II", "III", "IV", "V"):
        numbers = re.findall(rf"\b{layer}\s+((?:\d+(?:\.\d+)? +){{9}}\d+(?:\.\d+)?)\s*$", page, re.M)
        densities = re.findall(rf"\b{layer}\s+((?:\d+(?:\.\d+)? +){{8}}\d+(?:\.\d+)?)\s*$", page, re.M)
        if len(numbers) != 1 or len(densities) != 1:
            raise ValueError(f"Ambiguous table 3 or 4 row: {layer}")
        fields = numbers[0].split()
        counts = [int(fields[i]) for i in [0, 1, 2, 6, 7, 8]]
        if counts[1] + counts[2] != counts[0] or counts[5] > counts[0] or min(counts) < 0:
            raise ValueError(f"Invalid fauna row: {layer}")
        volume = Decimal(fields[-1])
        if not volume.is_finite() or volume <= 0:
            raise ValueError("Invalid excavated volume")
        published = [float(v) for v in densities[0].split()]
        rows[layer] = {"totalRemainsNRT": counts[0], "minimumIndividualsNMI": counts[5],
                       "volumeM3": float(volume), "publishedNRTperM3": published[0],
                       "publishedNMIperM3": published[-1],
                       "fromPrintedInputsNRTperM3": round(float(counts[0] / volume), 3),
                       "fromPrintedInputsNMIperM3": round(float(counts[5] / volume), 3)}
    return rows


def extract():
    register = json.loads(REGISTER.read_text())
    audit_sources(register)
    assays = fauna(pdf_page("fauna.pdf", 14))
    if not re.search(r"IV\s+Estéril\s+1200-1000", pdf_page("fauna.pdf", 16)):
        raise ValueError("Check Table 7 against the excavation report")
    # Keep left and right columns apart. Flattening the page merges descriptions
    # of the Bronze sand with a much later destruction level on the same line.
    columns = subprocess.check_output(["pdftotext", "-q", "-raw", "-f", "173", "-l", "173",
                                       str(CACHE / "1986.pdf"), "-"], encoding="utf-8")
    page = clean(columns)
    iv = page.partition("Estrato IV ")[2].partition("Estrato V ")[0]
    viii = page.partition("Estrato VIII ")[2].partition("Estrato IX ")[0]
    patterns = ["capa o nivel 28", "0,07 y los 0,20", "manchas negras de hogares", "Bronce final",
                "conchas marinas y huesos"]
    if not all(token in iv for token in patterns) or "500 a.C." not in viii or "500 a.C." in iv:
        raise ValueError("Review excavation layers IV and VIII separately")
    registry = [clean(pdf_page("barrio.pdf", p)) for p in [4, 6]]
    if ("Majada Vieja" not in registry[0] or "29.- MARISMA DE RAJALDABAS" not in registry[0]
            or "86.- MARISMA DE RAJALDABAS" not in registry[1] or "91.- MONTEAGUDO" not in registry[1]):
        raise ValueError("Check duplicate survey names")
    parcel = clean(pdf_page("h97.pdf", 4))
    if not all(v in parcel for v in ("6x4 m", "2.145 m2", "500 m2")):
        raise ValueError("Review Huelva area units")
    return {"sourceRegisterSha256": hashlib.sha256(REGISTER.read_bytes()).hexdigest(),
            "lebrija": {"source": "fauna.pdf pp. 147–149, Tables 3, 4 and 7; 1986.pdf p. 173",
                        "layerIV": {"fieldLevel": 28, "thicknessCm": [7, 20], "table7Label": "Estéril",
                                    "table7AssignedBCE": [1200, 1000], "eventDate": None},
                        "fauna": assays,
                        "limit": "Volume differs. Counts and assigned periods are not dated occupancies or marine events."},
            "survey": {"sameNameDifferentEntries": [29, 86], "majadaViejaProse": 86, "monteagudo": 91,
                       "tiesToMT2": None},
            "huelva": {"1997authorizedM2": 6*4, "1997proposedM2": 500, "lotM2": 2145,
                       "limit": "1997 permission footprint only. Not the 1998 exposure or area of wave deposits."}}


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = PHASE / "estuary-context.json"
    body = json.dumps(extract(), ensure_ascii=False, indent=2) + "\n"
    if args.check:
        if output.read_text() != body:
            raise ValueError("Field source replay drift")
    else:
        output.write_text(body)
    print("Estuary field context:", "checked" if args.check else "saved")
