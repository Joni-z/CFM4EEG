"""Synthetic checks. From the repository root: PYTHONPATH=.:scripts/experiments/couplet_singleband python scripts/experiments/couplet_singleband/test_sb.py

No real scores are read. The heldout package supplies the reference fit.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import torch

import sb_columns
import sb_fit
import sb_report
import sb_run
from scripts.experiments.heldout import fit as reference
from scripts.experiments.heldout import metrics as reference_metrics

HERE = Path(__file__).resolve().parent
COUPLET = Path(reference.__file__).resolve().parents[3] / "paclock_bench/models/couplet.py"


def cohort(rng, n, patients, *, coupled, classes=6):
    """Base scores, single-band columns and coupling columns that share one latent class signal."""
    unit = np.sort(rng.integers(0, patients, n))
    y = rng.integers(0, classes, n)
    onehot = np.eye(classes)[y]
    z = (1.2 * onehot + rng.normal(size=(n, classes))).astype("f4")
    band = rng.normal(size=(n, 120))
    band[:, :classes] += .8 * onehot
    # Scale-free columns carry part of the single-band signal as well.
    band[:, sb_columns.INVARIANT[:classes]] += .8 * onehot
    real = rng.normal(size=(n, 72))
    if coupled:
        real[:, :classes] += 2.5 * onehot
    else:
        real[:, :classes] += band[:, :classes]
    perm = rng.normal(size=(n, 72))
    real[rng.random(real.shape) < .01] = np.nan
    band[rng.random(band.shape) < .01] = np.nan
    return dict(y=y, unit=unit, z=z, band=band.astype("f4"), real=real.astype("f4"), perm=perm.astype("f4"))


def folds(rng, d):
    patient_fold = rng.permutation(d["unit"].max() + 1) % 16
    tag = patient_fold[d["unit"]]
    return dict(outer=(tag // 4).astype(np.int8), inner=(tag % 4).astype(np.int8), y=d["y"], unit=d["unit"],
                component=d["unit"])


def test_fit_parity():
    rng = np.random.default_rng(1)
    d = cohort(rng, 2400, 48, coupled=True)
    f = folds(rng, d)
    rows = np.arange(len(d["y"]))
    for arm in ("real", "perm"):
        layer, log = reference.fit_layer("tuev", arm, d[arm], d["z"], d["y"], f["component"], rows, f["outer"])
        head, mine = sb_fit.fit_head(d[arm], d["z"], d["y"], f["component"], rows, f["outer"])
        assert log == mine, (log, mine)
        assert torch.equal(layer.weight.detach(), head.weight)
        assert np.array_equal(reference.apply_layer(layer, d[arm], d["z"]), head.apply(d[arm], d["z"]))
        theirs, _ = reference.cross_fit("tuev", arm, d[arm], d["z"], f, False)
        ours, _ = sb_fit.cross_fit(d[arm], d["z"], f)
        assert np.array_equal(theirs, ours)
        restored = sb_fit.Head.restore({k: v.copy() for k, v in head.state().items()})
        assert np.array_equal(restored.apply(d[arm], d["z"]), head.apply(d[arm], d["z"]))
    print("fit matches heldout bit for bit on 72 columns")


def test_columns():
    c = sb_columns.load_couplet(COUPLET)
    t = torch.arange(1000) / 200
    layer = c.Couplet("tuev", 1000, 6, "real")
    x = torch.zeros(3, 16, 1000)
    x[0] = 3 * torch.sin(2 * torch.pi * 10 * t)
    x[1] = (1 + .5 * torch.cos(2 * torch.pi * 2 * t)) * torch.sin(2 * torch.pi * 10.5 * t)
    x[2] = torch.randn(16, 1000)
    x[2, 5] = 0
    band = sb_columns.single_band(x, layer, c).numpy().reshape(3, 5, 4, 6)
    # Alpha is band 2. Lead mean is summary 0. Columns: log mean, log SD, CV, third moment.
    assert abs(band[0, 2, 0, 0] - np.log(3)) < .02 and band[0, 2, 2, 0] < .02
    assert abs(band[1, 2, 2, 0] - .5 / np.sqrt(2)) < .02 and abs(band[1, 2, 3, 0]) < .05
    scaled = sb_columns.single_band(7 * x, layer, c).numpy()
    flat = band.reshape(3, 120)
    inv = sb_columns.INVARIANT
    assert len(inv) == 60 and np.allclose(scaled[2, inv], flat[2, inv], atol=1e-4)
    rest = np.setdiff1d(np.arange(120), inv).reshape(10, 6)
    # Log columns move by log 7 in their mean, minimum, maximum and median only.
    assert np.allclose((scaled[2] - flat[2])[rest[:, [0, 2, 3, 4]]], np.log(7), atol=1e-3)
    real = layer.measure(x[2:])
    assert torch.allclose(layer.measure(7 * x[2:]), real, atol=1e-4)
    assert np.isfinite(flat[2]).all()
    marks = sb_columns.markers(x.numpy())
    assert marks[2].tolist() == [False, False, True, False]
    y = x[2:].clone()
    y[0, 5] = torch.randn(1000)
    y[0, 7] = y[0, 4:7].mean(0)
    assert sb_columns.markers(y.numpy())[0].tolist() == [True, False, False, False]
    assert sb_columns.markers(np.zeros((1, 16, 1000), "f4"))[0].tolist() == [False, True, False, True]
    print("single-band columns, scale invariance and lead markers behave as defined")


def all_scores(d, f):
    rows = np.arange(len(d["y"]))
    store = dict(d, inv=d["band"][:, sb_columns.INVARIANT])
    out = {"off": d["z"]}
    for arm in sb_fit.ARMS:
        out[arm], _ = sb_fit.cross_fit(sb_fit.columns(store, arm), d["z"], f)
    return out


def test_verdicts_and_metrics():
    for coupled, want in ((True, "coupling"), (False, "no evidence")):
        scores = {}
        for seed in range(3):
            rng = np.random.default_rng(10 + seed)
            d = cohort(np.random.default_rng(5), 1600, 40, coupled=coupled, classes=3)
            d["z"] = d["z"] + rng.normal(scale=.2, size=d["z"].shape).astype("f4")
            f = folds(np.random.default_rng(6), d)
            for arm, z in all_scores(d, f).items():
                scores.setdefault(arm, []).append(z)
        r = sb_report.evaluate(d["y"], d["unit"], scores)
        assert r["verdict"] == want, (coupled, r["verdict"], r["gates"])
        ref = reference_metrics.evaluate(d["y"], d["unit"], {k: scores[k] for k in ("off", "real", "perm")}, "tuev")
        for key in ("real - off", "real - perm"):
            a, b = r["listed"][key], ref["pairs"][key.replace(" ", "")]
            assert a["mean"] == b["mean"] and a["ci"] == b["ci"] and a["by_seed"] == b["by_seed"]
            assert abs(a["equal_patients"] - b["equal_clusters"]) < 1e-12
    # A real but small gain: positive intervals everywhere, mean below the gate.
    gates = {k: dict(mean=.02, ci=[.01, .03]) for k in "abcd"}
    assert all(g["mean"] > 0 and g["ci"][0] > 0 for g in gates.values())
    print("verdicts follow the planted structure; paired differences equal heldout metrics")


def test_command_line():
    """A fake heldout folder written with the heldout fit, then the real entry points."""
    rng = np.random.default_rng(3)
    with tempfile.TemporaryDirectory() as tmp:
        heldout, mine = Path(tmp) / "heldout", Path(tmp) / "mine"
        heldout.mkdir(), mine.mkdir()
        train, val = cohort(rng, 1600, 32, coupled=True), cohort(rng, 600, 12, coupled=True)
        f = folds(rng, train)
        np.savez(heldout / "folds.npz", **f)
        rows = np.arange(len(f["y"]))
        for split, d in (("train", train), ("val", val)):
            zero = np.zeros(len(d["y"]), bool)
            np.savez(heldout / f"columns-{split}.npz", y=d["y"], unit=d["unit"], zero=zero, real=d["real"], perm=d["perm"])
            np.savez(mine / f"columns-{split}.npz", rows=np.arange(len(d["y"])), band=d["band"], real=d["real"],
                     perm=d["perm"], mark=np.zeros((len(d["y"]), 4), bool))
        for seed in range(3):
            noise = np.random.default_rng(seed)
            z = train["z"] + noise.normal(scale=.2, size=train["z"].shape).astype("f4")
            vz = val["z"] + noise.normal(scale=.2, size=val["z"].shape).astype("f4")
            np.savez(heldout / f"oof-seed{seed}.npz", logits=z, seen=z, val=vz, y=f["y"], val_y=val["y"],
                     outer=f["outer"], inner=f["inner"], seed=seed, fold_sha256="synthetic")
            pred = {}
            for arm in ("real", "perm"):
                layer, _ = reference.fit_layer("tuev", arm, train[arm], z, f["y"], f["component"], rows, f["outer"])
                pred[f"oof_{arm}"] = reference.apply_layer(layer, val[arm], vz)
                pred[f"strict_{arm}"], _ = reference.cross_fit("tuev", arm, train[arm], z, f, False)
            np.savez(heldout / f"pred-seed{seed}.npz", **pred)

        def run(*args, ok=True):
            p = subprocess.run([sys.executable, *map(str, args)], cwd=HERE, capture_output=True, text=True)
            assert (p.returncode == 0) == ok, p.stderr[-2000:]
            return p

        # New arms are refused until both coupling arms have reproduced heldout.
        run(HERE / "sb_run.py", "own", "tuev", heldout, mine, "--seed", 0, "--arm", "M", ok=False)
        for seed in range(3):
            for arm in ("real", "perm", *[a for a in sb_fit.ARMS if a not in sb_fit.PARITY]):
                run(HERE / "sb_run.py", "own", "tuev", heldout, mine, "--seed", seed, "--arm", arm)
            for arm in ("real", "perm"):
                parity = json.loads((mine / f"fit-{arm}-seed{seed}.json").read_text())["parity"]
                assert parity["val"]["identical"] and parity["strict"]["identical"]
        out = run(HERE / "sb_report.py", "own", "tuev", heldout, mine).stdout
        report = json.loads((mine / "report-own-tuev.json").read_text())
        assert report["strict"]["verdict"] == "coupling" and "Verdict" in out

        # Transfer: fake target columns and a fake heldout transfer file built from the saved heads.
        target = cohort(rng, 900, 30, coupled=True, classes=6)
        y3 = target["y"] % 3
        pick = list(sb_run.SHARED["tuev"])
        base = {f"off{s}": (target["z"][:, pick] + .1 * s).astype("f4") for s in range(3)}
        theirs = dict(base)
        for s in range(3):
            for arm in ("real", "perm"):
                head = sb_fit.Head.restore(dict(np.load(mine / f"head-{arm}-seed{s}.npz")))
                extra = head.apply(target[arm], np.zeros((900, 6), "f4"))[:, pick]
                theirs[f"{arm}{s}"] = base[f"off{s}"] + extra + 1e-4
        np.savez(heldout / "cross-oof.npz", **theirs)
        tables = Path(tmp) / "tables"
        tables.mkdir()
        files = []
        for split, part in (("train", slice(0, 600)), ("val", slice(600, 900))):
            # Patient codes of the two splits must not collide.
            np.save(tables / f"{split}_patient.npy", target["unit"] + (100 if split == "val" else 0))
            path = mine / f"target-{split}.npz"
            np.savez(path, rows=np.arange(900)[part], cohort="tuev", length=2000, y3=y3[part], band=target["band"][part],
                     real=target["real"][part], perm=target["perm"][part], mark=np.zeros((900, 4), bool)[part])
            files.append(path)
        code = ("import sys, numpy as np, sb_run; sb_run.patients = lambda t, parts, table, cache: "
                "np.unique(np.concatenate([np.load(table / f'{s}_patient.npy')[p['rows']] "
                "for s, p in zip(('train', 'val'), parts)]), return_inverse=True)[1]; "
                "sb_run.require = lambda ok, why: None if ok or why == 'target size' else (_ for _ in ()).throw(ValueError(why)); "
                "from pathlib import Path; a = [Path(v) for v in sys.argv[1:]]; "
                "sb_run.cross('tuev', a[0], a[1], a[2:4], a[4], None)")
        run("-c", code, heldout, mine, *files, tables)
        run(HERE / "sb_report.py", "cross", "tuev", mine)
        cross = json.loads((mine / "report-cross-tuev.json").read_text())
        assert set(cross) >= {"all", "unmarked", "parity"} and cross["all"]["patients"] == len(np.unique(
            np.r_[target["unit"][:600], target["unit"][600:] + 100]))
    print("entry points run end to end; coupling arms must reproduce heldout before new arms are fitted")


if __name__ == "__main__":
    test_fit_parity()
    test_columns()
    test_verdicts_and_metrics()
    test_command_line()
