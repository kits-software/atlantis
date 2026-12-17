import json
import unittest

import numpy as np

import delta_evidence as e
import poseidon as p


class DeltaTests(unittest.TestCase):
    def test_palimpsest(self):
        result = e.build()
        self.assertEqual(e.encode(result)+"\n", e.OUT.read_text())
        self.assertEqual(result["labelOverlapMultiset"]["rectoPalWithVersoPal"], 347)
        self.assertEqual(result["translation"][-1]["alphabeticLines"], 258)
        probe = result["literalLineProbes"]["versoPal"]
        self.assertEqual(probe["squareContentMasked"]["לימא"], 31)
        self.assertEqual(probe["excludingBracketBearingLines"]["לימא"], 0)

    def test_do_not_silently_complete_word(self):
        row = e.aramaic([("1", "ל[י]מא"), ("2", "לימא ⸢ז⸣ [...")])
        self.assertEqual(row["includingSquareBrackets"]["לימא"], 2)
        self.assertEqual(row["squareContentMasked"]["לימא"], 1)

    def test_chord_not_just_fixes(self):
        frame = np.array([[0,0],[1,0],[1,1],[0,1],[0,0]], dtype=float)
        self.assertEqual(p.separation(np.array([[-1,.5],[2,.5]]), frame)[0],0)
        self.assertEqual(p.separation(np.array([[-1,2.],[2,2.]]), frame)[0],1)

    def test_track_controls(self):
        doc, _ = p.replay(e.inputs())
        self.assertEqual(doc, json.loads(p.OUT.read_bytes()))
        self.assertEqual(doc["casts"]["over500m"], {"05-4":77832.3})
        self.assertEqual(doc["casts"]["withinGuadalquivir"],30)
        self.assertEqual(doc["toWindowM"],12359.9)
        self.assertEqual(doc["recordingAtBar"],"unknown")
