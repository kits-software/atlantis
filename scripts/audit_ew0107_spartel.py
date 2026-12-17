from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator


RAW_SHA256 = "6c4c68e9f8dab055b15013137b4329315f6b9a08b7b950dfd7c55df6c93481f6"
RAW_UNCOMPRESSED_SHA256 = "bc37bc443b6fad96beb8a71b3c25b5a4e4cc1f9a23a3484f4d148a7662e1791b"
FNV_SHA256 = "e8d0c4900dc876ae3dee028c44306a85bc48ec8dc0607176d07489cb71c60513"
INF_SHA256 = "6d7caa59e0235fb35dba3bf35bc7e6f9da019c99c68a0e5d322de0c9d8c334b6"
SUMMIT_GEOMETRY_SHA256 = "73ab974616844a7cc6424ed9c7322ed109e922514296e57115983d79927fbf83"
RAW_URL = "https://data.ngdc.noaa.gov/platforms/ocean/ships/maurice_ewing/EW0107/multibeam/data/version1/MB/0107hs.d194.mb21.gz"
FNV_URL = "https://data.ngdc.noaa.gov/platforms/ocean/ships/maurice_ewing/EW0107/multibeam/data/version1/MB/generated/0107hs.d194.mb21.fnv"
INF_URL = "https://data.ngdc.noaa.gov/platforms/ocean/ships/maurice_ewing/EW0107/multibeam/data/version1/MB/generated/0107hs.d194.mb21.inf"
AOI_LAT = 35.916667
AOI_LON = -5.966667
AOI_RADIUS_M = 5000.0
WGS84_A = 6378137.0
WGS84_F = 1 / 298.257223563
WGS84_B = (1 - WGS84_F) * WGS84_A


@dataclass(frozen=True)
class Beam:
    index: int
    depth_m: float
    across_m: float
    lon: float
    lat: float
    aoi_distance_m: float


@dataclass(frozen=True)
class Ping:
    kind: str
    time: datetime
    lon: float
    lat: float
    heading: float
    depth_scale: float
    beams: tuple[Beam, ...]


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def load_summit_geometry(path: Path) -> dict[str, object]:
    if digest(path) != SUMMIT_GEOMETRY_SHA256:
        raise ValueError("Published summit geometry hash drift")
    data = json.loads(path.read_text(encoding="utf-8"))
    try:
        result = data["result"]
        nominal = result["nominalMarkedHigh"]
        longitude = float(nominal["lon"])
        latitude = float(nominal["lat"])
        tolerance_m = float(result["nominalDigitizationToleranceM"])
        envelope_m = float(result["robustCoverageEnvelopeM"])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Published summit geometry has an invalid result contract") from error
    if not (-180 <= longitude <= 180 and -90 <= latitude <= 90):
        raise ValueError("Published summit geometry coordinate is out of range")
    if not (0 < tolerance_m < envelope_m <= AOI_RADIUS_M):
        raise ValueError("Published summit geometry envelopes are invalid")
    return data


def sha256_uncompressed(path: Path) -> str:
    value = hashlib.sha256()
    with gzip.open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def number(value: str, label: str) -> float:
    try:
        return float(value)
    except ValueError as error:
        raise ValueError(f"Invalid {label}: {value!r}") from error


def integer(value: str, label: str) -> int:
    try:
        return int(value)
    except ValueError as error:
        raise ValueError(f"Invalid {label}: {value!r}") from error


def parse_values(line: str) -> list[int]:
    if len(line) < 118 or integer(line[:2], "beam count") != 29:
        raise ValueError("Hydrosweep beam row is not an exact 29-by-4 record")
    return [integer(line[2 + index * 4 : 6 + index * 4], "beam value") for index in range(29)]


