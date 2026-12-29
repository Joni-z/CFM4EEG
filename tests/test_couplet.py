"""Whole-window class-score input. Synthetic windows only, no optimizer updates."""
import copy
import csv
import json
import random
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import torch
import yaml
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from paclock_bench.models import foundation_host
from paclock_bench.models.build import build_model
from paclock_bench.models.couplet import Couplet, _cut, permutation_indices
from paclock_bench.training.train import batch_to_device, build_optimizer, clip_gradients, host_loss
from scripts.experiments import cfc_atlas_features as atlas
from scripts.experiments import cfc_atlas_probe as probe

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ROOT / "configs/couplet"


def config(name):
    return yaml.safe_load((CONFIGS / f"{name}.yaml").read_text())


@pytest.mark.parametrize("dataset,length", [("tuev", 1000), ("iiic", 2000), ("isruc", 6000)])
def test_all_columns_match_atlas_with_missing_leads(dataset, length):
    x = torch.randn(5, len(atlas.channels(dataset)), length, generator=torch.Generator().manual_seed(74))
    x[1, 1], x[1, 2] = 0, .25
    x[2, 0, 0], x[2, 1, 1] = torch.nan, torch.inf
    x[3], x[4, 1:] = 0, 0
    ref = atlas.extract(x, dataset, start=11, orth=False)
    m = length // 2 - 50
    idx = torch.from_numpy(np.stack([_cut(k, m) for k in range(11, 16)]))
    np.testing.assert_array_equal(idx, atlas.arrangements(len(x), m, 11, 20261221)[2])
    for arm in ("real", "perm"):
        expected = []
        for relation in ("PAC", "AAC"):
            family, keep = probe.strength(relation, arm)
            cols = [i for i, name in enumerate(atlas.names()[family]) if keep(name.split("|"))]
            expected.append(ref[family][:, cols])
        got = Couplet(dataset, length, 6, arm).measure(x, idx if arm == "perm" else None)
        assert got.shape == (5, 72) and got[3].isnan().all() and got[[0, 1, 2, 4]].isfinite().all()
        np.testing.assert_allclose(got, np.concatenate(expected, 1), atol=1e-6, rtol=0, equal_nan=True)


def test_signed_aac_and_pac_modulus():
    t = torch.arange(2000) / 200
    envelope = .7 * torch.cos(2 * torch.pi * .5 * t)
    x = (1 + envelope) * torch.cos(2 * torch.pi * 2 * t) + (1 - envelope) * torch.cos(2 * torch.pi * 20 * t)
    f = Couplet("iiic", 2000, 6, "real").measure(torch.stack([x, -x])[None])
    assert f[0, 36 + 6] < -.9 and f[0, 6] >= 0 and f[0, 7] < 1e-6


def test_waveform_identity_and_private_displacement_search():
    x = torch.randn(9, 3, 1000)
    python, numpy, cpu = random.getstate(), np.random.get_state(), torch.get_rng_state()
    cuts = permutation_indices(x)
    order = [8, 1, 1, 5, 0]
    assert torch.equal(cuts[order], permutation_indices(x[order]))
    assert torch.equal(cuts[1:2], permutation_indices(x[1:2]))
    assert torch.unique(cuts, dim=0).shape[0] == len(x)
    for m in (450, 950):
        actual = np.stack([_cut(i, m) for i in range(100)])
        np.testing.assert_array_equal(actual, atlas.arrangements(100, m, 0, 20261221)[2])
    assert python == random.getstate() and torch.equal(cpu, torch.get_rng_state())
    np.testing.assert_equal(numpy, np.random.get_state())


def windows(x, split="train"):
    ds = TensorDataset(x, torch.arange(len(x)))
    ds.split = split
    return ds


@pytest.mark.parametrize("arm", ["real", "perm"])
def test_training_statistics_and_strict_reload(arm):
    x = torch.randn(7, 4, 1000)
    x[-1] = 0
    branch = Couplet("tuev", 1000, 6, arm)
    with pytest.raises(ValueError, match="training windows"):
        branch.fit(windows(x, "val"), 2)
    start = torch.get_rng_state()
    branch.fit(windows(x), 3)
    assert torch.equal(start, torch.get_rng_state()) and branch.train_windows == 7
    with pytest.raises(ValueError, match="exactly once"):
        branch.fit(windows(x), 3)
    raw = branch.measure(x, permutation_indices(x) if arm == "perm" else None)
    fill = raw[:-1].median(0).values
    filled = torch.cat((raw[:-1], fill[None])).double()
    torch.testing.assert_close(branch.fill, fill)
    torch.testing.assert_close(branch.center, filled.mean(0))
    torch.testing.assert_close(branch.scale, filled.std(0, unbiased=False))
    with torch.no_grad():
        branch.weight.normal_()
    restored = Couplet("tuev", 1000, 6, arm)
    restored.load_state_dict(branch.state_dict(), strict=True)
    other = Couplet("tuev", 1000, 6, "real" if arm == "perm" else "perm")
    with pytest.raises(ValueError, match="different dataset, window length or arm"):
        other.load_state_dict(branch.state_dict(), strict=True)
    logits = torch.randn(len(x), 6)
    z = ((filled - filled.mean(0)) / filled.std(0, unbiased=False)).float()
    torch.testing.assert_close(restored(logits, x), logits + z @ branch.weight.T)
    assert torch.equal(restored(logits, x), branch(logits, x))


