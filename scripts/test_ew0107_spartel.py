import gzip
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import audit_ew0107_spartel as audit


def put_field(record: list[str], start: int, end: int, value: str) -> None:
    if len(value) != end - start:
        raise AssertionError(f"field {start}:{end} has width {len(value)}")
    record[start:end] = value


def bathymetry_header(
    lon: float = -5.9573833,
    lat: float = 35.9166667,
    center_depth: float = 100.0,
    scale: float = 1.0,
) -> str:
    record = [" "] * 90
    put_field(record, 0, 12, f"{lon:12.7f}")
    put_field(record, 12, 24, f"{lat:12.7f}")
    put_field(record, 24, 38, "20010713201417")
    put_field(record, 77, 84, f"{center_depth:7.1f}")
    put_field(record, 84, 88, f"{scale:4.2f}")
    return "".join(record)


def beam_row(values: list[int]) -> str:
    if len(values) != 29:
        raise AssertionError("synthetic beam row must contain 29 values")
    row = "29" + "".join(f"{value:04d}" for value in values)
    if len(row) != 118:
        raise AssertionError("synthetic beam row must be exactly 118 columns")
    return row


def travel_time_header(lon: float = -5.9573833, heading: float = 56.3) -> str:
    record = [" "] * 84
    put_field(record, 0, 12, f"{lon:12.7f}")
    put_field(record, 38, 43, f"{heading:5.1f}")
    return "".join(record)


class Wgs84Tests(unittest.TestCase):
    def test_direct_inverse_round_trip(self) -> None:
        for bearing, distance in ((0.0, 1.0), (90.0, 5_000.0), (225.0, 25_000.0)):
            with self.subTest(bearing=bearing, distance=distance):
                lon, lat = audit.direct_wgs84(
                    audit.AOI_LON,
                    audit.AOI_LAT,
                    bearing,
                    distance,
                )
                recovered = audit.inverse_wgs84(
                    audit.AOI_LON,
                    audit.AOI_LAT,
                    lon,
                    lat,
                )
                self.assertAlmostEqual(recovered, distance, places=4)


class FixedWidthParsingTests(unittest.TestCase):
    def test_malformed_records_fail_closed(self) -> None:
        header = bathymetry_header()
        with self.assertRaisesRegex(ValueError, "shorter than 90 columns"):
            audit.parse_header(header[:-1])

        malformed_longitude = "X" + header[1:]
        with self.assertRaisesRegex(ValueError, "Invalid longitude"):
            audit.parse_header(malformed_longitude)

        with self.assertRaisesRegex(ValueError, "exact 29-by-4 record"):
            audit.parse_values(beam_row(list(range(29)))[:-1])

    def test_synthetic_ping_parses_exact_beam_layout(self) -> None:
        forward_distances = list(range(10, 300, 10))
        forward_depths = list(range(101, 130))
        aft_distances = list(range(20, 600, 20))
        aft_depths = list(range(201, 230))
        lines = [
            "ERGNMESS",
            bathymetry_header(),
            beam_row(forward_distances),
            beam_row(forward_depths),
            beam_row(aft_distances),
            beam_row(aft_depths),
            "ERGNSLZT",
            travel_time_header(),
            "0",
            "0",
            "0",
        ]

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.mb21.gz"
            with gzip.open(path, "wt", encoding="ascii", newline="\n") as handle:
                handle.write("\n".join(lines) + "\n")
            pings = list(audit.ping_stream(path))

        self.assertEqual(len(pings), 1)
        ping = pings[0]
        self.assertEqual(ping.kind, "survey")
        self.assertEqual(ping.time, datetime(2001, 7, 13, 20, 14, 17, tzinfo=timezone.utc))
        self.assertAlmostEqual(ping.lon, -5.9573833)
        self.assertAlmostEqual(ping.lat, 35.9166667)
        self.assertAlmostEqual(ping.heading, 56.3)
        self.assertEqual(ping.depth_scale, 1.0)
        self.assertEqual(len(ping.beams), 59)

        expected = {
            0: (229.0, -580.0),
            28: (201.0, -20.0),
            29: (100.0, 0.0),
            30: (101.0, 10.0),
            58: (129.0, 290.0),
        }
        for index, (depth, across) in expected.items():
            with self.subTest(beam=index):
                beam = ping.beams[index]
                self.assertEqual(beam.index, index)
                self.assertEqual(beam.depth_m, depth)
                self.assertEqual(beam.across_m, across)

        center = ping.beams[29]
        self.assertAlmostEqual(center.lon, ping.lon)
        self.assertAlmostEqual(center.lat, ping.lat)

        expected_lon, expected_lat = audit.direct_wgs84(
            ping.lon,
            ping.lat,
            ping.heading + 90.0,
            ping.beams[30].across_m,
        )
        self.assertAlmostEqual(ping.beams[30].lon, expected_lon, places=10)
        self.assertAlmostEqual(ping.beams[30].lat, expected_lat, places=10)
        self.assertAlmostEqual(
            ping.beams[30].aoi_distance_m,
            audit.inverse_wgs84(audit.AOI_LON, audit.AOI_LAT, expected_lon, expected_lat),
            places=6,
        )


class SummitGeometryContractTests(unittest.TestCase):
    def valid_geometry(self) -> dict[str, object]:
        return {
            "result": {
                "nominalMarkedHigh": {"lon": -5.98058, "lat": 35.90786},
                "nominalDigitizationToleranceM": 500,
                "robustCoverageEnvelopeM": 1000,
            }
        }

    def test_hash_drift_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "summit.json"
            path.write_text(json.dumps(self.valid_geometry()), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "hash drift"):
                audit.load_summit_geometry(path)

    def test_invalid_envelope_fails_at_load_boundary(self) -> None:
        geometry = self.valid_geometry()
        geometry["result"]["robustCoverageEnvelopeM"] = 400
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "summit.json"
            path.write_text(json.dumps(geometry), encoding="utf-8")
            with patch.object(audit, "digest", return_value=audit.SUMMIT_GEOMETRY_SHA256):
                with self.assertRaisesRegex(ValueError, "envelopes are invalid"):
                    audit.load_summit_geometry(path)

    def test_valid_geometry_is_accepted(self) -> None:
        geometry = self.valid_geometry()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "summit.json"
            path.write_text(json.dumps(geometry), encoding="utf-8")
            with patch.object(audit, "digest", return_value=audit.SUMMIT_GEOMETRY_SHA256):
                self.assertEqual(audit.load_summit_geometry(path), geometry)


if __name__ == "__main__":
    unittest.main()
