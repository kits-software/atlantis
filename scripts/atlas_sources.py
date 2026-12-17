"""Read the PNAS workbook without mutation and reconcile IDs with primary tables."""
from __future__ import annotations

import json
import re
import subprocess

from atlas_grid import CACHE, CONFIG, PHASE, pinned
from helike_event import encode

OUT = PHASE/"atlas-crosswalk.json"
FIELDS = {1: "Site", 6: "ID_site", 7: "Material", 9: "Specie", 15: "LabID", 16: "CRA",
          17: "Error", 23: "Class", 24: "Reason Class 3"}
RUNDATES = {"Beta-331838": 2380, "Beta-331835": 2370, "Beta-331834": 2340,
            "Beta-331837": 2320, "Beta-510608": 2030}


def extract(source):
    from openpyxl import load_workbook

    book = load_workbook(source, data_only=False, read_only=True)
    try:
        if book.sheetnames != ["Dataset 1"]:
            raise ValueError("Check workbook edition")
        sheet = book["Dataset 1"]
        if (sheet.max_row, sheet.max_column) != (715, 27):
            raise ValueError("Check workbook dimensions")
        header, *rows = sheet.iter_rows(values_only=True)
        if any(header[k].strip() != v for k, v in FIELDS.items()):
            raise ValueError("Unexpected column labels")
        subset, seen = {}, set()
        for i, row in enumerate(rows, 2):
            lab = str(row[15]).strip()
            seen.add(lab)
            if row[1] not in ("Buenavista", "Lobos"):
                continue
            if (not re.fullmatch("Beta-[0-9]+", lab) or lab in subset
                    or any(type(row[k]) is not int or row[k] <= 0 for k in (16, 17, 23))
                    or row[23] > 3 or (row[23] == 3) != bool(row[24])):
                raise ValueError(f"Check row {i}")
            subset[lab] = [i, row[1], row[6].strip(), row[7], row[9], row[16], row[17], row[23], row[24]]
        later = ["Beta-473647", "Beta-473648", "Beta-473649", "Beta-565895"]
        if len(subset) != 17 or seen.intersection(later):
            raise ValueError("Check site counts or missing new determinations")
        return subset, later
    finally:
        book.close()


def pages(file, lo, hi):
    data = subprocess.check_output(["pdftotext", "-layout", "-f", str(lo), "-l", str(hi),
                                    str(CACHE/file), "-"], text=True)
    return " ".join(data.replace("‑", "-").split())


def reconcile(rows, snippet, table):
    pattern = r'R_Date\("(Beta-\d+)\s*",\s*(\d+),\s*(\d+)\)'
    dates = re.findall(pattern, snippet)
    if (len(dates) != len(RUNDATES) or snippet.count("R_Date(") != 5
            or {k: (int(a), int(s)) for k, a, s in dates} != {k: (v, 30) for k, v in RUNDATES.items()}
            or 'Delta_R("LocalMarine",-201.9,32.4)' not in snippet):
        raise ValueError("Check Lobos single-phase model")
    accepted = {k: r[5] for k, r in rows.items() if r[1] == "Lobos" and r[7] != 3}
    if accepted != RUNDATES:
        raise ValueError("Check workbook vs phase model")
    matched = {}
    for key in (*RUNDATES, "Beta-510610"):
        row = rows[key]
        match = re.search(r"(\S+) "+key+r" (Shell|Ovicaprid) (\d+)±(\d+)", table)
        if not match or match[1] != row[2].replace(" ", "-") or int(match[4]) != row[6]:
            raise ValueError(f"{key}: incomplete context/sigma match")
        matched[key] = {"row": row[0], "context": match[1], "tableBP": int(match[3]),
                        "datasetBP": row[5], "phaseModel": key in accepted}
    diff = [k for k, v in matched.items() if v["tableBP"] != v["datasetBP"]]
    if diff != ["Beta-510610"] or matched[diff[0]] != {
        "row": 12, "context": "P13.81", "tableBP": 1980, "datasetBP": 2980, "phaseModel": False
    }:
        raise ValueError("Conflict changed; revisit the laboratory record")
    return matched


def build():
    meta = json.loads(CONFIG.read_bytes())
    files = ("santana-si.xlsx", "santana-si.pdf", "soares-2025.pdf", "buena.pdf")
    for f in files:
        pinned(CACHE/f, meta["files"][f]["sha256"])
    rows, later = extract(CACHE/files[0])
    text = pages(files[1], 53, 53)
    if "6.2.1." not in text or "6.2.2." not in text:
        raise ValueError("Check supplement layout")
    model = text.split("6.2.1.", 1)[1].split("6.2.2.", 1)[0]
    ocean = reconcile(rows, model, pages(files[2], 13, 13))
    t1 = pages(files[3], 15, 15)
    t2 = pages(files[3], 16, 16)
    if not all(t1.count(x) == 1 for x in later):
        raise ValueError("Check Structure 2 Table 1")
    compare = {}
    for key in ("Beta-251322", "Beta-237341", "Beta-230885", "Beta-237340", "Beta-251320"):
        row = rows[key]
        if not re.search(key+r".{0,55}?\b"+str(row[5])+r"\s*±\s*"+str(row[6])+r"\b", t2):
            raise ValueError(f"{key}: Check Table 2")
        compare[key] = {"row": row[0], "age": row[5], "class": row[7]}
    return {"sourcePins": {f: meta["files"][f]["sha256"] for f in files},
            "sheet": "Dataset 1", "columns": ["row", "B", "G", "H", "J", "Q", "R", "X", "Y"],
            "key": "P, LabID with edge whitespace stripped", "reported": rows,
            "lobosVsTable6": ocean, "buenavistaVsTable2": compare,
            "newBuenavistaIdsOutsideWorkbook": later,
            "limits": "Read-only. Published inputs checked, no change to class labels, ages or model. "
                      "Table 6 and workbook transcriptions are not laboratory originals."}


if __name__ == "__main__":
    OUT.write_text(encode(build())+"\n", encoding="utf-8")
