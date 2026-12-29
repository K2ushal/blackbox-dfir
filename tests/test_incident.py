import unittest
from incident import collect, analyse, reconcile


class Incident(unittest.TestCase):
    def setUp(self):
        self.e = collect()

    def test_reversal(self):
        self.assertEqual(analyse(reversed(self.e)), analyse(self.e))

    def test_rollback(self):
        self.assertIn("ROLLBACK", [x["event"] for x in self.e if x["job"] == "C"])
        self.assertEqual(analyse(self.e)["C"], "File without committed row")

    def test_commit(self):
        self.assertEqual(analyse(self.e)["D"], "Committed row without file")

    def test_mask(self):
        self.assertEqual(
            set(analyse(e for e in self.e if e["source"] != "file inventory").values()),
            {"Inconclusive"},
        )

    def test_conflict(self):
        self.e.append({"source": "file inventory", "job": "A", "event": "file absent"})
        self.assertEqual(analyse(self.e)["A"], "Inconclusive")

    def test_replay(self):
        r = reconcile()
        self.assertTrue(r["held"])
        self.assertEqual((r["second"], r["ready"]), ([], ["A"]))