def test_flat_training_columns_are_safe():
    head = Couplet("tuev", 1000, 6, "real")
    x = torch.full((3, 3, 1000), .25)
    head.fit(windows(x), 2)
    assert (head.fill == 0).all() and (head.center == 0).all() and (head.scale == 1).all()
    logits = torch.tensor([[0., 0., 1., -1., 1., 2.]]).repeat(3, 1)
    assert torch.equal(head(logits, x), logits)


@pytest.mark.parametrize("kind", ["paclock", "host", "wave"])
def test_matched_initialization_augmentation_order_and_optimizer(kind, monkeypatch):
    host = kind == "host"
    if host:
        cfg = config("cbramod-iiic-off")
        cfg["model_kwargs"]["classifier_hidden_dim"] = 8
        # Preserve the native host builder, two rates and IIIC head adaptation.
        fake = nn.Sequential(nn.Linear(200, 200))
        monkeypatch.setattr(foundation_host, "_cbramod_source", lambda _: SimpleNamespace(
            CBraMod=lambda: copy.deepcopy(fake)))
        monkeypatch.setattr(foundation_host, "load_weights", lambda *_: fake.state_dict())
    elif kind == "wave":
        cfg = config("wave-tuev-off")
        cfg["model_kwargs"].update(d_model=8, depth=1, n_heads=2, spatial_pe="index", augmentations=["jitter0.05"])
    else:
        cfg = config("tuev-real")
        cfg["model_kwargs"].update(d_model=8, depth=1, n_bands=3, n_heads=2, kernel_size=11,
                                   spatial_pe="index", augmentations=["jitter0.05"])
        del cfg["model_kwargs"]["couplet"]
    x = torch.randn(7, 4, 1000)
    ds = windows(x)
    runs, plain = [], {}
    for arm in (None, "real", "perm"):
        if arm:
            cfg["model_kwargs"]["couplet"] = arm
        random.seed(31)
        torch.manual_seed(31)
        model = build_model(cfg, x.shape[1:])
        init_rng = torch.get_rng_state()
        optimizer = build_optimizer(model, cfg)
        if arm:
            branch = model.couplet
            groups = [g for g in optimizer.param_groups for p in g["params"] if p is branch.weight]
            assert len(groups) == 1 and groups[0]["lr"] == (.0005 if host else .0001)
            assert list(branch.parameters()) == [branch.weight] and not branch.weight.count_nonzero()
            branch.fit(ds, 3)
            assert torch.equal(init_rng, torch.get_rng_state())
        seen, measured = [], []
        source = model.model if host else model.frontend
        source.register_forward_pre_hook(lambda _, args, seen=seen: seen.append(args[0].reshape(-1, 4, 1000)))
        if arm:
            branch.register_forward_pre_hook(lambda _, args, measured=measured: measured.append(args[1]))
        order, logits = [], []
        for batch in DataLoader(ds, batch_size=3, shuffle=True):
            raw, labels, kwargs = batch_to_device(batch, "cpu", cfg)
            if arm == "perm":
                assert torch.equal(kwargs["couplet_index"], permutation_indices(raw))
            order.extend(labels.tolist())
            logits.append(model(raw, **kwargs))
        logits = torch.cat(logits)
        outputs = (torch.tensor(order), torch.cat(seen), logits.detach(), torch.get_rng_state(), init_rng)
        if arm:
            assert torch.equal(torch.cat(measured), x[order])  # before augmentation
            for a, b in zip(outputs, runs[0]):
                assert torch.equal(a, b)
            current = model.state_dict()
            assert {k for k in current if not k.startswith("couplet.")} == plain.keys()
            assert all(torch.equal(v, current[k]) for k, v in plain.items())
            logits.square().sum().backward()
            assert branch.weight.grad.isfinite().all() and branch.weight.grad.count_nonzero()
            if not host:
                assert not torch.equal(outputs[1], x[order])
        else:
            plain = model.state_dict()
        runs.append(outputs)


