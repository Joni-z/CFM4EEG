import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/experiments"))
import cfc_method_screen as screen  # noqa: E402


def signal(depth, n=6, seconds=10, fs=200):
    """Two hertz drive whose crests carry 20 Hz bursts of the given depth, in all 16 leads."""
    rng, t = np.random.default_rng(0), np.arange(seconds * fs) / fs
    phase = rng.uniform(0, 2 * np.pi, (n, 16, 1))
    slow = np.cos(2 * np.pi * 2 * t + phase)
    fast = (1 + depth * slow) * np.cos(2 * np.pi * 20 * t + rng.uniform(0, 2 * np.pi, (n, 16, 1)))
    return slow + .3 * fast + .3 * rng.normal(size=(n, 16, len(t)))


def test_share_drops_strength_and_whole_keeps_it():
    pair = screen.PAIRS.index((0, 3))
    weak, strong = (screen.forms(signal(d), "tuev", 0, "cpu") for d in (.1, .9))
    column = pair * 6  # first view is the modulus, first statistic the mean over leads
    assert strong["whole|real"][:, column].mean() > 1.5 * weak["whole|real"][:, column].mean()
    lone = screen.PAIRS.index((0, 2)) * 6  # alpha has one distant slow band, so its share is always one
    for form in ("whole-share|real", "short-share|real"):
        np.testing.assert_allclose(strong[form][:, lone], 1, atol=1e-5)
    # Ten moved pieces of one periodic signal still agree by chance, by about one over root ten.
    assert strong["whole|real"][:, column].mean() > 1.5 * strong["whole|perm"][:, column].mean()


def test_whole_matches_the_atlas_columns():
    x = signal(.5)
    mine = screen.forms(x, "tuev", 0, "cpu")
    atlas, names = screen.af.extract(x, "tuev", seed=screen.SEED, orth=False), screen.af.names()
    for arrangement in ("real", "perm"):
        want = [names["local_real"].index(f"PAC|{screen.af._name(p)}|abs|mean") for p in screen.PAIRS]
        got = mine[f"whole|{arrangement}"][:, [6 * i for i in range(len(screen.PAIRS))]]
        np.testing.assert_allclose(got, atlas[f"local_{arrangement}"][:, want], atol=1e-5)


def test_share_rows_sum_to_one():
    v = torch.randn(len(screen.PAIRS), 5, dtype=torch.cfloat)
    s = screen.share(v)
    for fast in (2, 3, 4):
        row = [i for i, p in enumerate(screen.PAIRS) if p[1] == fast]
        torch.testing.assert_close(s[row].abs().sum(0), torch.ones(5))
