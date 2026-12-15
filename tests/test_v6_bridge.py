"""Small synthetic checks with independent known-weight and row-level calculations."""
import numpy as np
import pytest

from scripts.experiments import v6_bridge as bridge
from scripts.experiments import v6_bridge_inputs as inputs


def test_waveform_grouping_and_cross_block_duplicates():
    signals = np.arange(inputs.BLOCK + 2, dtype=np.float32)[:, None, None]
    signals[-1] = signals[1]
    signals[-2] = signals[2]
    group, first, count, blocks = inputs.waveform_groups(signals)
    assert len(first) == inputs.BLOCK
    np.testing.assert_array_equal(signals[first[group]], signals)
    assert group[-1] == group[1] and count[group[-1]] == 2
    assert blocks[-1] == blocks[-2] == 0
    np.testing.assert_allclose(np.bincount(group, weights=1 / count[group]), 1)


def test_paired_difference_with_unequal_weights_and_empty_draw():
    data = dict(rot=np.array([[1., 0.], [1., 0.], [0., 1.]]),
                identity=np.array([[0., 1.], [0., 1.], [1., 1.]]),
                probe=np.array([[1., 2.], [1., 2.], [3., 4.]]), group=np.array([0, 0, 1]))
    sel = np.ones(3, bool)
    blocks = np.array([0, 0, 1])
    draws = np.array([[1, 1, 1], [2, 0, 1], [0, 0, 3]])
    report = bridge.group_stats(data, sel, np.array([.5, .5, 1.]), blocks, draws)
    assert report["s0"]["delta_pp"]["estimate"] == 0
    assert report["s0"]["delta_pp"]["valid"] == 2
    assert report["s0"]["discordant_waveforms"] == 2
    assert report["s0"]["pac_error_reduction"]["estimate"] == 2
    assert report["s2"]["delta_pp"]["estimate"] == -50
    assert report["s2"]["pac_error_reduction"]["estimate"] == 3


def test_slope_replay_by_resampling_rows():
    rng = np.random.default_rng(41)
    b = np.repeat(np.arange(12), 4)
    w = rng.uniform(.2, 1., size=len(b))
    x = np.column_stack([np.ones(len(b)), rng.normal(size=(len(b), 7))])
    outcome = rng.integers(-1, 2, size=(len(b), 2)) * 100
    draws = rng.multinomial(12, np.full(12, 1 / 12), size=40)
    draws[2] = np.eye(12)[0] * 12  # Four rows for eight columns.
    actual = bridge.slope_draws(x, outcome, w, b, draws)
    for i, draw in enumerate(np.vstack([np.ones((1, 12), int), draws])):
        rows = np.repeat(np.arange(len(b)), draw[b])
        root = np.sqrt(w[rows])[:, None]
        coef, _, rank, _ = np.linalg.lstsq(root * x[rows], root * outcome[rows], rcond=None)
        if rank == x.shape[1]:
            np.testing.assert_allclose(actual[i], coef[1], atol=1.e-9)
        else:
            assert np.isnan(actual[i]).all()


@pytest.mark.parametrize("bounds,expected", [([1, 2], "positive"), ([-2, -1], "negative"),
                                              ([0, 1], "unresolved"), (None, "unresolved")])
def test_decision_requires_both_seeds_and_support(bounds, expected):
    results = {w: {"slope": {s: dict(adjusted=dict(ci95=bounds, ci98_75=bounds),
                                       support_failures=[]) for s in ("s0", "s2")}}
               for w in ("annotation", "waveform")}
    assert bridge.verdict(results) == expected
    results["annotation"]["slope"]["s2"]["adjusted"]["ci98_75"] = [-1, 1]
    assert bridge.verdict(results) == "unresolved"
    results["annotation"]["slope"]["s2"]["adjusted"]["ci98_75"] = bounds
    results["waveform"]["slope"]["s0"]["support_failures"] = ["<10 blocks"]
    assert bridge.verdict(results) == "unresolved"


def test_low_support_and_rank_deficiency():
    p = np.arange(12.)
    x = dict(persistence=p, power=np.ones((12, 5)), cycles=p + 1,
             rot=np.ones((12, 2)), identity=np.zeros((12, 2)))
    scores = dict(waveforms=5, blocks=2, s0=dict(discordant_waveforms=4),
                  s2=dict(discordant_waveforms=4))
    result = bridge.slope_report(x, np.ones(len(p), bool), np.ones(len(p)),
                                 np.arange(12) % 2, np.ones((100, 2)), "GPED", scores)
    assert result["s0"]["adjusted"]["estimate"] is None
    assert result["s0"]["adjusted"]["valid"] == 0
    assert "rank deficient" in result["s2"]["support_failures"]
    assert "<10 blocks" in result["s2"]["support_failures"]
