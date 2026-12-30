"""Tokens that separate the slow-locked part of an envelope from the rest."""
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

from paclock_bench.models.build import build_model
from paclock_bench.models.paclock.frontend.split import SplitFrontend

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts/experiments"))


def windows(n=6, c=16, t=1000, seed=0):
    return torch.as_tensor(np.random.default_rng(seed).normal(size=(n, c, t)).cumsum(-1) * .02, dtype=torch.float32)


def config(arm="real", **extra):
    return dict(model="paclock", dataset="tuev", num_classes=6, sample_rate=200, model_kwargs=dict(
        arch="triaxial", d_model=32, depth=1, n_bands=5, n_heads=4, dropout=0., patch_len=50, freq_mixer="none",
        band_pe="index", spatial_pe="xyz", space_over_bands=True, tokenizer_mode="split", split={"arm": arm}, **extra))


def make(arm="real", **extra):
    torch.manual_seed(3)
    return build_model(config(arm, **extra), (16, 1000))


@pytest.mark.parametrize("arm", ["real", "wrong"])
def test_matches_the_screen(arm):
    import cfc_split_check as check
    x = windows()
    f = SplitFrontend(8, 200, 1000, arm=arm)
    locked, rest, _ = f.split(x)
    bands = check.analyse(x, "cpu")
    if arm == "real":
        for j in check.SOURCES:
            old, _ = check.split(bands, j, f.ridge)
            torch.testing.assert_close(locked[:, :, j, 25:-25], old, rtol=1e-3, atol=2e-4)
    for j in range(5):
        torch.testing.assert_close((locked + rest)[:, :, j, 25:-25], bands[j].a, rtol=1e-3, atol=1e-3)


def test_arms_share_parameters_and_sum():
    x = windows()
    parts = {a: SplitFrontend(8, 200, 1000, arm=a).split(x) for a in ("real", "wrong", "unsplit")}
    for locked, rest, level in parts.values():
        torch.testing.assert_close(locked + rest, parts["real"][0] + parts["real"][1], atol=1e-5, rtol=1e-5)
        assert torch.equal(level, parts["real"][2])
        assert not locked[:, :, :2].any()
    assert not parts["unsplit"][0].any()
    assert (parts["real"][0] - parts["wrong"][0]).abs().max() > .01
    states = [make(a).state_dict() for a in ("real", "wrong", "unsplit")]
    for s in states[1:]:
        assert s.keys() == states[0].keys() and all(torch.equal(s[k], states[0][k]) for k in s)


def test_known_coupling_is_locked_only_in_the_real_arm():
    rng = np.random.default_rng(1)
    z = np.zeros((40, 1000), complex)
    z[:, 5:18] = rng.normal(size=(40, 13)) + 1j * rng.normal(size=(40, 13))
    slow = np.fft.ifft(z)
    fast = (1 + .9 * np.cos(np.angle(slow) + 1)) * np.cos(2 * np.pi * 21 * np.arange(1000) / 200)
    x = torch.as_tensor(slow.real / slow.real.std() + .5 * fast + .1 * rng.normal(size=fast.shape), dtype=torch.float32)[:, None]
    size = {a: SplitFrontend(8, 200, 1000, arm=a).split(x)[0][:, 0, 3].std(-1).mean() for a in ("real", "wrong")}
    assert size["real"] > 2 * size["wrong"]


def test_waveforms_add_up_to_the_input():
    x = windows()
    torch.testing.assert_close(SplitFrontend(8, 200, 1000).waveforms(x).sum(2), x, atol=1e-4, rtol=1e-4)


def test_flat_leads_and_large_units_stay_finite():
    x = windows()
    x[0] = 0
    x[1, 3] = 1.7
    x[2] *= 100
    for arm in ("real", "wrong", "unsplit"):
        m = make(arm)
        out = m(x)
        out.square().mean().backward()
        assert out.isfinite().all() and all(p.grad.isfinite().all() for p in m.parameters() if p.grad is not None)


def test_strength_survives_band_power():
    """Scaling a window changes its level, not its split."""
    x = windows()
    f = SplitFrontend(8, 200, 1000)
    (a, _, p), (b, _, q) = f.split(x), f.split(3 * x)
    torch.testing.assert_close(a, b, atol=2e-4, rtol=1e-3)
    torch.testing.assert_close(q - p, torch.full_like(p, np.log(3)), atol=1e-3, rtol=1e-3)


def test_wrong_order_belongs_to_the_window():
    f, x = SplitFrontend(8, 200, 1000, arm="wrong"), windows()
    whole, one = f.split(x)[0], f.split(x[2:3])[0]
    torch.testing.assert_close(whole[2:3], one, atol=1e-5, rtol=1e-4)
    noisy = x + torch.randn_like(x)
    assert torch.equal(f(x, x, x)[0], f(x, x)[0]) and not torch.equal(f(noisy, x, x)[0], f(x)[0])


def test_coupling_is_measured_before_destructive_augmentation(monkeypatch):
    m, x, seen = make(augmentations=["jitter0.05"]), windows(), []
    original = m.frontend.split
    monkeypatch.setattr(m.frontend, "split", lambda v, raw: seen.append(v) or original(v, raw))
    m.train()
    m(x)
    assert torch.equal(seen[0], x)
    m = make(augmentations=["channel0.5"])
    original = m.frontend.split
    monkeypatch.setattr(m.frontend, "split", lambda v, raw: seen.append(v) or original(v, raw))
    m.train()
    m(x)
    assert (seen[1] == 0).all(-1).all(0).sum() == 8


def test_grid_and_guards():
    m = make()
    assert m.frontend(windows())[0].shape == (6, 16, 5, 20, 32)
    for bad in (dict(freq_mixer="attention"), dict(band_pe="hz"), dict(n_bands=16)):
        c = config()
        c["model_kwargs"].update(bad)
        with pytest.raises(ValueError):
            build_model(c, (16, 1000))
    with pytest.raises(ValueError):
        SplitFrontend(8, 200, 1000, arm="other")


def test_window_coupling_on_the_plain_base():
    x = windows()
    base, real, perm = make("unsplit"), make("unsplit", couplet="real"), make("unsplit", couplet="perm")
    trunk = {k: v for k, v in real.state_dict().items() if not k.startswith("couplet.")}
    assert trunk.keys() == base.state_dict().keys()
    assert all(torch.equal(v, base.state_dict()[k]) for k, v in trunk.items())   # same start for every arm
    for m in (base, real, perm):
        m.eval()
    with torch.no_grad():
        torch.testing.assert_close(real(x), base(x))          # zero-initialised map
        real.couplet.weight.normal_()
        perm.couplet.weight.copy_(real.couplet.weight)
        assert (real(x) - base(x)).abs().max() > 1e-3
        assert (real(x) - perm(x)).abs().max() > 1e-3
    for arm in ("real", "wrong"):
        with pytest.raises(ValueError):
            make(arm, couplet="real")                         # coupling enters in one place only
