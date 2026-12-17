import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import audit_spartel_summit_geometry as audit


class GeometryTests(unittest.TestCase):
    def test_nominal_high_is_distinct_from_prior_aoi_center(self) -> None:
        longitude, latitude, metres_per_pixel = audit.nominal_summit()
        self.assertAlmostEqual(longitude, -5.98058, places=5)
        self.assertAlmostEqual(latitude, 35.90786, places=5)
        self.assertAlmostEqual(metres_per_pixel, 8.81057, places=5)
        distance = audit.haversine_m(longitude, latitude, audit.PRIOR_AOI_LON, audit.PRIOR_AOI_LAT)
        self.assertGreater(distance, 1500)
        self.assertLess(distance, 1700)

    def test_hash_drift_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "wrong.pdf"
            path.write_bytes(b"not the source")
            with self.assertRaisesRegex(ValueError, "hash drift"):
                audit.build(path)

    def test_build_seals_two_distinct_envelopes(self) -> None:
        with patch.object(audit, "digest", return_value=audit.SOURCE_SHA256):
            result, geojson = audit.build(Path("unused.pdf"))
        self.assertFalse(result["result"]["priorResearchAoiCenterIsSummitProxy"])
        self.assertEqual(result["result"]["nominalDigitizationToleranceM"], 500.0)
        self.assertEqual(result["result"]["robustCoverageEnvelopeM"], 1000.0)
        roles = [feature["properties"]["role"] for feature in geojson["features"]]
        self.assertEqual(
            roles,
            [
                "published_52m_high_nominal",
                "nominal_digitization_tolerance",
                "robust_coverage_test_envelope",
                "prior_research_aoi_center",
            ],
        )


if __name__ == "__main__":
    unittest.main()
