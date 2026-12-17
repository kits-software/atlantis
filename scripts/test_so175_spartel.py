import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import audit_so175_spartel as audit


def position_datagram(milliseconds: int, latitude: float = 35.9070, longitude: float = -5.9802, checksum_delta: int = 0) -> bytes:
    body = bytearray()
    body.extend(b"\x02P")
    body.extend(struct.pack(">HIIHHii", 120, 20031215, milliseconds, 19025, 102, round(latitude * 20_000_000), round(longitude * 10_000_000)))
    body.extend(b"\x00" * 20)
    body.extend(b"\x03")
    checksum = ((sum(body[1:-1]) & 0xFFFF) + checksum_delta) & 0xFFFF
    body.extend(struct.pack(">H", checksum))
    return struct.pack(">I", len(body)) + body


def depth_datagram() -> bytes:
    body = bytearray()
    body.extend(b"\x02D")
    body.extend(struct.pack(">HIIHHHHHBBBBH", 120, 20031215, 30_683_000, 3, 102, 9000, 15000, 773, 191, 1, 1, 1, 1000))
    body.extend(struct.pack(">HhhhHHBBbB", 8000, 0, 0, 9000, 0, 1000, 4, 1, -20, 1))
    body.extend(b"\x00\x03")
    body.extend(struct.pack(">H", sum(body[1:-1]) & 0xFFFF))
    return struct.pack(">I", len(body)) + body


def synthetic_payload(checksum_delta: int = 0) -> bytes:
    return position_datagram(30_682_000, checksum_delta=checksum_delta) + depth_datagram() + position_datagram(30_684_000)


class SummitContractTests(unittest.TestCase):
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
                audit.load_summit(path)

    def test_valid_geometry_is_accepted(self) -> None:
        geometry = self.valid_geometry()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "summit.json"
            path.write_text(json.dumps(geometry), encoding="utf-8")
            with patch.object(audit, "digest", return_value=audit.SUMMIT_GEOMETRY_SHA256):
                _, lon, lat, tolerance, envelope = audit.load_summit(path)
        self.assertAlmostEqual(lon, -5.98058)
        self.assertAlmostEqual(lat, 35.90786)
        self.assertEqual((tolerance, envelope), (500, 1000))


class KongsbergParsingTests(unittest.TestCase):
    def test_position_datagram_validates_and_parses(self) -> None:
        result = audit.parse_raw_payload(synthetic_payload(), -5.98058, 35.90786)
        self.assertEqual(result["positionCount"], 2)
        self.assertEqual(result["checksumFailures"], 0)
        self.assertEqual(result["datagramCounts"], {"D": 1, "P": 2})
        self.assertEqual(result["nearestPosition"]["model"], 120)
        self.assertEqual(result["soundingAudit"]["positiveDepthPositiveRangeSoundings"], 1)
        self.assertEqual(result["soundingAudit"]["nearestInterpolatedBeam"]["encodedWaterLineDepthM"], 87.73)

    def test_checksum_failure_fails_closed(self) -> None:
        with self.assertRaisesRegex(ValueError, "validation failed"):
            audit.parse_raw_payload(synthetic_payload(checksum_delta=1), -5.98058, 35.90786)


class GridContractTests(unittest.TestCase):
    def test_non_netcdf_payload_fails_closed(self) -> None:
        with self.assertRaisesRegex(ValueError, "not classic NetCDF"):
            audit.parse_netcdf(b"not-a-grid")

    def test_eight_neighbor_components_are_explicit(self) -> None:
        nodes = {(0, 0), (1, 1), (4, 4), (4, 5)}
        components = sorted((len(component) for component in audit.connected_components(nodes)), reverse=True)
        self.assertEqual(components, [2, 2])

    def test_range_hash_drift_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "wrong.bin"
            path.write_bytes(b"abc")
            with self.assertRaisesRegex(ValueError, "range bytes drift"):
                audit.load_range(path, (0, 2), "0" * 64)


if __name__ == "__main__":
    unittest.main()
