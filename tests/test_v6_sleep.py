"""S2 unit checks. No ISRUC data or network access required."""
import unittest

import numpy as np

from scripts.experiments import v6_sleep as s
from scripts.experiments import v6_sleep_controls as c
from scripts.experiments import v6_sleep_measure as m


class SleepTest(unittest.TestCase):
    def test_grid_parity(self):
        rng = np.random.default_rng(1138)
        x = np.array([c.record(rng, m.DB, family) for family in c.FAMILIES for _ in range(10)])
        reference = m.grid.indicators(x)
        measured = m.measure(x, m.DB)
        np.testing.assert_allclose(measured["mi"], reference["mi"][:, 0], rtol=1e-12)
        np.testing.assert_array_equal(measured["cycles"], reference["cycles"][:, 0])
        np.testing.assert_array_equal(measured["row"], m.grid.assign(reference)[:, 0])
        np.testing.assert_array_equal(measured["mi"], m.measure(x, m.DB, gate_only=True)["mi"])

    def test_coverage_and_degenerate_signals(self):
        for p in m.PROTOCOLS:
            n = 6000 if p == m.FULL else 1000
            x = np.zeros((2, n))
            self.assertTrue(np.isnan(m.measure(x, p)["mi"]).all())
            x[0, 0] = np.nan
            with self.assertRaises(ValueError):
                m.measure(x, p)
        # Exactly six or more well-separated sigma maxima required.
        amp = np.zeros(6000)
        amp[300:1800:300] = 1
        phase = np.zeros(6000)
        self.assertTrue(np.isnan(m.packet(phase, amp)))
        amp[3000] = 1
        self.assertEqual(m.packet(phase, amp), 1)
        phase[3000] = np.pi
        self.assertAlmostEqual(m.packet(phase, amp), 2/3)

    def test_packets(self):
        z = dict(mi=np.array([1, .5, 1, 1, 1]), r=np.array([.8, .9, .9, np.nan, .7]),
                 s=np.array([1.25, 2., 1.5, 1.9, 1.5]), cycles=np.array([8, 8, 7, 8, 8]))
        np.testing.assert_array_equal(c.packet_hits(z, 1., .8, 1.25), [1, 0, 0, 0, 0])
        data = {f: z for f in c.FAMILIES}
        # Of the 9 x 6 pairs, 6 x 2 accept row 0, another 4 accept row 4.
        self.assertEqual(c.calibrate(data, 1.), {"r": .95, "s": 3., "feasible": 54 - 12 - 4})

    def test_subject_aggregation(self):
        z = dict(mi=np.array([.1, .1, .1, .4]), row=np.array([0, 0, 1, 0]),
                 cycles=np.array([3, 4, 5, 8]))
        # Two subjects with different numbers of epochs. Eight others have no W.
        record, _ = s.summarize_stage(z, np.zeros(4), "W", np.array([0, 0, 0, 1]),
                                      m.DB, .2, {})
        self.assertEqual(record["counts"]["hits"], 1)
        self.assertEqual(record["subjects"]["hit_rate"]["mean"], .5)
        self.assertEqual(record["pooled"]["hit_rate"], .25)
        self.assertEqual(record["subjects"]["occupancy"]["n"], 1)
        self.assertEqual(record["subjects"]["cycles_ok"]["n"], 2)
        self.assertEqual(m.SUBJECT_LENGTHS.sum(), 8700)

    def test_statistics(self):
        self.assertEqual(s.sign_test(np.ones(10)), 2/1024)
        self.assertEqual(s.sign_test(np.zeros(10)), 1.)
        self.assertEqual(s.sign_test(np.array([-1, 1, -1, 1])), 1.)
        np.testing.assert_allclose(s.holm([.015, .02]), [.03, .03])
        np.testing.assert_allclose(s.holm([.3, .04]), [.3, .08])
        self.assertIsNone(s.describe([])["mean"])
        self.assertEqual(s.describe(np.ones(10))["ci95"], [1., 1.])


if __name__ == "__main__":
    unittest.main()
