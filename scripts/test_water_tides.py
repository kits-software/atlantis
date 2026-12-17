from importlib.util import find_spec
import json
from pathlib import Path
import unittest

PHASE = Path(__file__).resolve().parents[1]/"research/phase2"


class WaterTests(unittest.TestCase):
    def test_depth_not_wetness(self):
        data = json.loads((PHASE/"water-tides.json").read_bytes())
        for model in data["models"].values():
            rows = model["sillM"]
            for row in rows.values():
                fractions = [row[k]["pct"] for k in ["0.00 m", *data["tested"]]]
                self.assertEqual(fractions, sorted(fractions, reverse=True))
            self.assertGreater(rows["-0.50"]["0.00 m"]["pct"], 0)
            self.assertEqual(rows["-0.50"]["0.55 m"]["pct"], 0)
            self.assertGreater(rows["0.25"]["0.60 m"]["pct"], 27)
            self.assertEqual(rows["0.25"]["1.50 m"]["pct"], 0)
            self.assertGreater(rows["0.75"]["1.50 m"]["runsAtLeastHour"], 0)
            self.assertFalse(model["coarserSampling"]["hourFitChanges"])
        self.assertEqual(data["models"]["2200BP"]["sillM"]["0.50"]["1.50 m"]["minutesLongest"], 34)

    @unittest.skipUnless(find_spec("pypdf"), "Requires pypdf")
    def test_plot_and_sampling(self):
        from water_tides import compute, sample, windows
        self.assertEqual(compute(), json.loads((PHASE/"water-tides.json").read_bytes()))
        self.assertEqual(windows([1, 0, 1], 1, 30)["runsAtLeastHour"], 0)
        self.assertEqual(windows([1, 1, 0], 1, 30)["runsAtLeastHour"], 1)
        with self.assertRaises(ValueError):
            sample([200, 201], [0, 1], 1)


if __name__ == "__main__":
    unittest.main()
