import hashlib
import json
from pathlib import Path
import pickle

import numpy as np
import pytest
import torch
import yaml

from paclock_bench.data.datasets import build_dataloaders
from paclock_bench.models.build import build_model
from paclock_bench.models.paclock.montage import coords_for
from paclock_bench.training.losses import build_loss
from paclock_bench.training.metrics import primary_metric
from scripts.experiments.pack_cohorts import pack_cohort, validation_patients


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("preload", [True, False])
def test_indexed_pack(tmp_path, preload):
    source = tmp_path / "hmc"
    source.mkdir()
    dest = tmp_path / "_packed" / "hmc"
    patients = np.tile(np.arange(6), 2)
    labels = np.repeat([0, 1], 6)
    split = (patients == 5).astype(np.uint8)
    signals = np.broadcast_to(np.arange(1, 13, dtype=np.float32)[:, None, None],
                              (12, 4, 6000))
    for name, array in (("signals", signals), ("labels", labels), ("patient", patients), ("split", split)):
        np.save(source / f"{name}.npy", array)
    meta = {
        "dataset": "hmc", "sample_rate_hz": 200, "window_seconds": 30,
        "channel_names": ["F4-M1", "C4-M1", "O2-M1", "C3-M2"],
        "class_names": ["W", "N1"], "usable_upper_frequency_hz": 35,
    }
    (source / "meta.json").write_text(json.dumps(meta))

    pack_cohort(source, dest)
    cfg = {"data_root": str(dest), "dataset": "hmc", "sample_rate": 200,
           "loader_signal_mode": "uv_div100", "preload": preload, "num_workers": 0}
    *loaders, info = build_dataloaders(cfg)
    manifest = info["manifest"]
    second = tmp_path / "second" / "hmc"
    pack_cohort(source, second)
    assert (dest / "manifest.json").read_bytes() == (second / "manifest.json").read_bytes()
    for path in source.iterdir():
        assert manifest["source_sha256"][path.name] == hashlib.sha256(path.read_bytes()).hexdigest()
    for filename, digest in manifest["packed_sha256"].items():
        assert hashlib.sha256((dest / filename).read_bytes()).hexdigest() == digest
    assert "subjects" not in manifest["splits"]["test"]
    assert info["input_contract"]["stored_units"] == "microvolts"
    assert info["input_contract"]["manifest_sha256"] == hashlib.sha256(
        (dest / "manifest.json").read_bytes()
    ).hexdigest()

    expected_val = min(range(5), key=lambda p: hashlib.sha256(f"hmc:val:{p}".encode()).digest())
    expected = (set(range(5)) - {expected_val}, {expected_val}, {5})
    for name, loader, split_patients in zip(("train", "val", "test"), loaders, expected):
        ds = loader.dataset
        rows = np.flatnonzero(np.isin(patients, list(split_patients)))
        np.testing.assert_array_equal(np.load(dest / f"{name}_rows.npy"), rows)
        np.testing.assert_array_equal(ds.labels, labels[rows])
        assert ds.class_counts().tolist() == [len(split_patients)] * 2
        assert manifest["splits"][name]["class_patient_counts"] == {
            "0": len(split_patients), "1": len(split_patients),
        }
        assert (dest / f"{name}_signals.npy").samefile(source / "signals.npy")
        # In RAM a split holds its own rows and nothing of the other splits.
        assert isinstance(ds.signals, np.memmap) != preload
        assert len(ds.signals) == (len(rows) if preload else len(signals))
        assert (ds.rows is None) == preload
        for i, row in enumerate(rows):
            signal, label = ds[i]
            np.testing.assert_allclose(signal.numpy(), signals[row] / 100, rtol=1e-7)
            assert label == labels[row]
        serialized = pickle.dumps(ds)
        assert preload or len(serialized) < 4096
        torch.testing.assert_close(pickle.loads(serialized)[0][0], ds[0][0])

    with pytest.raises(FileExistsError):
        pack_cohort(source, dest)
    np.save(dest / "val_rows.npy", [9, 4])
    with pytest.raises(ValueError, match="invalid source row index"):
        build_dataloaders(cfg)


def test_hash_split_repairs_class_coverage():
    ranked = sorted(range(10), key=lambda p: hashlib.sha256(f"cap:val:{p}".encode()).digest())
    patients = np.array(ranked)
    labels = np.array([0] * 8 + [1, 1])
    assert validation_patients("cap", patients, labels, 2) == (ranked[0], ranked[8])
    labels[-1] = 0
    with pytest.raises(ValueError, match="covers all classes"):
        validation_patients("cap", patients, labels, 2)


@pytest.mark.parametrize("cohort,shape,classes,metric,ceiling", [
    ("hmc", (4, 6000), 5, "cohen_kappa", 35),
    ("sleepedf", (2, 6000), 5, "cohen_kappa", 45),
    ("cap", (3, 1600), 3, "cohen_kappa", 30),
    ("vepiset", (16, 800), 2, "auroc", 70),
])
def test_cohort_model_forward(cohort, shape, classes, metric, ceiling):
    cfg = yaml.safe_load((ROOT / "configs" / "model" / f"{cohort}-scratch.yaml").read_text())
    assert primary_metric(cohort) == metric
    assert cfg["sample_rate"] == 200
    assert cfg["evaluate_test"] is False
    assert cfg["model_kwargs"]["filter_range"] == [0.5, ceiling]
    coords = coords_for(cohort)
    if cfg["model_kwargs"]["spatial_pe"] == "xyz":
        assert coords.shape == (shape[0], 6)
    else:
        assert coords is None
    seed = torch.Generator().manual_seed(7)
    model = build_model(cfg, shape).eval()
    with torch.inference_mode():
        logits = model(torch.randn(1, *shape, generator=seed))
        assert logits.shape == (1, classes)
        assert torch.isfinite(logits).all()
        assert torch.isfinite(build_loss(cfg)(logits, torch.tensor([0])))
