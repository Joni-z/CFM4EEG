"""Tests for the exploratory δ–β profile analysis. No EEG files required."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/experiments"))
from mechanism_indicators import indicators
from v6_cluster import fit, patch_statistics, shares


def test_recurrence_and_persistence():
    t = np.arange(1000) / 200
    x = (np.cos(4*np.pi*t) + np.cos(40*np.pi*t) * (1+0.5*np.cos(4*np.pi*t)))[None]
    p, r = patch_statistics(x)
    np.testing.assert_allclose(p, indicators(x)["persistence"][:, 0], atol=1e-9)
    # The period is two patches. Lag 2 uses 18 of 20 identical-energy patches.
    np.testing.assert_allclose(r, [.9], atol=1e-9)
    p0, r0 = patch_statistics(np.zeros_like(x))
    assert p0[0] == r0[0] == 0


def test_oob_values_do_not_enter_imputation():
    a = np.array([[1., 3.], [2., 2.], [3., np.nan], [4., 4.], [99., 1000.]])
    _, z, fill = fit(a, 2, np.arange(4), 3, 15)
    np.testing.assert_array_equal(fill, [2.5, 3.])
    np.testing.assert_allclose(z[:4].mean(0), 0, atol=1e-12)


def test_duplicate_and_conflicting_labels():
    group = np.array([0, 0, 1, 2, 3, 4, 5])
    result = shares(group, np.array([2,1,1,1,1,1]), np.array([0,1,1,2,3,4,5]),
                    np.full(7, 3), np.array([0,0,1,2,2,1,0]), list("ABCDEF"))
    np.testing.assert_allclose(result["all"]["weighted_counts"], [2,2,2])
    np.testing.assert_allclose(result["B"]["weighted_counts"], [.5,1,0])
    np.testing.assert_allclose(result["pathological_unassigned"]["weighted_share"], [1/3]*3)
