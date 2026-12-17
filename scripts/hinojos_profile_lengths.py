import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "research/phase2/hinojos-profile-lengths.json"
CACHE = "sources/cache/open-data/hinojos-csic"
BITSTREAM = "https://digital.csic.es/bitstream/10261/395714"
MAL_TIEMPO = "Pacil del Mal Tiempo"
CARDALES = "Pacil de Cardales"
SOURCES = {
    "tableI": {
        "path": f"{CACHE}/igt.pdf",
        "url": f"{BITSTREAM}/1/2_IGT_INFORME_DEFINITIVO_2006.pdf",
        "sha256": "20b53bc68b02baca48f74c15894dd479e642d1aa8506e6ef75260e1e7ef56b91",
        "pdfPage": 26,
        "printedPage": 23,
        "locator": "Tabla I: Resumen de las medidas realizadas con cada uno de los métodos y en cada zona",
    },
    "plano1": {
        "path": f"{CACHE}/plan1.pdf",
        "url": f"{BITSTREAM}/2/2_IGT_PLANO1_PACILDELMALTIEMPO_2006.pdf",
        "sha256": "ae968eeaee843f2b3809580c030d39e937a1febfac1dd6dcb08d01464672072f",
        "pdfPage": 1,
        "sheet": "1 de 2",
        "zone": MAL_TIEMPO,
        "locator": "Sección de resistividad del Perfil; Esquema de situación de los perfiles medidos",
    },
    "plano2": {
        "path": f"{CACHE}/plan2.pdf",
        "url": f"{BITSTREAM}/3/2_IGT_PLANO2_PACILDECARDALES_2006.pdf",
        "sha256": "72f61be280c94453880c7fd370a67ea49e8c6cc3d2db577ec70bff28200b0698",
        "pdfPage": 1,
        "sheet": "2 de 2",
        "zone": CARDALES,
        "locator": "Sección de resistividad del Perfil; Esquema de situación de los perfiles medidos",
    },
}
METHODS = (
    ("georadar", "GR", "GEORADAR", (1, 2, 3, 4), (7, 8)),
    ("electricalTomography", "TE", "TOMOGRAFÍA ELÉCTRICA", (1, 2), (5, 6)),
    ("magnetometry", "MG", "MAGNETOMETRÍA", (1, 2, 3, 4), (7, 8)),
)
ROW = re.compile(rf"((?:GR|TE|MG)-[1-9][0-9]*) ({MAL_TIEMPO}|{CARDALES}) ([1-9][0-9]*) metros")
TABLE_CAPTION = [
    "Tabla I.- Resumen de las medidas realizadas con cada uno de los métodos",
    "y en cada zona",
    "-23-",
]
TE_ID = r"\bTE-[1-9][0-9]*\b"
PLAN_SECTION = re.compile(rf"Sección de resistividad del Perfil ({TE_ID})")
PLAN_ZONE = re.compile(rf"Resultados de las medidas en el ({MAL_TIEMPO}|{CARDALES})\b")
PLAN_SHEET = re.compile(r"\b[1-9][0-9]* de 2\b")


def extract_pdf(path: Path, expected_sha256: str, page: int) -> str:
    # Pipe the verified bytes so extraction cannot reopen a changed cache file.
    payload = path.read_bytes()
    if not payload.startswith(b"%PDF-") or hashlib.sha256(payload).hexdigest() != expected_sha256:
        raise ValueError(f"PDF identity check failed: {path.name}")
    return subprocess.run(
        ["pdftotext", "-layout", "-enc", "UTF-8", "-f", str(page), "-l", str(page), "-", "-"],
        input=payload,
        stdout=subprocess.PIPE,
        check=True,
    ).stdout.decode("utf-8")


