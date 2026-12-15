"""Synthetic checks for the frozen IIIC model export. No EEG or checkpoints needed."""
import json
from pathlib import Path

import numpy as np
import pytest
import torch
import yaml

from paclock_bench.models.build import build_model
from scripts.experiments import iiic_shape_models as replay

ROOT = Path(__file__).resolve().parents[1]


def fixture_model(arm):
    torch.manual_seed(123)
    cfg = yaml.safe_load((ROOT / "configs/model/iiic-identity-control.yaml").read_text())
    cfg["model_kwargs"]["pac_token_mode"] = arm
    model = build_model(cfg, (16, 2000)).eval().requires_grad_(False)
    # Untrained quadrature starts at zero. Nonzero weights test real/imag interleaving.
    model.frontend.waveform_quadrature.weight.normal_(0, 0.03)
    return model


@pytest.fixture(autouse=True)
def limit_threads():
    saved = torch.get_num_threads()
    torch.set_num_threads(2)
    with torch.random.fork_rng(devices=[]):
        yield
    torch.set_num_threads(saved)


def test_pool_preserves_band_and_coordinate():
    band = torch.arange(16, dtype=torch.float32)[None, None, :, None, None]
    coord = torch.arange(128, dtype=torch.float32)[None, None, None, None, :]
    grid = (1000 * band + coord).expand(2, 16, 16, 40, 128)
    want = (1000 * band + coord).flatten(1).expand(2, 2048)
    assert torch.equal(replay.pool(grid), want)
    with pytest.raises(ValueError, match="grid"):
        replay.pool(grid.transpose(2, 3))


@pytest.mark.parametrize("arm", ["measured", "identity"])
def test_pre_position_tokens_and_original_classifier(arm):
    model = fixture_model(arm)
    x = torch.randn(2, 16, 2000)
    x[0, 3] = 0
    reference_logits = model(x)
    reference_grid = model.frontend(x)[0]
    expected = reference_grid.mean((1, 3)).flatten(1)
    validation = replay.extract_batch(model, x, validation=True, verify=True)
    assert model.frontend.pac_token_mode == arm
    assert not model.frontend._forward_hooks
    np.testing.assert_array_equal(validation[f"logits_{arm}"], reference_logits.numpy())
    np.testing.assert_array_equal(validation[arm], expected.numpy())
    assert np.isfinite(validation[arm]).all()
    train = replay.extract_batch(model, x, validation=False)
    np.testing.assert_array_equal(train[arm], validation[arm])
    if arm == "measured":
        identity = fixture_model("identity")
        identity.load_state_dict(model.state_dict(), strict=True)
        expected_content = identity.frontend(x)[0].mean((1, 3)).flatten(1)
        np.testing.assert_array_equal(train["content"], expected_content.numpy())
        assert not np.allclose(train["content"], train[arm])
    else:
        assert set(train) == {"identity"}
    with pytest.raises(ValueError, match="eval"):
        replay.extract_batch(model.train(), x, validation=False)


def test_validation_gate():
    y = np.arange(6, dtype=np.int64)
    scores = np.eye(6)
    scores[-1] = scores[0]
    assert replay.validate(y, scores, 0.8) == pytest.approx(0.8)
    with pytest.raises(ValueError, match="kappa mismatch"):
        replay.validate(y, scores, 0.8001)
    scores[0, 0] = np.nan
    with pytest.raises(ValueError, match="invalid logits"):
        replay.validate(y, scores, 0.8)


def test_input_order_and_split_boundary(tmp_path, monkeypatch):
    source = tmp_path / "input"
    source.mkdir()
    out = tmp_path / "private"
    out.mkdir()
    manifest = source / "manifest.json"
    manifest.write_text(json.dumps({"dataset": "iiic"}))
    monkeypatch.setattr(replay, "MANIFEST", replay.sha(manifest))
    for split, n in (("train", 7), ("val", 8)):
        labels = np.arange(n)[::-1] % 6
        signals = np.broadcast_to(labels[:, None, None], (n, 16, 2000)).astype("f4")
        monkeypatch.setitem(replay.COUNTS, split, np.bincount(labels).tolist())
        for name, data, hashes in (("signals", signals, replay.SIGNALS),
                                   ("labels", labels, replay.LABELS)):
            p = source / f"{split}_{name}.npy"
            np.save(p, data)
            monkeypatch.setitem(hashes, split, replay.sha(p))
    arrays = replay.inputs(source, out)
    for split, (x, y) in arrays.items():
        np.testing.assert_array_equal(x[:, 0, 0], y)
        assert replay.sha(out / f"{split}_labels.npy") == replay.LABELS[split]
    np.save(source / "train_labels.npy", np.roll(arrays["train"][1], 1))
    with pytest.raises(ValueError, match="labels mismatch"):
        replay.inputs(source, out)


def test_plan_and_checkpoint_guard(tmp_path):
    assert replay.sha(ROOT / "experiments/audits/iiic-shape-plan-20261215.md") == replay.PLAN
    path = tmp_path / "wrong.pt"
    path.write_bytes(b"invalid file")
    with pytest.raises(ValueError, match="checkpoint mismatch"):
        replay.restore(path, "measured", "cpu")
