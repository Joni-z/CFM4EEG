"""Repetition operator in the model (A9.2): off by default, zero start, scrambled twin."""
import copy
from pathlib import Path

import pytest
import torch
import yaml

from paclock_bench.models.build import build_model
from paclock_bench.models.paclock.frontend.morphology import normalized_moment, repetition
from paclock_bench.models.paclock.frontend.analytic import hilbert, phase_amplitude
from paclock_bench.training.addon import freeze_except, load_init_checkpoint

ROOT = Path(__file__).resolve().parents[1]
NEW = ["frontend.repetition_weight"]


def reference_config():
    return yaml.safe_load((ROOT / "configs/model/tuev-select-reference.yaml").read_text())


def build(extra=None, seed=2):
    cfg = reference_config()
    cfg["model_kwargs"].update(extra or {})
    torch.manual_seed(seed)
    return build_model(cfg, (16, 1000))


def signal(batch=3):
    return torch.randn(batch, 16, 1000, generator=torch.Generator().manual_seed(19))


def test_off_by_default_and_adds_no_tensor():
    torch.set_num_threads(2)
    plain, explicit = build(), build(dict(repetition="none"))
    assert plain.frontend.repetition == "none" and not hasattr(plain.frontend, "repetition_weight")
    assert list(plain.state_dict()) == list(explicit.state_dict())
    assert all(torch.equal(a, b) for a, b in zip(plain.state_dict().values(), explicit.state_dict().values()))
    with pytest.raises(ValueError, match="repetition"):
        build(dict(repetition="other"))
    with pytest.raises(ValueError, match="repetition requires"):
        build(dict(repetition="add", pac_token_mode="identity"))


@pytest.mark.parametrize("mode", ["add", "scrambled"])
def test_same_initialization_and_same_output_at_the_zero_start(mode):
    torch.set_num_threads(2)
    plain, arm = build().eval(), build(dict(repetition=mode)).eval()
    shared = plain.state_dict()
    state = arm.state_dict()
    assert sorted(set(state) - set(shared)) == NEW and state[NEW[0]].shape == (128, 32)
    assert torch.count_nonzero(state[NEW[0]]) == 0
    assert all(torch.equal(state[k], v) for k, v in shared.items())        # no RNG consumed by the option
    with torch.no_grad():
        assert torch.equal(arm(signal()), plain(signal()))


@pytest.mark.parametrize("mode", ["add", "scrambled"])
def test_addon_loads_the_reference_and_only_the_new_map_trains(tmp_path, mode):
    torch.set_num_threads(2)
    base = build().eval()
    generator = torch.Generator().manual_seed(7)
    with torch.no_grad():
        for parameter in base.parameters():
            parameter.add_(0.02 * torch.randn(parameter.shape, generator=generator))
        expected = base(signal())
    path = tmp_path / "best.pt"
    torch.save({"model": base.state_dict(), "config": reference_config()}, path)
    model = build(dict(repetition=mode), seed=5)
    assert load_init_checkpoint(model, str(path), NEW) == {"loaded": len(base.state_dict()), "new": NEW}
    model.eval()
    with torch.no_grad():
        assert torch.equal(model(signal()), expected)
    assert freeze_except(model, NEW) == NEW
    before = copy.deepcopy(model.state_dict())
    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=1e-2, weight_decay=0.0)
    model.train()
    torch.manual_seed(0)
    torch.nn.functional.cross_entropy(model(signal()), torch.tensor([0, 3, 5])).backward()
    grads = {n: p.grad for n, p in model.named_parameters()}
    assert all(grads[n] is None for n in grads if n not in NEW)
    assert torch.isfinite(grads[NEW[0]]).all() and grads[NEW[0]].abs().sum() > 0
    optimizer.step()
    after = model.state_dict()
    assert all(torch.equal(after[k], before[k]) for k in before if k not in NEW)
    assert not torch.equal(after[NEW[0]], before[NEW[0]])


def test_features_are_the_lag_spectrum_and_the_twin_is_repeatable_in_evaluation():
    torch.set_num_threads(2)
    real, twin = build(dict(repetition="add")).eval(), build(dict(repetition="scrambled")).eval()
    front = real.frontend
    x = signal(2)
    with torch.no_grad():
        filtered = front.sinc(x.reshape(32, 1, 1000)).reshape(2, 16, 16, 1000)
        phase_unit, amplitude = phase_amplitude(hilbert(filtered))
        features = front._repetition_features(phase_unit, amplitude, 20)
        r = repetition(normalized_moment(phase_unit, amplitude, 20), 8)
        assert features.shape == (2, 16, 20, 32) and not features.requires_grad
        assert torch.equal(features, torch.cat([r.real, r.imag], dim=-1))
        first = twin.frontend._repetition_features(phase_unit, amplitude, 20)
        second = twin.frontend._repetition_features(phase_unit, amplitude, 20)
        assert torch.equal(first, second) and not torch.equal(first, features)       # fixed seed in evaluation
        twin.train()
        a = twin.frontend._repetition_features(phase_unit, amplitude, 20)
        b = twin.frontend._repetition_features(phase_unit, amplitude, 20)
        assert not torch.equal(a, b)                                                  # redrawn while training


def test_twin_draws_do_not_touch_the_global_random_stream():
    torch.set_num_threads(2)
    twin = build(dict(repetition="scrambled")).train()
    x = signal(2)
    torch.manual_seed(3)
    expected = torch.rand(4)
    torch.manual_seed(3)
    with torch.no_grad():
        filtered = twin.frontend.sinc(x.reshape(32, 1, 1000)).reshape(2, 16, 16, 1000)
        twin.frontend._repetition_features(*phase_amplitude(hilbert(filtered)), 20)
    assert torch.equal(torch.rand(4), expected)


def test_a_trained_map_changes_the_tokens_of_every_band_of_the_patch():
    torch.set_num_threads(2)
    plain, arm = build().eval(), build(dict(repetition="add")).eval()
    with torch.no_grad():
        arm.frontend.repetition_weight.normal_(generator=torch.Generator().manual_seed(1))
        base = plain.frontend(signal(2))[0]
        tokens = arm.frontend(signal(2))[0]
    difference = tokens - base                                    # (B, C, nb, P, D)
    assert difference.abs().sum() > 0
    assert torch.allclose(difference, difference[:, :, :1].expand_as(difference), atol=1e-5)   # same for every band