def parse_table(text: str) -> tuple[list[dict], dict[str, dict]]:
    lines = [" ".join(line.split()) for line in text.splitlines() if line.strip()]
    if lines[:1] != ["PERFIL ZONA LONGITUD"] or lines[-3:] != TABLE_CAPTION:
        raise ValueError("Table I header, caption, or printed page did not match")
    entries = lines[1:-3]
    expected_count = sum(len(mal_ids) + len(cardales_ids) + 1 for _, _, _, mal_ids, cardales_ids in METHODS)
    if len(entries) != expected_count:
        raise ValueError(f"Table I expected {expected_count} profile and subtotal lines, got {len(entries)}")

    entry_lines = iter(entries)
    profiles = []
    totals = {}
    for method, prefix, label, mal_ids, cardales_ids in METHODS:
        group = []
        for expected_zone, numbers in ((MAL_TIEMPO, mal_ids), (CARDALES, cardales_ids)):
            for number in numbers:
                expected_id = f"{prefix}-{number}"
                line = next(entry_lines)
                row = ROW.fullmatch(line)
                if row is None or row.group(1, 2) != (expected_id, expected_zone):
                    raise ValueError(f"Table I expected {expected_id} in {expected_zone}, got {line!r}")
                group.append({"id": row[1], "method": method, "zone": row[2], "lengthM": int(row[3])})

        total_line = next(entry_lines)
        total = re.fullmatch(rf"TOTAL {label} \.{{2,}} ([1-9][0-9]*) metros", total_line)
        if total is None:
            raise ValueError(f"Table I expected TOTAL {label}, got {total_line!r}")
        published = int(total[1])
        recomputed = sum(profile["lengthM"] for profile in group)
        profiles.extend(group)
        totals[method] = {
            "publishedLabel": f"TOTAL {label}",
            "profileCount": len(group),
            "publishedTotalM": published,
            "listedProfileSumM": recomputed,
            "publishedMinusListedM": published - recomputed,
        }
    return profiles, totals


def parse_plan(text: str, sheet: str, zone: str) -> tuple[list[str], list[str]]:
    normalized = " ".join(text.split())
    if PLAN_SHEET.findall(normalized) != [sheet] or PLAN_ZONE.findall(normalized) != [zone]:
        raise ValueError(f"Could not identify Plano {sheet} for {zone}")
    if normalized.count("Esquema de situación de los perfiles medidos") != 1:
        raise ValueError(f"Plano {sheet} schematic heading did not match")

    section_ids = PLAN_SECTION.findall(normalized)
    other_ids = re.findall(TE_ID, PLAN_SECTION.sub(" ", normalized))
    # Section headings and remaining labels are separate observations on the same sheet.
    for role, ids in (("section title", section_ids), ("other text", other_ids)):
        if len(ids) != 2 or len(set(ids)) != 2:
            raise ValueError(f"Plano {sheet} expected two distinct {role} electrical IDs, got {ids}")
    return sorted(section_ids), sorted(other_ids)


def compare_ids(table_ids: list[str], plan_ids: list[str]) -> dict[str, list[str]]:
    return {
        "ids": plan_ids,
        "tableOnlyIds": sorted(set(table_ids) - set(plan_ids)),
        "planOnlyIds": sorted(set(plan_ids) - set(table_ids)),
    }


def build() -> dict:
    pages = {
        key: extract_pdf(ROOT / source["path"], source["sha256"], source["pdfPage"])
        for key, source in SOURCES.items()
    }
    profiles, totals = parse_table(pages["tableI"])
    plans = {}
    for key in ("plano1", "plano2"):
        sheet, zone = SOURCES[key]["sheet"], SOURCES[key]["zone"]
        section_ids, other_ids = parse_plan(pages[key], sheet, zone)
        table_ids = [
            profile["id"] for profile in profiles
            if profile["method"] == "electricalTomography" and profile["zone"] == zone
        ]
        plans[key] = {
            "zone": zone,
            "tableIIds": table_ids,
            "resistivitySectionTitles": compare_ids(table_ids, section_ids),
            "otherPlanTextLabels": compare_ids(table_ids, other_ids),
        }
    return {
        "sources": SOURCES,
        "scope": "Transcription and arithmetic from Table I; electrical ID comparison with Plano 1 and Plano 2 only.",
        "claimBoundary": "The plans' plot axes were not measured. Label agreement does not explain the subtotal discrepancy, establish coverage, or show whether other profiles existed.",
        "profileCount": len(profiles),
        "profiles": profiles,
        "methodTotals": totals,
        "electricalPlanReconciliation": plans,
    }


def write_or_check(path: Path, result: dict, check: bool) -> None:
    rendered = (json.dumps(result, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    if check:
        if path.read_bytes() != rendered:
            raise ValueError(f"Stored {path.name} differs from source extraction")
    else:
        path.write_bytes(rendered)


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit IGT 2006 Table I profile lengths and Plano 1/2 electrical IDs.")
    parser.add_argument("--check", action="store_true", help="compare against the recorded JSON without writing")
    args = parser.parse_args()
    try:
        result = build()
        write_or_check(OUTPUT, result, args.check)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")

    electrical = result["methodTotals"]["electricalTomography"]
    print(f"{result['profileCount']} profiles; electrical tomography: "
          f"{electrical['publishedTotalM']} m published, {electrical['listedProfileSumM']} m listed "
          f"({electrical['publishedMinusListedM']:+d} m)")


if __name__ == "__main__":
    main()
