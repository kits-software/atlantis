from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import statistics
import struct
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from audit_so175_spartel import (
    COORDINATE_RANGE,
    COORDINATE_SHA256,
    ROW_INDEX_RANGE,
    ROW_RANGE,
    ROW_RANGE_SHA256,
    cell_area_m2,
    connected_components,
    coordinates,
    digest_bytes,
    inverse_wgs84,
    parse_netcdf,
)


CORE_AUDIT_SHA256 = "ea83d232e637fd8324f0c9669f225be0e3eef873c4846b642ab04bba51eb1769"
HAMSOM_SHA256 = "d5ade98a49da7ec8b302b8ab2170e5aeaea634a1b668bb2817fb94ae3806b4b1"
HAMSOM_SIZE = 944_394
TARIFA_YEAR_CATALOG_SHA256 = "60bb9de86e51f72ed4f58db829d144f94e45b0def8e0ec62db51a60fba5db956"
TARIFA_MONTH_CATALOG_SHA256 = "c6023eae333f10714003fb3dece993f5515be82ea2021cc27cb1eeed48237da0"
TARIFA_DATASET_DAS_SHA256 = "4fbfbec5a582aca3df688662070a7339d46dce9853b26f3753f6c706e529f8f9"
CRUISE_REPORT_SHA256 = "c1edd9caeabcf7fbc5607fec2c3c83dd93aee876576254012912fcfd02801825"
THRESHOLDS_M = (-55.0, -60.0, -65.0)
OFFSETS_M = tuple(float(value) for value in range(-5, 6))
GENERATED_AT = "2026-08-23T18:30:00Z"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def load_core_audit(path: Path) -> tuple[dict[str, object], float, float, float]:
    if digest(path) != CORE_AUDIT_SHA256:
        raise ValueError("SO175 core audit hash drift")
    value = json.loads(path.read_text(encoding="utf-8"))
    try:
        summit = value["sources"]["publishedSummitGeometry"]
        grid = value["processedGrid"]["robust1000M"]
        lon = float(grid["nearestNode"]["lon"])
        lat = float(grid["nearestNode"]["lat"])
        radius = float(grid["radiusM"])
        finite_count = int(grid["finiteNodeCount"])
        geometry_path = Path(str(summit["path"]))
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("SO175 core audit contract is invalid") from error
    geometry = json.loads(geometry_path.read_text(encoding="utf-8"))
    marked = geometry["result"]["nominalMarkedHigh"]
    lon, lat = float(marked["lon"]), float(marked["lat"])
    if finite_count != 712 or radius != 1000.0:
        raise ValueError("SO175 core grid denominator drift")
    return value, lon, lat, radius


def load_grid_points(
    coordinate_path: Path,
    row_path: Path,
    lon: float,
    lat: float,
    radius_m: float,
) -> tuple[tuple[float, ...], tuple[float, ...], dict[tuple[int, int], float], dict[tuple[int, int], float]]:
    coordinate_payload = coordinate_path.read_bytes()
    row_payload = row_path.read_bytes()
    if len(coordinate_payload) != COORDINATE_RANGE[1] - COORDINATE_RANGE[0] + 1 or digest_bytes(coordinate_payload) != COORDINATE_SHA256:
        raise ValueError("SO175 coordinate range bytes drift")
    if len(row_payload) != ROW_RANGE[1] - ROW_RANGE[0] + 1 or digest_bytes(row_payload) != ROW_RANGE_SHA256:
        raise ValueError("SO175 row range bytes drift")
    header = subprocess.run(["ncdump", "-h", str(coordinate_path)], check=True, capture_output=True, text=True).stdout
    required_header = (
        "float z(y, x) ;",
        'z:long_name = "Topography (m)"',
        "z:_FillValue = NaNf",
        'history = "mbgrid"',
        "MB-system Version 5.5.2334",
    )
    if any(value not in header for value in required_header) or "z:scale_factor" in header or "z:add_offset" in header:
        raise ValueError("SO175 grid value or processing metadata drift")
    dimensions, variables, _ = parse_netcdf(coordinate_payload)
    x = coordinates(coordinate_payload, variables["x"], dimensions[0][1])
    y = coordinates(coordinate_payload, variables["y"], dimensions[1][1])
    row_start, row_end = ROW_INDEX_RANGE
    candidate_x = [index for index, value in enumerate(x) if abs(value - lon) <= 0.02]
    candidate_y = [index for index, value in enumerate(y) if row_start <= index <= row_end and abs(value - lat) <= 0.02]
    neighborhood: dict[tuple[int, int], float] = {}
    inside: dict[tuple[int, int], float] = {}
    for j in candidate_y:
        row_offset = (j - row_start) * len(x) * 4
        for i in candidate_x:
            elevation = struct.unpack_from(">f", row_payload, row_offset + i * 4)[0]
            if not math.isfinite(elevation) or elevation <= -10_000:
                continue
            neighborhood[(i, j)] = elevation
            if inverse_wgs84(lon, lat, x[i], y[j]) <= radius_m:
                inside[(i, j)] = elevation
    if len(inside) != 712:
        raise ValueError("SO175 one-kilometre finite-node denominator drift")
    return x, y, neighborhood, inside