def direct_wgs84(lon: float, lat: float, bearing_deg: float, distance_m: float) -> tuple[float, float]:
    if distance_m == 0:
        return lon, lat
    alpha1 = math.radians(bearing_deg)
    phi1 = math.radians(lat)
    tan_u1 = (1 - WGS84_F) * math.tan(phi1)
    cos_u1 = 1 / math.sqrt(1 + tan_u1 * tan_u1)
    sin_u1 = tan_u1 * cos_u1
    sin_alpha = cos_u1 * math.sin(alpha1)
    cos_sq_alpha = 1 - sin_alpha * sin_alpha
    u_sq = cos_sq_alpha * (WGS84_A * WGS84_A - WGS84_B * WGS84_B) / (WGS84_B * WGS84_B)
    coefficient_a = 1 + u_sq / 16384 * (4096 + u_sq * (-768 + u_sq * (320 - 175 * u_sq)))
    coefficient_b = u_sq / 1024 * (256 + u_sq * (-128 + u_sq * (74 - 47 * u_sq)))
    sigma1 = math.atan2(tan_u1, math.cos(alpha1))
    sigma = distance_m / (WGS84_B * coefficient_a)
    for _ in range(20):
        two_sigma_m = 2 * sigma1 + sigma
        delta_sigma = coefficient_b * math.sin(sigma) * (
            math.cos(two_sigma_m)
            + coefficient_b
            / 4
            * (
                math.cos(sigma) * (-1 + 2 * math.cos(two_sigma_m) ** 2)
                - coefficient_b
                / 6
                * math.cos(two_sigma_m)
                * (-3 + 4 * math.sin(sigma) ** 2)
                * (-3 + 4 * math.cos(two_sigma_m) ** 2)
            )
        )
        updated = distance_m / (WGS84_B * coefficient_a) + delta_sigma
        if abs(updated - sigma) < 1e-13:
            sigma = updated
            break
        sigma = updated
    tmp = sin_u1 * math.sin(sigma) - cos_u1 * math.cos(sigma) * math.cos(alpha1)
    phi2 = math.atan2(
        sin_u1 * math.cos(sigma) + cos_u1 * math.sin(sigma) * math.cos(alpha1),
        (1 - WGS84_F) * math.sqrt(sin_alpha * sin_alpha + tmp * tmp),
    )
    lam = math.atan2(
        math.sin(sigma) * math.sin(alpha1),
        cos_u1 * math.cos(sigma) - sin_u1 * math.sin(sigma) * math.cos(alpha1),
    )
    coefficient_c = WGS84_F / 16 * cos_sq_alpha * (4 + WGS84_F * (4 - 3 * cos_sq_alpha))
    longitude_delta = lam - (1 - coefficient_c) * WGS84_F * sin_alpha * (
        sigma
        + coefficient_c
        * math.sin(sigma)
        * (math.cos(2 * sigma1 + sigma) + coefficient_c * math.cos(sigma) * (-1 + 2 * math.cos(2 * sigma1 + sigma) ** 2))
    )
    return ((lon + math.degrees(longitude_delta) + 540) % 360) - 180, math.degrees(phi2)


