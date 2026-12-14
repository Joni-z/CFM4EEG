"""Frozen add-on training: checkpoint loading, freezing, neutral start, control twins."""
import copy
import math
from pathlib import Path

import pytest
import torch
import yaml

from paclock_bench.models.build import build_model
from paclock_bench.models.paclock.frontend.triaxial import TriAxialFrontend, patch_pac_vector
from paclock_bench.training.addon import freeze_except, load_init_checkpoint

ROOT = Path(__file__).resolve().parents[1]
SCALE = ["frontend.scale_proj.weight", "frontend.scale_proj.bias"]
ALIGN = ["frontend.alignment_weight"]
ARMS = {
    "long": (dict(pac_patch_len=[50, 1000], pac_scale_init="first"), SCALE),
    "long_shift": (dict(pac_patch_len=[50, 1000], pac_scale_init="first",
                        pac_window_surrogate="circular_shift"), SCALE),
    "align": (dict(broadband_alignment="add"), ALIGN),
    "align_power": (dict(broadband_alignment="power", alignment_affine=[0.4, 0.1]), ALIGN),
    "both": (dict(pac_patch_len=[50, 1000], pac_scale_init="first", broadband_alignment="add"),
             SCALE + ALIGN),
}


def reference_config():
    return yaml.safe_load((ROOT / "configs/model/tuev-select-reference.yaml").read_text())


def build(extra=None, seed=2):
    cfg = reference_config()
    cfg["model_kwargs"].update(extra or {})
    torch.manual_seed(seed)
    return build_model(cfg, (16, 1000))


def signal(batch=3):
    return torch.randn(batch, 16, 1000, generator=torch.Generator().manual_seed(19))


@pytest.fixture(scope="module")
def reference(tmp_path_factory):
    torch.set_num_threads(2)
    model = build().eval()
    # A trained reference has non-initial weights everywhere; perturb all of them.
    generator = torch.Generator().manual_seed(7)
    with torch.no_grad():
        for parameter in model.parameters():
            parameter.add_(0.02 * torch.randn(parameter.shape, generator=generator))
    path = tmp_path_factory.mktemp("reference") / "best.pt"
    torch.save({"model": model.state_dict(), "config": reference_config()}, path)
    with torch.no_grad():
        logits = model(signal())
    return model, path, logits


@pytest.mark.parametrize("arm", list(ARMS))
def test_arm_starts_as_reference_and_only_new_parameters_train(reference, arm):
    base, path, expected = reference
    extra, new = ARMS[arm]
    model = build(extra, seed=5)          # a different seed: every shared tensor must come from the file
    report = load_init_checkpoint(model, str(path), new)
    assert report == {"loaded": len(base.state_dict()), "new": sorted(new)}
    state = model.state_dict()
    assert all(torch.equal(state[k], v) for k, v in base.state_dict().items())
    model.eval()
    with torch.no_grad():
        assert torch.equal(model(signal()), expected)

    patterns = sorted({n.rsplit(".", 1)[0] + ".*" if "scale_proj" in n else n for n in new})
    trainable = freeze_except(model, patterns)
    assert sorted(trainable) == sorted(new)
    assert {n for n, p in model.named_parameters() if p.requires_grad} == set(new)
    assert not [m for m in model.modules() if isinstance(m, torch.nn.modules.batchnorm._NormBase)]
    before = copy.deepcopy(model.state_dict())
    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=1e-2, weight_decay=0.0)
    model.train()
    torch.manual_seed(0)
    loss = torch.nn.functional.cross_entropy(model(signal()), torch.tensor([0, 3, 5]))
    loss.backward()
    grads = {n: p.grad for n, p in model.named_parameters()}
    assert all(grads[n] is None for n in grads if n not in new)
    assert all(torch.isfinite(grads[n]).all() and grads[n].abs().sum() > 0 for n in new)
    optimizer.step()
    after = model.state_dict()
    assert all(torch.equal(after[k], before[k]) for k in before if k not in new)
    assert all(not torch.equal(after[k], before[k]) for k in new)


