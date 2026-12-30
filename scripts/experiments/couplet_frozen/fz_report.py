"""Verdicts of couplet-frozen-20261231/plan.md from the saved predictions. Aggregates only."""
import json
import sys

import numpy as np

from fz_common import ARMS, ENCODERS, HERE, SEEDS, SPEC

DRAWS, LEAST = 4000, .05
UP = ("tuev", "iiic")
MUST = (("iiic", "cbramod"), ("iiic", "labram"), ("tuev", "labram"))
PAIRS = {"real-E": ("real", "E"), "real-perm": ("real", "perm"), "M-E": ("M", "E"), "Minv-E": ("Minv", "E"),
         "Minv+real-Minv": ("Minv+real", "Minv"), "Minv+real-Minv+perm": ("Minv+real", "Minv+perm"),
         "real-M": ("real", "M"), "real-Minv": ("real", "Minv")}


def kappa(c):
    """Cohen's kappa of confusion tables [..., k, k]."""
    c = np.asarray(c, float)
    t = c.sum((-1, -2))
    po, pe = np.trace(c, axis1=-2, axis2=-1) / t, (c.sum(-1) * c.sum(-2)).sum(-1) / t ** 2
    return (po - pe) / (1 - pe)


def tables(y, pred, g, n, k):
    """One confusion table per patient."""
    return np.bincount(g * k * k + y * k + pred, minlength=n * k * k).reshape(n, k, k).astype(float)


def level(c, keep=None):
    """Every patient weighs the same within a class; class totals stay as they are (L14)."""
    held = c.sum(2)
    total = held.sum(0)
    m = np.ones(len(c), bool) if keep is None else keep
    share = np.maximum((held[m] > 0).sum(0), 1)
    return kappa(((c[m] / np.maximum(held[m], 1)[:, :, None]).sum(0) * (total / share)[:, None]))


def compare(conf, seeds, weights):
    """conf[arm][seed]: [patients, k, k]. Paired differences, seed by seed, then averaged."""
    out = {}
    boot = {a: [kappa(np.einsum("dn,nij->dij", weights, conf[a][s])) for s in seeds] for a in conf}
    for name, (a, b) in PAIRS.items():
        d = [float(kappa(conf[a][s].sum(0)) - kappa(conf[b][s].sum(0))) for s in seeds]
        draws = np.mean([boot[a][i] - boot[b][i] for i in range(len(seeds))], 0)
        ok = np.isfinite(draws)
        low, high = np.quantile(draws[ok], [.025, .975])
        out[name] = dict(mean=float(np.mean(d)), by_seed=d, low=float(low), high=float(high), valid=int(ok.sum()),
                         equal=float(np.mean([level(conf[a][s]) - level(conf[b][s]) for s in seeds])))
    return out


def without(conf, seeds, a, b, count=5):
    """Equal-patient gain after removing, one at a time, the patients that help most. Sensitivity only."""
    n = len(conf[a][seeds[0]])
    keep, gains = np.ones(n, bool), []

    def gain(m):
        return float(np.mean([level(conf[a][s], m) - level(conf[b][s], m) for s in seeds]))

    # Rank once by each patient's own influence, then remove in that order: exact greedy search costs n^2 tables.
    base = gain(keep)
    drop = np.array([base - gain(np.arange(n) != j) for j in range(n)])
    for j in np.argsort(-drop)[:count]:
        keep[j] = False
        gains.append(gain(keep))
    return gains


