"""Window coupling: what it measures, what it ignores, and that it starts as the plain model."""
import copy
from pathlib import Path

import numpy as np
import pytest
import torch
import yaml

from paclock_bench.models.build import build_model
from paclock_bench.models.paclock.frontend.analytic import hilbert, phase_amplitude
from paclock_bench.models.paclock.frontend.relation import WindowCoupling, cuts

ROOT = Path(__file__).resolve().parents[1]
BASE = yaml.safe_load((ROOT / "configs/model/tuev-inject-identity.yaml").read_text())


def model(**coupling):
    cfg = copy.deepcopy(BASE)
    if coupling:
        cfg["model_kwargs"]["window_coupling"] = coupling
    torch.manual_seed(2)
    return build_model(cfg, (16, 1000)).eval()


def bands(depth=.8, t=2000, noise=.3, seed=0):
    """Three bands, two leads: 2 Hz drives the envelope of 20 Hz; 7 Hz is independent."""
    rng, time = np.random.default_rng(seed), np.arange(t) / 200
    drift = np.cumsum(rng.normal(0, .06, (3, 2, t)), -1)
    slow = np.cos(2 * np.pi * 2 * time + drift[0])
    other = np.cos(2 * np.pi * 7 * time + drift[1])
    fast = (1 + depth * slow + noise * np.cos(2 * np.pi * 1.1 * time + drift[2])) * np.cos(2 * np.pi * 20 * time)
    x = torch.as_tensor(np.stack([slow, other, fast], 1)[None], dtype=torch.float32)       # [1, lead, band, time]
    return phase_amplitude(hilbert(x))


def operator(**k):
    return WindowCoupling(3, 8, 200, 50, **k).eval()


def test_starts_exactly_as_the_model_without_coupling():
    plain, added = model(), model(kinds=["pac", "aac"])
    a, b = plain.state_dict(), added.state_dict()
    assert set(b) - set(a) == {"frontend.window_coupling.weight"}
    assert all(torch.equal(a[k], b[k]) for k in a)
    x = torch.randn(2, 16, 1000)
    with torch.no_grad():
        assert torch.equal(plain(x), added(x))


def test_measures_the_correlation_that_numpy_finds():
    phase, amp = bands()
    found = operator().measure(phase, amp)
    keep = slice(50, -50)
    a, u = amp[0, 0, 2, keep].double().numpy(), phase[0, 0, 0, keep].numpy().astype(complex)
    a = (a - a.mean()) / a.std()
    want = abs((a * u).mean()) / np.sqrt(1 - abs(u.mean()) ** 2)
    assert found["pac"][0, 0, 0, 2, 0, 0].item() == pytest.approx(want, abs=1e-4)
    assert want > .5 > 3 * found["pac"][0, 0, 0, 2, 1, 0]
    e = amp[0, 0, :, keep].double().numpy()
    assert found["aac"][0, 0, 0, 2, 1, 0].item() == pytest.approx(np.corrcoef(e[1], e[2])[0, 1], abs=1e-4)
    assert found["pac"][0, 0, 0].triu().abs().sum() >= 0 and (found["pac"][0, 0, 0, 0] == 0).all()


def test_ignores_power_and_polarity():
    phase, amp = bands()
    a = operator().measure(phase, amp)
    b = operator().measure(-phase, 7 * amp)
    for k in a:
        torch.testing.assert_close(a[k], b[k], atol=1e-5, rtol=0)


def test_without_direction_only_the_modulus_is_left():
    full, modulus = operator(), operator(direction=False)
    a, b = full.measure(*bands()), modulus.measure(*bands())
    assert b["pac"].shape[-1] == 1 and torch.equal(b["pac"][..., 0], a["pac"][..., 0])
    assert torch.equal(b["aac"], a["aac"])
    assert modulus.weight.shape == (8, 3 * 2)


def test_strength_is_kept_and_share_drops_it():
    weak, strong = bands(.15), bands(.9)
    size = [operator().measure(*v)["pac"][0, 0, 0, 2, 0, 0].item() for v in (weak, strong)]
    assert size[1] > 2 * size[0]
    share = operator(scale="share").measure(*weak)["pac"][0, :, 0, 1:, :, 0]
    torch.testing.assert_close(share.sum(-1), torch.ones(2, 2))


def test_permuted_control_breaks_only_the_pairing():
    phase, amp = bands()
    real, perm = operator(), operator(surrogate="perm")
    a, b = real.measure(phase, amp), perm.measure(phase, amp)
    assert b["pac"][0, :, 0, 2, 0, 0].mean() < .6 * a["pac"][0, :, 0, 2, 0, 0].mean()
    torch.testing.assert_close(b["pac"], perm.measure(phase, amp)["pac"])
    order = cuts(np.random.default_rng(0), 900, 200)
    assert sorted(order) == list(range(900)) and (np.diff(order) != 1).sum() == 3


def test_pooled_leads_leave_out_the_lead_itself():
    phase, amp = bands()
    found = operator(leads="pooled").measure(phase, amp)["pac"]
    crossed = operator().measure(phase.flip(1), amp.flip(1))  # same operator, leads swapped
    assert found.shape[-1] == 4 and crossed["pac"].shape[-1] == 3
    u, a = phase[0, 1, 0, 50:-50], amp[0, 0, 2, 50:-50]
    a = (a - a.mean()) / a.std(unbiased=False)
    want = (a * u).mean().abs() / (1 - u.mean().abs() ** 2).sqrt()
    torch.testing.assert_close(found[0, 0, 0, 2, 0, 3], want, atol=1e-4, rtol=0)


@pytest.mark.parametrize("options", [dict(placement="rows"), dict(leads="pooled"), dict(window=500), dict(surrogate="perm"),
                                     dict(direction=False)])
def test_trains_with_a_flat_lead(options):
    net = model(**options).train()
    x = torch.randn(3, 16, 1000)
    x[0, 3] = 0
    net(x).square().sum().backward()
    grads = [p.grad for n, p in net.named_parameters() if "window_coupling" in n]
    assert grads and all(g is not None and torch.isfinite(g).all() for g in grads)
    assert any(g.abs().sum() > 0 for g in grads)
    assert all(torch.isfinite(p.grad).all() for p in net.parameters() if p.grad is not None)


def test_rows_add_one_token_row_per_relation():
    net = model(placement="rows")
    tokens = net.frontend(torch.randn(2, 16, 1000))[0]
    assert tokens.shape[2] == 18 and net.frontend.n_token_bands == 18


def test_refuses_unknown_options():
    for bad in (dict(kinds=["ppc"]), dict(kinds=[]), dict(placement="rotate"), dict(window=130)):
        with pytest.raises(ValueError):
            operator(**bad)