def test_init_checkpoint_rejects_undeclared_differences(reference):
    _, path, _ = reference
    with pytest.raises(ValueError, match="init_checkpoint mismatch"):
        load_init_checkpoint(build(ARMS["both"][0]), str(path), ALIGN)        # scale_proj not declared
    with pytest.raises(ValueError, match="init_checkpoint mismatch"):
        load_init_checkpoint(build(ARMS["align"][0]), str(path), SCALE + ALIGN)  # declared but not in model
    with pytest.raises(ValueError, match="init_checkpoint mismatch"):
        load_init_checkpoint(build(), str(path), ALIGN)
    assert load_init_checkpoint(build(), str(path), [])["new"] == []
    with pytest.raises(ValueError, match="match nothing"):
        freeze_except(build(), ["frontend.alignment_weight"])
    with pytest.raises(ValueError, match="must not be empty"):
        freeze_except(build(), [])


def test_controls_are_off_by_default_and_add_no_tensor():
    torch.set_num_threads(2)
    plain, explicit = build(), build(dict(pac_window_surrogate="none"))
    assert plain.state_dict().keys() == explicit.state_dict().keys()
    assert all(torch.equal(v, explicit.state_dict()[k]) for k, v in plain.state_dict().items())
    assert plain.frontend.pac_window_surrogate == "none" and plain.frontend.alignment_affine == (1.0, 0.0)
    for arm, twin in (("long", "long_shift"), ("align", "align_power")):
        a, b = build(ARMS[arm][0]), build(ARMS[twin][0])
        assert a.state_dict().keys() == b.state_dict().keys()
        assert all(torch.equal(v, b.state_dict()[k]) for k, v in a.state_dict().items())
    with pytest.raises(ValueError, match="alignment_affine"):
        build(dict(broadband_alignment="add", alignment_affine=[1.0, 0.0]))
    with pytest.raises(ValueError, match="pac_window_surrogate"):
        build(dict(pac_window_surrogate="circular_shift"))


def options(**extra):
    return dict(n_bands=4, hidden_dim=8, sample_rate=200, patch_len=50, kernel_size=101,
                tokenizer_mode="pac_interaction", interaction_mode="rotation", pac_token_mode="measured",
                filter_range=(2.0, 60.0), **extra)


def test_band_power_twin_ignores_phase_and_applies_the_affine_map():
    amplitude = torch.rand(2, 3, 4, 200, generator=torch.Generator().manual_seed(1)) + 0.1
    raw = TriAxialFrontend(**options(broadband_alignment="power"))._band_power(amplitude, 4)
    mapped = TriAxialFrontend(**options(broadband_alignment="power", alignment_affine=(0.5, -0.2)))._band_power(amplitude, 4)
    expected = torch.log1p(amplitude.reshape(2, 3, 4, 4, 50).mean(-1)).mean(2)
    torch.testing.assert_close(raw, expected)
    torch.testing.assert_close(mapped, 0.5 * expected - 0.2)
    assert raw.shape == (2, 3, 4) and not raw.requires_grad
    # The scalar enters the tokens through alignment_weight only.
    front = TriAxialFrontend(**options(broadband_alignment="power"))
    x = torch.randn(2, 3, 200, generator=torch.Generator().manual_seed(2))
    base = front(x)[0]
    with torch.no_grad():
        front.alignment_weight.fill_(0.3)
    scalar = front._band_power(torch.view_as_complex(torch.stack(
        [front.sinc(x.reshape(6, 1, 200)).reshape(2, 3, 4, 200)] * 2, -1)).abs() * 0 + 1.0, 4)
    assert scalar.shape == (2, 3, 4)
    assert not torch.equal(front(x)[0], base)


