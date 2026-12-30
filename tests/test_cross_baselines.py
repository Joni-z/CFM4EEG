"""Source recipe and transfer contracts. Synthetic train/val only."""
import csv
import json
from itertools import product

import numpy as np
import pytest
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from scripts.experiments import cross_baselines as c2
from scripts.experiments import cross_dataset as l14


@pytest.mark.parametrize("source,arm", list(product(c2.OTHER, c2.ARMS)))
def test_all_three_historical_recipes(source, arm):
    cfg = c2.configuration(source, arm)
    with (c2.ROOT / "experiments/runs.csv").open(encoding="utf-8-sig") as f:
        rows = {r["record_id"]: r for r in csv.DictReader(f) if r["record_id"] in cfg["source_records"]}
    assert sorted(r["seed"] for r in rows.values()) == ["0", "1", "2"]
    for r in rows.values():
        assert r["recipe_id"] == cfg["recipe_id"] and r["dataset"] == source
        assert r["test_windows"] == {"tuev": "29421", "iiic": "15780"}[source]
        assert round(float(r["n_params_M"]) * 1e6) == cfg["parameters"]
        attrs = json.loads(r["config_json"])
        for key in ("epochs", "batch_size", "optimizer", "scheduler", "patience", "eval_every_steps",
                    "pretrained", "num_classes", "sample_rate", "lr", "grad_clip", "weight_decay",
                    "label_smoothing", "loss", "model", "multi_lr"):
            assert attrs.get(key) == cfg.get(key)
        assert attrs["model_kwargs"]["dropout"] == cfg["model_kwargs"]["dropout"]
    assert not cfg["evaluate_test"] and not cfg["train_drop_last"] and cfg["select_metric"] == "cohen_kappa"


@pytest.mark.parametrize("h,n", [(5, 11), (11, 5), (5, 10), (10, 5)])
def test_steps_do_not_mix_leads_or_features(h, n):
    x = torch.zeros(2, 16, h, 4)
    x[0, 5, :, 2] = torch.arange(h) + 1
    assert c2.match_steps(x, h) is x
    z = c2.match_steps(x, n)
    assert z.shape == (2, 16, n, 4)
    assert torch.count_nonzero(z) == n
    assert torch.all(z[0, 5, :, 2].diff() > 0)
    if h == 10:
        torch.testing.assert_close(z[0, 5, :, 2], torch.arange(1.5, 10, 2))
    if h == 5:
        assert z[0, 5, 0, 2] == 1 and z[0, 5, -1, 2] == 5


@pytest.mark.parametrize("source", c2.OTHER)
def test_native_source_length_logits(source):
    x = torch.arange(2 * 16 * l14.LENGTH[c2.OTHER[source]], dtype=torch.float32).reshape(2, 16, -1)
    calls = []

    def net(block):
        assert block.shape == (2, 16, l14.LENGTH[source])
        calls.append(block)
        return block[:, :6, 4].square()

    actual = c2.native_logits(net, x, source)
    if source == "tuev":
        assert len(calls) == 2 and torch.equal(torch.cat(calls, -1), x)
        expected = (x[:, :6, 4].square() + x[:, :6, 1004].square()) / 2
    else:
        assert len(calls) == 1 and torch.equal(calls[0], x.repeat(1, 1, 2))
        expected = x[:, :6, 4].square()
    torch.testing.assert_close(actual, expected, rtol=0, atol=0)
    with pytest.raises(ValueError, match="target length"):
        c2.native_logits(net, x[:, :, :500], source)


