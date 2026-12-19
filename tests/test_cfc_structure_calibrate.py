"""Sanity checks for synthetic calibration and denominators. No EEG required."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/experiments"))
import cfc_structure_calibrate as c


def test_cutoffs_and_assignment_accounting():
    row = dict(MI=np.array([0., .03, .04, .05]), assignment=np.array([0, 0, 3, 1]),
               H=np.array([.3, .1, np.nan, .54]))
    gate = c.counts(row, np.ones(4, bool), .03)
    assert gate["pass_gate"]["hits"] == 3
    assert gate["given_gate"]["N"]["n"] == 3
    assert gate["all_rows"]["N"]["n"] == 4
    assert gate["given_gate"]["N"]["hits"] == 1
    assert gate["all_rows"]["unassigned"]["hits"] == 1
    assert gate["missing_H_pass"]["hits"] == 1
    assert c.rate(0, 0) == {"hits": 0, "n": 0}


def test_peak_and_order_identity():
    a = np.zeros((1, 20))
    a[0, [3, 7, 11, 15]] = 1
    np.testing.assert_allclose(c.peak(a), .75)
    np.testing.assert_allclose(c.peak(np.full((2, 20), 1+2j)), .90)
    np.testing.assert_allclose(c.peak(a * 1j), c.peak(a))


def test_synthetic_signals_and_reference():
    x = c.synth("double", 5, 8)
    assert x.shape == (8, 1000)
    np.testing.assert_equal(x, c.synth("double", 5, 8))
    assert not np.array_equal(x, c.synth("single", 5, 8))
    g = c.measure(x, 8)
    assert np.allclose(g["Pfrac"], g["P"] / 20)
    assert np.all((g["MI"] >= 0) & (g["MI"] <= 1))


def test_pairing_and_ties():
    score = c.auc(np.array([1., np.nan, 2]), np.array([1., 3, 1]), c.stream(9), paired=True)
    assert score["positive"] == score["negative"] == 2
    assert score["value"] == .75