def test_circular_shift_breaks_coupling_and_keeps_the_first_window():
    torch.set_num_threads(2)
    rate, length = 200, 1000
    t = torch.arange(length) / rate
    generator = torch.Generator().manual_seed(3)
    # 40 Hz amplitude locked to the phase of a 6 Hz rhythm whose frequency drifts, so the
    # rhythm is not periodic and a shift in time removes the alignment. (For a perfectly
    # periodic slow rhythm a shift keeps |Z| and only turns its angle.)
    drift = torch.randn(4, 2, length, generator=generator).cumsum(-1) * 0.15
    slow = 2 * math.pi * 6.0 * t + drift
    x = torch.sin(slow) + (1 + torch.cos(slow)) * torch.sin(2 * math.pi * 40.0 * t)
    x = (x + 0.05 * torch.randn(4, 2, length, generator=generator)).float()
    real = TriAxialFrontend(**options(pac_patch_len=[50, 1000], pac_scale_init="first"))
    twin = TriAxialFrontend(**options(pac_patch_len=[50, 1000], pac_scale_init="first",
                                      pac_window_surrogate="circular_shift"))
    twin.load_state_dict(real.state_dict())
    seen = {}

    def spy(name):
        def moment(phase, amplitude, P, normalize=True):
            seen.setdefault(name, []).append((amplitude.detach().clone(), patch_pac_vector(phase, amplitude, P, normalize)))
            return seen[name][-1][1]
        return moment

    import paclock_bench.models.paclock.frontend.triaxial as module
    original = module.patch_pac_vector
    try:
        outputs = {}
        for name, front in (("real", real), ("twin", twin)):
            module.patch_pac_vector = spy(name)
            outputs[name] = front(x)
    finally:
        module.patch_pac_vector = original
    (amp_short, z_short), (amp_long, z_long) = seen["real"]
    (twin_amp_short, twin_z_short), (twin_amp_long, twin_z_long) = seen["twin"]
    # The 0.25 s moment, the returned coupling and (at the neutral start) the tokens are untouched.
    assert torch.equal(twin_z_short, z_short) and torch.equal(twin_amp_short, amp_short)
    assert torch.equal(outputs["twin"][1], outputs["real"][1])
    assert torch.equal(outputs["twin"][0], outputs["real"][0])
    # Each envelope is the same series rotated by the sample's offset.
    offsets = TriAxialFrontend._surrogate_offsets(4, length, x.device)
    assert offsets.min() >= length // 4 and offsets.max() <= 3 * length // 4
    assert torch.equal(offsets, TriAxialFrontend._surrogate_offsets(4, length, x.device))
    for b in range(4):
        assert torch.equal(twin_amp_long[b], amp_long[b].roll(int(offsets[b]), dims=-1))
    torch.testing.assert_close(twin_amp_long.sort(-1).values, amp_long.sort(-1).values)
    # The strongest slow-to-fast 5 s moment collapses once the alignment is broken.
    pair = z_long.abs().mean(dim=(0, 1, 2)).triu(1).flatten().argmax()
    strong = z_long.abs().flatten(-2)[..., pair].mean()
    broken = twin_z_long.abs().flatten(-2)[..., pair].mean()
    assert broken < 0.5 * strong
    # With the second half of the projection in use, the twin's tokens differ.
    with torch.no_grad():
        for front in (real, twin):
            front.scale_proj.weight[:, 8:] = 0.1
    assert not torch.equal(real(x)[0], twin(x)[0])


def test_trainer_runs_a_validation_only_addon(tmp_path, monkeypatch):
    """Whole trainer path: load, freeze, validate the starting model, train, never open the test split."""
    import json
    import sys

    import numpy as np

    from paclock_bench.training import train

    torch.set_num_threads(2)
    data = tmp_path / "tuev"
    data.mkdir()
    rng = np.random.default_rng(0)
    manifest = dict(dataset="tuev", protocol=dict(sample_rate=200, normalization="div100"),
                    splits={s: dict(n_windows=12, shape=[16, 1000]) for s in ("train", "val", "test")})
    (data / "manifest.json").write_text(json.dumps(manifest))
    for split in ("train", "val"):
        np.save(data / f"{split}_signals.npy", rng.standard_normal((12, 16, 1000)).astype(np.float32))
        np.save(data / f"{split}_labels.npy", (np.arange(12) % 6).astype(np.int64))
    cfg = reference_config()
    cfg.update(data_root=str(data), device="cpu", num_workers=0, batch_size=4, epochs=1, run_monitor=True)
    cfg["model_kwargs"].update(depth=1)
    torch.manual_seed(2)
    base = build_model(cfg, (16, 1000))
    with torch.no_grad():
        for parameter in base.parameters():
            parameter.add_(0.02 * torch.randn(parameter.shape))
    checkpoint = tmp_path / "reference.pt"
    torch.save({"model": base.state_dict()}, checkpoint)
    cfg["model_kwargs"].update(ARMS["both"][0])
    cfg.update(name="addon", lr=1e-2, weight_decay=0.0, init_checkpoint=str(checkpoint),
               init_new_parameters=SCALE + ALIGN,
               trainable_parameters=["frontend.scale_proj.*", "frontend.alignment_weight"],
               validate_at_start=True, evaluate_test=False)
    path = tmp_path / "addon.yaml"
    path.write_text(yaml.safe_dump(cfg))
    monkeypatch.setattr(sys, "argv", ["train", "--config", str(path), "--seed", "2", "--out", str(tmp_path / "runs")])
    train.main()
    run = tmp_path / "runs/addon/seed2"
    assert not (run / "result.json").exists() and not (run / "test_scores.npz").exists()
    result = json.loads((run / "validation_result.json").read_text())
    assert result["test_evaluated"] is False and len(result["val_curve"]) == 2
    history = json.loads((run / "progress.json").read_text())["history"]
    assert history[0]["tag"] == "init |"
    # The starting model is recorded but is not a selection candidate.
    assert result["best_val_index"] == 1 and result["best_val_tag"].startswith("epoch")
    groups = json.loads((run / "optimizer_groups.json").read_text())
    assert sorted(n for g in groups for n in g["parameters"]) == sorted(SCALE + ALIGN)
    # The starting model's validation logits are the reference's.
    base.eval()
    x = torch.from_numpy(np.load(data / "val_signals.npy"))
    with torch.no_grad():
        expected = base(x).argmax(-1)
    confusion = np.array(history[0]["confusion"])
    assert confusion.sum(0).tolist() == np.bincount(expected.numpy(), minlength=6).tolist()
    # Frozen tensors are unchanged in the selected checkpoint.
    saved = torch.load(run / "best.pt", map_location="cpu", weights_only=False)["model"]
    assert all(torch.equal(saved[k], v) for k, v in base.state_dict().items())


