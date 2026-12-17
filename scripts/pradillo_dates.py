"""Within-core chronology checks, not a pooled event-age estimator."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]
PHASE = ROOT / "research/phase2"
TABLE = PHASE / "pradillo-inputs.json"
PIN = "71419e98b7786572e01d72fcfaa18d7378a37c4eaa72c5b299b635e1a5cb10d3"
OUTPUT = PHASE / "pradillo-check.json"
POINTS = PHASE / "estuary-controls.geojson"
DEST = ROOT / "spatial/phase2/estuary-controls"
GARCIA = "https://repositorio.iaph.es/bitstream/11532/381550/1/TD_garc%C3%ADa_vi%C3%B1as_2025.pdf"
N = {"EP-I-1": 0, "EP-I-2": 0, "EP-I-3": 1, "EP-I-4": 8, "EP-II-1": 21, "EP-II-2": 16}


class Assay(NamedTuple):
    lab: str
    depth: float
    age: int | None
    sigma: int | None
    material: str
    median: int | None
    young: int | None
    old: int | None


def read_table():
    raw = TABLE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != PIN:
        raise ValueError("Check the journal table and transcription before changing its digest")
    return json.loads(raw)


def checked(table):
    if (set(table["locations"]) != set(N) or set(table["cores"]) != set(N) - {"EP-I-1"}
            or table["fields"] != ["lab", "depthM", "conventionalBP", "laboratorySigma",
                                   "material", "medianCalBP", "younger95CalBP", "older95CalBP"]):
        raise ValueError("Unexpected core or column layout")
    rows, seen = {}, set()
    for core, expected in N.items():
        lat, lon, length = table["locations"][core]
        if not (37 < lat < 38 and -7 < lon < -5 and 0 < length < 25):
            raise ValueError("Invalid core header")
        vals, last = [], 0
        for fields in table["cores"].get(core, []):
            row = Assay(*fields)
            if (not re.fullmatch(r"(?:KIA|MAMS)-[0-9]{5}", row.lab)
                    or row.lab in seen or not last < row.depth <= length
                    or row.material not in ("charcoal", "bulk sediment")):
                raise ValueError(f"Check identifier, depth ordering or material: {row.lab}")
            last = row.depth
            seen.add(row.lab)
            numbers = row.age, row.sigma, row.median, row.young, row.old
            if row.lab == "MAMS-77430":
                if core != "EP-II-1" or any(v is not None for v in numbers):
                    raise ValueError("Do not invent an age for the low-carbon sample")
            elif not all(type(v) is int and v > 0 for v in numbers) or not row.young <= row.median <= row.old:
                raise ValueError(f"Invalid numerical fields for {row.lab}")
            vals.append(row)
        if len(vals) != expected:
            raise ValueError(f"Denominator drift: {core}")
        rows[core] = vals
    if "MAMS-77430" not in seen:
        raise ValueError("Missing low-carbon sample")
    return rows


def core_summary(rows):
    # Compare consecutive dated positions only within one published depth axis.
    # A missing determination is not an age and remains separately accounted.
    valid = [r for r in rows if r.age is not None]
    reversed_pairs = []
    for above, below in zip(valid, valid[1:]):
        if above.median <= below.median:
            continue
        reversed_pairs.append({
            "labsShallowDeep": [above.lab, below.lab],
            "medianReversalYr": above.median - below.median,
            "disjointReportedRanges": above.young > below.old,
            "rangeGapYr": max(0, above.young - below.old),
            "conventionalDifferenceYr": above.age - below.age,
            "labOnlySigmaOfDifference": round(math.hypot(above.sigma, below.sigma), 2),
        })
    return {
        "labRows": len(rows), "numeric": len(valid),
        "unusable": [r.lab for r in rows if r.age is None],
        "datedMaterials": dict(Counter(r.material for r in valid)),
        "adjacentDated": max(0, len(valid)-1),
        "medianReversals": len(reversed_pairs),
        "disjointReversals": sum(r["disjointReportedRanges"] for r in reversed_pairs),
        "pairs": reversed_pairs,
    }


def audit(table):
    rows = checked(table)
    by_core = {core: core_summary(s) for core, s in rows.items()}
    totals = {k: sum(row[k] for row in by_core.values())
              for k in ("labRows", "numeric", "adjacentDated", "medianReversals", "disjointReversals")}
    index = {r.lab: r for seq in rows.values() for r in seq}
    checks = []
    target_bp = 1150 + 1949
    for lab in ("KIA-58864", "MAMS-73241", "MAMS-73249"):
        row = index[lab]
        checks.append({
            "lab": lab, "medianCalBP": row.median, "rangeCalBP": [row.old, row.young],
            "inside1150BCE": row.young <= target_bp <= row.old,
            "olderBoundShortOf1150BCEYr": target_bp - row.old,
            "olderBoundShortOfS1YoungEdgeYr": 3140 - row.old,
        })
    section = {core: [r.lab for r in seq if r.age and r.young <= target_bp <= r.old]
               for core, seq in rows.items()}
    return {
        "transcriptionSha256": PIN, "source": table["doi"], "totals": totals, "cores": by_core,
        "proseChecks": {
            "declaredDatingCount": 46, "dateCountDifference": 46 - totals["numeric"],
            "unitDAndUnitEAnchorsFromSections3_4And4": checks,
            "allPrintedRangesIncluding1150BCE": section,
            "calendarConvention": "0 cal BP = 1950 CE, no calendar year zero; 1150 BCE = 3099 cal BP",
            "contactCompare": "EP-II-1 19.80 and 20.12 m: check reported ages before assuming steady accumulation.",
        },
        "limits": [
            "All numeric rows, including those the authors interpret as outliers. This is not a fit to their selected model.",
            "No cross-core ordering; no conversion of individual drill lengths to composite depths.",
            "A reversal is not a test of statistical significance or proof of a specific process.",
            "A bulk organic date is not a wave date. Regional non-synchronization cannot exclude a coastal event."
        ],
    }


def controls(table):
    features = []

    def add(key, name, lat, lon, url, note, credit):
        features.append({"id": key, "type": "Feature",
                         "geometry": {"type": "Point", "coordinates": [round(lon, 8), round(lat, 8)]},
                         "properties": {
                             "name": name, "featureRole": "control", "sensitivity": "public",
                             "locationClass": "ordinary", "sourceUrl": url, "sourceCredit": credit,
                             "googleMapsLink": f"https://www.google.com/maps/search/?api=1&query={lat:.6f}%2C{lon:.6f}",
                             "precision": note, "fieldwork_authorized": False,
                             "observation": "Published context only, not a proposed city or wave limit."
                         }})

    for name, (lat, lon, length) in table["locations"].items():
        add(name, f"El Pradillo {name} ({length:g} m recovery)", lat, lon, table["url"],
            "WGS84 as printed, 6 decimals, positional accuracy not stated. Sediment control.",
            "Schirrmacher et al. 2026, Table 2, CC BY; numeric transcription via author text")
    add("lebrija-literature", "Lebrija — Calle Alcazaba literature locator",
        36 + 55/60 + 6.11/3600, -(6 + 4/60 + 54.62/3600), GARCIA,
        "Published DMS, datum unspecified, conditional WGS84. Locality only, not a surveyed trench corner.",
        "García Viñas, 2016, p. 135. Fig. 6.28 illustrates the surrounding hill.")
    return {"type": "FeatureCollection", "features": features}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--handoff-tool", type=Path)
    args = parser.parse_args()
    table = read_table()
    for path, obj in ((OUTPUT, audit(table)), (POINTS, controls(table))):
        body = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
        if args.check:
            if path.read_text() != body:
                raise ValueError(f"Replay differs: {path.name}")
        else:
            path.write_text(body)
    if args.handoff_tool:
        from hinojos_aerial import build_spatial_bundle
        build_spatial_bundle(args.handoff_tool, source=POINTS, dest=DEST,
                             title="Guadalquivir — published sediment and literature controls")
    print("El Pradillo table and public control points checked" if args.check else "El Pradillo replay generated")


if __name__ == "__main__":
    main()
