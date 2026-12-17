"""Replay the bounded IGME water inventory and modern Bonanza datum check."""

import argparse
from collections import Counter
from decimal import Decimal
from hashlib import sha256
import json
from math import hypot, isfinite
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / "research/phase2/water-inputs.json"
OUT = INPUTS.with_name("water-inventory.json")
CACHE = ROOT / "sources/cache/open-data/water"
ATTRIBUTION = "Source: © NC Geological Survey of Spain (IGME)"
EXPECTED_COUNT = 581
LAYER_CRS, CARD_CRS = 25830, 25829
OBJECT_ID, CODE = "OBJECTID", "Codigo_Ca"
DECLARATION, NATURE = "Dec_AGMA", "DES_NAT"
SHARED = ("DES_PRO", "Municipio", NATURE, "DES_UTI")
FIELDS = {
    "wells.json": (OBJECT_ID, "toponimia", *SHARED),
    "types.json": (OBJECT_ID, CODE, DECLARATION, *SHARED),
    "labels.json": (OBJECT_ID, CODE, "toponimia", "Cota", "URL_N1", "URL_N2"),
}
CARD_CODES = ("11-032-01", "11-032-02", "11-015-01")
SANLUCAR = "Sanlúcar de Barrameda"
CONTROLS = {"11-015-01": "Pozo", "18-054-02": "Manantial"}
FILES = (*FIELDS, "igcount.json", "springs.json", *(f"{code}.pdf" for code in CARD_CODES), "station.pdf")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def decode(raw):
    def unique_keys(pairs):
        values = dict(pairs)
        require(len(values) == len(pairs), "Duplicate JSON key")
        return values

    def invalid_constant(_):
        raise ValueError("Invalid JSON number")

    return json.loads(raw, object_pairs_hook=unique_keys, parse_constant=invalid_constant)


def verify_blob(raw, expected, name):
    require(type(expected) is str and re.fullmatch(r"[0-9a-f]{64}", expected), f"Invalid {name} digest")
    require(sha256(raw).hexdigest() == expected, f"{name}: source digest changed")
    return raw


def verified_inputs():
    manifest = INPUTS.read_bytes()
    meta = decode(manifest)
    require(type(meta) is dict and meta.get("caseId") == "water", "Invalid input register identity")
    entries = meta.get("files")
    require(type(entries) is dict and set(FILES) <= entries.keys(), "Missing input register entries")
    inputs = {}
    for name in FILES:
        require(type(entries[name]) is dict, f"Invalid input register entry: {name}")
        inputs[name] = verify_blob((CACHE / name).read_bytes(), entries[name].get("sha256"), name)
    return inputs, sha256(manifest).hexdigest()


def field_schema(names):
    special = {OBJECT_ID: "OID", "Cota": "Double"}
    return {name: "esriFieldType" + special.get(name, "String") for name in names}


def declared_fields(data):
    fields = data.get("fields")
    require(type(fields) is list, "Missing ArcGIS field definitions")
    result = {}
    for field in fields:
        require(type(field) is dict and type(field.get("name")) is str and type(field.get("type")) is str,
                "Invalid ArcGIS field definition")
        require(field["name"] not in result, "Duplicate ArcGIS field name")
        result[field["name"]] = field["type"]
    return result


def point_layer(data):
    sr = data.get("spatialReference")
    return (data.get("geometryType") == "esriGeometryPoint" and type(sr) is dict
            and all(type(sr.get(key)) is int and sr[key] == LAYER_CRS for key in ("wkid", "latestWkid")))


def finite_number(value):
    return type(value) in (int, float) and isfinite(value)


def valid_attribute(key, value):
    if key == OBJECT_ID:
        return type(value) is int and value > 0
    if key == "Cota":
        return finite_number(value)
    if key == "URL_N2" and value is None:
        return True
    if type(value) is not str or not value.strip():
        return False
    if key == CODE:
        return bool(re.fullmatch(r"[0-9]{2}-[0-9]{3}-[0-9]{2}", value))
    return True


