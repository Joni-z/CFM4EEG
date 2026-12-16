"""Known values for the exploratory L1 centering decomposition."""
import unittest

import numpy as np

from scripts.experiments import centering_features as cf
from scripts.experiments import mechanism_indicators as mi


class CenteringTest(unittest.TestCase):
    def test_step_has_only_between_patch_component(self):
        amp = np.repeat([1., 3., 1., 3.], 50)[None, None]
        phase = np.repeat([-1j, 1j, -1j, 1j], 50)[None, None]
        local, _, direction, offset, between, _ = cf.decompose(amp, phase)
        np.testing.assert_allclose(local, 0.)
        np.testing.assert_allclose(between, 1j)
        shifted = cf.shuffle_direction(offset, direction, np.array([[0, 2, 1, 3]]))
        np.testing.assert_allclose(abs(shifted), abs(between))
        np.testing.assert_allclose(shifted.sum(), 0.)

    def test_zero_direction_and_plateaus(self):
        direction = np.array([[[0j, .4j, -.5j, 0j]]])
        offset = np.array([[[-3., -1., 2., 2.]]])
        shuffled = cf.shuffle_direction(offset, direction, np.array([[2, 3, 0, 1]]))
        np.testing.assert_allclose(abs(shuffled), abs(direction * offset))
        np.testing.assert_array_equal(cf.peaks(np.array([[1, 1, 0, 1], [0, 0, 0, 0], [0, 2, 2, 0]])), [2, 0, 1])

    def test_fft_matches_mechanism_and_direct_sinc_convolution(self):
        x = np.random.default_rng(42).normal(size=(2, 16, 1000))
        (a, b), _ = cf.fixed(x, np.zeros((2, 16), bool))
        for band, actual in zip(("delta", "beta"), (a, b)):
            want = mi.analytic(np.fft.fft(x), np.fft.fftfreq(1000, 1 / 200), mi.BANDS[band], 1000)
            np.testing.assert_allclose(actual, want, atol=1e-12)
        taps = np.hamming(201)
        wave = cf.learned(x, taps[None, :])[0]
        np.testing.assert_allclose(wave[0, 0].real, np.convolve(x[0, 0], taps, "same"), atol=1e-11)

    def test_phase_origin_and_flat_lead(self):
        rng = np.random.default_rng(4)
        x = rng.normal(size=(2, 16, 2000))
        x[0, 0] = 0
        flat = np.ptp(x, axis=-1) == 0
        (a, b), _ = cf.fixed(x, flat)
        perm = rng.random((2, 40)).argsort(-1)
        first, _, err = cf.features(a, b, flat, perm, 0.)
        second, _, _ = cf.features(1j * a, b, flat, perm, 0.)
        self.assertTrue(np.isnan(first[0, 0]).all())
        self.assertLess(err, 1e-12)
        np.testing.assert_allclose(first, second, atol=1e-12, equal_nan=True)
