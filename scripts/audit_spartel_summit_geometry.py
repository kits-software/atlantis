from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path


SOURCE_SHA256 = "10b58c3ca83e7f277678e4aa6315afdbb5749acac2dd719d827c78e4fa91083f"
SOURCE_DOI = "https://doi.org/10.1130/G21597.1"
RENDER_DPI = 300
PAGE_WIDTH_PX = 2550
PAGE_HEIGHT_PX = 3300
CROP = {"leftPx": 520, "topPx": 2100, "widthPx": 1150, "heightPx": 1050}
SCALE_START_X_PX = 384.0
SCALE_END_X_PX = 1065.0
SCALE_LENGTH_M = 6000.0
LONGITUDE_TICK_X_PX = 280.0
LONGITUDE_TICK_DEG = -6.0
LATITUDE_TICK_Y_PX = 720.0
LATITUDE_TICK_DEG = 35.9
SUMMIT_X_PX = 479.0
SUMMIT_Y_PX = 621.0
PRIOR_AOI_LON = -5.966667
PRIOR_AOI_LAT = 35.916667
NOMINAL_TOLERANCE_M = 500.0
ROBUST_COVERAGE_ENVELOPE_M = 1000.0
WGS84_A = 6378137.0
WGS84_F = 1 / 298.257223563


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def metres_per_degree(latitude: float) -> tuple[float, float]:
    eccentricity_squared = WGS84_F * (2 - WGS84_F)
    phi = math.radians(latitude)
    denominator = math.sqrt(1 - eccentricity_squared * math.sin(phi) ** 2)
    prime_vertical = WGS84_A / denominator
    meridional = WGS84_A * (1 - eccentricity_squared) / denominator**3
    return math.pi * prime_vertical * math.cos(phi) / 180, math.pi * meridional / 180


def haversine_m(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    radius_m = 6371008.8
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    value = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lon / 2) ** 2
    return 2 * radius_m * math.asin(math.sqrt(value))


def nominal_summit() -> tuple[float, float, float]:
    metres_per_pixel = SCALE_LENGTH_M / (SCALE_END_X_PX - SCALE_START_X_PX)
    _, northing_per_degree = metres_per_degree(LATITUDE_TICK_DEG)
    latitude = LATITUDE_TICK_DEG + (LATITUDE_TICK_Y_PX - SUMMIT_Y_PX) * metres_per_pixel / northing_per_degree
    easting_per_degree, _ = metres_per_degree(latitude)
    longitude = LONGITUDE_TICK_DEG + (SUMMIT_X_PX - LONGITUDE_TICK_X_PX) * metres_per_pixel / easting_per_degree
    return longitude, latitude, metres_per_pixel


def destination(lon: float, lat: float, bearing_deg: float, distance_m: float) -> tuple[float, float]:
    radius_m = 6371008.8
    bearing = math.radians(bearing_deg)
    phi1 = math.radians(lat)
    lambda1 = math.radians(lon)
    angular = distance_m / radius_m
    phi2 = math.asin(math.sin(phi1) * math.cos(angular) + math.cos(phi1) * math.sin(angular) * math.cos(bearing))
    lambda2 = lambda1 + math.atan2(
        math.sin(bearing) * math.sin(angular) * math.cos(phi1),
        math.cos(angular) - math.sin(phi1) * math.sin(phi2),
    )
    return math.degrees(lambda2), math.degrees(phi2)


def circle(lon: float, lat: float, radius_m: float) -> list[list[float]]:
    points = [destination(lon, lat, bearing, radius_m) for bearing in range(0, 360, 5)]
    points.append(points[0])
    return [[point_lon, point_lat] for point_lon, point_lat in points]


