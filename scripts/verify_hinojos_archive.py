"""Reconcile submitted sample labels with downstream reports without assuming equal contexts."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
CACHE = ROOT / "sources/cache/open-data/hinojos-csic"
OUTPUT = PHASE / "hinojos-certificate-comparison.json"
SAMPLE = re.compile(
    r"^Beta - (\d+) (\d+) \+/- (\d+) BP ([+−-]?\d+\.\d+) o/oo (\d+) \+/- (\d+) BP\n"
    r"SAMPLE : (?:Hinojos Project: )?(S\d+) \(?(\d+)(?:-(\d+))? *cm\)?\n"
    r"ANALYSIS : [^\n]+\nMATERIAL/PRETREATMENT : \(([^)]+)\)", re.M
)


def parse(text, expected):
    cleaned = "\n".join(" ".join(line.split()) for line in text.splitlines() if line.strip())
    rows = {}
    for match in SAMPLE.finditer(cleaned):
        lab, measured, sm, delta, age, sigma, core, begin, end, material = match.groups()
        top, bottom = int(begin), int(end or begin)
        if lab in rows or bottom < top or min(int(sm), int(sigma), int(age)) <= 0:
            raise ValueError(f"Check sample or duplicate {lab}")
        rows[lab] = {"core": core, "depthCm": [top, bottom], "material": material,
                     "measuredBP": [int(measured), int(sm)], "delta13C": float(delta.replace("−", "-")),
                     "conventionalBP": [int(age), int(sigma)]}
    if set(rows) != {str(n) for n in expected}:
        raise ValueError(f"Unexpected certificate inventory: {list(rows)}")
    return rows


def extract(name, first, last):
    return subprocess.check_output(
        ["pdftotext", "-layout", "-f", str(first), "-l", str(last), str(CACHE / name), "-"],
        encoding="utf-8"
    )


def reconcile():
    record = json.loads((PHASE / "hinojos-csic-records.json").read_text())
    for section, parent in (("files", CACHE), ("otherFilesInParentDirectory", CACHE.parent)):
        for name, metadata in record[section].items():
            if Path(name).name != name or not name.endswith(".pdf"):
                raise ValueError("Invalid cached name")
            data = (parent / name).read_bytes()
            if not data.startswith(b"%PDF-") or hashlib.sha256(data).hexdigest() != metadata["sha256"]:
                raise ValueError(f"Verify source identity before use: {name}")
    assays = {}
    for name, pages, ids in (
        ("oct.pdf", 4, range(284999, 285009)),
        ("nov.pdf", 2, range(287645, 287649)),
        ("beta10.pdf", 2, range(288897, 288899)),
    ):
        rows = parse(extract(name, 2, pages), ids)
        for lab, row in rows.items():
            if lab in assays:
                raise ValueError("Assay counted twice")
            assays[lab] = {"certificate": name, **row}
    s6 = record["s6"]
    actual = assays["287646"]
    if (actual["depthCm"] != [s6["labDepthCm"]] * 2 or actual["core"] != s6["labCore"]
            or actual["conventionalBP"] != [s6["labReportedAgeBP"], s6["sigma"]]
            or actual["material"] != "shell" or "S6 (500 cm)" not in extract("nov.pdf", 1, 1)):
        raise ValueError("S6 certificate and record disagree")
    def box(cm):
        selected = [n for n, (lo, hi) in enumerate(s6["boreholeBoxesCm"], 1) if lo < cm < hi]
        if len(selected) != 1:
            raise ValueError("Depth ambiguous at box boundary or outside inventory")
        return selected[0]
    s11 = record["s11"]
    ids = [ref.removeprefix("B-") for ref in s11["twoBetaAssays"]]
    if any(assays[i]["core"] != "S11" or assays[i]["depthCm"] != s11["certificateBinCm"] for i in ids):
        raise ValueError("S11 sample bins disagree")
    delta = abs(assays[ids[0]]["conventionalBP"][0] - assays[ids[1]]["conventionalBP"][0])
    return {
        "sources": "hinojos-csic-records.json",
        "scope": "All depth-labelled Beta assays in the October, November and December 2010 reports. June wood sample has no core label.",
        "assays": assays,
        "s6DepthDifferenceCm": s6["labDepthCm"] - s6["publishedDepthCm"],
        "s6LabBoxIfLiteral": box(s6["labDepthCm"]),
        "s6PaperBoxIfSameCore": box(s6["publishedDepthCm"]),
        "s11WithinBinDifference14CYr": delta,
        "s1BetaPredatesReportedDrilling": record["s1"]["reportDate"][:7] < record["s1"]["paperCollectionMonth"],
        "limit": "Labels are transcribed evidence, not independent verification of pickup depth, stratigraphic equivalence or sherd association.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = reconcile()
    if args.check:
        if result != json.loads(OUTPUT.read_text()):
            raise ValueError("Stored certificate comparison differs from source extraction")
    else:
        OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    print(len(result["assays"]), "lab rows verified")
