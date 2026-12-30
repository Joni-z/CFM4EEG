"""Second-round verdicts and periodic-discharge recall (plan-2.md). Aggregates only.

    python fz_report2.py OUT.json [--minv-only]
"""
import json
import sys

import numpy as np

from fz_common import ENCODERS, HERE, SEEDS, SPEC
from fz_report import DRAWS, LEAST, kappa, level, tables

DISCHARGE = dict(tuev=dict(GPED=1, PLED=2), iiic=dict(LPD=2, GPD=3))   # positions in the sorted label codes


def load(folder, name, encoder, mode, arms):
    col = np.load(HERE / f"columns-{name}.npz")
    y, g, k = col["y"], col["g"], SPEC[name][3]
    conf, people = {a: {} for a in arms}, None
    for s in SEEDS:
        p = np.load(HERE / folder / f"{name}-{encoder}-{s}-{mode}.npz")
        rows = p["rows"]
        ids, gg = np.unique(g[rows], return_inverse=True)
        require_same = people is None or np.array_equal(ids, people)
        assert require_same
        people = ids
        for a in arms:
            conf[a][s] = tables(y[rows], p[a].astype(int), gg, len(ids), k)
    return conf, len(people)


def paired(conf, a, b, weights):
    d = [float(kappa(conf[a][s].sum(0)) - kappa(conf[b][s].sum(0))) for s in SEEDS]
    draws = np.mean([kappa(np.einsum("dn,nij->dij", weights, conf[a][s])) - kappa(np.einsum("dn,nij->dij", weights, conf[b][s]))
                     for s in SEEDS], 0)
    ok = np.isfinite(draws)
    low, high = np.quantile(draws[ok], [.025, .975])
    return dict(mean=float(np.mean(d)), by_seed=d, low=float(low), high=float(high), valid=int(ok.sum()),
                equal=float(np.mean([level(conf[a][s]) - level(conf[b][s]) for s in SEEDS])))


def recall(conf, a, b, weights, c):
    """Recall of class c, real minus permuted, with the same patient draws as kappa."""
    def value(t):                      # t: [..., patients, k, k] summed over patients already
        return t[..., c, c] / t[..., c, :].sum(-1)
    each = {x: [value(conf[x][s].sum(0)) for s in SEEDS] for x in (a, b)}
    d = [float(p - q) for p, q in zip(each[a], each[b])]
    draws = np.mean([value(np.einsum("dn,nij->dij", weights, conf[a][s])) - value(np.einsum("dn,nij->dij", weights, conf[b][s]))
                     for s in SEEDS], 0)
    ok = np.isfinite(draws)
    low, high = np.quantile(draws[ok], [.025, .975])
    held = conf[a][SEEDS[0]].sum(2)[:, c]
    return dict(real=float(np.mean(each[a])), perm=float(np.mean(each[b])), mean=float(np.mean(d)), by_seed=d,
                low=float(low), high=float(high), valid=int(ok.sum()), patients=int((held > 0).sum()), windows=int(held.sum()))


def cell(name, encoder, mode, minv_only):
    out = {}
    for base, folder in (("Minv", "pred"),) + (() if minv_only else (("M", "pred2"),)):
        arms = (base, f"{base}+real", f"{base}+perm") + (("E",) if folder == "pred2" else ())
        conf, n = load(folder, name, encoder, mode, arms)
        weights = np.random.default_rng(0).multinomial(n, np.ones(n) / n, size=DRAWS).astype(float)
        part = dict(patients=n, kappa={a: float(np.mean([kappa(conf[a][s].sum(0)) for s in SEEDS])) for a in arms})
        if name in DISCHARGE:
            part["recall"] = {label: recall(conf, f"{base}+real", f"{base}+perm", weights, c) for label, c in DISCHARGE[name].items()}
        if base == "M":
            over, perm = paired(conf, "M+real", "M", weights), paired(conf, "M+real", "M+perm", weights)
            part["pairs"] = {"M+real-M": over, "M+real-M+perm": perm}
            part["increment"] = bool(all(p["mean"] > 0 and min(p["by_seed"]) > 0 and p["low"] > 0 for p in (over, perm)))
            part["cannot_replace"] = bool(part["increment"] and over["mean"] >= LEAST and perm["mean"] >= LEAST)
            audit = [json.loads((HERE / folder / f"{name}-{encoder}-{s}-{mode}.json").read_text()) for s in SEEDS]
            part["ridge"] = {a: [[f[a]["ridge"] for f in r["folds"]] for r in audit] for a in ("M", "M+real", "M+perm")}
        out[base] = part
    return out


def main(dest, minv_only):
    result = dict(cells={}, official={})
    for name in SPEC:
        for encoder in ENCODERS:
            result["cells"][f"{name}|{encoder}"] = cell(name, encoder, "oof", minv_only)
    for encoder in ENCODERS:
        result["official"][f"iiic|{encoder}"] = cell("iiic", encoder, "official", minv_only)
    if not minv_only:
        result["verdict"] = {k: ("increment" if v["M"]["increment"] else "no evidence") for k, v in result["cells"].items()}
    with open(dest, "x") as f:
        json.dump(result, f, indent=1, allow_nan=False)
    print(json.dumps(result.get("verdict", "minv only"), indent=1))


if __name__ == "__main__":
    main(sys.argv[1], "--minv-only" in sys.argv)
