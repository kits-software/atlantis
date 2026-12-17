"""Reproduce the inventory totals and compare the two public La Beleña sample tables."""
import csv
import hashlib
import io
import json
import re
import subprocess
import zipfile
from collections import Counter
from decimal import Decimal
from pathlib import Path
from xml.etree import ElementTree

root = Path(__file__).parent
records = {}
with (root / "ies-inventory.csv").open() as stream:
    items = list(csv.DictReader(stream))
if len(items) != 12 or len({r["inventory_id"] for r in items}) != 12:
    raise ValueError("Check transcription for missing or duplicate rows")
if any(not re.fullmatch(r"IES/402/403/14-\d+(?:\.\d)?", r["inventory_id"]) for r in items):
    raise ValueError("Wrong inventory series")
waste = [r for r in items if r["inventory_category"] == "production waste"]
mass = lambda rows: sum(Decimal(r["mass_g"]) for r in rows)
assert (mass(items), len(waste), mass(waste)) == (Decimal("35.5"), 8, Decimal("6.5"))


def fetch(label, url, expected):
    data = subprocess.check_output(["curl", "-fsSL", "--max-time", "35", url])
    # The ENA endpoint may return identical records in a different order.
    checked = b"\n".join(sorted(data.splitlines())) if label == "ENA" else data
    digest = hashlib.sha256(checked).hexdigest()
    if digest != expected:
        raise ValueError(f"{label} changed. Check source version before comparison.")
    records[label] = {"url": url, "sha256": digest,
                      "hashInput": "sorted lines joined with LF" if label == "ENA" else "raw bytes"}
    return data


def sheet(data, header_row):
    with zipfile.ZipFile(io.BytesIO(data)) as book:
        ss = ElementTree.fromstring(book.read("xl/sharedStrings.xml"))
        labels = ["".join(t.itertext()) for t in ss]
        rows = ElementTree.fromstring(book.read("xl/worksheets/sheet1.xml")).findall(".//{*}row")
        values = []
        for row in rows[header_row-1:]:
            values.append({cell.get("r")[0]: (labels[int(cell[0].text)] if cell.get("t") == "s"
                           else "".join(cell.itertext())) for cell in row if len(cell)})
    fields = {name: col for col, name in values[0].items()}
    keys = [fields[x] for x in ["ID", "Family", "Genus"]]
    result = {row[keys[0]]: (row[keys[1]], row.get(keys[2])) for row in values[1:]}
    if len(result) != len(values)-1:
        raise ValueError("Duplicate sample ID")
    return result


supplement = sheet(fetch("journal", "https://static-content.springer.com/esm/art%3A10.1038%2Fs41598-026-44569-3/MediaObjects/41598_2026_44569_MOESM2_ESM.xlsx",
    "ef3ade527ec5183d52fcce9c8622c61aa9042ec6f21dbe7fdf47936470312e81"), 3)
archive = sheet(fetch("zenodo", "https://zenodo.org/api/records/16885952/files/Tab.S.xlsx/content",
    "2b803b4b87140bfb7e4b9fa52a6d743c6f8240c79fd5934c42c610f22b53681f"), 1)
assert supplement == archive
assert Counter(archive.values()) == {("Elephantidae", "Loxodonta"): 15, ("Failed", None): 4}
ena = fetch("ENA", "https://www.ebi.ac.uk/ena/portal/api/filereport?accession=PRJEB95946&result=read_run&fields=study_title,sample_alias,sample_title&format=tsv",
    "83cb909a5e189659ff62c84faa908a18534ad8787edde65c9166074c397575c4")
runs = list(csv.DictReader(io.StringIO(ena.decode()), delimiter="\t"))
aliases = {r["sample_alias"] for r in runs}
assert len(runs) == 50 and len(aliases) == 25 and all(n.startswith("BLÑ") for n in aliases)
assert all("La Beleña" in r["study_title"] for r in runs)
result = {
    "sources": records,
    "Valencina": {"cataloguedIvoryRows": len(items), "totalGrams": str(mass(items)),
                  "strictWasteRows": len(waste), "strictWasteGrams": str(mass(waste)),
                  "caution": "Table 1 only. One roughout is separately labelled waste in the individual catalogue. No Elf link inferred."},
    "LaBelena": {"records": len(archive), "Loxodonta": 15,
                  "failed": sorted(i for i, v in archive.items() if v[0] == "Failed"),
                  "sameClassificationsInJournalAndZenodo": True,
                  "ENAruns": len(runs), "ENAsampleAliases": len(aliases),
                  "caution": "Different site. DNA run aliases and protein sample IDs are separate lists."}}
(root/"checks.json").write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n")
print(result["Valencina"], result["LaBelena"])
