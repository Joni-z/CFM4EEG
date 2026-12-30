"""One host training must give the same branch as training the branch alongside it."""
import json
import random

import numpy as np
import pytest
import torch
import yaml
from torch import nn

from paclock_bench.models.build import build_model
from paclock_bench.models.couplet import window_keys
from paclock_bench.training.recipe_runtime import make_schedule
from paclock_bench.training.train import batch_to_device, build_optimizer, clip_gradients, host_loss
from scripts.experiments import couplet_replay
from tests.test_couplet import CONFIGS, windows


def test_replayed_branches_equal_joint_training(tmp_path):
    cfg = yaml.safe_load((CONFIGS / "separate/tuev-off.yaml").read_text())
    cfg["model_kwargs"].update(d_model=8, depth=1, n_heads=2, spatial_pe="index", augmentations=["jitter0.05"])
    cfg.update(epochs=3, batch_size=4, lr=.01)
    x, y = torch.randn(18, 4, 1000), torch.arange(18) % 6
    val, val_y = torch.randn(30, 4, 1000), torch.arange(30) % 6
    criterion = nn.CrossEntropyLoss(label_smoothing=.1)

    def train(arm):
        c = json.loads(json.dumps(cfg))
        if arm:
            c["model_kwargs"]["couplet"] = arm
        random.seed(3)
        torch.manual_seed(3)
        model = build_model(c, x.shape[1:])
        optimizer = build_optimizer(model, c)
        if arm:
            model.couplet.fit(windows(x), 5)
            model.couplet.separate = True
        schedule, curve = make_schedule(optimizer, c, 5), []
        for epoch in range(3):
            model.train()
            log, order = [], np.random.default_rng(epoch).permutation(len(x))
            for i in range(0, len(x), 4):
                raw, labels, kwargs = batch_to_device((x[order[i:i + 4]], y[order[i:i + 4]]), "cpu", c)
                logits = model(raw, **kwargs)
                log.append((window_keys(raw), labels.numpy(), logits.detach().numpy()))
                optimizer.zero_grad()
                (criterion(logits, labels) + host_loss(model, criterion, labels)).backward()
                clip_gradients(model, c["grad_clip"])
                optimizer.step()
                schedule.step()
            model.eval()
            with torch.no_grad():
                raw, _, kwargs = batch_to_device((val, val_y), "cpu", c)
                scores = model(raw, **kwargs)
            curve.append(couplet_replay.compute_metrics(val_y.numpy(), scores.numpy(), 6)["cohen_kappa"])
            if not arm:
                keys, labels, logits = (np.concatenate(v) for v in zip(*log))
                np.savez(tmp_path / f"host_scores_{epoch:02d}.npz", keys=keys, y=labels, logits=logits,
                         val_logits=scores.numpy(), steps=len(log))
        return model, curve

    _, curve = train(None)
    (tmp_path / "validation_result.json").write_text(json.dumps({"config": cfg, "val_curve": curve}))
    result = couplet_replay.replay(tmp_path, x.numpy(), val.numpy(), val_y.numpy(), "cpu")
    kept = torch.load(tmp_path / "replay_weights.pt")
    for arm in ("real", "perm"):
        model, joint = train(arm)
        assert model.couplet.weight.count_nonzero()
        torch.testing.assert_close(kept[arm]["weights"][-1], model.couplet.weight.detach(), rtol=1e-4, atol=1e-6)
        torch.testing.assert_close(kept[arm]["center"], model.couplet.center)
        assert [m["cohen_kappa"] for m in result["arms"][arm]] == pytest.approx(joint)
    (tmp_path / "host_scores_02.npz").unlink()
    with pytest.raises(ValueError, match="Unfinished"):
        couplet_replay.replay(tmp_path, x.numpy(), val.numpy(), val_y.numpy(), "cpu")


def test_unknown_windows_are_refused():
    with pytest.raises(ValueError, match="not in the training split"):
        couplet_replay.rows_of(np.array([3, 1, 2], dtype=np.uint64), np.array([4], dtype=np.uint64))


def test_triaxial_configs_share_the_recorded_recipe():
    configs = {p.stem: yaml.safe_load(p.read_text()) for p in (CONFIGS / "triaxial").glob("*.yaml")}
    assert set(configs) == {"tuev", "iiic"}
    for name, c in configs.items():
        assert c["evaluate_test"] is False and c["log_host_scores"] is True and "couplet" not in c["model_kwargs"]
        assert c["model_kwargs"]["freq_mixer"] == "attention" and "space_over_bands" not in c["model_kwargs"]
        c["dataset"], c["data_root"], c["name"] = "", "", ""
    assert configs["tuev"] == configs["iiic"]