def inverse_wgs84(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    reduced1 = math.atan((1 - WGS84_F) * math.tan(phi1))
    reduced2 = math.atan((1 - WGS84_F) * math.tan(phi2))
    longitude = math.radians(lon2 - lon1)
    lam = longitude
    for _ in range(100):
        sin_lam = math.sin(lam)
        cos_lam = math.cos(lam)
        sin_sigma = math.sqrt(
            (math.cos(reduced2) * sin_lam) ** 2
            + (math.cos(reduced1) * math.sin(reduced2) - math.sin(reduced1) * math.cos(reduced2) * cos_lam) ** 2
        )
        if sin_sigma == 0:
            return 0.0
        cos_sigma = math.sin(reduced1) * math.sin(reduced2) + math.cos(reduced1) * math.cos(reduced2) * cos_lam
        sigma = math.atan2(sin_sigma, cos_sigma)
        sin_alpha = math.cos(reduced1) * math.cos(reduced2) * sin_lam / sin_sigma
        cos_sq_alpha = 1 - sin_alpha * sin_alpha
        cos_two_sigma_m = cos_sigma - 2 * math.sin(reduced1) * math.sin(reduced2) / cos_sq_alpha if cos_sq_alpha else 0.0
        coefficient_c = WGS84_F / 16 * cos_sq_alpha * (4 + WGS84_F * (4 - 3 * cos_sq_alpha))
        updated = longitude + (1 - coefficient_c) * WGS84_F * sin_alpha * (
            sigma
            + coefficient_c
            * sin_sigma
            * (cos_two_sigma_m + coefficient_c * cos_sigma * (-1 + 2 * cos_two_sigma_m * cos_two_sigma_m))
        )
        if abs(updated - lam) < 1e-12:
            lam = updated
            break
        lam = updated
    else:
        raise ValueError("WGS84 inverse solution did not converge")
    u_sq = cos_sq_alpha * (WGS84_A * WGS84_A - WGS84_B * WGS84_B) / (WGS84_B * WGS84_B)
    coefficient_a = 1 + u_sq / 16384 * (4096 + u_sq * (-768 + u_sq * (320 - 175 * u_sq)))
    coefficient_b = u_sq / 1024 * (256 + u_sq * (-128 + u_sq * (74 - 47 * u_sq)))
    delta_sigma = coefficient_b * sin_sigma * (
        cos_two_sigma_m
        + coefficient_b
        / 4
        * (
            cos_sigma * (-1 + 2 * cos_two_sigma_m * cos_two_sigma_m)
            - coefficient_b
            / 6
            * cos_two_sigma_m
            * (-3 + 4 * sin_sigma * sin_sigma)
            * (-3 + 4 * cos_two_sigma_m * cos_two_sigma_m)
        )
    )
    return WGS84_B * coefficient_a * (sigma - delta_sigma)


def parse_header(line: str) -> tuple[float, float, datetime, float, list[int], list[int]]:
    if len(line) < 90:
        raise ValueError("Hydrosweep ping header is shorter than 90 columns")
    lon = number(line[0:12], "longitude")
    lat = number(line[12:24], "latitude")
    moment = datetime(
        integer(line[24:28], "year"),
        integer(line[28:30], "month"),
        integer(line[30:32], "day"),
        integer(line[32:34], "hour"),
        integer(line[34:36], "minute"),
        integer(line[36:38], "second"),
        tzinfo=timezone.utc,
    )
    center = number(line[77:84], "center depth")
    scale = number(line[84:88], "depth scale")
    if scale <= 0:
        raise ValueError("Hydrosweep depth scale must be positive")
    return lon, lat, moment, scale, [0] * 59, [round(center / scale)] * 59


def ping_stream(path: Path) -> Iterator[Ping]:
    pending: dict[str, object] | None = None
    with gzip.open(path, "rt", encoding="ascii", errors="strict", newline="") as handle:
        while label_line := handle.readline():
            label = label_line.strip()
            if label in {"ERGNMESS", "ERGNEICH"}:
                header = handle.readline().rstrip("\r\n")
                lon, lat, moment, scale, distances, depths = parse_header(header)
                forward_distances = parse_values(handle.readline().rstrip("\r\n"))
                forward_depths = parse_values(handle.readline().rstrip("\r\n"))
                aft_distances = parse_values(handle.readline().rstrip("\r\n"))
                aft_depths = parse_values(handle.readline().rstrip("\r\n"))
                for index in range(29):
                    distances[index + 30] = forward_distances[index]
                    depths[index + 30] = forward_depths[index]
                    distances[28 - index] = -aft_distances[index]
                    depths[28 - index] = aft_depths[index]
                distances[29] = 0
                pending = {
                    "kind": "survey" if label == "ERGNMESS" else "calibration",
                    "lon": lon,
                    "lat": lat,
                    "time": moment,
                    "scale": scale,
                    "distances": distances,
                    "depths": depths,
                }
            elif label == "ERGNSLZT" and pending is not None:
                header = handle.readline().rstrip("\r\n")
                if len(header) < 84:
                    raise ValueError("Hydrosweep travel-time header is shorter than 84 columns")
                heading = number(header[38:43], "heading")
                for _ in range(3):
                    if not handle.readline():
                        raise ValueError("Truncated Hydrosweep travel-time record")
                if abs(number(header[0:12], "travel-time longitude") - pending["lon"]) > 1e-7:
                    raise ValueError("Bathymetry and travel-time longitudes do not match")
                beams = []
                for index, (depth_raw, distance_raw) in enumerate(zip(pending["depths"], pending["distances"], strict=True)):
                    depth = pending["scale"] * depth_raw
                    across = pending["scale"] * distance_raw
                    if depth <= 0:
                        beam_lon, beam_lat = pending["lon"], pending["lat"]
                    else:
                        bearing = heading + (90 if across >= 0 else -90)
                        beam_lon, beam_lat = direct_wgs84(pending["lon"], pending["lat"], bearing, abs(across))
                    beams.append(
                        Beam(
                            index=index,
                            depth_m=depth,
                            across_m=across,
                            lon=beam_lon,
                            lat=beam_lat,
                            aoi_distance_m=inverse_wgs84(AOI_LON, AOI_LAT, beam_lon, beam_lat),
                        )
                    )
                yield Ping(
                    kind=pending["kind"],
                    time=pending["time"],
                    lon=pending["lon"],
                    lat=pending["lat"],
                    heading=heading,
                    depth_scale=pending["scale"],
                    beams=tuple(beams),
                )
                pending = None


def read_fnv(path: Path) -> list[dict[str, float]]:
    records = []
    for line in path.read_text(encoding="ascii").splitlines():
        fields = line.split()
        if len(fields) != 19:
            raise ValueError("Generated FNV row does not contain 19 fields")
        records.append(
            {
                "lon": float(fields[7]),
                "lat": float(fields[8]),
                "heading": float(fields[9]),
                "end1Lon": float(fields[15]),
                "end1Lat": float(fields[16]),
                "end2Lon": float(fields[17]),
                "end2Lat": float(fields[18]),
            }
        )
    return records


def validate_inf(path: Path, survey: list[Ping]) -> dict[str, int]:
    text = path.read_text(encoding="ascii")
    patterns = {
        "records": r"Number of Records:\s+(\d+)",
        "beams": r"Number of Beams:\s+(\d+)",
        "good": r"Number of Good Beams:\s+(\d+)",
        "zero": r"Number of Zero Beams:\s+(\d+)",
    }
    values = {key: integer(re.search(pattern, text).group(1), key) for key, pattern in patterns.items()}
    positive = sum(beam.depth_m > 0 for ping in survey for beam in ping.beams)
    if values != {"records": len(survey), "beams": len(survey) * 59, "good": positive, "zero": len(survey) * 59 - positive}:
        raise ValueError("Independent raw totals do not match the official MB-System summary")
    return values


def circle(lon: float, lat: float, radius_m: float) -> list[list[float]]:
    points = [direct_wgs84(lon, lat, bearing, radius_m) for bearing in range(0, 360, 5)]
    points.append(points[0])
    return [[point_lon, point_lat] for point_lon, point_lat in points]


def feature_collection(
    pings: list[Ping],
    nearest: tuple[Ping, Beam],
    shallowest: tuple[Ping, Beam],
    summit_geometry: dict[str, object],
    summit_nearest: tuple[Ping, Beam, float],
) -> dict[str, object]:
    centers = [[ping.lon, ping.lat] for ping in pings]
    port = []
    starboard = []
    for ping in pings:
        valid = [beam for beam in ping.beams if beam.depth_m > 0]
        port.append([min(valid, key=lambda beam: beam.across_m).lon, min(valid, key=lambda beam: beam.across_m).lat])
        starboard.append([max(valid, key=lambda beam: beam.across_m).lon, max(valid, key=lambda beam: beam.across_m).lat])
    ring = port + list(reversed(starboard)) + [port[0]]
    summit = summit_geometry["result"]
    nominal = summit["nominalMarkedHigh"]
    summit_lon = nominal["lon"]
    summit_lat = nominal["lat"]
    envelope_m = summit["robustCoverageEnvelopeM"]
    return {
        "type": "FeatureCollection",
        "name": "EW0107 raw Hydrosweep southern Spartel AOI transect",
        "claimBoundary": "Swath geometry is raw and does not establish a vertical datum, summit coverage, palaeoshore, archaeology, or Atlantis.",
        "features": [
            {"type": "Feature", "properties": {"role": "survey_ping_track"}, "geometry": {"type": "LineString", "coordinates": centers}},
            {"type": "Feature", "properties": {"role": "raw_swath_envelope"}, "geometry": {"type": "Polygon", "coordinates": [ring]}},
            {"type": "Feature", "properties": {"role": "nearest_valid_beam", "depthM": nearest[1].depth_m, "distanceToAoiCenterM": nearest[1].aoi_distance_m}, "geometry": {"type": "Point", "coordinates": [nearest[1].lon, nearest[1].lat]}},
            {"type": "Feature", "properties": {"role": "shallowest_valid_beam_in_aoi", "depthM": shallowest[1].depth_m, "distanceToAoiCenterM": shallowest[1].aoi_distance_m}, "geometry": {"type": "Point", "coordinates": [shallowest[1].lon, shallowest[1].lat]}},
            {"type": "Feature", "properties": {"role": "nominated_aoi_center", "radiusM": AOI_RADIUS_M}, "geometry": {"type": "Point", "coordinates": [AOI_LON, AOI_LAT]}},
            {"type": "Feature", "properties": {"role": "published_52m_high_nominal", "sourceGeometrySha256": SUMMIT_GEOMETRY_SHA256}, "geometry": {"type": "Point", "coordinates": [summit_lon, summit_lat]}},
            {"type": "Feature", "properties": {"role": "published_summit_robustness_envelope", "radiusM": envelope_m}, "geometry": {"type": "Polygon", "coordinates": [circle(summit_lon, summit_lat, envelope_m)]}},
            {"type": "Feature", "properties": {"role": "nearest_valid_beam_to_published_summit", "depthM": summit_nearest[1].depth_m, "distanceToPublishedSummitM": summit_nearest[2]}, "geometry": {"type": "Point", "coordinates": [summit_nearest[1].lon, summit_nearest[1].lat]}},
        ],
    }


def audit(raw: Path, fnv: Path, inf: Path, summit_geometry_path: Path) -> tuple[dict[str, object], dict[str, object]]:
    if digest(raw) != RAW_SHA256 or sha256_uncompressed(raw) != RAW_UNCOMPRESSED_SHA256:
        raise ValueError("Raw file hash drift")
    if digest(fnv) != FNV_SHA256 or digest(inf) != INF_SHA256:
        raise ValueError("Official generated validation file hash drift")
    summit_geometry = load_summit_geometry(summit_geometry_path)
    summit = summit_geometry["result"]
    summit_lon = summit["nominalMarkedHigh"]["lon"]
    summit_lat = summit["nominalMarkedHigh"]["lat"]
    summit_tolerance_m = summit["nominalDigitizationToleranceM"]
    summit_envelope_m = summit["robustCoverageEnvelopeM"]
    all_pings = list(ping_stream(raw))
    survey = [ping for ping in all_pings if ping.kind == "survey"]
    calibration = [ping for ping in all_pings if ping.kind == "calibration"]
    official = read_fnv(fnv)
    if len(official) != len(survey):
        raise ValueError("Official navigation and decoded survey inventories differ")
    max_nav_delta = 0.0
    max_endpoint_delta = 0.0
    endpoint_deltas: dict[datetime, float] = {}
    for ping, reference in zip(survey, official, strict=True):
        max_nav_delta = max(max_nav_delta, abs(ping.lon - reference["lon"]), abs(ping.lat - reference["lat"]))
        if abs(ping.heading - reference["heading"]) > 1e-9:
            raise ValueError("Official and decoded headings differ")
        valid = [beam for beam in ping.beams if beam.depth_m > 0]
        endpoints = [min(valid, key=lambda beam: beam.across_m), max(valid, key=lambda beam: beam.across_m)]
        reference_points = [(reference["end1Lon"], reference["end1Lat"]), (reference["end2Lon"], reference["end2Lat"])]
        direct = max(inverse_wgs84(endpoints[index].lon, endpoints[index].lat, *reference_points[index]) for index in range(2))
        reverse = max(inverse_wgs84(endpoints[index].lon, endpoints[index].lat, *reference_points[1 - index]) for index in range(2))
        endpoint_delta = min(direct, reverse)
        endpoint_deltas[ping.time] = endpoint_delta
        max_endpoint_delta = max(max_endpoint_delta, endpoint_delta)
    totals = validate_inf(inf, survey)
    survey_hits = [(ping, [beam for beam in ping.beams if beam.depth_m > 0 and beam.aoi_distance_m <= AOI_RADIUS_M]) for ping in survey]
    survey_hits = [(ping, beams) for ping, beams in survey_hits if beams]
    calibration_hits = [(ping, [beam for beam in ping.beams if beam.depth_m > 0 and beam.aoi_distance_m <= AOI_RADIUS_M]) for ping in calibration]
    calibration_hits = [(ping, beams) for ping, beams in calibration_hits if beams]
    inside = [(ping, beam) for ping, beams in survey_hits for beam in beams]
    hit_times = {ping.time for ping, _ in survey_hits}
    relevant_endpoint_delta = max(endpoint_deltas[time] for time in hit_times)
    with gzip.open(raw, "rt", encoding="ascii", errors="strict") as handle:
        label_counts = Counter(line.strip() for line in handle if line.startswith("ERGN"))
    nearest = min(inside, key=lambda item: item[1].aoi_distance_m)
    shallowest = min(inside, key=lambda item: item[1].depth_m)
    header_nearest = min(survey, key=lambda ping: inverse_wgs84(AOI_LON, AOI_LAT, ping.lon, ping.lat))
    summit_beams = [
        (ping, beam, inverse_wgs84(summit_lon, summit_lat, beam.lon, beam.lat))
        for ping in survey
        for beam in ping.beams
        if beam.depth_m > 0
    ]
    summit_nearest = min(summit_beams, key=lambda item: item[2])
    summit_header_nearest = min(survey, key=lambda ping: inverse_wgs84(summit_lon, summit_lat, ping.lon, ping.lat))
    summit_tolerance_hits = [item for item in summit_beams if item[2] <= summit_tolerance_m]
    summit_envelope_hits = [item for item in summit_beams if item[2] <= summit_envelope_m]
    result = {
        "schemaVersion": "1.0.0",
        "createdAt": "2026-08-23",
        "status": "supported_partial_transect_raw_vertical_datum_unresolved",
        "question": "Does the public EW0107 Hydrosweep raw swath constrain the 5-km Spartel/Majuan AOI, and does it intersect the separately digitized published 52 m high?",
        "claimBoundary": "EW0107 constrains only the measured southern transect. Raw sonar depths are not datum/tide/SVP-normalized elevations and cannot establish summit absence, a palaeoshore, archaeology, or Atlantis.",
        "aoi": {"center": {"lon": AOI_LON, "lat": AOI_LAT}, "radiusM": AOI_RADIUS_M},
        "inputs": {
            "raw": {"url": RAW_URL, "sha256": RAW_SHA256, "uncompressedSha256": RAW_UNCOMPRESSED_SHA256, "format": "MB-System 21 MBF_HSATLRAW"},
            "officialNavigation": {"url": FNV_URL, "sha256": FNV_SHA256},
            "officialSummary": {"url": INF_URL, "sha256": INF_SHA256},
            "publishedSummitGeometry": {"path": "research/phase2/spartel-published-summit-geometry.json", "sha256": SUMMIT_GEOMETRY_SHA256},
        },
        "inventory": {
            "surveyPings": len(survey),
            "surveyBeamSlots": len(survey) * 59,
            "surveyPositiveDepths": totals["good"],
            "surveyZeroDepths": totals["zero"],
            "calibrationPingsExcluded": len(calibration),
        },
        "aoiResult": {
            "surveyPingsWithPositiveBeamCentersInside": len(survey_hits),
            "surveyPositiveBeamCentersInside": len(inside),
            "calibrationPingsWithPositiveBeamCentersInsideExcluded": len(calibration_hits),
            "calibrationPositiveBeamCentersInsideExcluded": sum(len(beams) for _, beams in calibration_hits),
            "surveyTimeStart": min(ping.time for ping, _ in survey_hits).isoformat().replace("+00:00", "Z"),
            "surveyTimeEnd": max(ping.time for ping, _ in survey_hits).isoformat().replace("+00:00", "Z"),
            "rawDepthRangeM": [min(beam.depth_m for _, beam in inside), max(beam.depth_m for _, beam in inside)],
            "beamCountAtOrBelow70M": sum(beam.depth_m <= 70 for _, beam in inside),
            "beamCountAtOrBelow75M": sum(beam.depth_m <= 75 for _, beam in inside),
            "beamCentersWithin5MOfAoiBoundary": sum(
                abs(beam.aoi_distance_m - AOI_RADIUS_M) <= 5 for ping in survey for beam in ping.beams if beam.depth_m > 0
            ),
            "nearestBeam": {"lon": nearest[1].lon, "lat": nearest[1].lat, "depthM": nearest[1].depth_m, "distanceToCenterM": nearest[1].aoi_distance_m, "time": nearest[0].time.isoformat().replace("+00:00", "Z")},
            "shallowestBeam": {"lon": shallowest[1].lon, "lat": shallowest[1].lat, "depthM": shallowest[1].depth_m, "distanceToCenterM": shallowest[1].aoi_distance_m, "time": shallowest[0].time.isoformat().replace("+00:00", "Z")},
            "nearestSurveyPingHeader": {"lon": header_nearest.lon, "lat": header_nearest.lat, "distanceToCenterM": inverse_wgs84(AOI_LON, AOI_LAT, header_nearest.lon, header_nearest.lat), "time": header_nearest.time.isoformat().replace("+00:00", "Z")},
            "aoiCenterIsPublishedSummitProxy": False,
        },
        "publishedSummitResult": {
            "nominal": {"lon": summit_lon, "lat": summit_lat},
            "nominalDigitizationToleranceM": summit_tolerance_m,
            "robustCoverageEnvelopeM": summit_envelope_m,
            "surveyBeamCentersInsideNominalTolerance": len(summit_tolerance_hits),
            "surveyBeamCentersInsideRobustCoverageEnvelope": len(summit_envelope_hits),
            "nearestBeam": {"lon": summit_nearest[1].lon, "lat": summit_nearest[1].lat, "depthM": summit_nearest[1].depth_m, "distanceToPublishedSummitM": summit_nearest[2], "time": summit_nearest[0].time.isoformat().replace("+00:00", "Z")},
            "nearestSurveyPingHeader": {"lon": summit_header_nearest.lon, "lat": summit_header_nearest.lat, "distanceToPublishedSummitM": inverse_wgs84(summit_lon, summit_lat, summit_header_nearest.lon, summit_header_nearest.lat), "time": summit_header_nearest.time.isoformat().replace("+00:00", "Z")},
            "distanceFromNearestBeamToRobustEnvelopeM": summit_nearest[2] - summit_envelope_m,
            "summitEnvelopeSampled": bool(summit_envelope_hits),
            "decision": "EW0107 does not sample the published 52 m high even under the conservative 1 km robustness envelope.",
        },
        "validation": {
            "officialNavigationRecordCountMatched": len(official),
            "maxNavigationCoordinateDifferenceDegrees": max_nav_delta,
            "maxOuterBeamEndpointDifferenceM": max_endpoint_delta,
            "maxOuterBeamEndpointDifferenceInAoiPassageM": relevant_endpoint_delta,
            "officialRecordBeamNullTotalsMatched": True,
            "rawRecordLabels": dict(sorted(label_counts.items())),
            "meanKeelSoundVelocityDraftTideRecordCount": label_counts.get("ERGNHYDI", 0),
            "soundVelocityProfileRecordCount": label_counts.get("ERGNCTDS", 0),
        },
        "epistemicAssessment": {
            "claimType": "positive_coverage_and_bounded_non_observation",
            "expectation": "A real seafloor shallower than 74 m intersected by this swath should normally produce shallower positive beams.",
            "preservation": "Digital raw package and generated validation files are intact under fixed hashes.",
            "detectability": "High only within the 59-hard-beam swath; zero throughout the unsampled 1 km published-summit envelope. Vertical comparability is limited by unknown datum, tide, draft, and sound-velocity treatment.",
            "coverage": "One EW0107 southern transit swath through the 5-km AOI; neither the published 52 m high nor its conservative 1 km envelope is sampled.",
            "missingness": ["unsampled published summit and northern AOI", "unknown vertical datum", "no archived tide/draft/SVP records", "59-hard-beam conversion lineage not documented"],
            "strongestAlternative": "The true shallowest TV-GIB grid cell differs from the printed arrow-tip digitization by more than the 1 km robustness envelope.",
            "reversalObservation": "An author-supplied TV-GIB grid or summit coordinate, or a valid independent measurement inside the frozen 1 km summit envelope.",
        },
    }
    return result, feature_collection([ping for ping, _ in survey_hits], nearest, shallowest, summit_geometry, summit_nearest)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--fnv", type=Path, required=True)
    parser.add_argument("--inf", type=Path, required=True)
    parser.add_argument("--summit-geometry", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--geojson-out", type=Path, required=True)
    args = parser.parse_args()
    result, features = audit(args.raw, args.fnv, args.inf, args.summit_geometry)
    args.json_out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    args.geojson_out.write_text(json.dumps(features, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "aoiResult": result["aoiResult"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
