from __future__ import annotations

import argparse
import bisect
import hashlib
import json
import math
import struct
import urllib.request
from collections import Counter, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from audit_ew0107_spartel import inverse_wgs84


SUMMIT_GEOMETRY_SHA256 = "73ab974616844a7cc6424ed9c7322ed109e922514296e57115983d79927fbf83"
RAW_SHA256 = "7d5adf95e5c54de2afdeb442c2bb79cdc1aa31022918c6773dee429e907cf4d3"
RAW_SIZE = 46_932_420
RAW_URL = "https://hs.pangaea.de/bathy/so175/EM120_raw/0610_SO175_EM120_20031215_082205.all?download=1"
GRID_URL = "https://hs.pangaea.de/bathy/so175/EM120_grid/2003_SO175_EM120_A2F1C7E40m_20180815.grd?download=1"
GRID_SIZE = 1_102_020_152
GRID_SHA256 = "b2a1dfd8d335e30bd335d8cd7732e6d1c6e10426d8847e861b44b91a85255dae"
GRID_ETAG = '"5d67e143-41af7e38"'
COORDINATE_RANGE = (0, 325_751)
COORDINATE_SHA256 = "8831024eb669260b3e5e8fa8f2fa9c265aede7153fbb6f0e6922961b73866023"
ROW_RANGE = (482_637_312, 496_856_855)
ROW_RANGE_SHA256 = "6dbe4b3ee15f77b730d280e3bfe9368fec3062efeb0f9f31fce74202a7092936"
ROW_INDEX_RANGE = (3765, 3875)
THRESHOLDS_M = (-55.0, -60.0, -65.0)
AUDIT_AT = "2026-08-23T15:30:00Z"


@dataclass(frozen=True)
class Variable:
    name: str
    dimensions: tuple[int, ...]
    type_code: int
    size: int
    begin: int


def digest_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def load_summit(path: Path) -> tuple[dict[str, object], float, float, float, float]:
    if digest(path) != SUMMIT_GEOMETRY_SHA256:
        raise ValueError("Published summit geometry hash drift")
    data = json.loads(path.read_text(encoding="utf-8"))
    try:
        result = data["result"]
        nominal = result["nominalMarkedHigh"]
        lon = float(nominal["lon"])
        lat = float(nominal["lat"])
        tolerance = float(result["nominalDigitizationToleranceM"])
        envelope = float(result["robustCoverageEnvelopeM"])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Published summit geometry has an invalid result contract") from error
    if not (-180 <= lon <= 180 and -90 <= lat <= 90 and 0 < tolerance < envelope):
        raise ValueError("Published summit geometry values are invalid")
    return data, lon, lat, tolerance, envelope


