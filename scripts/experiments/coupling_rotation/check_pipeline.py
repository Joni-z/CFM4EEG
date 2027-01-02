"""Synthetic CPU-only I/O and evaluation smoke test. No training, optimizer or external data."""
import json
import tempfile
from pathlib import Path

import numpy as np
import torch

import rotation as rot
import run_rotation as run
import score
import score_rotation
import train

HERE = Path(__file__).resolve().parent


def make(root, name, rng):
    folder, ids, table = [root / d[name] for d in (train.FOLDER, score.PATIENT, train.TABLE)]
    for path in (folder, ids, table):
        path.mkdir(parents=True)
    sec = {"tuev": 5, "iiic": 10}[name]
    for split, n, start in (("train", 4, 0), ("val", 1, 4)):
        patient = np.repeat(np.arange(start, start + n), 6)
        y = np.tile(np.arange(6), n)
        x = rng.normal(size=(len(y), 16, sec * 200)).astype("f4")
        t = np.arange(x.shape[-1]) / 200
        x += np.sin(4 * np.pi * t) + (1 + .8 * np.sin(4 * np.pi * t)) * np.sin(40 * np.pi * t)
        x[0, 0] = 0
        np.save(folder / f"{split}_signals.npy", x)
        np.save(folder / f"{split}_labels.npy", y)
        np.save(ids / f"{split}_patient.npy", patient)
        if split == "train":
            np.savez(table / "folds.npz", outer=patient, y=y, unit=patient)
    np.savez(table / "removed.npz", **{f"fold{k}": np.array([], dtype=int) if name == "tuev"
                                      else np.array([6 * ((k + 1) % 4)]) for k in range(4)})
    # Synthetic files only. Isolate these fixture bindings from the production entry point.
    run.FOLD_SHA[name] = run.digest(table / "folds.npz")
    if name == "iiic":
        run.IIIC_REMOVED = run.digest(table / "removed.npz")
    run.SIZES[name] = (24, 6, sec, 4, 15)
    score.cross_dataset.WINDOWS[name] = 15


def smoke(root):
    rng = np.random.default_rng(123)
    out = root / "fixture-results"
    out.mkdir()
    (out / "manifest.json").write_text(json.dumps(dict(sources=run.sources())))
    for name in train.FOLDER:
        make(root, name, rng)
    for name, other in score.OTHER.items():
        data = train.Cohort(root, name, "bands", set(rot.ARMS), home="cpu", device="cpu", rotate=True)
        data.name = name
        target = train.Cohort(root, other, "bands", set(rot.ARMS), train.SHARED[other],
                              home="cpu", device="cpu", rotate=True, scale_rows=8)
        target.fit(target.any)
        folds, gone = run.tables(root, name)
        for fold in range(4):
            take, held = run.split(folds, gone, fold)
            assert len(take) == (17 if name == "iiic" else 18)
            take, rows, val = torch.from_numpy(take), torch.from_numpy(held), torch.arange(24, 30)
            data.fit(take)
            model, _ = run.stack(name, "cpu")
            initial = {k: v.clone() for k, v in model.state_dict().items()}
            result = run.evaluate(model, data, target, take, rows, val)
            assert all(torch.equal(initial[k], v) for k, v in model.state_dict().items())
            assert result["oof"].shape == (9, 6, 6) and result["cross"].shape == (9, 15, 3)
            assert result["pac_pred"].shape == (10, 15, 16, 6)
            np.savez(out / f"{name}-f{fold}.npz", **result)
        print(name, "4 synthetic folds, 9 untrained models per fold, all weights unchanged", flush=True)
    summary = score_rotation.report(root, out)
    assert len(summary["cells"]) == 4
    for name, cell in summary["cells"].items():
        assert cell["patients"] == (5 if "->" in name else 4)
        assert cell["windows"] == (15 if "->" in name else 24)
        for k in ("kappa", "readout"):
            assert np.isfinite(cell[k]["by_arm_seed"]).all()
    assert not (root / "token-20261231").exists()
    print("PASS: 4 cells, 4000 paired patient resamples, no EEG, no training")


if __name__ == "__main__":
    torch.set_num_threads(2)
    print("CPU", torch.__version__, np.__version__, flush=True)
    with tempfile.TemporaryDirectory(prefix=".synthetic-", dir=HERE.parent) as tmp:
        smoke(Path(tmp))
