import json
import math
import unittest
from collections import Counter
from unittest.mock import patch

import numpy as np

import cardales_matched as matched
from hinojos_relief import Surface


def dfs_components(mask, connectivity):
    remaining = set(zip(*mask.nonzero()))
    offsets = [(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1)
               if (dr or dc) and (connectivity == 8 or abs(dr) + abs(dc) == 1)]
    components = []
    while remaining:
        start = remaining.pop()
        component, todo = {start}, [start]
        while todo:
            row, col = todo.pop()
            for dr, dc in offsets:
                cell = (row + dr, col + dc)
                if cell in remaining:
                    remaining.remove(cell)
                    component.add(cell)
                    todo.append(cell)
        components.append(frozenset(component))
    return Counter(components)


def rectangle_cells(row, col, width, n):
    return [(row + k // width, col + k % width) for k in range(n)]


def center(layer, cells):
    row, col = np.array(cells).mean(axis=0)
    return layer.x0 + 5 * (col + 0.5), layer.y0 - 5 * (row + 0.5)


class TestCardalesMatched(unittest.TestCase):
    def test_runs_match_independent_cell_walk(self):
        def verify(mask, connectivity):
            groups = []
            for spans in matched.groups(mask, connectivity):
                cells = []
                for row, start, stop in spans:
                    self.assertTrue(0 <= row < mask.shape[0] and 0 <= start < stop <= mask.shape[1])
                    cells.extend((row, col) for col in range(start, stop))
                self.assertEqual(len(cells), len(set(cells)))
                groups.append(frozenset(cells))
            self.assertEqual(Counter(groups), dfs_components(mask, connectivity))

        for connectivity in (4, 8):
            for bits in range(1 << 9):
                mask = np.array([(bits >> cell) & 1 for cell in range(9)], dtype=bool).reshape(3, 3)
                with self.subTest(connectivity=connectivity, bits=bits):
                    verify(mask, connectivity)
            for shape in ((0, 4), (4, 0), (1, 7), (7, 1), (6, 8)):
                rng = np.random.default_rng(746)
                for _ in range(8):
                    verify((rng.random(shape[::-1]) < 0.5).T, connectivity)

    def test_runs_reject_unsupported_shape_type_and_connectivity(self):
        for data, n in ((np.ones((2, 2), dtype=bool), 6),
                        (np.ones((2, 2), dtype=int), 4),
                        (np.ones(2, dtype=bool), 4),
                        (np.ones((2, 2, 1), dtype=bool), 8)):
            with self.subTest(shape=data.shape, dtype=data.dtype, connectivity=n):
                with self.assertRaises(ValueError):
                    matched.groups(data, n)

    def test_selection_rejects_edges_outside_sizes_and_partial_screen(self):
        cfg = json.loads(matched.PROTOCOL.read_text())
        layer = Surface(np.ones((680, 780)), (500, 5, 0, 4000, 0, -5))
        cases = {
            "B": rectangle_cells(610, 640, 26, 674),
            "edge": rectangle_cells(0, 30, 20, 337),
            "rightEdge": rectangle_cells(100, 763, 17, 337),
            "tooSmall": rectangle_cells(100, 30, 14, 168),
            "widerMin": rectangle_cells(100, 70, 13, 169),
            "widerMax": rectangle_cells(100, 110, 53, 2696),
            "tooLarge": rectangle_cells(180, 30, 53, 2697),
            "noScreen": rectangle_cells(200, 140, 20, 337),
            "partialScreen": rectangle_cells(200, 200, 20, 337),
            "primaryMin": rectangle_cells(610, 603, 17, 337),
            "primaryMax": rectangle_cells(360, 20, 37, 1348),
            "marshExactly": rectangle_cells(120, 330, 20, 340),
            "marshBelow": rectangle_cells(120, 380, 20, 350),
            "ring": [(r, c) for r in range(580, 606) for c in range(700, 726)
                     if not (584 <= r < 602 and 704 <= c < 722)],
        }
        marsh = np.ones(layer.z.shape, dtype=bool)
        for cells in cases.values():
            layer.z[tuple(zip(*cells))] = 2
        marsh[tuple(zip(*cases["marshExactly"][:34]))] = False
        marsh[tuple(zip(*cases["marshBelow"][:36]))] = False
        kept = ("B", "widerMin", "widerMax", "primaryMin", "primaryMax", "marshExactly", "marshBelow", "ring")
        screened = (*kept, "noScreen", "partialScreen")
        centroid_values = {name: center(layer, cases[name]) for name in screened}
        complete = {name: index for index, name in enumerate(kept, start=1)}
        responses = {centroid_values[name]: {"validAngles": 18, "anglesAtThreshold": complete[name]}
                     for name in kept}
        responses[centroid_values["noScreen"]] = None
        responses[centroid_values["partialScreen"]] = {"validAngles": 17, "anglesAtThreshold": 17}
        locator = center(layer, [(611, 647)])
        plan = {"controls": {"sizeM2": [8425, 33700]}}

        def screen(surface, point, config):
            self.assertIs(surface, layer)
            self.assertIs(config, cfg)
            return responses[point]

        with patch.object(matched, "project", return_value=locator), patch.object(matched, "screen", side_effect=screen) as call:
            result = matched.run(cfg, plan, layer, marsh, 4)
        self.assertCountEqual([c.args[1] for c in call.call_args_list], centroid_values.values())
        self.assertEqual(result["selection"], {"allComponents": 14, "edgeCensored": 2,
                         "outsideWiderSizeBand": 2, "incompleteRotationCoverage": 2, "retainedWiderSize": 8})
        self.assertTrue(result["B"]["target"])
        self.assertEqual(result["B"]["areaM2"], 16850)
        self.assertEqual(result["B"]["passes"], complete["B"])
        self.assertEqual(result["B"]["shiftM"], round(math.dist(locator, centroid_values["B"]), 1))
        for key, counts in (("primary", [5, 4, 3]), ("wider", [7, 6, 5])):
            summary = result[key]
            self.assertEqual([summary[s]["n"] for s in ("allLand", "marsh", "marshExternal")], counts)
            self.assertEqual(summary["marsh"]["centroidOffHigh"], 1)
            self.assertEqual(summary["marshExternal"]["centroidOffHigh"], 0)
            rows = {r[0]: r[1:3] for r in summary["marshRows"]}
            for name in ("primaryMin", "primaryMax", "marshExactly", "ring"):
                self.assertEqual(rows[len(cases[name]) * 25], [int(name != "ring"), complete[name]])
            self.assertNotIn(len(cases["marshBelow"]) * 25, rows)
            for name in ("widerMin", "widerMax"):
                area = len(cases[name]) * 25
                if key == "wider":
                    self.assertEqual(rows[area], [1, complete[name]])
                else:
                    self.assertNotIn(area, rows)

    def test_published_component_must_be_containing_exact_size_and_marsh_matched(self):
        cfg = json.loads(matched.PROTOCOL.read_text())
        band = (8425, 33700)
        okay = rectangle_cells(30, 30, 26, 674)
        for n, missed, locator in ((674, 0, (29, 30)), (673, 0, (30, 30)), (674, 68, (30, 30))):
            with self.subTest(n=n, uncovered=missed, locator=locator):
                layer = Surface(np.ones((100, 100)), (0, 5, 0, 500, 0, -5))
                cells = okay[:n]
                layer.z[tuple(zip(*cells))] = 2
                marsh = np.ones(layer.z.shape, dtype=bool)
                if missed:
                    marsh[tuple(zip(*cells[:missed]))] = False
                score = {"validAngles": 18, "anglesAtThreshold": 10}
                with patch.object(matched, "project", return_value=center(layer, [locator])), \
                        patch.object(matched, "screen", return_value=score):
                    with self.assertRaises(ValueError):
                        matched.classify(layer, marsh, cfg, band, 4)

    def test_iou_counts_the_whole_object_even_where_it_extends_past_template(self):
        cfg = {"measurement": {"orientationDegreesFromGridEast": [0]}}
        cols = np.arange(101)
        rows = np.zeros_like(cols)
        score = matched.object_fit(rows, cols, (cols - 50) * 5, rows, cfg)
        rectangle = 47 * 29
        self.assertAlmostEqual(score[0], 47 / (101 + rectangle - 47))

    def test_frozen_inputs_and_replay(self):
        result = matched.build()
        self.assertTrue(result == json.loads(matched.OUTPUT.read_text()), "Replay drift")
        self.assertTrue(result == json.loads(matched.encode(result)), "JSON did not round-trip")
        self.assertEqual(result["sourceLocatorAngles"], 10)
        self.assertEqual(result["overlapUnequalCells"], 0)
        self.assertEqual(set(result["sensitivity"]), {"4", "8"})
        for n, expected in (("4", ((39, 2), (93, 11))), ("8", ((34, 3), (89, 15)))):
            with self.subTest(connectivity=n):
                branch = result["sensitivity"][n]
                target = branch["B"]
                self.assertEqual((target["areaM2"], target["passes"], target["shiftM"]), (16850, 10, 23.5))
                self.assertTrue(target["inHigh"])
                self.assertFalse(target["entirelyExternal"])
                selection = dict(branch["selection"])
                self.assertEqual(selection.pop("allComponents"), sum(selection.values()))
                self.assertEqual(selection["retainedWiderSize"], branch["wider"]["allLand"]["n"] + 1)
                self.assertLessEqual(branch["primary"]["allLand"]["n"], branch["wider"]["allLand"]["n"])
                for key, (count, off_high) in zip(("primary", "wider"), expected, strict=True):
                    summary = branch[key]
                    marsh = summary["marsh"]
                    rows = summary["marshRows"]
                    external = [row for row in rows if row[1]]
                    self.assertEqual(len(rows), count)
                    self.assertEqual(marsh["n"], count)
                    self.assertEqual(marsh["centroidOffHigh"], off_high)
                    self.assertLessEqual(count, summary["allLand"]["n"])
                    self.assertEqual(summary["passHistogram"], dict(Counter(str(row[2]) for row in rows)))
                    for stats, subset in ((marsh, rows), (summary["marshExternal"], external)):
                        self.assertEqual(stats["n"], len(subset))
                        passes = [row[2] for row in subset]
                        self.assertEqual(stats["anyPass"], sum(x > 0 for x in passes))
                        self.assertEqual(stats["anglesAtLeastB"], sum(x >= target["passes"] for x in passes))
                        self.assertEqual(stats["bestAngleCount"], max(passes))


if __name__ == "__main__":
    unittest.main()
