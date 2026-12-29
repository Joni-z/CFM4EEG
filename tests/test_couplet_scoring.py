"""Synthetic shared-signal fixture for validation-gated scoring."""
import json
from pathlib import Path

import numpy as np
import pytest
import torch
import yaml

from paclock_bench.data.datasets import build_dataloaders
from paclock_bench.models.build import build_model
from paclock_bench.training.metrics import compute_metrics
from paclock_bench.training.run_control import RunControl
from paclock_bench.training.score_couplet import score_once
from paclock_bench.training.train import cpu_state_dict
from scripts.experiments.pack_cohorts import pack_cohort


def fixture(tmp_path, mismatch=False, base="iiic-perm"):
    torch.manual_seed(89)
    source, data, run = tmp_path / "hmc", tmp_path / "packed/hmc", tmp_path / "run"
    source.mkdir()
    patients = np.tile(np.arange(6), 6)
    labels = np.repeat(np.arange(3), 12)
    signals = np.random.default_rng(89).normal(size=(36, 4, 1000)).astype("f4")
    arrays = {"signals": signals, "labels": labels, "patient": patients, "split": (patients == 5).astype("u1")}
    for name, x in arrays.items():
        np.save(source / f"{name}.npy", x)
    meta = {"dataset": "hmc", "sample_rate_hz": 200, "window_seconds": 5, "usable_upper_frequency_hz": 35,
            "channel_names": ["F4-M1", "C4-M1", "O2-M1", "C3-M2"], "class_names": ["A", "B", "C"]}
    (source / "meta.json").write_text(json.dumps(meta))
    pack_cohort(source, data)

    root = Path(__file__).resolve().parents[1]
    cfg = yaml.safe_load((root / f"configs/couplet/{base}.yaml").read_text())
    cfg.update(dataset="hmc", data_root=str(data), device="cpu", batch_size=3, num_classes=3,
               num_workers=0, loader_signal_mode="uv_div100", val_subsample=5)
    cfg["model_kwargs"].update(d_model=8, n_bands=3, depth=1, n_heads=2, kernel_size=11, spatial_pe="index")
    train, val, test, info = build_dataloaders(cfg, include_test=False)
    assert test is None
    model = build_model(cfg, info["input_shape"]).eval()
    model.couplet.fit(train.dataset, train.batch_size)
    # A visible residual makes wrong arm, scaling or omission of saved statistics detectable.
    with torch.no_grad():
        model.couplet.weight.normal_()
        select = np.sort(np.random.default_rng(0).choice(len(val.dataset), 5, replace=False))
        rows = np.load(data / "val_rows.npy")[select]
        logits = model(torch.from_numpy(signals[rows] * .01)).numpy()
    metrics = compute_metrics(labels[rows], logits, 3)
    if mismatch:
        metrics["cohen_kappa"] += .1
    value = metrics["cohen_kappa"]
    monitor = RunControl(run, cfg, info)
    try:
        monitor.record(tag="synthetic", val_loss=1., metrics=metrics, logits=logits, labels=labels[rows],
                       lr=[0.], train_loss=None, best=value, best_state=cpu_state_dict(model))
    finally:
        monitor.restore_handlers()
    record = {"config": cfg, "best_val": value, "best_val_metrics": metrics, "selection_metric": "cohen_kappa",
              "best_val_tag": "synthetic", "test_evaluated": False}
    (run / "validation_result.json").write_text(json.dumps(record))
    (run / "provenance.json").write_text(json.dumps({"input_contract": info["input_contract"]}))
    return run, data, rows, model, signals, labels


def track_rows(monkeypatch):
    original = np.memmap.__getitem__
    reads = []

    def guarded(array, index):
        if array.ndim == 3:
            reads.append(int(index))
        return original(array, index)

    monkeypatch.setattr(np.memmap, "__getitem__", guarded)
    return reads


@pytest.mark.parametrize("base", ["iiic-perm", "wave-tuev-perm"])
def test_validation_then_only_indexed_test_rows_once(base, tmp_path, monkeypatch):
    run, data, val_rows, model, signals, labels = fixture(tmp_path, base=base)
    test_rows = np.load(data / "test_rows.npy")
    reads = track_rows(monkeypatch)
    result = score_once(run, "cpu")
    assert reads == [*val_rows, *test_rows]
    assert result["validation_replay"]["cohen_kappa"] == result["best_val"]
    out = run / "score-once"
    assert result == json.loads((out / "result.json").read_text())
    with np.load(out / "test_scores.npz") as z, torch.no_grad():
        np.testing.assert_array_equal(z["rows"], test_rows)
        np.testing.assert_array_equal(z["y"], labels[test_rows])
        expected = model(torch.from_numpy(signals[test_rows] * .01))
        torch.testing.assert_close(torch.from_numpy(z["logits"]), expected, atol=1e-5, rtol=1e-5)
    with pytest.raises(FileExistsError):
        score_once(run, "cpu")
    assert reads == [*val_rows, *test_rows]


def test_mismatch_opens_no_test_files(tmp_path, monkeypatch):
    run, data, rows, *_ = fixture(tmp_path, mismatch=True)
    for name in ("signals", "rows", "labels"):
        (data / f"test_{name}.npy").unlink()
    reads = track_rows(monkeypatch)
    with pytest.raises(ValueError, match="Validation mismatch"):
        score_once(run, "cpu")
    assert reads == rows.tolist() and not (run / "score-once").exists()


def test_changed_manifest_stops_before_loading_signals(tmp_path, monkeypatch):
    run, data, *_ = fixture(tmp_path)
    with (data / "manifest.json").open("a") as f:
        f.write("\n")
    reads = track_rows(monkeypatch)
    with pytest.raises(ValueError, match="Manifest"):
        score_once(run, "cpu")
    assert not reads and not (run / "score-once").exists()


def test_changed_index_cannot_expose_other_split_or_resume(tmp_path, monkeypatch):
    run, data, rows, *_ = fixture(tmp_path)
    np.save(data / "test_rows.npy", rows)
    reads = track_rows(monkeypatch)
    with pytest.raises(ValueError, match="changed split index"):
        score_once(run, "cpu")
    with pytest.raises(FileExistsError):
        score_once(run, "cpu")
    assert reads == rows.tolist()
