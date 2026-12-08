"""Feature alignment, paired controls, injection placement and the fixed recipe."""
import copy
import hashlib
import io
import json
import random
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

import numpy as np
import pytest
import torch
import yaml

from paclock_bench.data.datasets import build_dataloaders
from paclock_bench.data.priors import FAMILIES, split_derangement
from paclock_bench.models.build import build_model
from scripts.experiments.generate_prior_arms import DATASETS, arm_configs


ROOT = Path(__file__).resolve().parents[1]
PARENT = "fa3d5bca1fa762269d27372fdcdb0a5c6bade5df"


def config(dataset="tuev"):
    return yaml.safe_load((ROOT / f"configs/model/{dataset}-prior-tiny.yaml").read_text())


def model(cfg):
    torch.set_num_threads(2)
    torch.manual_seed(19)
    return build_model(cfg, (16, 1000)).eval()


def test_default_matches_parent_parameters_and_logits(tmp_path):
    if not shutil.which("git") or subprocess.run(
        ["git", "cat-file", "-e", PARENT], cwd=ROOT, capture_output=True
    ).returncode:
        pytest.skip("pinned parent unavailable in this source distribution")
    archive = subprocess.check_output(["git", "archive", PARENT, "paclock_bench"], cwd=ROOT)
    with tarfile.open(fileobj=io.BytesIO(archive)) as snapshot:
        snapshot.extractall(tmp_path, filter="data")
    cfg = config()
    del cfg["model_kwargs"]["prior_injection"]
    (tmp_path / "config.yaml").write_text(yaml.safe_dump(cfg))
    script = """
import torch, yaml
from paclock_bench.models.build import build_model
torch.set_num_threads(2)
torch.manual_seed(19)
m = build_model(yaml.safe_load(open("config.yaml")), (16,1000)).eval()
x = torch.randn(2,16,1000)
with torch.no_grad():
    torch.save((m.state_dict(), x, m(x)), "parent.pt")
"""
    subprocess.run([sys.executable, "-c", script], cwd=tmp_path, check=True)
    expected, x, logits = torch.load(tmp_path / "parent.pt", weights_only=True)
    for current_cfg in (cfg, config()):
        current = model(current_cfg)
        assert current.state_dict().keys() == expected.keys()
        assert all(torch.equal(t, expected[k]) for k, t in current.state_dict().items())
        with torch.no_grad():
            assert torch.equal(current(x), logits)


@pytest.mark.parametrize("placement", ["early", "late"])
def test_weight_placement_gradients_and_init(placement):
    cfg = config()
    plain = model(cfg)
    expected_rng = torch.get_rng_state()
    cfg["model_kwargs"].update(prior_injection=placement, prior_dim=3)
    injected = model(cfg)
    assert torch.equal(torch.get_rng_state(), expected_rng)
    before, after = plain.state_dict(), injected.state_dict()
    assert after.keys() - before.keys() == {"prior_weight"}
    assert all(torch.equal(after[k], t) for k, t in before.items())
    weight = injected.prior_weight
    assert weight.shape == (64, 3) and weight.count_nonzero() == 0
    x = torch.randn(2, 16, 1000)
    prior = torch.randn(2, 16, 3)
    with torch.no_grad():
        expected = plain(x)
    logits = injected(x, prior=prior)
    assert torch.equal(expected, logits)
    logits.square().mean().backward()
    assert torch.isfinite(weight.grad).all() and weight.grad.abs().sum() > 0

    def inputs_at(mod, net, kwargs):
        captured = []
        handle = mod.register_forward_pre_hook(lambda _, args: captured.append(args[0]))
        with torch.no_grad():
            net(x, **kwargs)
        handle.remove()
        return captured[0]

    with torch.no_grad():
        weight.copy_(torch.arange(weight.numel()).view_as(weight) * 0.001)
    projected = prior @ weight.T
    if placement == "early":
        tokens = inputs_at(plain.encoder, plain, {})
        observed = inputs_at(injected.encoder, injected, {"prior": prior})
        torch.testing.assert_close(observed, tokens + projected[:, :, None, None, :])
    else:
        pooled = inputs_at(plain.head.proj, plain, {})
        observed = inputs_at(injected.head.proj, injected, {"prior": prior})
        torch.testing.assert_close(observed, pooled + projected.mean(dim=1))
        assert torch.equal(inputs_at(plain.encoder, plain, {}),
                           inputs_at(injected.encoder, injected, {"prior": prior}))


def test_zero_init_preserves_training_augmentation():
    cfg = config()
    plain = model(cfg).train()
    cfg["model_kwargs"].update(prior_injection="early", prior_dim=2)
    injected = model(cfg).train()
    x, prior = torch.randn(2, 16, 1000), torch.randn(2, 16, 2)
    with torch.no_grad():
        random.seed(7)
        torch.manual_seed(7)
        expected = plain(x)
        random.seed(7)
        torch.manual_seed(7)
        assert torch.equal(expected, injected(x, prior=prior))