@pytest.mark.parametrize("arm", ["real", "perm"])
def test_separate_branch_leaves_the_trunk_exactly_as_without_it(arm):
    x, y = torch.randn(12, 4, 1000), torch.arange(12) % 6
    criterion = nn.CrossEntropyLoss(label_smoothing=.1)

    def train(branch_arm, separate):
        cfg = config("wave-tuev-off")
        cfg["model_kwargs"].update(d_model=8, depth=1, n_heads=2, spatial_pe="index", augmentations=["jitter0.05"])
        if branch_arm:
            cfg["model_kwargs"]["couplet"] = branch_arm
        random.seed(5)
        torch.manual_seed(5)
        model = build_model(cfg, x.shape[1:])
        optimizer = build_optimizer(model, cfg)
        if branch_arm:
            model.couplet.fit(windows(x), 4)
            model.couplet.separate = separate
        for _ in range(4):
            optimizer.zero_grad()
            raw, _, kwargs = batch_to_device((x, y), "cpu", cfg)
            (criterion(model(raw, **kwargs), y) + host_loss(model, criterion, y)).backward()
            clip_gradients(model, .01)  # always active, so a shared norm would show
            optimizer.step()
        return model

    plain = train(None, False).state_dict()
    same = lambda model: all(torch.equal(v, model.state_dict()[k]) for k, v in plain.items())
    separate = train(arm, True)
    assert same(separate) and separate.couplet.weight.count_nonzero()
    assert separate.couplet.host_logits is None
    assert not same(train(arm, False))


def test_configs_match_their_recorded_recipes():
    refs = {"tuev": "063df42c92e5acc1a444", "iiic": "5c70a5e64af509aed8be",
            "isruc": "8d7ac7a2256b3c484606", "tusz": "fb38f043c08151b8fe79",
            "chbmit": "3bcd7d9ff0df48467fed", "tuab": "940d4d1fd52af260b58b",
            "cbramod-iiic": "59b6630f733113ac5ed8", "wave-tuev": "67a2c1b7f63b6e9fb6d8",
            "wave-iiic": "67a2c1b7f63b6e9fb6d8"}  # no earlier IIIC run of this model: TUEV recipe
    csv.field_size_limit(10**8)
    with (ROOT / "experiments/runs.csv").open(encoding="utf-8-sig") as f:
        records = {r["record_id"]: r["config_json"] for r in csv.DictReader(f) if r["record_id"] in refs.values()}
    expected = {name + "-real" for name in refs}
    expected.update(("cbramod-iiic-off", "cbramod-iiic-perm", "iiic-perm", "tuev-perm",
                     "wave-tuev-off", "wave-tuev-perm", "wave-iiic-off", "wave-iiic-perm"))
    assert {p.stem for p in CONFIGS.glob("*.yaml")} == expected
    for name in expected:
        base, arm = name.rsplit("-", 1)
        ref = json.loads(records[refs[base]])
        ref.update(name="couplet-" + name, group="couplet_20261229", evaluate_test=False,
                   save_checkpoint=True, run_monitor=True, checkpoint_selection="validation_best")
        if base == "tuab":
            ref["model_kwargs"]["pac_token_mode"] = "identity"
        if base == "cbramod-iiic":
            ref.update(model="cbramod_host", pretrained_path="$PACLOCK_CBRAMOD_WEIGHTS",
                       pretrained_sha256=foundation_host.WEIGHT_SHA256["cbramod"])
            ref["model_kwargs"].update(source_dir="$PACLOCK_CBRAMOD_SOURCE", classifier_hidden_dim=1000)
        if base == "wave-iiic":
            ref.update(dataset="iiic", data_root=ref["data_root"].replace("tuev", "iiic"))
        if base.startswith("wave-"):
            ref["group"] = "couplet_wave_20261229"
            for key in ("reproduction", "require_rebuild_ready"):  # notes and a retired gate, not the recipe
                del ref[key]
        if arm != "off":
            ref["model_kwargs"]["couplet"] = arm
        assert config(name) == ref


def test_recipe_configs_change_only_length_and_selection():
    paths = sorted((CONFIGS / "recipe").glob("*.yaml"))
    assert len(paths) == 10
    for path in paths:
        dataset, epochs, arm = path.stem.split("-")
        ref = config(f"wave-{dataset}-{arm}")
        ref.update(name=f"couplet-recipe-{path.stem}", group="couplet_recipe_20261230",
                   epochs=int(epochs[1:]), checkpoint_selection="terminal")
        assert yaml.safe_load(path.read_text()) == ref


def test_separate_configs_change_only_how_the_branch_is_trained():
    paths = sorted((CONFIGS / "separate").glob("*.yaml"))
    assert len(paths) == 6
    for path in paths:
        dataset, arm = path.stem.split("-")
        ref = yaml.safe_load((CONFIGS / f"recipe/{dataset}-e3-{arm}.yaml").read_text())
        ref.update(name=f"couplet-separate-{path.stem}", group="couplet_separate_20261230", couplet_separate=True)
        assert yaml.safe_load(path.read_text()) == ref