def test_report_quantities_match_reference_implementations():
    import importlib.util

    import numpy as np
    from sklearn.metrics import balanced_accuracy_score, cohen_kappa_score, roc_auc_score

    spec = importlib.util.spec_from_file_location("frozen_addon_report", ROOT / "scripts/experiments/frozen_addon_report.py")
    report = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(report)
    rng = np.random.default_rng(0)
    y = rng.integers(6, size=3000)
    logits = {arm: (rng.standard_normal((3000, 6)) + 1.5 * np.eye(6)[y]).astype(np.float32) for arm in ("T0", "A", "A-ctrl")}
    logits["A"][:, 0] = np.round(logits["A"][:, 0])          # ties
    model = {a: dict(pred=z.argmax(-1), prob=report.probabilities(z), odds=report.true_class_log_odds(z, y))
             for a, z in logits.items()}
    out = report.stats(y, model)
    for arm, z in logits.items():
        p = report.probabilities(z)
        np.testing.assert_allclose(out[f"{arm}.kappa"], cohen_kappa_score(y, z.argmax(-1)))
        np.testing.assert_allclose(out[f"{arm}.balanced_acc"], balanced_accuracy_score(y, z.argmax(-1)))
        for k, name in enumerate(report.CLASSES):
            np.testing.assert_allclose(out[f"{arm}.auc.{name}"], roc_auc_score(y == k, p[:, k]))
        own = p[np.arange(3000), y]
        np.testing.assert_allclose(model[arm]["odds"], np.log(own) - np.log1p(-own), rtol=1e-9)
    d = model["A"]["odds"] - model["A-ctrl"]["odds"]
    per_class = np.array([d[y == k].mean() for k in range(6)])
    np.testing.assert_allclose(out["A-A-ctrl.logodds.balanced"], per_class.mean())
    np.testing.assert_allclose(out["A-A-ctrl.logodds.windows"], d.mean())
    np.testing.assert_allclose(out["A-A-ctrl.logodds.periodic_minus_rest"],
                               per_class[[1, 2]].mean() - per_class[[0, 3, 4, 5]].mean())
    draws = list(zip(report.block_draws(29421), range(3)))
    assert all(len(rows) <= 80 * 368 and (np.diff(rows[:368]) == 1).all() for rows, _ in draws)
    assert int(np.ceil(29421 / report.BLOCK)) == 80
    assert report.verdict(dict(value=0.2, ci95=[0.1, 0.3]))["label"] == "held"
    assert report.verdict(dict(value=0.2, ci95=[-0.1, 0.3]))["label"] == "held, not resolved"
    assert report.verdict(dict(value=-0.2, ci95=[-0.3, -0.1]), -1.0)["label"] == "held"
    assert report.verdict(dict(value=-0.2, ci95=[-0.3, 0.1]))["label"] == "not held, not resolved"
