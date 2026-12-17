"""Replay the modern Mount Cameroon–Niger surface-drainage control."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "research/phase2/river-hydro-inputs.json"
OUT = INPUTS.with_name("river-hydro.json")
CACHE = "sources/cache/open-data"
LEVELS = ("06", "08")
FILES = {
    **{level: f"{CACHE}/river/af{level}.zip" for level in LEVELS},
    "technicalNotes": f"{CACHE}/river/basins.pdf",
    "license": f"{CACHE}/river/license.pdf",
    "marx": f"{CACHE}/atlas/horn.pdf",
}
POINTS = ("fakoSummit", "garoua", "lokoja", "marxRepresentative", "menchum")
DISTANCES = ("fakoSummit", "mountainEnvelope", "marxRepresentative", "menchum")
SOURCE_EPSG = 4326
DISTANCE_EPSG = 32632
REFERENCE_KEYS = ("title", "url", "locator")
HIT_KEYS = ("basin", "main", "sink", "next_down", "endo", "coast", "interior")
DISTANCE_KEYS = ("candidates", "measured", "terminals", "named_outlet", "distance_m")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode_json(raw):
    def unique_keys(items):
        result = dict(items)
        require(len(result) == len(items), "Duplicate JSON key")
        return result

    def reject_constant(value):
        raise ValueError(f"Invalid JSON constant: {value}")

    return json.loads(raw, object_pairs_hook=unique_keys, parse_constant=reject_constant)


def record(value, keys, label):
    require(type(value) is dict and value.keys() == set(keys), f"Invalid {label} fields")


def nonempty(value):
    return type(value) is str and bool(value.strip())


def https_url(value):
    return nonempty(value) and value.startswith("https://") and len(value) > len("https://")


def bounded_number(value, lower, upper):
    return type(value) in (int, float) and lower <= value <= upper


def coords(values, length, label):
    require(type(values) is list and len(values) == length and all(
        bounded_number(value, -limit, limit)
        for value, limit in zip(values, (180, 90) * (length // 2), strict=True)
    ), f"Invalid WGS84 coordinates for {label}")
    return tuple(values)


def validate_inputs(meta):
    record(meta, ("schemaVersion", "caseId", "model", "files", "locators", "attribution", "references"),
           "input register")
    require(type(meta["schemaVersion"]) is int and meta["schemaVersion"] == 1
            and meta["caseId"] == "river-hydro", "Unexpected input register identity")
    model = meta["model"]
    record(model, ("label", "sourceEpsg", "distanceEpsg", "lineage", "scope", "verifiedWith"), "model")
    require(all(type(model[k]) is int and model[k] == v for k, v in
                (("sourceEpsg", SOURCE_EPSG), ("distanceEpsg", DISTANCE_EPSG)))
            and all(nonempty(model[k]) for k in ("label", "lineage", "scope", "verifiedWith")), "Invalid model")
    record(meta["files"], FILES, "file register")
    for key, path in FILES.items():
        item = meta["files"][key]
        record(item, ("path", "url", "sha256"), f"{key} source")
        require(item["path"] == path and https_url(item["url"]) and type(item["sha256"]) is str
                and re.fullmatch(r"[0-9a-f]{64}", item["sha256"]), f"Invalid {key} source identity")
    refs = meta["references"]
    record(refs, ("hydrobasins", "hydrosheds", "menchumRouting", "bamendaDrainage"), "reference register")
    for key, item in refs.items():
        record(item, REFERENCE_KEYS, key)
        require(nonempty(item["title"]) and nonempty(item["locator"]) and https_url(item["url"]),
                f"Invalid reference for {key}")
    attribution = meta["attribution"]
    record(attribution, ("license", "handling", "notice"), "attribution")
    require(https_url(attribution["license"]) and all(nonempty(attribution[k]) for k in ("handling", "notice")),
            "Invalid attribution")

    locators = meta["locators"]
    record(locators, (*POINTS, "mountainEnvelope"), "locator register")
    for key, item in locators.items():
        coordinate_key = "boundsWestSouthEastNorth" if key == "mountainEnvelope" else "longitudeLatitude"
        record(item, (*REFERENCE_KEYS, coordinate_key), key)
        require(nonempty(item["title"]) and nonempty(item["locator"]) and https_url(item["url"]),
                f"Invalid citation for {key}")
    points = {key: coords(locators[key]["longitudeLatitude"], 2, key) for key in POINTS}
    west, south, east, north = envelope = coords(locators["mountainEnvelope"]["boundsWestSouthEastNorth"], 4,
                                                "mountain envelope")
    x, y = points["fakoSummit"]
    require(west < x < east and south < y < north, "Mountain envelope does not strictly enclose the summit")
    require(len(set(points.values())) == len(POINTS), "Probe coordinates must be distinct")
    return points, envelope


def verify_file(path, expected):
    digest = sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    require(digest.hexdigest() == expected, f"{path.name}: source digest changed")


def scalar_properties(raw):
    data = decode_json(raw)
    record(data, ("type", "name", "features"), "GDAL collection")
    require(data["type"] == "FeatureCollection" and data["name"] == "SELECT"
            and type(data["features"]) is list, "Unexpected GDAL collection")
    rows = []
    for feature in data["features"]:
        record(feature, ("type", "geometry", "properties"), "GDAL feature")
        require(feature["type"] == "Feature" and feature["geometry"] is None, "Expected scalar GDAL results only")
        rows.append(feature["properties"])
    return rows


def query(archive, layer, sql):
    result = subprocess.run(
        ["ogr2ogr", "-f", "GeoJSON", "/vsistdout/", f"/vsizip/{archive}/{layer}.shp",
         "-nlt", "NONE", "-dialect", "SQLite", "-sql", sql],
        capture_output=True, check=False,
    )
    require(result.returncode == 0 and not result.stderr.strip(), f"{archive.name}: GDAL spatial query failed")
    return scalar_properties(result.stdout)


def keyed_rows(rows, keys, properties):
    found = {}
    for row in rows:
        record(row, ("probe", *properties), "probe result")
        key = row["probe"]
        require(type(key) is str and key in keys and key not in found, "Duplicate or unexpected probe result")
        found[key] = row
    require(found.keys() == set(keys), "Missing probe result")
    return found


def recover_open_basin(rows, level):
    # MAIN_BAS alone can group virtual links across endorheic sinks. A shared
    # NEXT_SINK and ENDO=0 distinguish the intended open surface catchment.
    hits = keyed_rows(rows, POINTS, HIT_KEYS)
    low = int(f"1{level}0000000")
    for key, hit in hits.items():
        require(all(type(hit[field]) is int for field in HIT_KEYS) and hit["interior"] == 1,
                f"{key}: not an unambiguous strict-interior polygon hit")
        require(all(low < hit[field] < low + 10_000_000 for field in ("basin", "main", "sink"))
                and (hit["next_down"] == 0 or low < hit["next_down"] < low + 10_000_000)
                and hit["endo"] in (0, 1, 2) and hit["coast"] in (0, 1), f"{key}: invalid routing fields")
    garoua, lokoja = hits["garoua"], hits["lokoja"]
    outlet = garoua["main"]
    require(garoua["basin"] != lokoja["basin"] and all(
        hit["main"] == outlet and hit["sink"] == outlet and hit["endo"] == 0 for hit in (garoua, lokoja)
    ), "Garoua and Lokoja do not verify a shared open basin")
    return outlet, hits


def validated_distances(rows):
    found = keyed_rows(rows, DISTANCES, DISTANCE_KEYS)
    candidates = found["fakoSummit"]["candidates"]
    require(type(candidates) is int and candidates > 0, "No open basin polygons to measure")
    for key, row in found.items():
        require(all(type(row[f]) is int for f in DISTANCE_KEYS[:-1])
                and row["candidates"] == row["measured"] == candidates
                and row["terminals"] == row["named_outlet"] == 1
                and type(row["distance_m"]) in (int, float) and 0 <= row["distance_m"] < float("inf"),
                f"{key}: incomplete open-basin distance or outlet check")
    return {key: row["distance_m"] for key, row in found.items()}


def measure(archive, level, points, envelope):
    assert level in LEVELS and points.keys() == set(POINTS)
    layer = f"hybas_af_lev{level}_v1c"
    point_sql = {k: f"MakePoint({x}, {y}, {SOURCE_EPSG})" for k, (x, y) in points.items()}
    probes = ", ".join(f"('{k}', {g})" for k, g in point_sql.items())
    # Include boundary-only hits in the response so they fail validation rather
    # than appearing to be an unambiguous hit on a neighboring polygon.
    hits_sql = f"""
        WITH probes(probe, g) AS (VALUES {probes})
        SELECT probe, HYBAS_ID AS basin, MAIN_BAS AS main, NEXT_SINK AS sink,
               NEXT_DOWN AS next_down, ENDO AS endo, COAST AS coast,
               ST_Contains(geometry, g) AS interior
        FROM probes JOIN {layer} ON ST_Intersects(geometry, g) = 1
    """
    outlet, hits = recover_open_basin(query(archive, layer, hits_sql), level)
    box = ", ".join(map(str, (*envelope, SOURCE_EPSG)))
    targets = {**point_sql, "mountainEnvelope": f"BuildMbr({box})"}
    projected_probes = " UNION ALL ".join(
        f"SELECT '{key}', ST_Transform({targets[key]}, {DISTANCE_EPSG})" for key in DISTANCES
    )
    # The minimum over all open sub-basins is the distance to their union;
    # no union geometry or basin rows have to leave the spatial query.
    distance_sql = f"""
        WITH basins AS MATERIALIZED (
            SELECT ST_Transform(geometry, {DISTANCE_EPSG}) AS basin_g, HYBAS_ID, NEXT_DOWN
            FROM {layer}
            WHERE MAIN_BAS = {outlet} AND ENDO = 0 AND NEXT_SINK = {outlet}
        ), probes(probe, g) AS ({projected_probes}), distances AS (
            SELECT probe, ST_Distance(basin_g, g) AS distance_m, HYBAS_ID, NEXT_DOWN
            FROM basins CROSS JOIN probes
        )
        SELECT probe, COUNT(*) AS candidates, COUNT(distance_m) AS measured,
               SUM(NEXT_DOWN = 0) AS terminals, SUM(NEXT_DOWN = 0 AND HYBAS_ID = {outlet}) AS named_outlet,
               MIN(distance_m) AS distance_m
        FROM distances GROUP BY probe
    """
    distances = validated_distances(query(archive, layer, distance_sql))
    member = {k: h["main"] == outlet == h["sink"] and h["endo"] == 0 for k, h in hits.items()}
    require(all(member[k] == (distances[k] == 0) for k in DISTANCES if k in member),
            "Basin membership disagrees with projected distance")
    require(distances["mountainEnvelope"] <= distances["fakoSummit"], "Envelope is farther than its summit")

    summary = {k: {"inOpenNigerBasin": member[k]} for k in ("garoua", "lokoja")}
    for key in DISTANCES:
        distance = distances[key]
        inclusion = {"intersectsOpenNigerBasin": distance == 0} if key == "mountainEnvelope" else {
            "inOpenNigerBasin": member[key]}
        summary[key] = {**inclusion, "distanceToOpenNigerBasinKm": round(distance / 1000, 1)}
    fako = hits["fakoSummit"]
    summary["fakoSummit"].update(
        openTerminal=fako["basin"] == fako["main"] == fako["sink"] and fako["next_down"] == fako["endo"] == 0,
        lumpedCoastalUnit=fako["coast"] == 1,
    )
    return summary


def build():
    raw = INPUTS.read_bytes()
    meta = decode_json(raw)
    points, envelope = validate_inputs(meta)
    for key, relative in FILES.items():
        verify_file(ROOT / relative, meta["files"][key]["sha256"])
    return {
        "schemaVersion": 1,
        "caseId": meta["caseId"],
        "inputs": {"path": INPUTS.relative_to(ROOT).as_posix(), "sha256": sha256(raw).hexdigest()},
        "model": meta["model"],
        "attribution": meta["attribution"],
        "levels": {level: measure(ROOT / FILES[level], level, points, envelope) for level in LEVELS},
    }


def encode(report):
    return json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the local replay with the recorded result")
    args = parser.parse_args()
    try:
        result = encode(build())
        if args.check:
            require(OUT.read_bytes() == result.encode(), f"{OUT.name}: replay differs from the recorded result")
        else:
            print(result, end="")
    except (OSError, ValueError) as error:
        raise SystemExit(f"river-hydro: {error}") from None


if __name__ == "__main__":
    main()
