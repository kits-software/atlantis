from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from subprocess import CompletedProcess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import river_hydro as hydro


class InputTests(unittest.TestCase):
    def setUp(self):
        self.meta = json.loads(hydro.INPUTS.read_bytes())

    def test_published_locators(self):
        points, envelope = hydro.validate_inputs(self.meta)
        self.assertEqual(points, {
            "fakoSummit": (9.17, 4.203),
            "garoua": (13.4028, 9.2931),
            "lokoja": (6.7667, 7.8),
            "marxRepresentative": (10.5, 6.5),
            "menchum": (10.0277, 6.2914),
        })
        self.assertEqual(envelope, (8 + 58 / 60, 3 + 57 / 60, 9 + 24 / 60, 4 + 27 / 60))

    def test_invalid_input_register(self):
        mutations = (
            (("schemaVersion",), True),
            (("model", "distanceEpsg"), 4326),
            (("files", "06", "path"), "../af06.zip"),
            (("files", "08", "sha256"), "not-a-sha256"),
            (("locators", "garoua", "longitudeLatitude"), [True, 9.2931]),
            (("locators", "menchum", "longitudeLatitude"), [10.5, 6.5]),
            (("locators", "mountainEnvelope", "boundsWestSouthEastNorth"), [9.18, 3.95, 9.4, 4.45]),
        )
        for path, value in mutations:
            with self.subTest(path=path):
                edited = deepcopy(self.meta)
                parent = edited
                for part in path[:-1]:
                    parent = parent[part]
                parent[path[-1]] = value
                with self.assertRaises(ValueError):
                    hydro.validate_inputs(edited)

    def test_json_is_strict(self):
        for raw in (b'{"a": 1, "a": 2}', b'{"a": NaN}', b'{"a": Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                hydro.decode_json(raw)

    def test_missing_or_changed_file_fails(self):
        digest = sha256(b"original").hexdigest()
        with TemporaryDirectory() as work:
            source = Path(work) / "af06.zip"
            with self.assertRaises(FileNotFoundError):
                hydro.verify_file(source, digest)
            source.write_bytes(b"different")
            with self.assertRaisesRegex(ValueError, "source digest changed"):
                hydro.verify_file(source, digest)


def point_hits():
    outlet = 1_060_001_000
    rows = [dict(probe=key, basin=outlet + i + 1, main=outlet, sink=outlet, next_down=outlet,
                 endo=0, coast=0, interior=1) for i, key in enumerate(hydro.POINTS)]
    rows[0].update(main=outlet + 1, sink=outlet + 1, next_down=0, coast=1)
    return outlet, rows


def distance_rows():
    return [dict(probe=key, candidates=9, measured=9, terminals=1, named_outlet=1, distance_m=metres)
            for key, metres in zip(hydro.DISTANCES, (200_000, 165_000, 0, 0), strict=True)]


class ResultBoundaryTests(unittest.TestCase):
    def test_scalar_transport_refuses_geometry(self):
        raw = {"type": "FeatureCollection", "name": "SELECT", "features": [
            {"type": "Feature", "geometry": None, "properties": {"distance_m": 0}}
        ]}
        self.assertEqual(hydro.scalar_properties(json.dumps(raw)), [{"distance_m": 0}])
        raw["features"][0]["geometry"] = {"type": "Point", "coordinates": [0, 0]}
        with self.assertRaisesRegex(ValueError, "scalar GDAL results only"):
            hydro.scalar_properties(json.dumps(raw))

    def test_query_rejects_failure_or_warning(self):
        for code, stderr in ((1, b""), (0, b"GDAL issued a warning")):
            result = CompletedProcess(["ogr2ogr"], code, b"", stderr)
            with patch.object(hydro.subprocess, "run", return_value=result):
                with self.assertRaisesRegex(ValueError, "GDAL spatial query failed"):
                    hydro.query(Path("af06.zip"), "hybas_af_lev06_v1c", "SELECT")

    def test_basin_control_requires_unique_interior_hits(self):
        outlet, rows = point_hits()
        self.assertEqual(hydro.recover_open_basin(rows, "06")[0], outlet)
        with self.assertRaisesRegex(ValueError, "Missing probe"):
            hydro.recover_open_basin(rows[:-1], "06")
        with self.assertRaisesRegex(ValueError, "Duplicate or unexpected probe"):
            hydro.recover_open_basin(rows + [rows[0]], "06")
        rows[0]["interior"] = 0
        with self.assertRaisesRegex(ValueError, "strict-interior"):
            hydro.recover_open_basin(rows, "06")

    def test_basin_controls_refuse_disagreement_or_virtual_sinks(self):
        for name, value in (("main", 1_060_001_001), ("sink", 1_060_001_001), ("endo", 2)):
            with self.subTest(field=name):
                _, rows = point_hits()
                rows[1][name] = value
                with self.assertRaisesRegex(ValueError, "shared open basin"):
                    hydro.recover_open_basin(rows, "06")

    def test_distance_requires_complete_measurement_and_one_outlet(self):
        self.assertEqual(hydro.validated_distances(distance_rows())["mountainEnvelope"], 165_000)
        for name, value in (("measured", 8), ("terminals", 0), ("terminals", 2), ("named_outlet", 0),
                            ("distance_m", -1), ("distance_m", None), ("distance_m", float("inf"))):
            with self.subTest(field=name, value=value):
                rows = distance_rows()
                rows[0][name] = value
                with self.assertRaisesRegex(ValueError, "incomplete open-basin distance or outlet check"):
                    hydro.validated_distances(rows)

    def test_membership_and_distance_must_agree(self):
        points, envelope = hydro.validate_inputs(json.loads(hydro.INPUTS.read_bytes()))
        _, rows = point_hits()
        contrary = distance_rows()
        contrary[2]["distance_m"] = 100
        with patch.object(hydro, "query", side_effect=[rows, contrary]):
            with self.assertRaisesRegex(ValueError, "membership disagrees"):
                hydro.measure(Path("af06.zip"), "06", points, envelope)


class ReplayTests(unittest.TestCase):
    def test_output_replays_from_the_pinned_archives(self):
        report = hydro.build()
        self.assertEqual(hydro.encode(report).encode(), hydro.OUT.read_bytes())
        self.assertEqual(set(report["levels"]), {"06", "08"})
        for level, result in report["levels"].items():
            self.assertEqual(result["fakoSummit"], {
                "inOpenNigerBasin": False, "distanceToOpenNigerBasinKm": 201.3,
                "openTerminal": True, "lumpedCoastalUnit": level == "06",
            })
            self.assertEqual(result["mountainEnvelope"], {
                "intersectsOpenNigerBasin": False, "distanceToOpenNigerBasinKm": 165.2,
            })
            for key in ("marxRepresentative", "menchum"):
                self.assertEqual(result[key], {"inOpenNigerBasin": True, "distanceToOpenNigerBasinKm": 0.0})
            for key in ("garoua", "lokoja"):
                self.assertEqual(result[key], {"inOpenNigerBasin": True})


if __name__ == "__main__":
    unittest.main()