def feature_rows(data, name):
    fields = FIELDS[name]
    has_geometry = name == "wells.json"
    require(type(data) is dict and type(data.get("features")) is list
            and data.get("exceededTransferLimit", False) is False, f"{name}: incomplete ArcGIS response")
    require(declared_fields(data) == field_schema(fields), f"{name}: unexpected field definitions")
    require(point_layer(data) if has_geometry else "spatialReference" not in data, f"{name}: unexpected CRS")
    expected_keys = {"attributes", "geometry"} if has_geometry else {"attributes"}
    rows, points = {}, {}
    for feature in data["features"]:
        require(type(feature) is dict and feature.keys() == expected_keys, f"{name}: invalid feature")
        attrs = feature["attributes"]
        require(type(attrs) is dict and attrs.keys() == set(fields)
                and all(valid_attribute(key, value) for key, value in attrs.items()), f"{name}: invalid attributes")
        identifier = attrs[OBJECT_ID]
        require(identifier not in rows, f"{name}: duplicate OBJECTID")
        rows[identifier] = attrs
        if has_geometry:
            xy = feature["geometry"]
            require(type(xy) is dict and xy.keys() == {"x", "y"} and all(map(finite_number, xy.values())),
                    f"{name}: invalid point geometry")
            points[identifier] = xy["x"], xy["y"]
    return rows, points


def service_capacity(count_doc, layer):
    require(type(count_doc) is dict and count_doc.keys() == {"count"}
            and type(count_doc["count"]) is int and count_doc["count"] == EXPECTED_COUNT,
            "Unexpected layer 0 count")
    require(type(layer) is dict and type(layer.get("id")) is int and layer["id"] == 0
            and layer.get("type") == "Feature Layer" and point_layer(layer), "Unexpected layer 0 schema")
    schema = declared_fields(layer)
    require(all(schema.get(key) == kind for names in FIELDS.values() for key, kind in field_schema(names).items()),
            "Layer 0 metadata does not match the query fields")
    capacity = layer.get("maxRecordCount")
    require(type(capacity) is int and capacity >= EXPECTED_COUNT, "Layer count exceeds query capacity")
    return capacity


def join_inventory(wells, types, labels, expected_count):
    require(len(wells) == len(types) == expected_count and wells.keys() == types.keys(),
            "Incomplete OBJECTID join between geometry and declaration queries")
    require(all(geo[key] == types[oid][key] for oid, geo in wells.items() for key in SHARED),
            "Shared geometry/declaration fields disagree")
    codes = {row[CODE]: row for row in types.values()}
    require(len(codes) == expected_count, "Duplicate intake code in declaration query")
    require(len(labels) == len(CARD_CODES) and {row[CODE] for row in labels.values()} == set(CARD_CODES)
            and set(CARD_CODES) <= codes.keys(), "Unexpected card-label set")
    require(all(oid == codes[row[CODE]][OBJECT_ID] and row["toponimia"] == wells[oid]["toponimia"]
                for oid, row in labels.items()), "Card labels do not match both inventory queries")
    return codes


def first_page(raw):
    result = subprocess.run(["pdftotext", "-f", "1", "-l", "1", "-layout", "-", "-"],
                            input=raw, capture_output=True, check=True)
    return result.stdout.decode("utf-8")


def one_match(pattern, text, label):
    matches = re.findall(pattern, text, re.MULTILINE)
    require(len(matches) == 1, f"Missing or ambiguous PDF field: {label}")
    return matches[0]


def card_point(text, row):
    fields = {CODE: r"Código captación: (.+)$", "DES_PRO": r"Provincia: (.+)$",
              "Municipio": r"T\. Municipal: (.+)$", NATURE: r"Naturaleza: (.+)$",
              DECLARATION: r"Declaración: (.+?)[ \t]+Perímetro:"}
    require(all(one_match(r"^" + pattern, text, key).strip() == row[key] for key, pattern in fields.items()),
            "IGME card fields disagree with the declaration query")
    x, zone = one_match(r"^UTM X \(ETRS89\): ([0-9]+)[ \t]+Huso: ([0-9]+)[ \t]*$", text, "UTM X and zone")
    y = one_match(r"^UTM Y \(ETRS89\): ([0-9]+)[ \t]+Cota:", text, "UTM Y")
    require(zone == "29" and 100000 <= int(x) <= 900000 and 0 <= int(y) <= 10000000,
            "Unexpected PDF ETRS89 UTM point")
    return int(x), int(y)