def synthetic(root, target, monkeypatch):
    folder = root / target
    folder.mkdir()
    monkeypatch.setitem(l14.WINDOWS, target, 360)
    for s in ("train", "val"):
        labels = np.tile([*l14.SHARED[target], 4], 60)
        np.save(folder / f"{s}_labels.npy", labels)
        x = np.zeros((len(labels), 16, l14.LENGTH[target]), "f4")
        x[:, 0, 0] = np.arange(len(x)) + .0001
        np.save(folder / f"{s}_signals.npy", x)
        if target == "tuev":
            np.save(folder / f"{s}_patient.npy", np.arange(len(x)) // 40)
        else:
            np.save(folder / f"{s}_rows.npy", np.arange(len(x)))
    return folder


class Six(nn.Module):
    def forward(self, x):
        return torch.arange(6)[None, :] + x[:, 0, 0, None]


@pytest.mark.parametrize("source", c2.OTHER)
def test_target_order_and_shared_classes(source, tmp_path, monkeypatch):
    target = c2.OTHER[source]
    folder = synthetic(tmp_path, target, monkeypatch)
    z, digest, gaps = c2.target_pass(folder, source, Six())
    assert z.shape == (360, 3)
    cols = [5, 2, 1] if source == "tuev" else [0, 2, 3]
    np.testing.assert_allclose(z[0], np.array(cols) + .0001, atol=1e-6)
    np.testing.assert_allclose(z[3], np.array(cols) + 4, atol=.0002)
    np.testing.assert_array_equal(z[:180], z[180:])
    assert bool(gaps) == (target == "iiic")
    if target == "iiic":
        rows, _ = l14.shared(folder, target)
        for s in ("train", "val"):
            ix = rows[s] if s == "train" else np.arange(240)
            for field in ("signals", "labels"):
                path = folder / f"{s}_{field}.npy"
                val = np.load(path)[ix]
                np.save(path, val.astype("f2") if field == "signals" else val)
            np.save(folder / f"{s}_rows.npy", ix)
    assert c2.target_pass(folder, source, cached=True)[1] == digest
    a = np.load(folder / "val_signals.npy")
    a[0, 0, 0] += 1
    np.save(folder / "val_signals.npy", a)
    assert c2.target_pass(folder, source, cached=True)[1] != digest
    with pytest.raises(ValueError, match="Unsupported split"):
        c2.signals(folder, target, "unregistered")


@pytest.mark.parametrize("source", c2.OTHER)
def test_paired_statistics_and_report_binding(source, tmp_path, monkeypatch):
    target = c2.OTHER[source]
    folder = synthetic(tmp_path, target, monkeypatch)
    _, y = l14.shared(folder, target)
    if target == "iiic":
        with pytest.raises(ValueError, match="requires IIIC patient maps"):
            c2.comparison({target: folder}, tmp_path, source, tmp_path, tmp_path)
        maps = tmp_path / "iiic_patient"
        maps.mkdir()
        for i, split in enumerate(("train", "val")):
            np.save(folder / f"{split}_rows.npy", 2 * np.arange(240) + 1)
            by_row = np.full(480, -1)
            by_row[1::2] = i * 6 + np.arange(240) // 40
            np.save(maps / f"{split}_patient.npy", by_row)
            path = folder / f"{split}_signals.npy"
            np.save(path, np.load(path).astype("f2"))
    _, digest, _ = c2.target_pass(folder, source, cached=True)
    z = {f"{arm}{seed}": np.eye(3)[y if arm == "real" else (y + 1) % 3]
         for arm in l14.ARMS for seed in c2.SEEDS}
    np.savez(tmp_path / f"logits-{source}-{target}.npz", **z)
    folders = {target: folder}
    ref = l14.direction(folders, tmp_path, source, target, c2.SEEDS)
    report = tmp_path / "cross-dataset.json"
    report.write_text(json.dumps({"checks": {}, "own_validation": {}, f"{source}->{target}": ref}))
    for arm, seed in product(c2.ARMS, c2.SEEDS):
        path = tmp_path / f"{source}-{arm}-{seed}.npz"
        fields = dict(token=z[f"off{seed}"], native=z[f"off{seed}"], digest=digest, source=source, arm=arm, seed=seed,
                      gaps=np.zeros((2, 2 if target == "iiic" else 0)),
                      kappa=.51, best_val=.51, checkpoint="x", recipe=c2.configuration(source, arm)["recipe_id"])
        np.savez(path, **fields)
    got = c2.comparison(folders, tmp_path, source, tmp_path, tmp_path)
    assert got["c1_controls"] == ref
    assert got["leads_all"] and "passed" not in got
    assert got["clusters"] == ref["clusters"] == (12 if target == "iiic" else 6)
    assert got["unit"] == ref["unit"] == "patient"
    for name in c2.ARMS:
        assert got["selected"][name]["variant"] == f"{name}_token"
        for method in c2.METHODS:
            key = f"{name}_{method}"
            assert got["pairs"]["real-" + key] == ref["pairs"]["real-off"]
            assert got["delta"][key] == pytest.approx(1.5)
            assert got["mean"][key] == ref["mean"]["off"]
    for seed in c2.SEEDS:
        np.savez(tmp_path / f"{source}-{arm}-{seed}.npz", **dict(fields, seed=seed, native=z["real2"]))
    assert not c2.comparison(folders, tmp_path, source, tmp_path, tmp_path)["leads_all"]
    np.savez(path, **dict(fields, gaps=np.full((2, 2), .02)))
    with pytest.raises(ValueError, match="precision"):
        c2.comparison(folders, tmp_path, source, tmp_path, tmp_path)
    for override in (dict(digest="wrong"), dict(seed=1), dict(best_val=.49), dict(recipe="other")):
        np.savez(path, **dict(fields, **override))
        with pytest.raises(ValueError, match="Wrong target or model"):
            c2.comparison(folders, tmp_path, source, tmp_path, tmp_path)

    # No per-seed picking. One token win vs two native wins yields mean .5, not 1.
    for seed in c2.SEEDS:
        token = "real0" if seed == 0 else "off0"
        native = "off0" if seed == 0 else "real0"
        np.savez(tmp_path / f"{source}-reve-{seed}.npz",
                 **dict(fields, arm="reve", seed=seed, token=z[token], native=z[native],
                        recipe=c2.configuration(source, "reve")["recipe_id"]))
    first = c2.comparison(folders, tmp_path, source, tmp_path, tmp_path, batch="reve")
    assert first["pending"] == ["cb_pre", "cb_scratch"]
    assert first["leads_all"] is None and first["leads_batch"]
    assert first["selected"]["reve"] == dict(variant="reve_native", kappa=.5, delta=.5)

    report.write_text(json.dumps({"checks": {}, "own_validation": {}, f"{source}->{target}": {}}))
    with pytest.raises(ValueError, match="C1 replay mismatch"):
        c2.comparison(folders, tmp_path, source, tmp_path, tmp_path)


def test_source_first_strict_peak_and_patience(monkeypatch):
    cfg = dict(c2.configuration("tuev", "reve"), patience=2, epochs=8)
    x = torch.eye(6)
    dataset = TensorDataset(x, torch.arange(6))
    dataset.labels = np.arange(6)
    batches = DataLoader(dataset, batch_size=6)
    net = nn.Linear(6, 6)
    scores = iter([.4, .5, .5, .3])
    states = []

    def kappa(actual, pred):
        states.append(net.weight.detach().clone())
        return next(scores)

    monkeypatch.setattr(c2, "cohen_kappa_score", kappa)
    best, curve = c2.fit(net, cfg, batches, batches, "cpu")
    assert curve == [.4, .5, .5, .3]
    assert torch.equal(best["weight"], states[1]) and not torch.equal(best["weight"], states[-1])


def test_bad_input_manifest_is_rejected_before_loader(tmp_path):
    (tmp_path / "iiic").mkdir()
    (tmp_path / "iiic" / "manifest.json").write_text("{}")
    with pytest.raises(ValueError, match="Wrong manifest"):
        c2.source_folder(tmp_path, "iiic")
