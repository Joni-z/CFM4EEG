"""Second round (plan-2.md): coupling on top of all 120 single-band columns.

    python fz_run2.py COHORT ENCODER SEED oof|official

Same folds, E readout and head fit as fz_run.py. Arms: E, M, M+real, M+perm, written to pred2/.
E and M must give the first round's predictions row for row, or nothing is saved.
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import torch

from fz_common import HERE, SPEC, folds, require
import fz_run as one

sb_fit, INVARIANT = one.sb_fit, one.INVARIANT
ARMS = ("E", "M", "M+real", "M+perm")


def run(name, encoder, seed, mode):
    out = HERE / "pred2" / f"{name}-{encoder}-{seed}-{mode}.npz"
    require(not out.exists(), "already scored")
    first = np.load(HERE / "pred" / f"{name}-{encoder}-{seed}-{mode}.npz")
    k, c = SPEC[name][3], SPEC[name][4][encoder]
    col = np.load(HERE / f"columns-{name}.npz")
    y, g, wave, part = col["y"], col["g"], col["wave"], col["part"]
    e, weights = one.embedding(name, encoder, len(y))
    store = dict(band=col["band"], inv=col["band"][:, INVARIANT], real=col["real"], perm=col["perm"])
    if mode == "oof":
        outer, inner = folds(g, seed)
        tasks = [(np.flatnonzero(outer != f), np.flatnonzero(outer == f)) for f in range(5)]
    else:
        require(name == "iiic", "the official split is reported for IIIC only")
        position, _ = folds(g, seed, part == 0)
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
            z[query], steps = one.readout(e, y, k, c, take, query)
        take, dropped = sb_fit.purge(wave, fit, held)
        base, steps = one.readout(e, y, k, c, take, held)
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
    require(np.array_equal(rows, first["rows"]), "row order differs from the first round")
    pred = {a: v[rows].argmax(1).astype(np.int8) for a, v in scores.items()}
    flips = {a: int((pred[a] != first[a]).sum()) for a in ("E", "M")}
    print(name, encoder, seed, mode, "rows that differ from the first round", flips, flush=True)
    require(not any(flips.values()), f"E or M differs from the first round: {flips}")
    out.parent.mkdir(exist_ok=True)
    with out.open("xb") as f:
        np.savez(f, rows=rows, **pred)
    with out.with_suffix(".json").open("x") as f:
        json.dump(dict(cohort=name, encoder=encoder, seed=seed, mode=mode, C=c, weights=weights, folds=audit,
                       seconds=round(time.time() - began), job=os.getenv("SLURM_JOB_ID")), f, indent=1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("name", choices=tuple(SPEC))
    ap.add_argument("encoder", choices=("cbramod", "labram"))
    ap.add_argument("seed", type=int)
    ap.add_argument("mode", choices=("oof", "official"))
    a = ap.parse_args()
    torch.set_num_threads(int(os.getenv("SLURM_CPUS_PER_TASK", "8")))
    run(a.name, a.encoder, a.seed, a.mode)
