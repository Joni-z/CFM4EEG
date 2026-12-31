"""No cohort files or existing checkpoints are needed."""
import hashlib
import json
import numpy as np
import pytest
import torch
import yaml

from scripts.experiments.heldout import folds


def test_duplicates_and_subjects_never_cross_either_level():
    y = np.arange(960) % 6
    u = np.arange(len(y)) // 10
    keys = np.array([hashlib.sha256(str(k).encode()).digest() for k in range(len(y))], dtype="V32")
    keys[0] = keys[10]
    keys[11] = keys[20]
    a, summary = folds.split(y, u, keys)
    b, _ = folds.split(y, u, keys)
    assert summary["components"] == 94 and summary["unique_waves"] == 958
    tag = a["outer"] * 4 + a["inner"]
    assert len(np.unique(tag[:30])) == 1 and len(np.unique(tag)) == 16
    assert all(len(np.unique(tag[u == g])) == 1 for g in np.unique(u))
    assert all(np.array_equal(a[k], b[k]) for k in a)
    assert max(abs(np.bincount(a["outer"]) - 240)) < 30
    with pytest.raises(ValueError, match="missing verified"):
        folds.units("iiic", "train", 1105)
    with pytest.raises(ValueError, match="closed split"):
        folds.units("iiic", "test", 10)


def test_train_subset_only_and_fingerprint(tmp_path, monkeypatch):
    from paclock_bench.data.datasets import build_dataloaders
    monkeypatch.setenv("PACLOCK_PROC", str(tmp_path))
    root = tmp_path / "processed" / "iiic"
    root.mkdir(parents=True)
    (root / "manifest.json").write_text("{}")
    for split, n in (("train", 368 * 32), ("val", 12)):
        np.save(root / f"{split}_signals.npy", np.arange(n, dtype="f4")[:, None, None])
        np.save(root / f"{split}_labels.npy", np.arange(n) % 6)
    out = tmp_path / "work"
    np.save(tmp_path / "train_patient.npy", np.arange(368 * 32) % 862)
    folds.prepare("iiic", out, tmp_path)
    tables = folds.load_folds("iiic", out)
    cfg = yaml.safe_load((out / "fold1.yaml").read_text())
    assert cfg == folds.fold_config("iiic", 1, tables[1]["sha256"])
    assert {k for k in cfg if cfg[k] != folds.config("iiic").get(k)} == {"patience", "heldout", "name"}
    cfg["num_workers"] = 0
    base = build_dataloaders(cfg, include_test=False)
    loader, val, closed, info = folds.restricted_loader(cfg, *base, tables)
    expected = np.flatnonzero(tables[0]["outer"] != 1)
    assert np.array_equal(loader.dataset.indices, expected)
    assert len(loader.dataset) == info["n_samples"]["train"] == len(expected)
    assert sum(info["class_counts"]["train"]) == len(expected)
    assert val is base[1] and len(val.dataset) == 12 and closed is None
    assert torch.equal(loader.dataset[0][0], torch.tensor([[float(expected[0])]]))
    with (out / "folds.npz").open("ab") as f:
        f.write(b"bad")
    with pytest.raises(ValueError, match="fold binding"):
        folds.load_folds("iiic", out)


@pytest.mark.parametrize("dataset", ["iiic", "tuev"])
def test_config_two_axis_and_same_seed(dataset):
    from paclock_bench.models.build import build_model
    cfg = folds.config(dataset)
    m = cfg["model_kwargs"]
    assert m["freq_mixer"] == "none" and m["space_over_bands"] and m["split"]["arm"] == "unsplit"
    assert "couplet" not in m and cfg["evaluate_test"] is False
    shape = (16, {"tuev": 1000, "iiic": 2000}[dataset])
    torch.manual_seed(2)
    a = build_model(cfg, shape).state_dict()
    torch.manual_seed(2)
    b = build_model(folds.fold_config(dataset, 3, "x"), shape).state_dict()
    assert a.keys() == b.keys() and all(torch.equal(a[k], b[k]) for k in a)


def test_zero_windows_do_not_merge_patients_but_are_purged_at_every_level():
    y = np.arange(3200) % 6
    u = np.arange(len(y)) // 100
    keys = np.arange(len(y))
    keys[::100] = -1
    f, audit = folds.split(y, u, keys, zero=keys == -1)
    assert audit["largest_linked_units"] == 1 and audit["largest_linked_rows"] == 100
    for i in folds.FOLDS:
        take, cut = folds.encoder_rows(f, i)
        rows = np.flatnonzero(f["outer"] == i)
        assert len(take) + len(cut) + len(rows) == len(y)
        assert np.all(keys[cut] == -1) and np.all(keys[take] != -1)
        assert len(cut) == audit["folds"][i]["removed"] == 24
        for j in folds.FOLDS:
            query = rows[f["inner"][rows] == j]
            fit, removed = folds.purge(f["wave"], rows[f["inner"][rows] != j], query)
            assert len(removed) == 6 and not np.intersect1d(keys[fit], keys[query]).size


