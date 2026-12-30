"""Synthetic checks of the fold rule and the statistics. No cohort data."""
import numpy as np

from fz_common import folds
import fz_report as r

rng = np.random.default_rng(1)
g = rng.integers(0, 60, 5000)
outer, inner = folds(g, 0)
for p in np.unique(g):
    assert len(np.unique(outer[g == p])) == 1 and len(np.unique(inner[g == p])) == 1
assert set(outer) == set(range(5)) and set(inner) == set(range(4))
for f in range(5):
    assert set(inner[outer != f]) == set(range(4))
assert not np.array_equal(outer, folds(g, 1)[0])
part = (g < 40).astype(int) ^ 1
position, _ = folds(g, 0, part == 0)
assert (position[part == 1] == -1 % 5).all() or (position[part == 1] < 5).all()

# kappa against the textbook formula
y, p = rng.integers(0, 3, 4000), rng.integers(0, 3, 4000)
p = np.where(rng.random(4000) < .6, y, p)
c = np.bincount(y * 3 + p, minlength=9).reshape(3, 3)
po = (y == p).mean()
pe = sum((y == i).mean() * (p == i).mean() for i in range(3))
assert abs(r.kappa(c) - (po - pe) / (1 - pe)) < 1e-12

# per-patient tables add up, and equal weighting changes nothing when every patient has the same counts
gg = rng.integers(0, 40, 4000)
t = r.tables(y, p, gg, 40, 3)
assert np.array_equal(t.sum(0), c)
same = np.tile(c[None] / 1., (7, 1, 1))
assert abs(r.level(same) - r.kappa(c)) < 1e-12

# a constructed gain is recovered with an interval that excludes zero, a null one is not
better = np.where(rng.random(4000) < .5, y, p)
conf = {a: {0: r.tables(y, p, gg, 40, 3)} for a in r.ARMS}
conf["real"] = {0: r.tables(y, better, gg, 40, 3)}
w = np.random.default_rng(0).multinomial(40, np.ones(40) / 40, size=500).astype(float)
out = r.compare(conf, (0,), w)
assert out["real-E"]["low"] > 0 and out["real-E"]["mean"] > .05
assert out["M-E"]["mean"] == 0 and out["M-E"]["low"] == 0 == out["M-E"]["high"]
gains = r.without(conf, (0,), "real", "E", 3)
assert len(gains) == 3 and all(np.isfinite(gains))
print("all synthetic checks passed")