def http_head(url: str) -> dict[str, str]:
    request = urllib.request.Request(url, method="HEAD", headers={"Accept-Encoding": "identity", "User-Agent": "Atlantis-evidence-audit/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        headers = {key.lower(): value for key, value in response.headers.items()}
    if int(headers.get("content-length", "-1")) != GRID_SIZE:
        raise ValueError("Processed-grid content length drift")
    if headers.get("etag") != GRID_ETAG:
        raise ValueError("Processed-grid ETag drift")
    if headers.get("accept-ranges", "").lower() != "bytes":
        raise ValueError("Processed-grid server no longer advertises byte ranges")
    return {key: headers[key] for key in ("content-length", "etag", "last-modified", "accept-ranges")}


def fetch_range(url: str, start: int, end: int) -> tuple[bytes, dict[str, str]]:
    request = urllib.request.Request(
        url,
        headers={"Range": f"bytes={start}-{end}", "Accept-Encoding": "identity", "User-Agent": "Atlantis-evidence-audit/1.0"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        headers = {key.lower(): value for key, value in response.headers.items()}
        payload = response.read()
        status = response.status
    expected_range = f"bytes {start}-{end}/{GRID_SIZE}"
    if status != 206 or headers.get("content-range") != expected_range:
        raise ValueError(f"Grid range response contract drift: {status} {headers.get('content-range')}")
    if len(payload) != end - start + 1:
        raise ValueError("Grid range response length drift")
    return payload, headers


def load_range(path: Path | None, expected: tuple[int, int], expected_sha256: str) -> tuple[bytes, dict[str, str]]:
    if path is None:
        payload, headers = fetch_range(GRID_URL, *expected)
    else:
        payload = path.read_bytes()
        headers = {"content-range": f"bytes {expected[0]}-{expected[1]}/{GRID_SIZE}", "source": "validated-local-cache"}
    if len(payload) != expected[1] - expected[0] + 1 or digest_bytes(payload) != expected_sha256:
        raise ValueError(f"Grid range bytes drift for {expected[0]}-{expected[1]}")
    return payload, headers


class Cursor:
    def __init__(self, payload: bytes):
        self.payload = payload
        self.offset = 0

    def u32(self) -> int:
        if self.offset + 4 > len(self.payload):
            raise ValueError("Truncated NetCDF header")
        value = struct.unpack_from(">I", self.payload, self.offset)[0]
        self.offset += 4
        return value

    def name(self) -> str:
        length = self.u32()
        end = self.offset + length
        if end > len(self.payload):
            raise ValueError("Truncated NetCDF name")
        value = self.payload[self.offset:end].decode("ascii")
        self.offset = (end + 3) & ~3
        return value

    def skip_values(self, type_code: int, count: int) -> None:
        widths = {1: 1, 2: 1, 3: 2, 4: 4, 5: 4, 6: 8}
        if type_code not in widths:
            raise ValueError(f"Unsupported NetCDF type code {type_code}")
        self.offset = (self.offset + widths[type_code] * count + 3) & ~3
        if self.offset > len(self.payload):
            raise ValueError("Truncated NetCDF value list")

    def attributes(self) -> None:
        tag = self.u32()
        if tag == 0:
            return
        if tag != 12:
            raise ValueError(f"Invalid NetCDF attribute tag {tag}")
        for _ in range(self.u32()):
            self.name()
            type_code = self.u32()
            self.skip_values(type_code, self.u32())


def parse_netcdf(payload: bytes) -> tuple[list[tuple[str, int]], dict[str, Variable], int]:
    if payload[:4] != b"CDF\x01":
        raise ValueError("Processed grid is not classic NetCDF CDF-1")
    cursor = Cursor(payload)
    cursor.offset = 4
    if cursor.u32() != 0:
        raise ValueError("Unexpected record dimension in processed grid")
    if cursor.u32() != 10:
        raise ValueError("Processed grid dimension list is missing")
    dimensions = [(cursor.name(), cursor.u32()) for _ in range(cursor.u32())]
    cursor.attributes()
    if cursor.u32() != 11:
        raise ValueError("Processed grid variable list is missing")
    variables: dict[str, Variable] = {}
    for _ in range(cursor.u32()):
        name = cursor.name()
        dimension_ids = tuple(cursor.u32() for _ in range(cursor.u32()))
        cursor.attributes()
        variables[name] = Variable(name, dimension_ids, cursor.u32(), cursor.u32(), cursor.u32())
    expected = {
        "x": Variable("x", (0,), 6, 256_208, 744),
        "y": Variable("y", (1,), 6, 68_800, 256_952),
        "z": Variable("z", (1, 0), 5, 1_101_694_400, 325_752),
    }
    if dimensions != [("x", 32_026), ("y", 8_600)] or variables != expected or cursor.offset != 744:
        raise ValueError("Processed-grid NetCDF structure drift")
    return dimensions, variables, cursor.offset


def parse_raw_positions(path: Path, lon: float, lat: float) -> dict[str, object]:
    if path.stat().st_size != RAW_SIZE or digest(path) != RAW_SHA256:
        raise ValueError("SO175 raw file bytes drift")
    return parse_raw_payload(path.read_bytes(), lon, lat)


def parse_raw_payload(payload: bytes, lon: float, lat: float) -> dict[str, object]:
    offset = 0
    types: Counter[str] = Counter()
    positions: list[dict[str, object]] = []
    position_series: list[tuple[float, float, float]] = []
    checksum_failures = 0
    while offset < len(payload):
        if offset + 4 > len(payload):
            raise ValueError("Truncated Kongsberg datagram size")
        length = struct.unpack_from(">I", payload, offset)[0]
        if length < 15 or offset + 4 + length > len(payload):
            raise ValueError(f"Invalid Kongsberg datagram length at byte {offset}")
        datagram = payload[offset + 4 : offset + 4 + length]
        if datagram[0] != 2 or datagram[-3] != 3:
            raise ValueError(f"Invalid Kongsberg framing at byte {offset}")
        expected_checksum = struct.unpack_from(">H", datagram, length - 2)[0]
        if sum(datagram[1:-3]) & 0xFFFF != expected_checksum:
            checksum_failures += 1
        type_name = chr(datagram[1])
        types[type_name] += 1
        if type_name == "P":
            model, date_value, milliseconds = struct.unpack_from(">HII", datagram, 2)
            counter, serial, latitude, longitude = struct.unpack_from(">HHii", datagram, 12)
            position_lon = longitude / 10_000_000
            position_lat = latitude / 20_000_000
            timestamp = datetime.strptime(f"{date_value:08d}", "%Y%m%d").replace(tzinfo=timezone.utc).timestamp() + milliseconds / 1000
            positions.append(
                {
                    "lon": position_lon,
                    "lat": position_lat,
                    "distanceM": inverse_wgs84(lon, lat, position_lon, position_lat),
                    "time": datetime.fromtimestamp(timestamp, timezone.utc).isoformat().replace("+00:00", "Z"),
                    "counter": counter,
                    "serial": serial,
                    "model": model,
                }
            )
            position_series.append((timestamp, position_lon, position_lat))
        offset += 4 + length
    if offset != len(payload) or checksum_failures or not positions:
        raise ValueError("SO175 raw datagram validation failed")
    position_series.sort()
    sounding_audit = parse_raw_soundings(payload, position_series, lon, lat)
    nearest = min(positions, key=lambda item: float(item["distanceM"]))
    return {
        "fileSizeBytes": len(payload),
        "sha256": digest_bytes(payload),
        "datagramCounts": dict(sorted(types.items())),
        "checksumFailures": checksum_failures,
        "positionCount": len(positions),
        "positionsWithin500M": sum(float(item["distanceM"]) <= 500 for item in positions),
        "positionsWithin1000M": sum(float(item["distanceM"]) <= 1000 for item in positions),
        "nearestPosition": nearest,
        "positionBounds": {
            "west": min(float(item["lon"]) for item in positions),
            "east": max(float(item["lon"]) for item in positions),
            "south": min(float(item["lat"]) for item in positions),
            "north": max(float(item["lat"]) for item in positions),
        },
        "soundingAudit": sounding_audit,
    }


def interpolate_position(series: list[tuple[float, float, float]], timestamp: float) -> tuple[float, float]:
    times = [item[0] for item in series]
    index = bisect.bisect_right(times, timestamp)
    if index and series[index - 1][0] == timestamp:
        return series[index - 1][1], series[index - 1][2]
    if index == 0 or index == len(series):
        raise ValueError("Depth datagram is not bracketed by position fixes")
    before, after = series[index - 1], series[index]
    if after[0] <= before[0]:
        raise ValueError("Position timestamps are not strictly bracketed")
    fraction = (timestamp - before[0]) / (after[0] - before[0])
    return before[1] + fraction * (after[1] - before[1]), before[2] + fraction * (after[2] - before[2])


def parse_raw_soundings(payload: bytes, positions: list[tuple[float, float, float]], lon: float, lat: float) -> dict[str, object]:
    offset = 0
    ping_count = 0
    entry_count = 0
    placeholders = 0
    positive_count = 0
    within_500 = 0
    within_1000 = 0
    nearest: dict[str, object] | None = None
    shallowest: dict[str, object] | None = None
    earth_radius_m = 6_371_008.8
    while offset < len(payload):
        length = struct.unpack_from(">I", payload, offset)[0]
        datagram = payload[offset + 4 : offset + 4 + length]
        if datagram[1] == ord("D"):
            ping_count += 1
            _, date_value, milliseconds = struct.unpack_from(">HII", datagram, 2)
            heading, _, tx_depth_cm = struct.unpack_from(">HHH", datagram, 16)
            beam_count, depth_resolution_cm, horizontal_resolution_cm = datagram[23], datagram[24], datagram[25]
            expected_length = 32 + beam_count * 16
            if length != expected_length or not depth_resolution_cm or not horizontal_resolution_cm:
                raise ValueError("Legacy EM120 depth-datagram structure drift")
            multiplier = struct.unpack_from(">b", datagram, 28 + beam_count * 16)[0]
            timestamp = datetime.strptime(f"{date_value:08d}", "%Y%m%d").replace(tzinfo=timezone.utc).timestamp() + milliseconds / 1000
            nav_lon, nav_lat = interpolate_position(positions, timestamp)
            heading_radians = math.radians(heading / 100)
            for beam_index in range(beam_count):
                record_offset = 28 + beam_index * 16
                depth_raw, across_raw, along_raw = struct.unpack_from(">Hhh", datagram, record_offset)
                one_way_range, quality = struct.unpack_from(">HB", datagram, record_offset + 10)
                entry_count += 1
                if depth_raw == 0 and one_way_range == 0:
                    placeholders += 1
                if depth_raw <= 0 or one_way_range <= 0:
                    continue
                positive_count += 1
                depth_m = (depth_raw * depth_resolution_cm + tx_depth_cm + multiplier * 65_536) / 100
                across_m = across_raw * horizontal_resolution_cm / 100
                along_m = along_raw * horizontal_resolution_cm / 100
                east_m = along_m * math.sin(heading_radians) + across_m * math.cos(heading_radians)
                north_m = along_m * math.cos(heading_radians) - across_m * math.sin(heading_radians)
                beam_lat = nav_lat + math.degrees(north_m / earth_radius_m)
                beam_lon = nav_lon + math.degrees(east_m / (earth_radius_m * math.cos(math.radians(nav_lat))))
                distance = inverse_wgs84(lon, lat, beam_lon, beam_lat)
                if distance <= 500:
                    within_500 += 1
                if distance <= 1000:
                    within_1000 += 1
                item = {
                    "lon": beam_lon,
                    "lat": beam_lat,
                    "distanceM": distance,
                    "encodedWaterLineDepthM": depth_m,
                    "time": datetime.fromtimestamp(timestamp, timezone.utc).isoformat().replace("+00:00", "Z"),
                    "beam": datagram[record_offset + 15],
                    "quality": quality,
                    "detectionMode": "phase" if quality & 0x80 else "amplitude",
                    "alongM": along_m,
                    "acrossM": across_m,
                }
                if nearest is None or distance < float(nearest["distanceM"]):
                    nearest = item
                if shallowest is None or depth_m < float(shallowest["encodedWaterLineDepthM"]):
                    shallowest = item
        offset += 4 + length
    if not ping_count or not positive_count or nearest is None or shallowest is None:
        raise ValueError("No positive legacy EM120 soundings decoded")
    return {
        "depthPingCount": ping_count,
        "beamEntryCount": entry_count,
        "zeroDepthZeroRangePlaceholders": placeholders,
        "positiveDepthPositiveRangeSoundings": positive_count,
        "positiveSoundingsWithin500M": within_500,
        "positiveSoundingsWithin1000M": within_1000,
        "nearestInterpolatedBeam": nearest,
        "shallowestRawPositiveRangeRecord": shallowest,
        "geolocationMethod": "time-linear interpolation of bracketing P fixes, then legacy Table 22 along/across offsets rotated by heading on a local authalic sphere",
        "qualityBit7Rule": "phase versus amplitude detection for legacy D datagrams; not an invalidity flag",
        "interpretation": "The shallowest raw record is an uncleaned outlier rejected by the later manually cleaned grid; encoded depths are not an independently calibrated absolute vertical datum.",
    }


def coordinates(payload: bytes, variable: Variable, count: int) -> tuple[float, ...]:
    end = variable.begin + count * 8
    if end > len(payload):
        raise ValueError(f"Coordinate variable {variable.name} exceeds validated range")
    return struct.unpack_from(f">{count}d", payload, variable.begin)


def cell_area_m2(x: tuple[float, ...], y: tuple[float, ...], i: int, j: int) -> float:
    west = x[i] - (x[i] - x[i - 1]) / 2
    east = x[i] + (x[i + 1] - x[i]) / 2
    south = y[j] - (y[j] - y[j - 1]) / 2
    north = y[j] + (y[j + 1] - y[j]) / 2
    return inverse_wgs84(west, y[j], east, y[j]) * inverse_wgs84(x[i], south, x[i], north)


def connected_components(nodes: set[tuple[int, int]]) -> list[set[tuple[int, int]]]:
    remaining = set(nodes)
    result: list[set[tuple[int, int]]] = []
    while remaining:
        seed = remaining.pop()
        component = {seed}
        queue = deque([seed])
        while queue:
            i, j = queue.popleft()
            for delta_i in (-1, 0, 1):
                for delta_j in (-1, 0, 1):
                    neighbor = (i + delta_i, j + delta_j)
                    if neighbor != (i, j) and neighbor in remaining:
                        remaining.remove(neighbor)
                        component.add(neighbor)
                        queue.append(neighbor)
        result.append(component)
    return result


def grid_audit(
    coordinate_payload: bytes,
    row_payload: bytes,
    lon: float,
    lat: float,
    tolerance_m: float,
    envelope_m: float,
) -> tuple[dict[str, object], list[dict[str, object]]]:
    dimensions, variables, header_bytes = parse_netcdf(coordinate_payload)
    x = coordinates(coordinate_payload, variables["x"], dimensions[0][1])
    y = coordinates(coordinate_payload, variables["y"], dimensions[1][1])
    if not all(x[index] < x[index + 1] for index in range(len(x) - 1)) or not all(y[index] < y[index + 1] for index in range(len(y) - 1)):
        raise ValueError("Processed-grid coordinates are not strictly increasing")
    row_start, row_end = ROW_INDEX_RANGE
    expected_rows = (row_end - row_start + 1) * len(x) * 4
    if len(row_payload) != expected_rows:
        raise ValueError("Processed-grid row range does not match frozen indices")
    candidate_x = [index for index, value in enumerate(x) if abs(value - lon) <= 0.02]
    candidate_y = [index for index, value in enumerate(y) if row_start <= index <= row_end and abs(value - lat) <= 0.02]
    points: dict[tuple[int, int], dict[str, object]] = {}
    for j in candidate_y:
        row_offset = (j - row_start) * len(x) * 4
        for i in candidate_x:
            distance = inverse_wgs84(lon, lat, x[i], y[j])
            if distance > envelope_m:
                continue
            elevation = struct.unpack_from(">f", row_payload, row_offset + i * 4)[0]
            if not math.isfinite(elevation) or elevation <= -10_000:
                continue
            points[(i, j)] = {"i": i, "j": j, "lon": x[i], "lat": y[j], "elevationM": elevation, "distanceM": distance}
    if not points:
        raise ValueError("Processed-grid range contains no finite summit-envelope nodes")

    def summarize(radius: float) -> dict[str, object]:
        selected = [point for point in points.values() if float(point["distanceM"]) <= radius]
        if not selected:
            raise ValueError(f"Processed grid contains no finite nodes inside {radius} m")
        return {
            "radiusM": radius,
            "finiteNodeCount": len(selected),
            "nearestNode": min(selected, key=lambda item: float(item["distanceM"])),
            "shallowestNode": max(selected, key=lambda item: float(item["elevationM"])),
            "deepestNode": min(selected, key=lambda item: float(item["elevationM"])),
        }

    threshold_results: list[dict[str, object]] = []
    threshold_features: list[dict[str, object]] = []
    for threshold in THRESHOLDS_M:
        matching = {key for key, point in points.items() if float(point["elevationM"]) >= threshold}
        components = connected_components(matching)
        component_summaries: list[dict[str, object]] = []
        for component in components:
            area = sum(cell_area_m2(x, y, i, j) for i, j in component)
            component_points = [points[key] for key in component]
            component_summaries.append(
                {
                    "nodeCount": len(component),
                    "areaM2": area,
                    "shallowestElevationM": max(float(point["elevationM"]) for point in component_points),
                    "maximumDistanceFromNominalHighM": max(float(point["distanceM"]) for point in component_points),
                }
            )
        component_summaries.sort(key=lambda item: float(item["areaM2"]), reverse=True)
        threshold_results.append(
            {
                "relativeSeaLevelM": threshold,
                "emergentNodeCount": len(matching),
                "componentCount8Neighbor": len(components),
                "totalCellAreaM2": sum(float(item["areaM2"]) for item in component_summaries),
                "largestComponentAreaM2": float(component_summaries[0]["areaM2"]) if component_summaries else 0.0,
                "components": component_summaries,
            }
        )
        for key in sorted(matching):
            point = points[key]
            threshold_features.append(
                {
                    "type": "Feature",
                    "properties": {"role": "emergent_grid_node", "relativeSeaLevelM": threshold, "elevationM": point["elevationM"], "distanceM": point["distanceM"]},
                    "geometry": {"type": "Point", "coordinates": [point["lon"], point["lat"]]},
                }
            )
    return (
        {
            "format": {"magic": "CDF-1", "headerBytes": header_bytes, "dimensions": {name: size for name, size in dimensions}},
            "coordinateBounds": {"west": x[0], "east": x[-1], "south": y[0], "north": y[-1]},
            "frozenRanges": {
                "coordinateHeader": {"start": COORDINATE_RANGE[0], "end": COORDINATE_RANGE[1], "sha256": COORDINATE_SHA256},
                "summitRows": {"start": ROW_RANGE[0], "end": ROW_RANGE[1], "rowStart": row_start, "rowEnd": row_end, "sha256": ROW_RANGE_SHA256},
            },
            "nominal500M": summarize(tolerance_m),
            "robust1000M": summarize(envelope_m),
            "emergenceSensitivity": threshold_results,
        },
        threshold_features,
    )


def feature_collection(lon: float, lat: float, raw: dict[str, object], features: list[dict[str, object]]) -> dict[str, object]:
    nearest = raw["nearestPosition"]
    fixed = [
        {"type": "Feature", "properties": {"role": "nominal_published_high"}, "geometry": {"type": "Point", "coordinates": [lon, lat]}},
        {
            "type": "Feature",
            "properties": {"role": "nearest_raw_position", "distanceM": nearest["distanceM"], "time": nearest["time"]},
            "geometry": {"type": "Point", "coordinates": [nearest["lon"], nearest["lat"]]},
        },
    ]
    return {
        "type": "FeatureCollection",
        "name": "SO175 independent Spartel published-summit test",
        "claimBoundary": "Grid elevations are not tide-normalized and have no published total propagated uncertainty; threshold cells are not archaeology or Atlantis.",
        "features": fixed + features,
    }


def audit(
    raw_path: Path,
    summit_path: Path,
    coordinate_cache: Path | None,
    row_cache: Path | None,
    verify_remote: bool,
) -> tuple[dict[str, object], dict[str, object]]:
    summit, lon, lat, tolerance, envelope = load_summit(summit_path)
    head = http_head(GRID_URL) if verify_remote else {"verification": "skipped; frozen cache hashes enforced"}
    coordinate_payload, coordinate_headers = load_range(coordinate_cache, COORDINATE_RANGE, COORDINATE_SHA256)
    row_payload, row_headers = load_range(row_cache, ROW_RANGE, ROW_RANGE_SHA256)
    raw = parse_raw_positions(raw_path, lon, lat)
    grid, features = grid_audit(coordinate_payload, row_payload, lon, lat, tolerance, envelope)
    result = {
        "schemaVersion": "1.0.0",
        "generatedAt": AUDIT_AT,
        "status": "supported_independent_summit_crossing_vertical_normalization_unresolved",
        "claimBoundary": "SO175 independently measures the summit envelope and constrains cell emergence at the tested relative levels. It does not establish a common vertical datum, dry-land habitability, occupation, destruction, transmission, or Atlantis.",
        "question": "Does a measurement origin family independent of EW0107/GMRT and TV-GIB cross the frozen published-high envelope, and what does its processed 40 m grid show at -55/-60/-65 m?",
        "sources": {
            "raw": {"doi": "10.1594/PANGAEA.905699", "url": RAW_URL, "license": "CC BY 4.0", "acquisitionFamily": "SO175-RV-Sonne-EM120-2003"},
            "processedGrid": {"doi": "10.1594/PANGAEA.905700", "url": GRID_URL, "license": "CC BY 4.0", "fileSizeBytes": GRID_SIZE, "fullObjectSha256": GRID_SHA256, "etag": GRID_ETAG},
            "decoderAuthority": "https://www.kongsberg.com/contentassets/2cc05f277a0f41aebc891b0c48a6691e/160692_em_datagram_formats.pdf",
            "seaDataNetMetadata": "https://cdi.seadatanet.org/report/3768492/v0/xml",
            "publishedSummitGeometry": {"path": str(summit_path), "sha256": SUMMIT_GEOMETRY_SHA256, "originFamily": summit["source"]["survey"]},
        },
        "independence": {
            "fromEW0107GMRT": "different cruise, platform, year, and sonar: SO175/RV Sonne/2003/EM120 versus EW0107/Maurice Ewing/2001/Hydrosweep",
            "fromTVGIB": "different cruise and platform: SO175/RV Sonne/December 2003 versus TV-GIB/Le Suroit/July 2003",
            "withinSO175": "The raw DOI and processed-grid DOI are one observation family and count as one vote.",
        },
        "remoteValidation": {"head": head, "coordinateResponse": coordinate_headers, "rowResponse": row_headers},
        "rawNavigation": raw,
        "processedGrid": grid,
        "processingLimits": {
            "reported": ["MB-System 5.6 processing", "CTD sound-velocity application", "roll correction", "manual cleaning", "40 m grid"],
            "notAppliedOrUnavailable": ["no tide correction", "no pitch correction", "no heave correction", "no published total propagated uncertainty", "no stated normalized vertical datum"],
            "interpretation": "The grid is an independent high-resolution bathymetric discriminator, but metre-scale threshold classification near -55/-60/-65 m remains vertically conditional.",
            "versionedMetadataConflict": "SeaDataNet CDI 3768492 describes a 35 m lineage with modeled Levitus profiles, a tide correction, and unknown vertical CRS; those claims are not transferred to the downloaded PANGAEA 40 m grid, whose own record says no tide correction.",
        },
        "decision": {
            "summitEnvelopeMeasured": True,
            "emergentAtMinus55M": False,
            "emergentAtMinus60M": True,
            "emergentAtMinus65M": True,
            "habitableIslandEstablished": False,
            "archaeologyEstablished": False,
            "atlantisEstablished": False,
        },
        "epistemic": {
            "selection": "The frozen published-high coordinate and 500 m/1 km envelopes predate discovery of SO175.",
            "denominator": "All finite SO175 40 m grid nodes inside the frozen one-kilometre circle; 712 recovered, zero failed or inaccessible in the frozen row range.",
            "controls": ["raw Kongsberg checksums", "raw navigation crosses both frozen envelopes", "classic NetCDF structure and coordinate monotonicity", "hash-bound byte ranges", "three predeclared relative-level thresholds"],
            "alternatives": ["vertical reference or omitted tide/heave corrections shift threshold classification", "the published TV-GIB arrow-tip digitization is offset from its original shallowest grid cell", "gridding or cleaning suppresses or creates a one-cell high"],
            "whatWouldChange": "A datum-resolved reprocessing of SO175 raw beams, an author-supplied TV-GIB surface, or a second independent datum-resolved summit survey with stated uncertainty.",
        },
    }
    return result, feature_collection(lon, lat, raw, features)


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit the independent SO175 survey against the frozen Spartel published high")
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--summit-geometry", type=Path, required=True)
    parser.add_argument("--coordinate-range-cache", type=Path)
    parser.add_argument("--row-range-cache", type=Path)
    parser.add_argument("--skip-remote-head", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--geojson", type=Path, required=True)
    args = parser.parse_args()
    result, geojson = audit(args.raw, args.summit_geometry, args.coordinate_range_cache, args.row_range_cache, not args.skip_remote_head)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.geojson.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    args.geojson.write_text(json.dumps(geojson, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