def cell(name, encoder, mode="oof", mask=None):
    col = np.load(HERE / f"columns-{name}.npz")
    y, g, k = col["y"], col["g"], SPEC[name][3]
    conf, runs = {a: {} for a in ARMS}, {a: [] for a in ARMS}
    for s in SEEDS:
        p = np.load(HERE / "pred" / f"{name}-{encoder}-{s}-{mode}.npz")
        rows = p["rows"]
        use = np.ones(len(rows), bool) if mask is None else mask[rows]
        people, gg = np.unique(g[rows][use], return_inverse=True)
        for a in ARMS:
            c = tables(y[rows][use], p[a][use].astype(int), gg, len(people), k)
            conf[a][s] = c
            t = c.sum(0)
            runs[a].append(dict(kappa=float(kappa(t)), balanced=float(np.mean(np.diag(t) / t.sum(1))),
                                recall=(np.diag(t) / t.sum(1)).tolist()))
    n = len(people)
    weights = np.random.default_rng(0).multinomial(n, np.ones(n) / n, size=DRAWS).astype(float)
    pairs = compare(conf, SEEDS, weights)
    audit = [json.loads((HERE / "pred" / f"{name}-{encoder}-{s}-{mode}.json").read_text()) for s in SEEDS]
    chosen = {a: [[f[a]["ridge"] for f in r["folds"]] for r in audit] for a in ARMS[1:]}
    scale = {a: [[round(f[a]["scale"], 4) for f in r["folds"]] for r in audit] for a in ARMS[1:]}
    out = dict(patients=n, windows=int(conf["E"][SEEDS[0]].sum()),
               per_class_patients=(conf["E"][SEEDS[0]].sum(2) > 0).sum(0).tolist(),
               per_class_windows=conf["E"][SEEDS[0]].sum((0, 2)).astype(int).tolist(),
               mean={a: {m: float(np.mean([r[m] for r in runs[a]])) for m in ("kappa", "balanced")} for a in ARMS},
               runs=runs, pairs=pairs, ridge=chosen, scale=scale)
    rise = name in UP
    off, perm = pairs["real-E"], pairs["real-perm"]
    risen = bool(off["mean"] >= LEAST and perm["mean"] >= LEAST and min(off["by_seed"]) > 0 and min(perm["by_seed"]) > 0 and perm["low"] > 0)
    out["predicted"] = "rises" if rise else "stays below 0.05"
    out["rises"] = risen
    out["correct"] = risen if rise else bool(off["mean"] < LEAST)
    out["upper_below_threshold"] = bool(off["high"] < LEAST)
    c = pairs["Minv+real-Minv+perm"]
    b = pairs["Minv+real-Minv"]
    out["coupling_beyond_single_band"] = bool(c["mean"] > 0 and min(c["by_seed"]) > 0 and c["low"] > 0)
    out["single_band_cannot_replace"] = bool(out["coupling_beyond_single_band"] and c["mean"] >= LEAST and b["mean"] >= LEAST)
    out["single_band_alone_rises"] = bool(pairs["Minv-E"]["mean"] >= LEAST or pairs["M-E"]["mean"] >= LEAST)
    if rise:
        out["equal_patients_ok"] = bool(off["equal"] >= LEAST and perm["equal"] >= LEAST)
        out["equal_without_best"] = {q: without(conf, SEEDS, "real", r) for q, r in (("real-E", "E"), ("real-perm", "perm"))}
    return out


def main(dest):
    result = dict(cells={}, official={}, unmarked={})
    for name in SPEC:
        for encoder in ENCODERS:
            result["cells"][f"{name}|{encoder}"] = cell(name, encoder)
    mark = ~np.load(HERE / "columns-iiic.npz")["mark"]
    for encoder in ENCODERS:
        result["official"][f"iiic|{encoder}"] = cell("iiic", encoder, "official")
        result["unmarked"][f"iiic|{encoder}"] = cell("iiic", encoder, "oof", mark)
    right = [k for k, v in result["cells"].items() if v["correct"]]
    need = [f"{a}|{b}" for a, b in MUST]
    result["verdict"] = dict(correct=right, n_correct=len(right), required=need,
                             required_correct=all(k in right for k in need),
                             passed=bool(len(right) >= 6 and all(k in right for k in need)))
    with open(dest, "x") as f:
        json.dump(result, f, indent=1, allow_nan=False)
    print(json.dumps(result["verdict"], indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
