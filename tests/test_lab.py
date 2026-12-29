import unittest
import lab as l


class TimelineTests(unittest.TestCase):
    def test_packet_roundtrip(self):
        packets = list(l.decode(l.PCAP))
        self.assertEqual(len(packets), 20)
        self.assertEqual(packets[0], (l.BASE + 9, "portal"))

    def test_truncated(self):
        for data in (b"", l.PCAP[:-1], l.PCAP[:30]):
            with self.assertRaises(ValueError):
                list(l.decode(data))

    def test_sample_lengths(self):
        for mode in ["Blackout", "Random loss"]:
            for seed in range(30):
                rows = l.collect(l.evidence(), 0.3, mode, seed)
                self.assertEqual(len(rows), 48)
                self.assertEqual(len(l.reconstruct(rows, l.ANCHORS)), 42)

    def test_offset_outlier(self):
        result = l.reconstruct(l.evidence(), l.ANCHORS)
        self.assertEqual([e["estimated"] for e in result], [x[0] for x in l.TRUTH])

    def test_half_events_is_less_than_quarter_pairs(self):
        t = l.reconstruct(l.evidence()[:30], l.ANCHORS)
        self.assertEqual(l.metrics(t), (1, 435 / 1770))

    def test_missing_order(self):
        self.assertIsNone(l.metrics([]))

    def test_conflicting_records(self):
        e = l.evidence()[0]
        with self.assertRaises(ValueError):
            l.reconstruct([e, dict(e, detail="different")], l.ANCHORS)

    def test_drift_not_corrected(self):
        events = l.evidence()
        events[0]["recorded"] += 20
        self.assertLess(l.metrics(l.reconstruct(events, l.ANCHORS))[0], 1)

    def test_missing_session_structure(self):
        rows = l.experiment()["rows"]
        self.assertEqual(rows[3][5], rows[7][5])
        self.assertLess(
            float(rows[3][6].split("/")[0]), float(rows[7][6].split("/")[0])
        )