def connected_components_four(nodes: set[tuple[int, int]]) -> list[set[tuple[int, int]]]:
    remaining = set(nodes)
    result: list[set[tuple[int, int]]] = []
    while remaining:
        seed = remaining.pop()
        component = {seed}
        queue = [seed]
        while queue:
            i, j = queue.pop()
            for neighbor in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)):
                if neighbor in remaining:
                    remaining.remove(neighbor)
                    component.add(neighbor)
                    queue.append(neighbor)
        result.append(component)
    return result


def transformed_surfaces(
    neighborhood: dict[tuple[int, int], float],
    inside: dict[tuple[int, int], float],
) -> tuple[dict[tuple[int, int], float], dict[tuple[int, int], float]]:
    medians: dict[tuple[int, int], float] = {}
    minima: dict[tuple[int, int], float] = {}
    for key in inside:
        values = [neighborhood.get((key[0] + delta_i, key[1] + delta_j)) for delta_i in (-1, 0, 1) for delta_j in (-1, 0, 1)]
        if any(value is None for value in values):
            continue
        numeric_values = [float(value) for value in values if value is not None]
        medians[key] = statistics.median(numeric_values)
        minima[key] = min(numeric_values)
    return medians, minima


def strongest_component_elevation(
    inside: dict[tuple[int, int], float],
    minimum_size: int,
    connectivity: int,
) -> float:
    component_function = connected_components if connectivity == 8 else connected_components_four
    for elevation in sorted(set(inside.values()), reverse=True):
        nodes = {key for key, value in inside.items() if value >= elevation}
        if any(len(component) >= minimum_size for component in component_function(nodes)):
            return elevation
    raise ValueError("No component support found")


def compact_offset_matrix(rows: list[dict[str, object]]) -> dict[str, object]:
    return {
        "rowOrder": "offset-major, then threshold-major using controlDeclaration.uniformOffsetsM and thresholdsM",
        "rawNodeCount": [row["rawThreshold"]["nodeCount"] for row in rows],
        "rawComponentCount8Neighbor": [row["rawThreshold"]["componentCount8Neighbor"] for row in rows],
        "rawComponentCount4Neighbor": [row["rawThreshold"]["componentCount4Neighbor"] for row in rows],
        "minimumTwoCellNodeCount": [row["minimumTwoCellComponent"]["nodeCount"] for row in rows],
        "minimumFourCellNodeCount": [row["minimumFourCellComponent"]["nodeCount"] for row in rows],
        "fullThreeByThreeMedianNodeCount": [row["fullThreeByThreeMedian"]["nodeCount"] for row in rows],
        "fullThreeByThreeCoreNodeCount": [row["fullThreeByThreeCore"]["nodeCount"] for row in rows],
    }


