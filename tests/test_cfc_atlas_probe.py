"""The GPU solver must reproduce scikit-learn, and arms must keep equal widths."""
import numpy as np
import pytest
import torch
from sklearn.linear_model import LogisticRegression

from scripts.experiments import cfc_atlas_features as af, cfc_atlas_probe as probe


@pytest.mark.parametrize("k", (2, 4))
def test_fit_matches_sklearn(k):
    rng = np.random.default_rng(k)
    x = rng.normal(size=(1500, 12))
    y = (x @ rng.normal(size=(12, k)) + 2 * rng.gumbel(size=(1500, k)) + np.arange(k)).argmax(1)
    ref = LogisticRegression(C=.01, class_weight="balanced", tol=1e-8, max_iter=5000).fit(x, y)
    theta, _ = probe.fit(torch.tensor(x), torch.tensor(y), k, .01, tol=1e-8)
    z = torch.softmax(probe.logits(theta, torch.tensor(x)), 1).numpy()
    np.testing.assert_allclose(z, ref.predict_proba(x), atol=1e-5)


def test_offset_fits_only_new_columns():
    rng = np.random.default_rng(3)
    x = torch.tensor(rng.normal(size=(4000, 3)))
    y = torch.tensor((x[:, 0].numpy() + rng.logistic(size=4000) > 0).astype(int))
    free = probe.fit(x[:, 1:], y, 2, 1., offset=1.0 * x[:, :1])[0]
    assert free[:-1].abs().max() < .15


def test_calibration_recovers_scale_and_offsets():
    rng = np.random.default_rng(0)
    z = torch.tensor(rng.normal(size=(20000, 3)) * 2)
    y = torch.tensor((z.numpy() + rng.gumbel(size=z.shape)).argmax(1))
    wrong = 3 * z + torch.tensor([1., 0., -1.])
    fixed = probe.calibrated(wrong, probe.calibrate(wrong, y, 3))
    assert probe.balanced_loss(fixed, y, 3) < probe.balanced_loss(wrong, y, 3) - .1
    assert abs(probe.balanced_loss(fixed, y, 3) - probe.balanced_loss(z, y, 3)) < .01


def widths():
    names = {k: [c.split("|") for c in v] for k, v in af.names().items()}
    names["spectrum"] = [["F", str(i)] for i in range(96)]
    return {k: sum(sum(rule(c) for c in names[f]) for f, rule in blocks) for k, blocks in probe.arms().items()}


def test_controls_have_equal_width():
    w = widths()
    assert (w["F"], w["M"], w["W"], w["S"]) == (96, 516, 630, 756)
    for name, value in w.items():
        for control in ("perm", "perm2", "shift"):
            other = name.replace("|real", "|" + control)
            if other in w:
                assert w[other] == value > 0
    assert {v for k, v in w.items() if "swap" in k} == {w["M|four|real"]} == {516 + 144}
    assert sum("swap" in k for k in w) == 14


def test_columns_are_disjoint():
    names = [c.split("|") for c in af.names()["local_real"]]
    seen = np.zeros(len(names), int)
    for kind in af.TYPES:
        for pairs in (probe.named(kind), probe.named(kind, False)):
            _, rule = probe.strength(kind, "real", pairs)
            seen += [rule(c) for c in names]
    assert seen.max() == 1 and seen.sum() == 360
    assert all(len(probe.named(t)) == 6 for t in af.TYPES)