def build(source_pdf: Path) -> tuple[dict[str, object], dict[str, object]]:
    if digest(source_pdf) != SOURCE_SHA256:
        raise ValueError("Gutscher reading-copy PDF hash drift")
    longitude, latitude, metres_per_pixel = nominal_summit()
    distance_to_prior = haversine_m(longitude, latitude, PRIOR_AOI_LON, PRIOR_AOI_LAT)
    result = {
        "schemaVersion": "1.0.0",
        "createdAt": "2026-08-23",
        "status": "published_map_digitization_with_conservative_coverage_envelope",
        "question": "Where is the 52 m high marked in Gutscher Figure 4, and can the rounded research-AOI centre stand in for that high?",
        "claimBoundary": "This is an analyst digitization of a printed figure, not a survey coordinate supplied by the author. It locates the marked high for coverage testing only and does not establish its vertical datum, age, archaeology, occupation, or Atlantis.",
        "source": {
            "doi": SOURCE_DOI,
            "localReadingCopySha256": SOURCE_SHA256,
            "pdfPage": 4,
            "articlePage": 687,
            "figure": 4,
            "reportedGridSpacingM": 5,
            "reportedHighDepthM": 52,
            "survey": "TV-GIB, R/V Le Suroit, Simrad EM300, July 2003",
        },
        "renderContract": {
            "command": "pdftoppm -f 4 -l 4 -png -r 300 -singlefile",
            "dpi": RENDER_DPI,
            "pagePixels": [PAGE_WIDTH_PX, PAGE_HEIGHT_PX],
            "figureCrop": CROP,
        },
        "manualPicksInFigureCrop": {
            "scaleBar": {"startXPx": SCALE_START_X_PX, "endXPx": SCALE_END_X_PX, "lengthM": SCALE_LENGTH_M},
            "longitudeAnchor": {"xPx": LONGITUDE_TICK_X_PX, "longitude": LONGITUDE_TICK_DEG, "label": "6°00′W"},
            "latitudeAnchor": {"yPx": LATITUDE_TICK_Y_PX, "latitude": LATITUDE_TICK_DEG, "label": "35°54′N"},
            "marked52MHigh": {"xPx": SUMMIT_X_PX, "yPx": SUMMIT_Y_PX, "selection": "arrow tip at the orange high"},
        },
        "derivation": {
            "assumptions": [
                "Figure axes are north-up and locally linear.",
                "The horizontal scale bar applies in both plotted directions over this small map.",
                "The arrow tip, not the label centre, marks the reported 52 m high.",
            ],
            "metresPerPixel": metres_per_pixel,
            "method": "Offset the marked high east of the 6°00′W tick and north of the 35°54′N tick using the printed 6 km scale and local WGS84 metres per degree.",
        },
        "result": {
            "nominalMarkedHigh": {"lon": longitude, "lat": latitude},
            "roundedForSearch": {"lon": round(longitude, 5), "lat": round(latitude, 5)},
            "nominalDigitizationToleranceM": NOMINAL_TOLERANCE_M,
            "robustCoverageEnvelopeM": ROBUST_COVERAGE_ENVELOPE_M,
            "priorResearchAoiCenter": {"lon": PRIOR_AOI_LON, "lat": PRIOR_AOI_LAT},
            "distanceToPriorResearchAoiCenterM": distance_to_prior,
            "priorResearchAoiCenterIsSummitProxy": False,
        },
        "uncertainty": {
            "interpretation": "The 500 m tolerance is deliberately wider than pixel-pick error. The 1 km envelope is a robustness challenge for survey-coverage claims, not a statistical confidence interval.",
            "unresolved": ["original grid georeferencing", "map projection", "author-supplied summit coordinate", "vertical datum", "label-to-cell convention"],
            "reversalObservation": "An author-supplied grid or coordinate can replace this digitization; any coverage claim must then be rerun against the replacement geometry.",
        },
        "epistemicAssessment": {
            "identity": "The rounded 5 km research AOI and the published marked high are separate objects.",
            "coverageRule": "A transit does not sample the published summit unless a valid measurement intersects the 1 km robustness envelope; mere intersection with the 5 km AOI is insufficient.",
            "strongestAlternative": "The true shallowest grid cell differs materially from the printed arrow-tip digitization.",
            "completionEffect": "This repairs the summit-location test instrument but cannot complete the Atlantis goal.",
        },
    }
    geojson = {
        "type": "FeatureCollection",
        "name": "Digitized Gutscher Figure 4 Spartel 52 m high",
        "claimBoundary": result["claimBoundary"],
        "features": [
            {
                "type": "Feature",
                "properties": {"role": "published_52m_high_nominal", "sourceFigure": "Gutscher 2005 Figure 4"},
                "geometry": {"type": "Point", "coordinates": [longitude, latitude]},
            },
            {
                "type": "Feature",
                "properties": {"role": "nominal_digitization_tolerance", "radiusM": NOMINAL_TOLERANCE_M},
                "geometry": {"type": "Polygon", "coordinates": [circle(longitude, latitude, NOMINAL_TOLERANCE_M)]},
            },
            {
                "type": "Feature",
                "properties": {"role": "robust_coverage_test_envelope", "radiusM": ROBUST_COVERAGE_ENVELOPE_M},
                "geometry": {"type": "Polygon", "coordinates": [circle(longitude, latitude, ROBUST_COVERAGE_ENVELOPE_M)]},
            },
            {
                "type": "Feature",
                "properties": {"role": "prior_research_aoi_center", "notSummitProxy": True},
                "geometry": {"type": "Point", "coordinates": [PRIOR_AOI_LON, PRIOR_AOI_LAT]},
            },
        ],
    }
    return result, geojson


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-pdf", required=True, type=Path)
    parser.add_argument("--json-out", required=True, type=Path)
    parser.add_argument("--geojson-out", required=True, type=Path)
    args = parser.parse_args()
    result, geojson = build(args.source_pdf)
    args.json_out.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    args.geojson_out.write_text(json.dumps(geojson, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "result": result["result"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
