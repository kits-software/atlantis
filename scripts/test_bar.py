import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import bar_check as b
import bar_map as m
import source_archive as a


class TestArchive(unittest.TestCase):
    def test_selected_index(self):
        index = a.read_index()
        subset = a.choose(index, ["bar"])
        self.assertIn("bar/cruise.pdf", subset)
        self.assertTrue(all(k.startswith("bar/") for k in subset))
        self.assertEqual(len(a.choose(index, ["bar/cruise.pdf"])), 1)
        with self.assertRaises(ValueError):
            a.choose(index, ["../other"])

    def test_unsafe_index_and_collision(self):
        with TemporaryDirectory() as t:
            root = Path(t)
            p = root/"files.json"
            bad = {"version":1,"collection":"open-data","algorithm":"sha256",
                   "files":[["foo/../secret",1,"a"*64]]}
            p.write_text(json.dumps(bad))
            with self.assertRaises(ValueError):
                a.read_index(p)
            (root/"link").symlink_to(root)
            with self.assertRaises(ValueError):
                a.check_path(root, "link/x")
            with patch.object(a.subprocess, "run") as call:
                with self.assertRaises(ValueError):
                    a.fetch({"files.json": (1,"b"*64)}, root)
                call.assert_not_called()


class TestBar(unittest.TestCase):
    def test_control_residuals(self):
        data = b.build()
        self.assertEqual(b.encode(data)+"\n", b.OUT.read_text())
        self.assertLess(data["modernMaxResidualM"], 4)
        for series in data["alignments"].values():
            self.assertTrue(100 < series["omittedMissM"] < 120)
            gates = list(series["gates"].values())
            d = [g["crossM"] for g in gates]
            self.assertEqual(d, sorted(d))
            self.assertGreater(d[-1], 1000)
            self.assertLess(d[0], 210)
            z = gates[-1]["oldGrid"]["positiveDownCentreAndMedian3"]
            self.assertLess(z["mean"][0], 0)
            self.assertGreater(z["mean_2018"][0], 4)
        self.assertEqual(data["alignments"]["bon"]["gates"]["G4"]["oldGrid"]["coarseAndFineSource"],
                         ["GEBCO2024", None])

    def test_bad_geometry_rejected(self):
        meta = b.read_inputs()
        meta["chart"]["lampDots"]["bon"] = [0,0]
        with self.assertRaises(ValueError):
            b.transform(meta["chart"], "bon")
        with self.assertRaises(ValueError):
            b.coverage("g4", [130, 55], meta)

    def test_map(self):
        m.check_maps(m.features(), dest=m.DEST, points=15, areas=3)
        rows = json.loads((m.PLATE/"window.json").read_bytes())["annotations"]
        rows[-1]["points"][1] = [1180, 267]
        with self.assertRaises(ValueError):
            m.check_pixels(b.read_inputs()["chart"], b.build(), rows)


if __name__ == "__main__":
    unittest.main()
