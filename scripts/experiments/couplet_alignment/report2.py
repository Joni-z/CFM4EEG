"""Kappa of the two trained versions with patient-bootstrap intervals and the fixed verdict (plan.md, addendum).

    python report2.py FOLDER       reads FOLDER/pred2/*.npz, writes FOLDER/results-2.json (no row-level content)
"""
import json
import sys
from pathlib import Path

import numpy as np

import al_shift as al

CELLS = ("tuev-heldout", "iiic-val", "tuev-iiic", "iiic-tuev", "tuev-val")
VERSIONS, DRAWS, LEAST = ("joint", "misaligned"), 4000, .05
OWN = dict(joint=list(range(1, 1 + al.DRAWS)), misaligned=list(range(1 + al.DRAWS, 1 + 2 * al.DRAWS)))
CLASSES = dict(tuev=("SPSW", "GPED", "PLED", "EYEM", "ARTF", "BCKG"), iiic=("Other", "SZ", "LPD", "GPD", "LRDA", "GRDA"),
               shared=("other", "lateralized", "generalized"))


def kappa(c):
    t = c.sum((-1, -2))
    po, pe = np.trace(c, axis1=-2, axis2=-1) / t, (c.sum(-1) * c.sum(-2)).sum(-1) / t ** 2
    return (po - pe) / (1 - pe)


def interval(v):
    return [float(v[0]), *(float(q) for q in np.nanquantile(v[1:], (.025, .975)))]   # a draw can miss a class


def cell(folder, name):
    z = dict(np.load(folder / "pred2" / f"{name}.npz"))
    y, g = z["y"], np.unique(z["g"], return_inverse=True)[1]
    k, n = int(y.max()) + 1, g.max() + 1
    # confusion counts per cluster: (cluster, version, seed, column, true, predicted)
    c = np.zeros((n, 2, 3, 9, k, k))
    for i, v in enumerate(VERSIONS):
        for s in range(3):
            p = z[f"{v}{s}"]
            assert p.shape == (len(y), 9) and p.min() >= 0 and p.max() < k
            for j in range(9):
                np.add.at(c[:, i, s, j], (g, y, p[:, j]), 1)
    w = np.concatenate([np.ones((1, n)), np.random.default_rng(0).multinomial(n, np.full(n, 1 / n), DRAWS)])
    boot = (w @ c.reshape(n, -1)).reshape(-1, 2, 3, 9, k, k)       # first row is the data itself
    kap = kappa(boot)                                                # (draw, version, seed, column)
    rec = np.diagonal(boot, axis1=-2, axis2=-1) / boot.sum(-1)       # (draw, version, seed, column, class)
    # every patient weighs the same within a class; class totals stay as they are (as in cross_dataset.py)
    held = c[:, 0, 0, 0].sum(-1)                                     # (cluster, class)
    total, share = held.sum(0), (held > 0).sum(0)
    level = kappa((c / np.maximum(held, 1)[:, None, None, None, :, None]).sum(0) * (total / share)[:, None])
    own = {v: kap[:, i][:, :, OWN[v]].mean(-1) for i, v in enumerate(VERSIONS)}          # (draw, seed)
    plain = {v: kap[:, i, :, 0] for i, v in enumerate(VERSIONS)}
    other = {v: kap[:, i][:, :, OWN[VERSIONS[1 - i]]].mean(-1) for i, v in enumerate(VERSIONS)}
    out = dict(windows=int(len(y)), clusters=int(n), counts=np.bincount(y, minlength=k).tolist())
    for key, table in (("own_shift", own), ("plain_input", plain), ("other_shift", other)):
        out[key] = {v: dict(mean=interval(t.mean(1)), seeds=t[0].tolist()) for v, t in table.items()}
        d = table["joint"] - table["misaligned"]
        out[key]["joint-misaligned"] = dict(mean=interval(d.mean(1)), seeds=d[0].tolist())
    lev = {v: level[i][:, OWN[v]].mean(-1) for i, v in enumerate(VERSIONS)}               # (seed,)
    out["equal_patients_within_class"] = dict(
        {v: float(t.mean()) for v, t in lev.items()}, **{"joint-misaligned": float((lev["joint"] - lev["misaligned"]).mean())},
        plain={v: float(level[i][:, 0].mean()) for i, v in enumerate(VERSIONS)})
    names = CLASSES["shared" if name in ("tuev-iiic", "iiic-tuev") else name.split("-")[0]]
    r = {v: rec[:, i][:, :, OWN[v]].mean(2) for i, v in enumerate(VERSIONS)}             # (draw, seed, class)
    out["recall"] = {c_: dict(joint=float(r["joint"][0].mean(0)[j]), misaligned=float(r["misaligned"][0].mean(0)[j]),
                              delta=interval((r["joint"] - r["misaligned"]).mean(1)[:, j]),
                              plain={v: float(rec[0, i, :, 0, j].mean()) for i, v in enumerate(VERSIONS)})
                     for j, c_ in enumerate(names)}
    d, lo, hi = out["own_shift"]["joint-misaligned"]["mean"]
    if d >= LEAST and min(out["own_shift"]["joint-misaligned"]["seeds"]) > 0 and lo > 0:
        verdict = "useful"
    elif hi < LEAST:
        verdict = "about the same without it"
    else:
        verdict = "undecided"
    out["verdict"] = verdict
    return out


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    result = {c: cell(folder, c) for c in CELLS if (folder / "pred2" / f"{c}.npz").exists()}
    own = [result[c]["verdict"] for c in ("tuev-heldout", "iiic-val") if c in result]
    result["overall"] = "useful" if own == ["useful", "useful"] else "by cohort"
    (folder / "results-2.json").write_text(json.dumps(result, indent=1))
    for c, r in result.items():
        if c in CELLS:
            o, p = r["own_shift"], r["plain_input"]
            print(c, r["verdict"], "own", {v: round(o[v]["mean"][0], 4) for v in VERSIONS},
                  "delta", [round(v, 4) for v in o["joint-misaligned"]["mean"]],
                  "seeds", [round(v, 4) for v in o["joint-misaligned"]["seeds"]],
                  "plain", {v: round(p[v]["mean"][0], 4) for v in VERSIONS},
                  "equal", round(r["equal_patients_within_class"]["joint-misaligned"], 4))
    print("overall", result["overall"])
