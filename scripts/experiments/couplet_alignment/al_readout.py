"""How much of the 72 coupling columns a linear map reads out of frozen representations (plan.md, readout check).

    python al_readout.py       validation rows of TUEV and IIIC, patient five-fold; writes readout.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path("/scratch/zz5070")
HERE, FROZEN = Path(__file__).resolve().parent, ROOT / "CFM4EEG-frozen-20261231"
CACHE = ROOT / "CFM4EEG-cfc-atlas-20261221/data/encoders"
sys.path.insert(0, str(FROZEN))
from fz_common import folds                                   # noqa: E402

RIDGE, FOLD_SEED, LIMIT = (1e-3, 1e-2, 1e-1, 1.), 0, 5.


def scale(a, fit):
    m, s = a[fit].mean(0), a[fit].std(0)
    return (a - m) / torch.where(s > 1e-8, s, torch.ones_like(s))


def solve(x, y, p):
    gram = x.T @ x / len(x)
    return torch.linalg.solve(gram + p * torch.eye(len(gram), dtype=x.dtype), x.T @ y / len(x))


def r2(x, y, fit, test, p):
    w = y[test]
    total = (w - w.mean(0)).square().sum(0).clamp_min(1e-12)
    return 1 - (w - x[test] @ solve(x[fit], y[fit], p)).square().sum(0) / total


def read(e, targets, outer, inner):
    """Mean over the five folds of the held-out R2 of every column, per target."""
    out = {k: [] for k in targets}
    for f in range(5):
        fit, test = outer != f, outer == f
        x = scale(e, fit)
        for k, t in targets.items():
            y = t(fit) if callable(t) else t
            y = scale(y, fit).clamp(-LIMIT, LIMIT)
            choose, hold = fit & (inner != 3), fit & (inner == 3)
            best = max(RIDGE, key=lambda p: float(r2(x, y, choose, hold, p).median()))
            out[k].append(r2(x, y, fit, test, best))
    return {k: torch.stack(v).mean(0) for k, v in out.items()}


def cohort(name):
    z = np.load(FROZEN / f"columns-{name}.npz")
    val = z["part"] == 1
    y, g = z["y"][val], z["g"][val]
    outer, inner = (torch.as_tensor(v) for v in folds(g, FOLD_SEED))
    cols = {k: torch.as_tensor(z[k][val]).double() for k in ("real", "perm", "band")}
    for k, v in cols.items():                                   # non-finite entries take the column median
        bad = ~v.isfinite()
        if bad.any():
            v[bad] = v.masked_fill(bad, torch.nan).nanmedian(0).values.expand_as(v)[bad]

    def rest(fit):
        """Real coupling with the shuffled columns and the 120 single-band columns regressed out on the fitting rows."""
        x = torch.cat([scale(torch.cat([cols["perm"], cols["band"]], 1), fit), torch.ones(len(y), 1).double()], 1)
        return cols["real"] - x @ solve(x[fit], cols["real"][fit], 1e-6)

    targets = dict(real=cols["real"], perm=cols["perm"], rest=rest)
    reps = {}
    for tag in ("seed0", "seed1", "seed2", "random"):
        f = np.load(HERE / "features" / f"{name}-{tag}.npz")
        assert np.array_equal(f["y"], y) or np.array_equal(f["y"], z["codes"][y])
        for k in ("summary", "pooled", "band"):
            if tag != "random" or k == "summary":
                reps[f"base-{k}-{tag}"] = torch.as_tensor(f[k]).double()
    for key in ("cbramod", "labram"):
        e = np.load(CACHE / f"{key}-{name}-val.npy")
        assert len(e) == len(y)
        reps[key] = torch.as_tensor(e).double()
    reps["singleband"] = cols["band"]
    out = {}
    for k, e in reps.items():
        assert len(e) == len(y) and e.isfinite().all()
        r = read(e, targets, outer, inner)
        out[k] = dict(width=e.shape[1], **{f"{t}_{part}": float(v[s].mean()) for t, v in r.items()
                                             for part, s in (("pac", slice(0, 36)), ("aac", slice(36, 72)))})
        print(name, k, {a: round(b, 3) for a, b in out[k].items()}, flush=True)
    for kind in ("summary", "pooled", "band"):                  # the three trained seeds, averaged
        seeds = [out[f"base-{kind}-seed{s}"] for s in range(3)]
        out[f"base-{kind}"] = {a: float(np.mean([s[a] for s in seeds])) for a in seeds[0]}
    for k, v in out.items():
        v.update({f"gap_{p}": v[f"real_{p}"] - v[f"perm_{p}"] for p in ("pac", "aac")})
    return dict(windows=int(len(y)), patients=int(len(np.unique(g))), representations=out)


if __name__ == "__main__":
    torch.set_num_threads(8)
    result = {c: cohort(c) for c in ("tuev", "iiic")}
    (HERE / "readout.json").write_text(json.dumps(result, indent=1))
