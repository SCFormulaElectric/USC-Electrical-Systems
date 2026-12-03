import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import bspd_analysis as an  # noqa: E402


class Verdicts(unittest.TestCase):
    def test_limits(self):
        self.assertEqual(an.verdict(5.0, 4.0, 6.0), an.PASS)
        self.assertEqual(an.verdict(7.0, 4.0, 6.0), an.FAIL)
        self.assertEqual(an.verdict(7.0, 4.0, 6.0, soft=True), an.REVIEW)
        self.assertEqual(an.verdict(None, 4.0, 6.0), an.FAIL)
        self.assertEqual(an.verdict(3.0), an.INFO)

    def test_open_circuit_reading_meets_lower_bound(self):
        self.assertEqual(an.verdict(math.inf, 100000, None), an.PASS)
        self.assertEqual(an.verdict(math.nan, 100000, None), an.FAIL)

    def test_exit_code(self):
        self.assertEqual(an.exit_code([an.PASS, an.INFO]), 0)
        self.assertEqual(an.exit_code([an.PASS, an.REVIEW]), 2)
        self.assertEqual(an.exit_code([an.SKIP]), 2)
        self.assertEqual(an.exit_code([an.REVIEW, an.FAIL]), 1)


class Waveforms(unittest.TestCase):
    def test_crossing_interpolates(self):
        t = an.crossings([0.0, 2.0, 4.0], 1e-3, -1e-3, 3.0, "rise")
        self.assertAlmostEqual(t[0], 0.5e-3)
        self.assertEqual(an.crossings([0.0, 2.0, 4.0], 1e-3, 0, 3.0, "fall"), [])

    def test_trip_latency(self):
        out = [9.0] * 370 + [0.0] * 30   # trigger at sample 100, output falls between samples 369 and 370
        lat = an.edge_delay(out, 1e-3, -0.1, 4.0, "fall", 0.0)
        self.assertAlmostEqual(lat, 0.269 + 5 / 9 * 1e-3)

    def test_rise_time(self):
        ramp = [0.0] * 10 + [i * 1.0 for i in range(11)] + [10.0] * 10
        self.assertAlmostEqual(an.rise_fall_time(ramp, 1e-6, 0.0, 0.0, 10.0, "rise"), 8e-6)

    def test_high_while_below(self):
        vin = [6, 8, 10, 12, 10, 8]
        out = [0, 0, 9, 9, 9, 0]
        self.assertEqual(an.high_while_below(vin, out, 10.7, 4.0), (2, 10))

    def test_low_coverage(self):
        self.assertEqual(an.low_coverage([0, 1, 1, 1, 0], [9, 0, 0, 9, 9], 4.0), 2 / 3)
        self.assertIsNone(an.low_coverage([0, 0], [9, 9], 4.0))


class Search(unittest.TestCase):
    def test_bisect_finds_timer_edge(self):
        lo, hi = an.bisect_edge(lambda w: w >= 0.2704, 0.15, 0.45, 0.001)
        self.assertTrue(lo < 0.2704 <= hi)
        self.assertLessEqual(hi - lo, 0.001)

    def test_bisect_needs_a_change(self):
        self.assertIsNone(an.bisect_edge(lambda w: True, 0.15, 0.45, 0.001))

    def test_frange_both_directions(self):
        self.assertEqual(an.frange(12.0, 11.9, 0.02), [12.0, 11.98, 11.96, 11.94, 11.92, 11.9])
        self.assertEqual(an.frange(1.0, 1.04, 0.02), [1.0, 1.02, 1.04])

    def test_scaled_by_reference(self):
        for got, want in zip(an.scaled([1.0, 0.9, 1.1], 5.05), [1.01, 0.909, 1.111]):
            self.assertAlmostEqual(got, want)
        self.assertEqual(an.scaled([1.0, 0.9, 1.1], None), [1.0, 0.9, 1.1])


if __name__ == "__main__":
    unittest.main()
