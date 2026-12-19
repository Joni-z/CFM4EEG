"""Composition, statistics, and integrity checks for the CFC structure analysis."""
import json

import numpy as np
import pytest
from scipy.stats import rankdata

from scripts.experiments import cfc_structure_probe as p


def test_grid_is_complete():
    jobs = list(p.jobs())
    assert len(set(jobs)) == len(jobs) == 340
    for d in p.cd.ORDER:
        assert {a for c, t, a in jobs if c == d and t == "full"} == set(p.ARMS)
        for task in p.PAIRS.get(d, p.DEFAULT_PAIR):
            have = {a for c, t, a in jobs if c == d and t == task}
            assert set(p.BINARY) <= have
    for name in ("all", "fine", "env", "Rshuffle", "Rphase", "Renv"):
        n, names = p.ARMS[name]
        assert n + len(names)*6 == 138


def test_columns_and_lag_permutation():
    a = np.arange(6*114).reshape(6, 114)
    s = np.arange(6*210).reshape(6, 210)
    def make(name):
        return p.design(a, s, (p.ARMS | p.BINARY)[name], name, 40)
    np.testing.assert_array_equal(make("all"), np.c_[a, s[:, :24]])
    np.testing.assert_array_equal(make("pair"), a[:, :102])
    np.testing.assert_array_equal(make("subband"), np.c_[a[:, :96], s[:, 72:78]])
    np.testing.assert_array_equal(make("noR"), np.c_[a, s[:, :18]])
    plain, perm = make("lags"), make("randomlags")
    np.testing.assert_array_equal(plain[:, :132], perm[:, :132])
    assert not np.array_equal(plain, perm)
    np.testing.assert_array_equal(plain[:, 132:], s[:, 162:204])
    np.testing.assert_array_equal(np.sort(perm[:, 132:], axis=1), plain[:, 132:])
    assert np.all(np.diff(perm[:, 132:].reshape(-1, 6), axis=-1) == 1)


def test_equal_waveform_and_blocks():
    x = np.array([5, 5, 5, 1, 3, 4])
    assert p.lower_median(x, np.ones(6)) == 4
    assert p.lower_median(x, np.array([1/3]*3+[1]*3)) == 3
    first = np.arange(750)
    first[740] = 5
    g, draws = p.make_draws(first)
    assert g[740] == g[5] != g[739]
    assert np.all(draws.sum(axis=1) == 3)
    assert p.make_draws(first, np.arange(750) % 2)[1].shape == (1000, 2)


@pytest.mark.parametrize("metric", ["cohen_kappa", "pr_auc", "auroc"])
def test_reference_scoring(metric):
    rng = np.random.default_rng(14)
    y = rng.integers(0, 2, size=1600)
    pred = rng.integers(0, 2 if metric == "cohen_kappa" else 11, size=len(y))
    held = np.arange(len(y)) % 7 != 0
    info, samples = p.assess(y, pred, metric, np.arange(len(y)), np.ones(len(y)), held)
    assert info["score"] == info["equal"] and info["groups"] == 5
    assert info["held"] == p.va.score(y[held], pred[held], metric)
    groups, draws = p.make_draws(np.arange(len(y)))
    for i in range(10):
        rows = np.repeat(np.arange(len(y)), draws[i][groups])
        assert samples[i] == pytest.approx(p.va.score(y[rows], pred[rows], metric))
    if metric == "auroc":
        n = y.sum()
        assert info["score"] == pytest.approx((rankdata(pred)[y == 1].sum()-n*(n+1)/2)/(n*(len(y)-n)))


def test_pair_extraction_and_replay(tmp_path, monkeypatch):
    d = "tuev"
    folder = tmp_path / d
    folder.mkdir()
    rng = np.random.default_rng(44)
    for s in p.vf.SPLITS:
        y = np.tile(np.arange(6), 100)
        np.save(folder / f"{s}_labels.npy", y)
        np.save(folder / f"{s}_X.npy", rng.normal(size=(len(y), 210)))
        baseline = rng.uniform(size=(len(y), 114))
        baseline[:, 96] = np.where(np.isin(y, [1, 2]), 2., 1.)
        np.save(folder / f"{s}_summaries.npy", baseline)
        np.savez(folder / f"{s}_groups.npz", first=np.arange(len(y)), weights=np.ones(len(y)))
        np.save(folder / f"{s}_held.npy", np.ones(len(y), dtype=bool))
    p.vf.write_json(folder / "summary.json", {})
    p.vf.write_json(folder / "checked.json", {"source": p.source(), "summary": p.vf.sha(folder / "summary.json")})
    monkeypatch.setattr(p.vf, "paths", lambda r, d: (folder, None))
    monkeypatch.setattr(p.cd, "baseline", lambda r, d, s: folder / f"{s}_summaries.npy")
    monkeypatch.setattr(p.cd, "digest", lambda: {})
    monkeypatch.setattr(p.cd, "reference", lambda d: {"validation": {"F": {"C": 0.1}}})
    i = list(p.jobs()).index((d, "target", "pair"))
    p.run(tmp_path, tmp_path, i)
    result = json.loads((folder/"target"/"pair.json").read_text())
    assert result["median"]["ratio"] == 2
    assert result["val"]["score"] == 1 and result["counts"]["train"] == [100, 200]
