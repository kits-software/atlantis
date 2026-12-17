import json
import unittest

import numpy as np

import cardales_flood as flood
from hinojos_relief import Surface, transform


BOUNDS = (0, 0, 1230, 1230)
GT = (0, 30, 0, 1230, 0, -30)


class TestCardalesFlood(unittest.TestCase):
    def test_native_grid_contract(self):
        flood.validate_grid(GT, 2, (41, 41), BOUNDS)
        approximate = (4, 29.99, 0, 1227, 0, -29.99)
        flood.validate_grid(approximate, 1, (41, 41), BOUNDS)
        for gt, version, shape, reason in (
            (approximate, 2, (41, 41), "spacing"),
            (GT, 2, (41, 42), "41 x 41"),
            ((0, 30, 1, 1230, 0, -30), 2, (41, 41), "north-up"),
            ((30, 30, 0, 1230, 0, -30), 1, (41, 41), "planned window"),
        ):
            with self.subTest(gt=gt, shape=shape), self.assertRaisesRegex(ValueError, reason):
                flood.validate_grid(gt, version, shape, BOUNDS)

    def test_bound_tiff_encoding_crs_and_hash(self):
        bounds = json.loads(flood.PROTOCOL.read_text())["inputs"]["hydroTargetWindow32629"]
        manifest = json.loads(flood.INPUTS.read_text())
        row = next(r for r in manifest["hydro"] if r["file"] == "hydro-v2-2024.tif")
        masked, gt = flood.load_hydro(row, bounds)
        self.assertEqual(gt, (bounds[0], 30, 0, bounds[3], 0, -30))
        self.assertEqual(masked.shape, (41, 41))
        with self.assertRaisesRegex(ValueError, "CRS"):
            flood.load_hydro({**row, "version": 1}, bounds)
        with self.assertRaisesRegex(ValueError, "Changed input"):
            flood.load_hydro({**row, "sha256": "0" * 64}, bounds)

    def test_mask_retains_valid_zero_not_missing_zero(self):
        values = np.array([0, 0, -32768, -1, 5, 367, np.nan, np.inf])
        mask = np.array([0, 255, 255, 255, 255, 255, 255, 255])
        result = flood.masked_hydro(values, mask)
        np.testing.assert_equal(result, [np.nan, 0, np.nan, np.nan, 5, np.nan, np.nan, np.nan])

    def test_terrain_disk_is_around_locator_and_exact_one_metre(self):
        z = np.ones((100, 100))
        z[49, 50:53] = [2, 1.1, 2]
        surface = Surface(z, (-250, 5, 0, 250, 0, -5))
        labels = flood.terrain_labels(surface, (2.5, 2.5), {(49, 50)})
        np.testing.assert_equal(labels[49, 50:54], [1, 0, 0, 2])
        np.testing.assert_equal(labels[49, 90:92], [2, 0])
        surface.z[49, 90] = np.nan
        with self.assertRaisesRegex(ValueError, "Missing terrain"):
            flood.terrain_labels(surface, (2.5, 2.5), {(49, 50)})

    def test_shifts_use_one_half_cell_along_each_native_axis(self):
        surface = Surface(np.ones((100, 100)), (-50, 5, 0, 50, 0, -5))
        labels = np.arange(10000).reshape(surface.z.shape)
        gt = (0, 30, 0, 30, 0, -30)
        groups = flood.assign_cells(surface, labels, gt, (1, 1), transform(25830, 25830))
        self.assertEqual({name: data.item() for name, data in groups.items()},
                         {"center": 713, "east": 716, "west": 710, "north": 413, "south": 1013})

    def test_exact_eligibility_cutoffs_and_tails(self):
        groups = np.repeat([1, 2], [10, 50])
        data = np.zeros(60)
        data[:2] = data[10:20] = np.nan
        at_cutoffs = flood.measure(data, groups)
        self.assertTrue(at_cutoffs["eligible"])
        self.assertEqual(at_cutoffs["sign"], "tie")
        self.assertEqual(at_cutoffs["interior"]["zero"], 8)
        self.assertEqual(at_cutoffs["exterior"]["zero"], 40)

        data[20:60] = np.arange(40)
        positive = flood.measure(data, groups)
        self.assertEqual(positive["exteriorMinusInterior"], 19.5)
        self.assertEqual(positive["exterior"]["q10"], 3.9)
        self.assertEqual(positive["exterior"]["q90"], 35.1)

        below_fraction = flood.measure(np.append(data, np.nan), np.append(groups, 2))
        self.assertEqual(below_fraction["failures"], ["exteriorBelow80Percent"])
        self.assertIsNone(below_fraction["exteriorMinusInterior"])
        self.assertEqual(below_fraction["exterior"]["median"], 19.5)

        below_absolute = flood.measure(np.zeros(47), np.repeat([1, 2], [7, 40]))
        self.assertEqual(below_absolute["failures"], ["interiorFewerThan8"])
        self.assertIsNone(below_absolute["sign"])

    def test_same_season_pairs_include_ties_and_missing(self):
        def cycle(v, year, deltas):
            return {"start": year, "version": v, "byShift": {
                k: {"exteriorMinusInterior": x} for k, x in zip(flood.SHIFTS, deltas, strict=True)}}

        pairs = flood.same_season([
            cycle(2, 2024, [1]*5), cycle(1, 2019, [-4, 0, None, 2, -3]), cycle(2, 2019, [6, 0, 1, 0, -4]),
        ])
        self.assertEqual([p["start"] for p in pairs], [2019])
        shifts = pairs[0]["byShift"]
        self.assertEqual(shifts["center"]["v2MinusV1"], 10)
        self.assertFalse(shifts["center"]["sameSign"])
        self.assertEqual(shifts["east"]["changeSign"], "tie")
        self.assertTrue(shifts["east"]["sameSign"])
        self.assertIsNone(shifts["west"]["v2MinusV1"])
        self.assertIsNone(shifts["west"]["sameSign"])
        self.assertFalse(shifts["north"]["sameSign"])
        self.assertTrue(shifts["south"]["sameSign"])
        counts = flood.summarize([r["v2MinusV1"] for r in shifts.values()])
        self.assertEqual(counts["signCounts"], {"positive": 1, "tie": 1, "negative": 2})
        self.assertEqual(counts["ineligible"], 1)

    def test_manifest_binds_file_to_version_cycle_and_window(self):
        row = {"version": 2, "start": 2024, "sha256": "1" * 64, "file": "hydro-v2-2024.tif",
               "url": "https://geoserver.icts-donana.es/geoserver/hidroperiodov2/wcs?service=WCS&version=2.0.1"
                      "&request=GetCoverage&coverageId=hidroperiodov2__hidroperiodo_2024_2025"
                      "&subset=E(0,1230)&subset=N(0,1230)&format=image/tiff"}
        self.assertEqual(flood.manifest_sources([row], [2024], BOUNDS), {(2, 2024): row})
        for rows, reason in (([row, row], "duplicate"), ([], "Missing planned"),
                             ([{**row, "file": "../hydro-v2-2024.tif"}], "filename"),
                             ([{**row, "url": row["url"].replace("2024_2025", "2025_2026")}], "coverage request")):
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, reason):
                flood.manifest_sources(rows, [2024], BOUNDS)

    def test_frozen_inputs_and_replay(self):
        result = flood.build()
        encoded = flood.OUT.read_text(encoding="utf-8")
        self.assertTrue(flood.encode(result) == encoded, "Replay drift")
        self.assertTrue(result == json.loads(encoded), "JSON did not round-trip")
        self.assertEqual(result["terrain"]["bComponentAreaM2"], 16850)
        self.assertEqual(len(result["cycles"]), 21)
        self.assertEqual(len(result["sameSeason"]), 10)
        for version, count in (("v1", 10), ("v2", 11)):
            for counts in result["series"][version]["byShift"].values():
                self.assertEqual(counts["attempted"], count)
                self.assertEqual(sum(counts["signCounts"].values()), counts["eligible"])
        self.assertEqual(result["series"]["v1"]["cyclesUnavailableInVersion"], [2024])
        self.assertTrue(all(result["cycles"][i]["version"] == 2 for i in range(11)))


if __name__ == "__main__":
    unittest.main()
