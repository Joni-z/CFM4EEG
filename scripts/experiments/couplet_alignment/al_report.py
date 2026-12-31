"""Kappa under shifted tokens with patient-bootstrap intervals and the fixed verdict (plan.md, first step).

    python al_report.py        reads pred/*.npz, writes summary.json (no row-level content)
"""
import json
from pathlib import Path

import numpy as np

import al_shift as al

HERE = Path(__file__).resolve().parent
CELLS = ("tuev-heldout", "iiic-val", "tuev-iiic", "iiic-tuev", "tuev-val")
DRAWS, LEAST, SEAM = 4000, .05, .02
COLS = dict(plain=[0], **{m: list(range(1 + i * al.DRAWS, 1 + (i + 1) * al.DRAWS)) for i, m in enumerate(al.MODES)})
CLASSES = dict(tuev=("SPSW", "GPED", "PLED", "EYEM", "ARTF", "BCKG"), iiic=("Other", "SZ", "LPD", "GPD", "LRDA", "GRDA"),
               shared=("other", "lateralized", "generalized"))


def kappa(c):
    t = c.sum((-1, -2))
    po, pe = np.trace(c, axis1=-2, axis2=-1) / t, (c.sum(-1) * c.sum(-2)).sum(-1) / t ** 2
    return (po - pe) / (1 - pe)


def recall(c):
    return np.diagonal(c, axis1=-2, axis2=-1) / c.sum(-1)


def interval(v):
    return [float(v[0]), *(float(q) for q in np.nanquantile(v[1:], (.025, .975)))]   # a draw can miss a class


def cell(name):
    z = dict(np.load(HERE / "pred" / f"{name}.npz"))
    y, g = z["y"], np.unique(z["g"], return_inverse=True)[1]
    k, n = int(max(y.max(), max(z[f"z{s}"].max() for s in range(3)))) + 1, g.max() + 1
    # confusion counts per cluster: (cluster, seed, column, true, predicted)
    c = np.zeros((n, 3, 13, k, k))
    for s in range(3):
        p = z[f"z{s}"]
        assert p.shape == (len(y), 13)
        for j in range(13):
            np.add.at(c[:, s, j], (g, y, p[:, j]), 1)
    w = np.concatenate([np.ones((1, n)), np.random.default_rng(0).multinomial(n, np.full(n, 1 / n), DRAWS)])
    c = (w @ c.reshape(n, -1)).reshape(-1, 3, 13, k, k)          # first row is the data itself
    kap, rec = kappa(c), recall(c)                                # (draw, seed, column[, class])
    arm = {a: kap[:, :, j].mean(-1) for a, j in COLS.items()}     # (draw, seed)
    arm_r = {a: rec[:, :, j].mean(2) for a, j in COLS.items()}    # (draw, seed, class)
    pairs = dict(delta=("joint", "misaligned"), seam=("plain", "joint"), slowfast=("joint", "slowfast"))
    out = dict(windows=int(len(y)), clusters=int(n), counts=np.bincount(y, minlength=k).tolist(),
               kappa={a: dict(mean=interval(v.mean(1)), seeds=v[0].tolist()) for a, v in arm.items()})
    for key, (a, b) in pairs.items():
        d = arm[a] - arm[b]
        out[key] = dict(mean=interval(d.mean(1)), seeds=d[0].tolist())
    names = CLASSES["shared" if name in ("tuev-iiic", "iiic-tuev") else name.split("-")[0]]
    out["recall"] = {c_: dict({a: float(v[0].mean(0)[i]) for a, v in arm_r.items()},
                              delta=interval((arm_r["joint"] - arm_r["misaligned"]).mean(1)[:, i]))
                     for i, c_ in enumerate(names)}
    d, lo, hi = out["delta"]["mean"]
    if d >= LEAST and min(out["delta"]["seeds"]) > 0 and lo > 0:
        verdict = "in use"
    elif hi < LEAST and lo > 0:
        verdict = "in use, below 0.05"
    elif hi < LEAST:
        verdict = "not in use"
    else:
        verdict = "undecided"
    out.update(verdict=verdict, seam_large=bool(abs(out["seam"]["mean"][0]) > SEAM))
    return out


def gaps():
    """Realised distances between the bands' shifts, and how often they are whole seconds (4 patches)."""
    out = {}
    for patches in al.LEAST:
        s, places, gap = al.table(20000, patches, 9)
        off = al.offsets("misaligned", s, places, patches)
        pair = (off[..., :, None] - off[..., None, :]) % patches
        pair = np.minimum(pair, patches - pair)[..., np.triu(np.ones((5, 5), bool), 1)]
        out[patches] = dict(neighbour={int(v): float((gap == v).mean()) for v in np.unique(gap)},
                            pair={int(v): float((pair == v).mean()) for v in np.unique(pair)},
                            neighbour_whole_seconds=float((gap % 4 == 0).mean()),
                            pair_whole_seconds=float((pair % 4 == 0).mean()))
    return out


if __name__ == "__main__":
    result = {c: cell(c) for c in CELLS if (HERE / "pred" / f"{c}.npz").exists()}
    own = [result[c]["verdict"] for c in ("tuev-heldout", "iiic-val") if c in result]
    result["overall"] = (own[0] if len(own) == 2 and own[0] == own[1] and own[0] in ("in use", "not in use")
                         else "by cohort")
    result["gaps"] = gaps()
    (HERE / "summary.json").write_text(json.dumps(result, indent=1))
    for c, r in result.items():
        if c in CELLS:
            print(c, r["verdict"], {a: round(v["mean"][0], 4) for a, v in r["kappa"].items()},
                  "delta", [round(v, 4) for v in r["delta"]["mean"]], "seeds", [round(v, 4) for v in r["delta"]["seeds"]],
                  "seam", round(r["seam"]["mean"][0], 4), "slowfast", [round(v, 4) for v in r["slowfast"]["mean"]])
    print("overall", result["overall"])