def summarize_threshold(
    x: tuple[float, ...],
    y: tuple[float, ...],
    neighborhood: dict[tuple[int, int], float],
    inside: dict[tuple[int, int], float],
    threshold_m: float,
    offset_m: float,
) -> dict[str, object]:
    selected = {key for key, elevation in inside.items() if elevation + offset_m >= threshold_m}
    components = connected_components(selected)
    components.sort(key=len, reverse=True)
    components_four = connected_components_four(selected)
    components_four.sort(key=len, reverse=True)
    minimum_two = {key for component in components if len(component) >= 2 for key in component}
    minimum_four = {key for component in components if len(component) >= 4 for key in component}
    median_surface, minimum_surface = transformed_surfaces(neighborhood, inside)
    median_selected = {key for key, value in median_surface.items() if value + offset_m >= threshold_m}
    full_neighborhood_core = {key for key, value in minimum_surface.items() if value + offset_m >= threshold_m}

    def shape(nodes: set[tuple[int, int]]) -> dict[str, object]:
        node_components = connected_components(nodes)
        node_components.sort(key=len, reverse=True)
        return {
            "nodeCount": len(nodes),
            "componentCount8Neighbor": len(node_components),
            "componentNodeCounts": [len(component) for component in node_components],
            "cellAreaM2": sum(cell_area_m2(x, y, i, j) for i, j in nodes),
        }

    return {
        "relativeSeaLevelM": threshold_m,
        "uniformVerticalOffsetM": offset_m,
        "rawThreshold": {
            "nodeCount": len(selected),
            "componentCount8Neighbor": len(components),
            "componentNodeCounts": [len(component) for component in components],
            "componentCount4Neighbor": len(components_four),
            "componentNodeCounts4Neighbor": [len(component) for component in components_four],
            "cellAreaM2": sum(cell_area_m2(x, y, i, j) for i, j in selected),
        },
        "minimumTwoCellComponent": shape(minimum_two),
        "minimumFourCellComponent": shape(minimum_four),
        "fullThreeByThreeMedian": shape(median_selected),
        "fullThreeByThreeCore": shape(full_neighborhood_core),
    }


def parse_ncdump_values(output: str, variable: str) -> list[float | None]:
    marker = f" {variable} ="
    if marker not in output:
        raise ValueError(f"ncdump did not expose {variable}")
    block = output.split(marker, 1)[1].split(";", 1)[0]
    tokens = re.findall(r"(?<![A-Za-z])(?:-?\d+(?:\.\d+)?|_)(?![A-Za-z])", block)
    return [None if token == "_" else float(token) for token in tokens]