def test_derangement():
    n = 211
    a = split_derangement(n, "train")
    assert np.array_equal(np.sort(a), np.arange(n)) and (a != np.arange(n)).all()
    assert np.array_equal(a, split_derangement(n, "train"))
    assert not np.array_equal(a, split_derangement(n, "val"))
    with pytest.raises(ValueError, match="at least two"):
        split_derangement(1, "test")


def write_dataset(tmp_path, sequences):
    ds = "isruc" if sequences else "tuev"
    signal_root = tmp_path / "signals"
    signal_root.mkdir()
    (signal_root / "manifest.json").write_text('{"protocol":{"sample_rate":200}}')
    root = tmp_path / "features"
    directory = root / ds
    directory.mkdir(parents=True)
    (directory / "norm.json").write_text(json.dumps({
        "families": {"frequency": {"mean": [2, 3], "std": [2, 1]}}}))
    for offset, split in enumerate(("train", "val", "test")):
        rows = np.arange(40, dtype=np.float32) + offset * 40
        signal = np.broadcast_to(rows[:, None, None], (40, 2, 100)).copy()
        labels = rows.astype("int64") % 6
        features = np.stack([signal[..., 0] * 2 + 2, signal[..., 0] + 3], axis=-1)
        features[:, 1] += [2, 1]
        if sequences:
            signal, labels = signal.reshape(2, 20, 2, 100), labels.reshape(2, 20)
        np.save(signal_root / f"{split}_signals.npy", signal)
        np.save(signal_root / f"{split}_labels.npy", labels)
        np.save(directory / f"{split}_frequency.npy", features)
    return dict(dataset=ds, data_root=str(signal_root), flatten_sequences=sequences,
                batch_size=8, num_workers=0, preload=False,
                prior_features=dict(root=str(root), family="frequency", shuffle=False))


@pytest.mark.parametrize("sequences", [False, True])
@pytest.mark.parametrize("shuffle", [False, True])
def test_rows_align_with_signals_and_epochs(tmp_path, sequences, shuffle):
    cfg = write_dataset(tmp_path, sequences)
    cfg["prior_features"]["shuffle"] = shuffle
    train, val, test, info = build_dataloaders(cfg)
    assert info["prior_dim"] == 2
    for split_idx, loader in enumerate((train, val, test)):
        ds = loader.dataset
        assert len(ds) == 40 and isinstance(ds.priors.array, np.memmap)
        ids = split_derangement(40, ds.split) if shuffle else np.arange(40)
        for i in range(len(ds)):
            x, y, prior = ds[i]
            assert y == (i + split_idx * 40) % 6 and x[0, 0].item() == i + split_idx * 40
            value = ids[i] + split_idx * 40
            assert prior.tolist() == [[value, value], [value + 1, value + 1]]


@pytest.mark.parametrize("dataset", DATASETS)
def test_arm_matrix_preserves_recipe(dataset):
    source = "tuev-inject-identity" if dataset == "tuev" else f"{dataset}-identity-control"
    reference = yaml.safe_load((ROOT / f"configs/model/{source}.yaml").read_text())
    arms = list(arm_configs(dataset, "/fixture", "complexity", "cross_channel"))
    base = arms[0]
    expected = copy.deepcopy(reference)
    expected.update(name=base["name"], group=base["group"])
    expected["model_kwargs"].update(d_model=64, depth=2, head="mean", prior_injection="none")
    assert expected == base and len(arms) == len({arm["name"] for arm in arms}) == 17
    actual = {(a["model_kwargs"]["prior_injection"], a["prior_features"]["family"],
               a["prior_features"]["shuffle"]) for a in arms[1:]}
    assert actual == {(p, f, s) for p, fs in (("early", FAMILIES),
                      ("late", ("complexity", "cross_channel"))) for f in fs for s in (True, False)}
    assert len(list(arm_configs(dataset, "/fixture"))) == 13
    template = f"configs/model/{dataset}-prior-tiny.yaml"
    registry = json.loads((ROOT / "review/accepted_configs.json").read_text())
    assert registry[template] == hashlib.sha256((ROOT / template).read_bytes()).hexdigest()


def test_full_trainer_uses_prior_in_train_val_test(tmp_path, monkeypatch):
    from paclock_bench.training.train import main
    cfg = config()
    cfg.update(write_dataset(tmp_path, False), epochs=1, device="cpu",
               max_hours=0, batch_size=10, name="fixture")
    cfg["model_kwargs"].update(spatial_pe="index", prior_injection="late", n_bands=3,
                               d_model=8, depth=1, n_heads=2, kernel_size=11)
    path = tmp_path / "test.yaml"
    path.write_text(yaml.safe_dump(cfg))
    monkeypatch.setattr(sys, "argv", ["train", "--config", str(path), "--out", str(tmp_path)])
    main()
    run = tmp_path / "fixture/seed2"
    result = json.loads((run / "result.json").read_text())
    assert result["stopped_by"] == "epochs" and result["config"]["model_kwargs"]["prior_dim"] == 2
    assert len(np.load(run / "test_scores.npz")["y"]) == 40