def card_residuals(inputs, rows, points):
    from osgeo import osr

    osr.UseExceptions()
    source, target = (osr.SpatialReference() for _ in range(2))
    for sr, epsg in ((source, CARD_CRS), (target, LAYER_CRS)):
        sr.ImportFromEPSG(epsg)
        sr.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    transform = osr.CoordinateTransformation(source, target)
    residuals = []
    for code in CARD_CODES:
        row = rows[code]
        x, y, _ = transform.TransformPoint(*card_point(first_page(inputs[f"{code}.pdf"]), row))
        gx, gy = points[row[OBJECT_ID]]
        residuals.append({"code": code, "residualM": round(hypot(x - gx, y - gy), 5)})
    return {"cardCrs": f"EPSG:{CARD_CRS}", "layerCrs": f"EPSG:{LAYER_CRS}", "records": residuals,
            "maxResidualM": max(row["residualM"] for row in residuals),
            "scope": "Same-source coordinate consistency, not a survey accuracy estimate."}


def station_differentials(text):
    one_match(r"^\s*Señal de referencia: CN-BON\s*$", text, "CN-BON")
    labels = {
        "localObservedMean": "NMM Local Observado", "alicanteMean1998": "NMM Alicante (1998)",
        "chartZero2018": "Cero Hidrográfico (2018)", "gaugePortZero": "Cero Mareógrafo / Puerto",
    }
    offsets = {key: Decimal(one_match(r"^[ \t]*" + re.escape(label) + r"\s+(\d+,\d{3}) m[ \t]*$",
                                     text, label).replace(",", ".")) for key, label in labels.items()}
    require(0 < offsets["localObservedMean"] < offsets["alicanteMean1998"] < offsets["chartZero2018"]
            < offsets["gaugePortZero"], "Unexpected downward benchmark order")
    differences = {f"{higher}Above{lower[0].upper() + lower[1:]}": float(offsets[lower] - offsets[higher])
                   for i, higher in enumerate(labels) for lower in list(labels)[i + 1:]}
    return {"referenceBenchmark": "CN-BON", "sourcePage": 1,
            "offsetsBelowBenchmarkM": {k: float(v) for k, v in offsets.items()}, "differencesM": differences,
            "scope": "Modern Bonanza datums only; not a historical level or a correction for another site."}


def public_record(row):
    return {"code": row[CODE], "declaration": row[DECLARATION], "nature": row[NATURE], "use": row["DES_UTI"]}


def build():
    inputs, inputs_hash = verified_inputs()
    capacity = service_capacity(decode(inputs["igcount.json"]), decode(inputs["springs.json"]))
    wells, points = feature_rows(decode(inputs["wells.json"]), "wells.json")
    types, _ = feature_rows(decode(inputs["types.json"]), "types.json")
    labels, _ = feature_rows(decode(inputs["labels.json"]), "labels.json")
    rows = join_inventory(wells, types, labels, EXPECTED_COUNT)
    hits = sorted(code for code, row in rows.items() if row["Municipio"] == SANLUCAR)
    require(hits == sorted(CARD_CODES[:2]) and all(rows[code][DECLARATION] == "MI" for code in hits),
            "Unexpected Sanlúcar municipality hits")
    require(all(code in rows and rows[code][DECLARATION] == "MM + T" and rows[code][NATURE] == nature
                for code, nature in CONTROLS.items()), "MM + T positive control missing or mismatched")
    return {
        "attribution": ATTRIBUTION, "inputs": str(INPUTS.relative_to(ROOT)), "inputsSha256": inputs_hash,
        "verifiedFiles": sorted(inputs),
        "scope": "Aggregate of the cached IGME Andalucía layer 0 queries; entries are administrative records.",
        "completeness": {"serviceCount": EXPECTED_COUNT, "maxRecordCount": capacity,
                         "geometryRows": len(wells), "declarationRows": len(types), "joinedRows": len(rows),
                         "distinctIntakeCodes": len(rows), "matchingSharedFields": list(SHARED),
                         "cardLabelRows": len(labels)},
        "declarationCounts": dict(Counter(row[DECLARATION] for row in rows.values())),
        "sanlucarDeBarrameda": {"matchField": "Municipio", "matchValue": SANLUCAR, "count": len(hits),
                                "records": [public_record(rows[code]) for code in hits]},
        "positiveControls": [public_record(rows[code]) for code in CONTROLS],
        "cardAlignment": card_residuals(inputs, rows, points),
        "bonanzaStation": station_differentials(first_page(inputs["station.pdf"])),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the replay with the saved aggregate")
    args = parser.parse_args()
    result = (json.dumps(build(), indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode()
    if args.check:
        require(OUT.read_bytes() == result, "Water inventory differs from the saved evidence")
        print("Water inventory replay matches the saved evidence.")
    else:
        OUT.write_bytes(result)


if __name__ == "__main__":
    main()