def load_hamsom(path: Path, lon: float, lat: float) -> dict[str, object]:
    if path.stat().st_size != HAMSOM_SIZE or digest(path) != HAMSOM_SHA256:
        raise ValueError("Puertos HAMSOM file bytes drift")
    header = subprocess.run(["ncdump", "-h", str(path)], check=True, capture_output=True, text=True).stdout
    required = (
        'time = 24 ;',
        'latitude = 97 ;',
        'longitude = 201 ;',
        'res:standard_name = "sea_surface_height_correction_due_to_air_pressure_and_wind_at_high_frequency"',
        'res:scale_factor = 0.0001',
        ':institution = "IMEDEA (UIB-CSIC)"',
        ':source = "CLIMATE HAMSOM MODEL"',
    )
    if any(value not in header for value in required):
        raise ValueError("Puertos HAMSOM metadata contract drift")
    dump = subprocess.run(["ncdump", "-v", "time,latitude,longitude,res", str(path)], check=True, capture_output=True, text=True).stdout
    times = parse_ncdump_values(dump, "time")
    latitudes = parse_ncdump_values(dump, "latitude")
    longitudes = parse_ncdump_values(dump, "longitude")
    values = parse_ncdump_values(dump, "res")
    if len(times) != 24 or len(latitudes) != 97 or len(longitudes) != 201 or len(values) != 24 * 97 * 201:
        raise ValueError("Puertos HAMSOM dimensions or values drift")
    numeric_times = [int(value) for value in times if value is not None]
    numeric_latitudes = [float(value) for value in latitudes if value is not None]
    numeric_longitudes = [float(value) for value in longitudes if value is not None]
    north_index = max(index for index, value in enumerate(numeric_latitudes) if value >= lat)
    south_index = north_index + 1
    west_index = max(index for index, value in enumerate(numeric_longitudes) if value <= lon)
    east_index = west_index + 1
    north, south = numeric_latitudes[north_index], numeric_latitudes[south_index]
    west, east = numeric_longitudes[west_index], numeric_longitudes[east_index]
    longitude_fraction = (lon - west) / (east - west)
    latitude_fraction = (north - lat) / (north - south)

    def packed(time_index: int, latitude_index: int, longitude_index: int) -> float:
        value = values[(time_index * len(numeric_latitudes) + latitude_index) * len(numeric_longitudes) + longitude_index]
        if value is None:
            raise ValueError("Puertos HAMSOM target stencil contains fill values")
        return value

    hourly: list[float] = []
    for time_index in range(24):
        northwest = packed(time_index, north_index, west_index)
        northeast = packed(time_index, north_index, east_index)
        southwest = packed(time_index, south_index, west_index)
        southeast = packed(time_index, south_index, east_index)
        north_value = northwest * (1 - longitude_fraction) + northeast * longitude_fraction
        south_value = southwest * (1 - longitude_fraction) + southeast * longitude_fraction
        hourly.append((north_value * (1 - latitude_fraction) + south_value * latitude_fraction) * 0.0001)

    def temporal_value(timestamp: str) -> float:
        moment = datetime.fromisoformat(timestamp.replace("Z", "+00:00")).timestamp()
        if moment < numeric_times[0] or moment >= numeric_times[-1] + 3600:
            raise ValueError("Requested SO175 time falls outside HAMSOM day")
        index = min(int((moment - numeric_times[0]) // 3600), 22)
        fraction = (moment - numeric_times[index]) / 3600
        return hourly[index] + (hourly[index + 1] - hourly[index]) * fraction

    timestamps = {
        "rawFileStart": "2003-12-15T08:22:05Z",
        "nearestNavigationFix": "2003-12-15T08:31:23.111Z",
        "nearestInterpolatedBeam": "2003-12-15T08:46:51.023Z",
        "rawFileEndSensitivity": "2003-12-15T08:53:00Z",
    }
    return {
        "fileSizeBytes": path.stat().st_size,
        "sha256": HAMSOM_SHA256,
        "standardName": "sea_surface_height_correction_due_to_air_pressure_and_wind_at_high_frequency",
        "institution": "IMEDEA (UIB-CSIC)",
        "source": "CLIMATE HAMSOM MODEL",
        "grid": {
            "latitudeCount": 97,
            "longitudeCount": 201,
            "timeCount": 24,
            "boundingLatitude": [north, south],
            "boundingLongitude": [west, east],
            "spatialInterpolation": "bilinear on the four bounding model nodes",
            "temporalInterpolation": "linear between hourly model values",
        },
        "dailyTargetRangeM": {"minimum": min(hourly), "maximum": max(hourly)},
        "targetValuesM": {name: temporal_value(timestamp) for name, timestamp in timestamps.items()},
        "claimBoundary": "This is a coarse meteorological residual only. It is not astronomical tide, observed sea level, chart datum, a total water-level correction, or an uncertainty interval for SO175.",
    }


def load_tarifa_availability(year_catalog_path: Path, month_catalog_path: Path, dataset_das_path: Path) -> dict[str, object]:
    expected = (
        (year_catalog_path, TARIFA_YEAR_CATALOG_SHA256),
        (month_catalog_path, TARIFA_MONTH_CATALOG_SHA256),
        (dataset_das_path, TARIFA_DATASET_DAS_SHA256),
    )
    if any(digest(path) != expected_sha256 for path, expected_sha256 in expected):
        raise ValueError("Puertos Tarifa catalogue or metadata bytes drift")
    year = year_catalog_path.read_text(encoding="utf-8")
    month = month_catalog_path.read_text(encoding="utf-8")
    das = dataset_das_path.read_text(encoding="utf-8")
    month_titles = re.findall(r'xlink:title="(\d{2})"', year)
    dataset_names = re.findall(r'<dataset name="([^"]+\.nc4)"', month)
    required_das = (
        'String time_coverage_start "2003-01-01T00:00:00Z"',
        'String time_coverage_end "2003-01-01T23:59:59.500000Z"',
        'String sea_level_datum "Harbour Local Datum"',
        'String long_name "Observed sea level"',
    )
    if month_titles != ["01"] or dataset_names != ["MIR2Z_Tarifa_Tari_3540_20030101.nc4"] or any(value not in das for value in required_das):
        raise ValueError("Puertos Tarifa 2003 availability contract drift")
    return {
        "station": "Tarifa Tari 3540",
        "stationCoordinates": {"lat": 36.00646, "lon": -5.60351},
        "public2003MonthEntries": month_titles,
        "public2003DatasetEntries": dataset_names,
        "exposedTimeCoverage": {"start": "2003-01-01T00:00:00Z", "end": "2003-01-01T23:59:59.500000Z"},
        "seaLevelDatum": "Harbour Local Datum",
        "december15ObservedRecordFound": False,
        "catalogueDenominator": {"calendarMonths": 12, "listed": 1, "notListed": 11, "decemberListed": False},
        "claimBoundary": "This is a current-public-route non-observation: the official Tarifa 2003 THREDDS catalogue exposes only 1 January. It does not prove no 15 December observation, prediction, harmonic constants, or private/archive record exists elsewhere, and the exposed local harbour datum is not the SO175 grid datum.",
    }


def build_result(
    core_audit_path: Path,
    coordinate_path: Path,
    row_path: Path,
    hamsom_path: Path,
    tarifa_year_catalog_path: Path,
    tarifa_month_catalog_path: Path,
    tarifa_dataset_das_path: Path,
    cruise_report_path: Path,
) -> dict[str, object]:
    core, lon, lat, radius = load_core_audit(core_audit_path)
    if cruise_report_path.stat().st_size <= 20_000_000 or digest(cruise_report_path) != CRUISE_REPORT_SHA256:
        raise ValueError("SO175 cruise report bytes drift")
    x, y, neighborhood, inside = load_grid_points(coordinate_path, row_path, lon, lat, radius)
    median_surface, minimum_surface = transformed_surfaces(neighborhood, inside)
    if len(median_surface) != 621 or len(minimum_surface) != 621:
        raise ValueError("SO175 complete-neighborhood denominator drift")
    offset_matrix = [summarize_threshold(x, y, neighborhood, inside, threshold, offset) for offset in OFFSETS_M for threshold in THRESHOLDS_M]
    maximum_elevation = max(inside.values())
    strongest_support = {
        "rawCell": maximum_elevation,
        "componentAtLeastTwo8Neighbor": strongest_component_elevation(inside, 2, 8),
        "componentAtLeastFour8Neighbor": strongest_component_elevation(inside, 4, 8),
        "componentAtLeastFour4Neighbor": strongest_component_elevation(inside, 4, 4),
        "fullThreeByThreeMedian": max(median_surface.values()),
        "fullThreeByThreeCore": max(minimum_surface.values()),
    }
    incomplete_neighborhood = {key: value for key, value in inside.items() if key not in median_surface}
    critical_offsets = {
        method: {str(int(threshold)): threshold - elevation for threshold in THRESHOLDS_M}
        for method, elevation in strongest_support.items()
    }
    zero_offset = [item for item in offset_matrix if item["uniformVerticalOffsetM"] == 0]
    hamsom = load_hamsom(hamsom_path, lon, lat)
    tarifa = load_tarifa_availability(tarifa_year_catalog_path, tarifa_month_catalog_path, tarifa_dataset_das_path)
    return {
        "schemaVersion": "1.0.0",
        "generatedAt": GENERATED_AT,
        "status": "summit_real_threshold_emergence_morphologically_and_vertically_fragile",
        "question": "Do the SO175 -55/-60/-65 m emergence results survive simple morphology controls and uniform metre-scale vertical shifts?",
        "claimBoundary": "The controls diagnose dependence on a single processed grid. They do not calibrate its datum, estimate its uncertainty, reconstruct a palaeocoast, establish habitability, or provide archaeological evidence.",
        "sources": {
            "coreAudit": {"path": str(core_audit_path), "sha256": CORE_AUDIT_SHA256},
            "processedGridRanges": {
                "coordinate": {"start": COORDINATE_RANGE[0], "end": COORDINATE_RANGE[1], "sha256": COORDINATE_SHA256},
                "rows": {"start": ROW_RANGE[0], "end": ROW_RANGE[1], "sha256": ROW_RANGE_SHA256},
            },
            "meteorologicalResidual": {
                "url": "https://opendap.puertos.es/thredds/fileServer/nivmar_large_nivmar/2003/12/RES-20031215-HC.nc",
                "catalog": "https://opendap.puertos.es/thredds/catalog/nivmar_large_nivmar/2003/12/catalog.xml",
                "sha256": HAMSOM_SHA256,
            },
            "tarifaObservedSeaLevelCatalogue": {
                "yearCatalog": "https://opendap.puertos.es/thredds/catalog/tidegauge_tari/2003/catalog.xml",
                "januaryCatalog": "https://opendap.puertos.es/thredds/catalog/tidegauge_tari/2003/01/catalog.xml",
                "datasetMetadata": "https://opendap.puertos.es/thredds/dodsC/tidegauge_tari/2003/01/MIR2Z_Tarifa_Tari_3540_20030101.nc4.das",
                "sha256": [TARIFA_YEAR_CATALOG_SHA256, TARIFA_MONTH_CATALOG_SHA256, TARIFA_DATASET_DAS_SHA256],
            },
            "cruiseReport": {
                "url": "https://elib.suub.uni-bremen.de/ip/docs/ELibD1195_228.pdf",
                "sha256": CRUISE_REPORT_SHA256,
                "relevantPages": [22, 23, 142, 143, 203],
            },
        },
        "denominator": {
            "rawAndComponent": {"unit": "finite 40 m processed-grid node", "radiusM": radius, "total": len(inside), "searched": len(inside), "failed": 0, "inaccessible": 0, "unsearchable": 0},
            "completeThreeByThree": {"unit": "finite AOI node with a complete finite 3x3 source neighborhood", "radiusM": radius, "total": len(inside), "searched": len(median_surface), "failed": 0, "inaccessible": 0, "unsearchable": len(incomplete_neighborhood), "unsearchableCenterMaximumElevationM": max(incomplete_neighborhood.values()), "rawNegativeAcrossDeclaredMatrix": max(incomplete_neighborhood.values()) + max(OFFSETS_M) < min(THRESHOLDS_M), "missingRule": "No-data neighbors are never imputed or counted negative; raw center values are reported only as a missingness diagnostic."},
        },
        "controlDeclaration": {
            "timing": "Controls were fixed after the original three threshold counts were known, but before this offset/morphology matrix was computed; they are sensitivity analyses, not an independent preregistration.",
            "uniformOffsetsM": list(OFFSETS_M),
            "thresholdsM": list(THRESHOLDS_M),
            "positiveOffsetMeaning": "add metres to every grid elevation, making the seabed uniformly shallower",
            "morphology": {
                "minimumTwoCellComponent": "retain threshold components with at least two eight-connected 40 m nodes",
                "minimumFourCellComponent": "retain threshold components with at least four eight-connected 40 m nodes; repeat with four-neighbor connectivity as a topology sensitivity",
                "fullThreeByThreeMedian": "replace the center by the median of a complete finite 3x3 neighborhood, then threshold",
                "fullThreeByThreeCore": "retain a center only when all nine cells in its complete finite 3x3 neighborhood meet the threshold",
                "boundaryRule": "Compute with the validated finite raster halo, then clip output centers to the frozen one-kilometre circle so the AOI edge is not treated as seabed no-data.",
            },
            "offsetBoundary": "The plus/minus 5 m bracket is diagnostic and is not asserted to be a calibrated uncertainty interval.",
        },
        "maximumProcessedElevationM": maximum_elevation,
        "strongestSupportedElevationByControlM": strongest_support,
        "criticalUniformOffsetByControlM": critical_offsets,
        "zeroOffsetMorphology": zero_offset,
        "offsetMatrix": compact_offset_matrix(offset_matrix),
        "meteorologicalResidual": hamsom,
        "observedSeaLevelAvailability": tarifa,
        "documentAudit": {
            "instrumentProcessing": "The cruise report states that EM120 beams were corrected for ray bending with CTD sound-speed profiles and ship motion, then stored with GPS position; the report does not state a tide correction, normalized vertical datum, or propagated uncertainty for this downloaded 40 m product.",
            "versionDiscrepancy": "The grid header records mbgrid and MB-System 5.5.2334, while the PANGAEA processing record says MB-System 5.6. Both are preserved; neither resolves the vertical reference.",
            "summitContext": "The report describes a roughly 50-51 m shoal and an OFOS start near 60 m, but says the July 2003 TV-GIB map guided the December work; those figures are context, not a second datum-compatible surface.",
        },
        "decision": {
            "physicalShoalIndependentlyMeasured": True,
            "minus55RawEmergenceAtZeroOffset": False,
            "minus60RawEmergenceAtZeroOffset": True,
            "minus60SurvivesTwoCellControlAtZeroOffset": False,
            "minus65RawEmergenceAtZeroOffset": True,
            "minus65SurvivesThreeByThreeMedianAtZeroOffset": True,
            "minus65SurvivesThreeByThreeCoreAtZeroOffset": False,
            "absoluteThresholdClassificationResolved": False,
            "publicTarifaObservedSeaLevelForPassageFound": False,
            "habitableIslandEstablished": False,
            "archaeologyEstablished": False,
            "atlantisEstablished": False,
        },
        "interpretation": "SO175 confirms a real rugged shoal, but the -60 m result is one unsupported 40 m cell and disappears under every declared shape control. The -65 m patch has multi-cell support and survives a 3x3 median, yet has no full 3x3 core at zero offset. A uniform +2.9375 m shift creates one raw -55 m cell, while a shift below -2.0625 m removes the lone -60 m cell. The available 2003 HAMSOM field contributes only centimetre-scale meteorological residual and cannot supply the missing astronomical tide or datum. Spartel therefore remains a palaeogeographic branch-closure candidate, not an Atlantis identification.",
        "alternatives": [
            "a vertical-reference or installation offset changes all threshold labels",
            "manual cleaning or 40 m gridding creates or suppresses the isolated summit cell",
            "the frozen published arrow marks a nearby high rather than the exact shallowest TV-GIB cell",
            "the shoal was briefly emergent but too small and wave-swept for durable occupation",
        ],
        "whatWouldChange": "Obtain installation/reference files and astronomical tide for datum-resolved SO175 reprocessing, or recover an independently datum-resolved TV-GIB/RC2911 summit surface with stated uncertainty.",
    }


def markdown(result: dict[str, object]) -> str:
    zero = {item["relativeSeaLevelM"]: item for item in result["zeroOffsetMorphology"]}
    residual = result["meteorologicalResidual"]
    tarifa = result["observedSeaLevelAvailability"]
    raw_offsets = result["criticalUniformOffsetByControlM"]["rawCell"]
    complete = result["denominator"]["completeThreeByThree"]
    return f"""# SO175 vertical and morphology sensitivity\n\n## Result\n\nThe independent SO175 survey confirms a real rugged shoal, but it does **not** resolve absolute emergence at -55/-60/-65 m. At zero offset, -60 m is one 40 m cell and fails every declared shape control. The -65 m result has 17 cells and survives the full 3x3 median ({zero[-65.0]['fullThreeByThreeMedian']['nodeCount']} cells in {zero[-65.0]['fullThreeByThreeMedian']['componentCount8Neighbor']} components), but it has no full 3x3 core.\n\n- -55 m: {zero[-55.0]['rawThreshold']['nodeCount']} raw cells. A uniform +{raw_offsets['-55']:.4f} m shift would create the first raw cell.\n- -60 m: {zero[-60.0]['rawThreshold']['nodeCount']} raw cell; {zero[-60.0]['minimumTwoCellComponent']['nodeCount']} remain after the two-cell control. A shift below {raw_offsets['-60']:.4f} m removes it.\n- -65 m: {zero[-65.0]['rawThreshold']['nodeCount']} raw cells in {zero[-65.0]['rawThreshold']['componentCount8Neighbor']} components; {zero[-65.0]['minimumTwoCellComponent']['nodeCount']} survive the two-cell control, {zero[-65.0]['fullThreeByThreeMedian']['nodeCount']} survive the median, and {zero[-65.0]['fullThreeByThreeCore']['nodeCount']} form a complete 3x3 core.\n\nThe official 2003 Puertos del Estado/IMEDEA HAMSOM field gives a target-day meteorological residual from {residual['dailyTargetRangeM']['minimum']:.4f} to {residual['dailyTargetRangeM']['maximum']:.4f} m; it is {residual['targetValuesM']['nearestInterpolatedBeam']:.4f} m at the nearest decoded beam time. This is weather-only residual, not astronomical tide, chart datum, total water level, or a grid uncertainty estimate.\n\nThe official Tarifa 2003 public catalogue lists only month {tarifa['public2003MonthEntries'][0]} and one dataset covering {tarifa['exposedTimeCoverage']['start']} through {tarifa['exposedTimeCoverage']['end']}; it exposes no 15 December observation. That is route-bounded catalogue silence, not proof that no observation, tide prediction, harmonic constants, or archived record exists elsewhere. Its exposed reference is Harbour Local Datum, not a demonstrated SO175 grid datum.\n\n## Epistemic boundary\n\nThese are sensitivity controls selected after the original threshold counts were known. They diagnose fragility; they are not a calibrated uncertainty model or independent preregistration. Raw and component controls searched all 712 finite AOI nodes. Complete-neighborhood controls searched {complete['searched']} and retained {complete['unsearchable']} as unsearchable because a finite 3x3 source neighborhood was absent; no values were imputed.\n\nThe cruise report documents CTD ray-bending and ship-motion correction, but supplies no tide correction, normalized vertical datum, or propagated uncertainty for the downloaded 40 m grid. The grid header records MB-System 5.5.2334 while the PANGAEA record says 5.6; both versions are preserved.\n\nThe result can demote an overconfident Spartel emergence claim. It cannot establish a habitable island, occupation, destruction, Plato transmission, or Atlantis.\n\n## Reproduction\n\n`python3 scripts/audit_so175_vertical_sensitivity.py --core-audit research/phase2/spartel-so175-independent-summit-audit.json --coordinate-range-cache sources/cache/open-data/so175-grid-coordinate-header.bin --row-range-cache sources/cache/open-data/so175-grid-summit-rows.bin --hamsom sources/cache/open-data/puertos-hamsom-RES-20031215-HC.nc --tarifa-year-catalog sources/cache/open-data/puertos-tarifa-2003-catalog.xml --tarifa-month-catalog sources/cache/open-data/puertos-tarifa-2003-01-catalog.xml --tarifa-dataset-das sources/cache/open-data/puertos-tarifa-20030101.das --cruise-report sources/cache/open-data/so175-cruise-report.pdf --out research/phase2/spartel-so175-vertical-sensitivity.json --markdown research/phase2/spartel-so175-vertical-sensitivity.md`\n"""


def main() -> None:
    parser = argparse.ArgumentParser(description="Stress-test SO175 threshold emergence against vertical offsets and morphology controls")
    parser.add_argument("--core-audit", type=Path, required=True)
    parser.add_argument("--coordinate-range-cache", type=Path, required=True)
    parser.add_argument("--row-range-cache", type=Path, required=True)
    parser.add_argument("--hamsom", type=Path, required=True)
    parser.add_argument("--tarifa-year-catalog", type=Path, required=True)
    parser.add_argument("--tarifa-month-catalog", type=Path, required=True)
    parser.add_argument("--tarifa-dataset-das", type=Path, required=True)
    parser.add_argument("--cruise-report", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--markdown", type=Path, required=True)
    args = parser.parse_args()
    result = build_result(args.core_audit, args.coordinate_range_cache, args.row_range_cache, args.hamsom, args.tarifa_year_catalog, args.tarifa_month_catalog, args.tarifa_dataset_das, args.cruise_report)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    args.markdown.write_text(markdown(result), encoding="utf-8")


if __name__ == "__main__":
    main()