def test_gradient_and_scale():
    from scipy.optimize import check_grad
    from scripts.experiments.heldout.fit import loss_grad, solve
    rng = np.random.default_rng(83)
    x = rng.normal(size=(220, 5))
    z = rng.normal(size=(220, 3))
    y = (z + x[:, :3] + rng.normal(size=z.shape)).argmax(1)
    theta = rng.normal(size=16)
    value = lambda t: loss_grad(t, x, z, y, .1)
    assert check_grad(lambda a: value(a)[0], lambda a: value(a)[1], theta) < 1.e-6
    opt = solve(x, z, y, .1)
    assert value(opt)[0] < value(np.r_[1., np.zeros(15)])[0]
    assert np.max(np.abs(value(opt)[1])) < 1.e-5 and opt[0] > 0
    scores = z * opt[0] + x @ opt[1:].reshape(3, 5).T
    deployed = z + x @ (opt[1:].reshape(3, 5).T / opt[0])
    assert np.array_equal(scores.argmax(1), deployed.argmax(1))


def test_strict_and_reference_partitions():
    from scripts.experiments.heldout.fit import partitions
    y = np.arange(3200) % 6
    keys = np.arange(len(y))
    keys[::100] = -1
    f, _ = folds.split(y, np.arange(len(y)) // 100, keys, zero=keys == -1)
    for reference in (True, False):
        all_rows = []
        for i, j, fit, query, cv, cut in partitions(f, reference):
            all_rows.extend(query)
            assert not np.intersect1d(keys[fit], keys[query]).size and len(cut)
            assert np.all(f["outer"][query] == i)
            assert np.all((f["outer"][fit] == i) != reference)
            assert np.unique(cv[fit]).size == 3
            assert not np.intersect1d(f["unit"][fit], f["unit"][query]).size
        assert np.array_equal(np.sort(all_rows), np.arange(len(y)))


@pytest.mark.parametrize("arm", ["real", "perm"])
def test_original_checkpoint_roundtrip(tmp_path, arm):
    from scripts.experiments.heldout.fit import fit_layer, apply_layer
    from scripts.experiments.heldout.score import build, package, check_state
    from paclock_bench.models.build import build_model
    from paclock_bench.models.couplet import Couplet, permutation_indices
    torch.manual_seed(0)
    cfg = folds.config("tuev")
    net = build_model(cfg, (16, 1000)).eval()
    state = dict(config=cfg, model=net.state_dict())
    rng = np.random.default_rng(123)
    x = rng.normal(size=(256, 72)).astype("f4")
    x[:10, 0] = np.nan
    z = rng.normal(size=(len(x), 6))
    y = (z + x[:, 1:7] + rng.normal(size=z.shape)).argmax(1)
    idx = np.arange(len(x))
    head, info = fit_layer("tuev", arm, x, z, y, idx, idx, idx % 4)
    assert info["scale"] > 0 and len(info["cv"]) == 4
    assert info["fit"] == head.train_windows.item() == len(x)
    bundle = package(state, head)
    torch.save(bundle, tmp_path / "model.pt")
    saved = torch.load(tmp_path / "model.pt", map_location="cpu", weights_only=False)
    check_state(state, saved)
    assert "couplet" not in cfg["model_kwargs"]
    with torch.no_grad():
        raw = torch.randn(3, 16, 1000)
        control = permutation_indices(raw) if arm == "perm" else None
        values = Couplet("tuev", 1000, 6, arm).measure(raw, control)
        manual = apply_layer(head, values.numpy(), net(raw).numpy())
        restored = build(saved, 1000, "cpu")
        np.testing.assert_allclose(restored(raw).numpy(), manual, rtol=0, atol=1.e-5)
        assert build(saved, 2000, "cpu", transfer=True).couplet.signature == ("tuev", 2000, arm)


def test_paired_metrics_agree_with_l14(tmp_path, monkeypatch):
    from scripts.experiments import cross_dataset as l14
    from scripts.experiments.heldout.metrics import evaluate
    rng = np.random.default_rng(1)
    n = 90
    y = np.tile(np.arange(3), 30)
    g = np.arange(n) // 5
    z = {a: [rng.normal(size=(n, 3)) + np.eye(3)[y] * (1 + (a == "real")) for _ in range(3)]
         for a in l14.ARMS}
    key = l14.SHARED["tuev"]
    tuev = tmp_path / "tuev"
    tuev.mkdir()
    for s, idx in (("train", slice(None, 60)), ("val", slice(60, None))):
        np.save(tuev / f"{s}_labels.npy", np.asarray(key)[y[idx]])
        np.save(tuev / f"{s}_patient.npy", g[idx])
    monkeypatch.setitem(l14.WINDOWS, "tuev", n)
    np.savez(tmp_path / "logits-iiic-tuev.npz", **{f"{a}{s}": z[a][s] for a in z for s in range(3)})
    expected = l14.direction(dict(tuev=tuev), tmp_path, "iiic", "tuev", (0, 1, 2))
    actual = evaluate(y, g, z, "tuev")
    for k in ("real-off", "real-perm"):
        for metric in ("by_seed", "mean", "ci", "equal_clusters"):
            np.testing.assert_allclose(actual["pairs"][k][metric], expected["pairs"][k][metric],
                                       atol=.00005001, rtol=0)
    for k in z:
        for s in range(3):
            for metric in ("kappa", "auroc", "balanced_acc"):
                assert abs(actual["runs"][k][s][metric] - expected["runs"][f"{k}{s}"][metric]) < .000051
    assert actual["passed"] == expected["passed"]


def test_six_class_kappa_zero_and_patient_weights():
    from scripts.experiments.heldout.metrics import evaluate
    from sklearn.metrics import cohen_kappa_score
    rng = np.random.default_rng(7)
    y = np.tile(np.arange(6), 60)
    g = np.repeat(np.arange(8), np.arange(1, 9) * 10)
    z = rng.normal(size=(len(y), 6))
    zero = np.arange(len(y)) % 19 == 0
    values = evaluate(y, g, {a: [z]*3 for a in ("off", "real", "perm")}, "iiic", zero=zero)
    assert not values["passed"] and values["pairs"]["real-perm"]["ci"] == [0., 0.]
    mean = values["mean"]["real"]
    pred = z.argmax(1)
    expected = cohen_kappa_score(y, pred, sample_weight=1 / np.bincount(g)[g])
    assert mean["equal_overall"] == pytest.approx(expected)
    assert mean["nonzero_kappa"] == pytest.approx(cohen_kappa_score(y[~zero], pred[~zero]))
    assert "mean_max_prob" in values["mean"]["off"] and values["mean"]["off"]["cross_entropy"] > 0


def test_gate_uses_unrounded_seed_and_confidence_values():
    from scripts.experiments.heldout.metrics import passed
    pairs = {k: dict(mean=.05, by_seed=[.04, .05, .06], ci=[.00001, .09])
             for k in ("real-off", "real-perm")}
    assert passed(pairs)
    pairs["real-perm"]["mean"] = .0499999
    assert not passed(pairs)
    pairs["real-perm"]["mean"] = .05
    pairs["real-off"]["by_seed"] = [0., .07, .08]
    assert not passed(pairs)
    pairs["real-off"]["by_seed"] = [.00001, .07, .08]
    pairs["real-perm"]["ci"][0] = 0
    assert not passed(pairs)


def test_end_to_end_one_seed_without_any_closed_files(tmp_path, monkeypatch):
    """Synthetic, fixed checkpoints and small network. No optimizer runs on the base."""
    from sklearn.metrics import cohen_kappa_score
    from scripts.experiments.heldout import score, learn
    from paclock_bench.models.build import build_model
    rng = np.random.default_rng(40)
    name, seed = "tuev", 1
    recipe = folds.config(name)
    recipe["model_kwargs"].update(d_model=8, depth=1, n_heads=2, spatial_pe="index")
    (tmp_path / "split").mkdir()
    (tmp_path / "split/tuev-unsplit.yaml").write_text(yaml.safe_dump(recipe))
    monkeypatch.setattr(folds, "BASE", tmp_path)
    monkeypatch.setenv("PACLOCK_PROC", str(tmp_path))
    data = tmp_path / "processed" / name
    data.mkdir(parents=True)
    (data / "manifest.json").write_text("{}")
    for split, n in (("train", 232), ("val", 58)):
        np.save(data / f"{split}_signals.npy", rng.normal(size=(n, 16, 1000)).astype("f4"))
        np.save(data / f"{split}_labels.npy", np.arange(n) % 6)
        np.save(data / f"{split}_patient.npy", np.arange(n))
    out = tmp_path / "work"
    folds.prepare(name, out, data)
    table, audit = folds.load_folds(name, out)
    vx, vy = score.data(name, "val")
    torch.manual_seed(1)
    base = tmp_path / "base"
    for i in (None, *folds.FOLDS):
        cfg = folds.config(name) if i is None else folds.fold_config(name, i, audit["sha256"])
        cfg["seed"] = seed
        root = base if i is None else out / "runs" / cfg["name"] / f"seed{seed}"
        root.mkdir(parents=True)
        model = build_model(cfg, (16, 1000)).eval()
        logits = score.run(model, vx, np.arange(len(vx)), "cpu")
        k = float(cohen_kappa_score(vy, logits.argmax(1)))
        curve = [k] * (20 if i is None else 8)
        score.save_json(root / "validation_result.json", dict(config=cfg, seed=seed, test_evaluated=False,
                        val_curve=curve, best_val=k, best_val_index=0, best_val_tag="epoch 0",
                        stopped_by="epochs" if i is None else "patience", epochs_run=len(curve), wall_time_sec=0))
        torch.save(dict(config=cfg, model=model.state_dict(), tag="epoch 0", best_val=k), root / "best.pt")
        if i is not None:
            take, _ = folds.encoder_rows(table, i)
            score.save_json(root / "progress.json",
                            dict(class_counts=dict(train=np.bincount(table["y"][take], minlength=6).tolist())))
    for split in ("train", "val"):
        score.measure(name, out, split, "cpu", data)
    score.score(name, out, base, seed, "cpu")
    learn.learn(name, out, base, seed)
    learn.replay(name, out, seed, "cpu")
    assert len(json.loads((out / "replay-seed1.json").read_text())) == 4
    with np.load(out / "pred-seed1.npz") as z:
        assert z["strict_real"].shape == z["reference_perm"].shape == (232, 6)
        assert z["oof_real"].shape == z["seen_perm"].shape == (58, 6)


def test_joint_archive_compared_in_same_patient_draws(tmp_path, monkeypatch):
    from scripts.experiments.heldout import cross
    rng = np.random.default_rng(719)
    n = 180
    monkeypatch.setitem(cross.l14.WINDOWS, "tuev", n)
    y = np.tile([5, 2, 1], 60)
    for split, idx in [("train", slice(0, 120)), ("val", slice(120, None))]:
        np.save(tmp_path / f"{split}_patient.npy", np.arange(n)[idx] // 6)
        np.save(tmp_path / f"{split}_labels.npy", y[idx])
    z = {f"{a}{i}": rng.normal(size=(n, 3)) for a in cross.l14.ARMS for i in range(3)}
    np.savez(tmp_path / "cross-oof.npz", **z)
    np.savez(tmp_path / "cross-seen.npz", **z)
    for s in range(3):
        z[f"real{s}"] = z[f"perm{s}"].copy()
    joint = tmp_path / "joint.npz"
    np.savez(joint, **z)
    cross.compare("iiic", tmp_path, {"tuev":tmp_path}, tmp_path, joint)
    r = json.loads((tmp_path / "cross.json").read_text())
    assert r["oof"]["pairs"]["real-perm"] == r["joint_reference"]["contrast"]
    assert r["joint_reference"]["metrics"]["passed"] is None


@pytest.mark.parametrize("mode", ["oof", "seen"])
def test_cross_stages_verified_checkpoints_and_replay_targets(tmp_path, monkeypatch, mode):
    from scripts.experiments.heldout import cross
    source, bases, summary = "iiic", [], {"score": [], "fit": [], mode: {"runs": {}}}
    expected = {}
    for seed in folds.SEEDS:
        bases.append(tmp_path / f"base{seed}")
        summary["fit"].append({"fits": {}})
        for arm in cross.l14.ARMS:
            tag = f"{mode}_{arm}"
            path = bases[-1] / "best.pt" if arm == "off" else tmp_path / "models" / f"seed{seed}" / f"{tag}.pt"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"{arm}{seed}")
            proof = {"sha256": folds.digest(path)}
            if arm == "off":
                summary["score"].append({"full": proof})
            else:
                summary["fit"][-1]["fits"][tag] = proof
            kappa = len(expected) / 10
            expected[arm, seed] = (path, kappa)
            summary[mode]["runs"].setdefault(arm, []).append({"kappa": kappa})
    (tmp_path / "source.json").write_text(json.dumps(summary))

    def fake_score(folders, staging, name, family):
        assert name == source and family == "window"
        for (arm, seed), (path, kappa) in expected.items():
            d = staging / "models" / cross.l14.FAMILY[family]["name"](name, arm) / f"seed{seed}"
            assert (d / "best.pt").resolve() == path
            assert json.loads((d / "validation_result.json").read_text())["best_val"] == kappa
        np.savez(staging / "logits-iiic-tuev.npz", off0=np.zeros((3, 3)))

    monkeypatch.setattr(cross.l14, "score", fake_score)
    cross.score(source, tmp_path, {}, bases, mode)
    with np.load(tmp_path / f"cross-{mode}.npz") as z:
        assert z["off0"].shape == (3, 3)
    with pytest.raises(ValueError, match="already scored"):
        cross.score(source, tmp_path, {}, bases, mode)
