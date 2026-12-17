"""Checks for stale audits, accidental joins and safe index replacement."""
from contextlib import closing
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import expedition_db as index


class ExpeditionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dest = Path(temp.name) / "index.sqlite3"

    def test_records_and_provenance(self):
        index.rebuild(target=self.dest)
        with closing(index.open_index(self.dest)) as db:
            index.verify(db)
            self.assertGreaterEqual(index.stats(db)["claims"], 617)
            self.assertEqual(db.execute("""
                SELECT count(*) FROM origin_keys WHERE origin_key='Domingo-Rubio:VR-3'
                AND study IN ('atlantis-huelva-records','atlantis-port-crosscheck')
            """).fetchone(), (12,))
            self.assertEqual(db.execute("""
                SELECT audited_families,count(*) FROM claims JOIN evidence USING(study,claim_id)
                WHERE study='atlantis-huelva-records' AND claim_id='vr3-reuse' GROUP BY audited_families
            """).fetchall(), [(1, 4)])
            self.assertIn("unknown", db.execute("""
                SELECT state FROM claims WHERE study='atlantis-huelva-records' AND claim_id='vr3-assay'
            """).fetchone())
            self.assertTrue(list(index.find(db, "Hacienda")))
            self.assertEqual(db.execute("SELECT COUNT(*) FROM evidence").fetchone(),
                             db.execute("SELECT COUNT(*) FROM trace").fetchone())
            with patch.object(index, "checked_inputs", return_value=("stale", {})):
                with self.assertRaisesRegex(ValueError, "Stale index"):
                    index.verify(db)

    def test_bad_audit_keeps_previous_database(self):
        index.rebuild(target=self.dest)
        before = self.dest.read_bytes()
        digest, raw = index.checked_inputs(index.ROOT)
        path = "research/phase2/huelva-ledger.json"
        raw[path] = raw[path].replace(b"vr3-assay", b"unbound")
        with patch.object(index, "checked_inputs", return_value=(digest, raw)):
            with self.assertRaisesRegex(ValueError, "Unbound"):
                index.rebuild(target=self.dest)
        self.assertEqual(self.dest.read_bytes(), before)

    def test_rejects_an_unrelated_database(self):
        with closing(index.sqlite3.connect(self.dest)) as db:
            db.execute("CREATE TABLE unrelated(note)")
        with self.assertRaisesRegex(ValueError, "Not an expedition"):
            index.rebuild(target=self.dest)


if __name__ == "__main__":
    unittest.main()
