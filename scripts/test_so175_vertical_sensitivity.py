import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import audit_so175_vertical_sensitivity as audit


class NcdumpBoundaryTests(unittest.TestCase):
    def test_packed_values_and_fill_tokens_parse(self) -> None:
        output = "netcdf fixture { data:\n res = -7, _, 12 ;\n}"
        self.assertEqual(audit.parse_ncdump_values(output, "res"), [-7.0, None, 12.0])

    def test_missing_variable_fails_closed(self) -> None:
        with self.assertRaisesRegex(ValueError, "did not expose"):
            audit.parse_ncdump_values("netcdf fixture {}", "res")

    def test_hamsom_byte_drift_fails_before_decode(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "wrong.nc"
            path.write_bytes(b"not a NetCDF file")
            with self.assertRaisesRegex(ValueError, "bytes drift"):
                audit.load_hamsom(path, -5.98, 35.91)

    def test_tarifa_catalogue_silence_is_route_bounded(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            year = root / "year.xml"
            month = root / "month.xml"
            das = root / "dataset.das"
            year.write_text('<catalogRef xlink:title="01"/>', encoding="utf-8")
            month.write_text('<dataset name="MIR2Z_Tarifa_Tari_3540_20030101.nc4"/>', encoding="utf-8")
            das.write_text(
                'String time_coverage_start "2003-01-01T00:00:00Z";\n'
                'String time_coverage_end "2003-01-01T23:59:59.500000Z";\n'
                'String sea_level_datum "Harbour Local Datum";\n'
                'String long_name "Observed sea level";\n',
                encoding="utf-8",
            )
            hashes = iter(
                (
                    audit.TARIFA_YEAR_CATALOG_SHA256,
                    audit.TARIFA_MONTH_CATALOG_SHA256,
                    audit.TARIFA_DATASET_DAS_SHA256,
                )
            )
            with patch.object(audit, "digest", side_effect=lambda _: next(hashes)):
                result = audit.load_tarifa_availability(year, month, das)
        self.assertEqual(result["public2003MonthEntries"], ["01"])
        self.assertFalse(result["december15ObservedRecordFound"])
        self.assertIn("current-public-route", result["claimBoundary"])


class MorphologyControlTests(unittest.TestCase):
    def coordinates(self) -> tuple[tuple[float, ...], tuple[float, ...]]:
        return (
            tuple(-6.01 + index * 0.001 for index in range(7)),
            tuple(35.90 + index * 0.001 for index in range(7)),
        )

    def test_isolated_spike_fails_every_shape_control(self) -> None:
        x, y = self.coordinates()
        neighborhood = {(i, j): -70.0 for i in range(1, 6) for j in range(1, 6)}
        neighborhood[(3, 3)] = -57.0
        result = audit.summarize_threshold(x, y, neighborhood, neighborhood, -60.0, 0.0)
        self.assertEqual(result["rawThreshold"]["nodeCount"], 1)
        self.assertEqual(result["minimumTwoCellComponent"]["nodeCount"], 0)
        self.assertEqual(result["fullThreeByThreeMedian"]["nodeCount"], 0)
        self.assertEqual(result["fullThreeByThreeCore"]["nodeCount"], 0)

    def test_three_by_three_plateau_has_one_complete_core(self) -> None:
        x, y = self.coordinates()
        neighborhood = {(i, j): -70.0 for i in range(1, 6) for j in range(1, 6)}
        for i in range(2, 5):
            for j in range(2, 5):
                neighborhood[(i, j)] = -64.0
        result = audit.summarize_threshold(x, y, neighborhood, neighborhood, -65.0, 0.0)
        self.assertEqual(result["rawThreshold"]["nodeCount"], 9)
        self.assertEqual(result["minimumFourCellComponent"]["nodeCount"], 9)
        self.assertEqual(result["fullThreeByThreeMedian"]["nodeCount"], 5)
        self.assertEqual(result["fullThreeByThreeCore"]["nodeCount"], 1)

    def test_positive_uniform_offset_makes_elevations_shallower(self) -> None:
        x, y = self.coordinates()
        neighborhood = {(i, j): -70.0 for i in range(1, 6) for j in range(1, 6)}
        neighborhood[(3, 3)] = -62.0
        baseline = audit.summarize_threshold(x, y, neighborhood, neighborhood, -60.0, 0.0)
        shifted = audit.summarize_threshold(x, y, neighborhood, neighborhood, -60.0, 2.0)
        self.assertEqual(baseline["rawThreshold"]["nodeCount"], 0)
        self.assertEqual(shifted["rawThreshold"]["nodeCount"], 1)

    def test_compact_matrix_preserves_declared_row_order(self) -> None:
        rows = [
            {
                "rawThreshold": {"nodeCount": 1, "componentCount8Neighbor": 1, "componentCount4Neighbor": 1},
                "minimumTwoCellComponent": {"nodeCount": 0},
                "minimumFourCellComponent": {"nodeCount": 0},
                "fullThreeByThreeMedian": {"nodeCount": 0},
                "fullThreeByThreeCore": {"nodeCount": 0},
            },
            {
                "rawThreshold": {"nodeCount": 4, "componentCount8Neighbor": 2, "componentCount4Neighbor": 3},
                "minimumTwoCellComponent": {"nodeCount": 3},
                "minimumFourCellComponent": {"nodeCount": 0},
                "fullThreeByThreeMedian": {"nodeCount": 2},
                "fullThreeByThreeCore": {"nodeCount": 1},
            },
        ]
        result = audit.compact_offset_matrix(rows)
        self.assertEqual(result["rawNodeCount"], [1, 4])
        self.assertEqual(result["fullThreeByThreeCoreNodeCount"], [0, 1])


if __name__ == "__main__":
    unittest.main()
