"""Patient-wise out-of-fold scores of the seven arms on a frozen encoder.

    python fz_run.py COHORT ENCODER SEED oof|official [--time-only]

E         class-balanced logistic regression of the atlas (probe.fit) on the cached embedding
others    a*z + W x on fixed E scores z, fitted by the single-band control's sb_fit.fit_head
oof       five outer patient folds over all rows; official: fit on IIIC train, score IIIC validation
"""
import argparse
import hashlib
import json
import os
import sys
import time

import numpy as np
import torch

from fz_common import ARMS, ATLAS, HERE, SHARED, SPEC, SPLITS, folds, require

sys.path[:0] = [str(SHARED), str(ATLAS / "src-14")]
import cfc_atlas_general as gen  # noqa: E402
import cfc_atlas_probe as probe  # noqa: E402
import sb_fit  # noqa: E402
from sb_columns import INVARIANT  # noqa: E402


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 24), b""):
            h.update(block)
    return h.hexdigest()


def embedding(name, encoder, n):
    """Cached atlas files, verified against the records written next to them. Test files are never named."""
    parts, weights = [], set()
    for s in (("all",) if name in ("hmc", "sleepedf") else SPLITS):
        path = ATLAS / "data/encoders" / f"{encoder}-{name}-{s}.npy"
        record = json.loads(path.with_suffix(".json").read_text())
        require(sha(path) == record["file"], f"{path.name} differs from its record")
        x = np.load(path, mmap_mode="r")
        require(len(x) == record["rows"], "row count differs from the record")
        weights.add(record["weights"])
        parts.append(np.asarray(x, dtype=np.float64))
    e = np.concatenate(parts)
    require(len(weights) == 1 and len(e) == n and np.isfinite(e).all(), "embedding does not match the columns")
    return e, weights.pop()


def readout(e, y, k, c, fit, held):
    """Standardize on the fitting rows, fit, and score the held rows."""
    x = torch.from_numpy(e[fit])
    m, s = gen.scale(x)
    theta, n = probe.fit((x - m) / s, torch.from_numpy(y[fit]), k, c, tol=1e-4)
    return probe.logits(theta, (torch.from_numpy(e[held]) - m) / s).numpy().astype(np.float32), n


def run(name, encoder, seed, mode, time_only=False):
    out = HERE / "pred" / f"{name}-{encoder}-{seed}-{mode}.npz"
    require(not out.exists(), "already scored")
    k, c = SPEC[name][3], SPEC[name][4][encoder]
    col = np.load(HERE / f"columns-{name}.npz")
    y, g, wave, part = col["y"], col["g"], col["wave"], col["part"]
    e, weights = embedding(name, encoder, len(y))
    store = dict(band=col["band"], inv=col["band"][:, INVARIANT], real=col["real"], perm=col["perm"])
    if mode == "oof":
        outer, inner = folds(g, seed)
        tasks = [(np.flatnonzero(outer != f), np.flatnonzero(outer == f)) for f in range(5)]
    else:
        require(name == "iiic", "the official split is reported for IIIC only")
        position, _ = folds(g, seed, part == 0)       # train patients in a seeded order
        inner = np.where(part == 0, position % 4, -1)
        tasks = [(np.flatnonzero(part == 0), np.flatnonzero(part == 1))]
    for people in tasks:
        require(not np.intersect1d(g[people[0]], g[people[1]]).size, "a patient is on both sides")
    scores = {a: np.full((len(y), k), np.nan, np.float32) for a in ARMS}
    audit, began = [], time.time()
    for fit, held in tasks:
        z = np.full((len(y), k), np.nan, np.float32)
        for j in range(4):
            query = fit[inner[fit] == j]
            take, _ = sb_fit.purge(wave, fit[inner[fit] != j], query)
            z[query], steps = readout(e, y, k, c, take, query)
            print(name, encoder, seed, mode, "inner", j, len(take), steps, round(time.time() - began), flush=True)
            if time_only:
                return
        take, dropped = sb_fit.purge(wave, fit, held)
        base, steps = readout(e, y, k, c, take, held)
        require(np.isnan(scores["E"][held]).all() and np.isfinite(z[fit]).all(), "fold bookkeeping")
        scores["E"][held] = base
        row = dict(fit=len(take), held=len(held), removed=len(dropped), steps=steps)
        for arm in ARMS[1:]:
            x = sb_fit.columns(store, arm)
            head, detail = sb_fit.fit_head(x, z, y, wave, fit, inner)
            scores[arm][held] = head.apply(x[held], base)
            row[arm] = dict(scale=detail["scale"], ridge=detail["ridge"], boundary=detail["boundary"])
        audit.append(row)
        print(name, encoder, seed, mode, "outer done", round(time.time() - began), flush=True)
    rows = np.concatenate([t[1] for t in tasks])
    require(len(np.unique(rows)) == len(rows) and all(np.isfinite(v[rows]).all() for v in scores.values()), "incomplete scoring")
    out.parent.mkdir(exist_ok=True)
    with out.open("xb") as f:
        np.savez(f, rows=rows, **{a: v[rows].argmax(1).astype(np.int8) for a, v in scores.items()})
    with out.with_suffix(".json").open("x") as f:
        json.dump(dict(cohort=name, encoder=encoder, seed=seed, mode=mode, C=c, weights=weights, folds=audit,
                       seconds=round(time.time() - began), job=os.getenv("SLURM_JOB_ID")), f, indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name", choices=tuple(SPEC))
    ap.add_argument("encoder", choices=("cbramod", "labram"))
    ap.add_argument("seed", type=int)
    ap.add_argument("mode", choices=("oof", "official"))
    ap.add_argument("--time-only", action="store_true", help="one E fit, nothing scored or saved")
    a = ap.parse_args()
    torch.set_num_threads(int(os.getenv("SLURM_CPUS_PER_TASK", "8")))
    run(a.name, a.encoder, a.seed, a.mode, a.time_only)
