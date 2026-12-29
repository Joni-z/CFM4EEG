"""Do the 72 coupling columns still add to the class scores of other, stronger or weaker, networks? No network is trained.

    python couplet_trunk_cv.py ROOT OUT LOGITS.npz

Same fit as couplet_head_check.py (z = a z0 + b + W f, ten patient-disjoint folds, natural weights).
Diagnostic on sets already used by the screen; never used to pick a trunk.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import torch

import cfc_atlas_probe as probe
import cfc_atlas_report as rep
import cfc_atlas_tokens as tok

source = Path(__file__).with_name("couplet_head_check.py").read_text()
start, stop = source.index("def fit("), source.index("saved = torch.load")
GRID = (1e-4, 1e-3, 1e-2, 1e-1)
torch.set_default_dtype(torch.float64)
exec(source[start:stop])  # fit, kappa, confusion: the exact functions of the earlier check

root, out, path = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
dataset, name = path.stem.split("-", 1)
saved = np.load(path)
have = [s for s in ("val", "test") if s in saved.files]
cohort = probe.Cohort(root, out, dataset, device="cpu")
splits = rep.load(root, out, dataset)
z0, f = {}, {"real": {}, "perm": {}}
for s in have:
    assert np.array_equal(np.asarray(cohort.y[s]), saved["y_" + s]), (name, s, "labels differ")
    rows = torch.as_tensor(np.flatnonzero(splits[s].keep))
    z0[s] = torch.log_softmax(torch.as_tensor(saved[s]).double(), 1)[rows]
    for a in f:
        f[a][s] = cohort.matrix([probe.strength("PAC", a), probe.strength("AAC", a)], s, rows)
sets = [("test", ("test",), splits["test"])]
if len(have) == 2:
    sets += [("val+test", ("val", "test"), rep.pool(splits))]
result = {}
for label, parts, split in sets:
    z = torch.cat([z0[s] for s in parts])
    x = {a: torch.cat([f[a][s] for s in parts]) for a in f}
    y = torch.as_tensor(split.y)
    fold = torch.as_tensor(tok.groups(split))
    weight = torch.ones(len(y))

    def cv(g, lam):
        s = torch.empty_like(z)
        for q in fold.unique():
            tr, te = fold != q, fold == q
            s[te] = fit(z[tr], None if g is None else g[tr], y[tr], weight[tr], lam)(z[te], None if g is None else g[te])
        return float(torch.nn.functional.cross_entropy(s, y)), s

    conf, loss, lam = {"native": confusion(split, z.argmax(1).numpy())}, {}, {}
    loss["base"], s = cv(None, 0)
    conf["base"] = confusion(split, s.argmax(1).numpy())
    for a in f:
        tries = {v: cv(x[a], v) for v in GRID}
        lam[a] = min(tries, key=lambda v: tries[v][0])
        loss[a], s = tries[lam[a]]
        conf[a] = confusion(split, s.argmax(1).numpy())
    draws = np.random.default_rng(20261229).multinomial(split.n, np.ones(split.n) / split.n, size=2000)
    boot = {k: kappa(np.einsum("bp,pij->bij", draws, c)) for k, c in conf.items()}
    k = {a: float(kappa(c.sum(0))) for a, c in conf.items()}
    diff = {f"{p}-{q}": [k[p] - k[q], *np.nanpercentile(boot[p] - boot[q], [2.5, 97.5]).tolist()]
            for p, q in (("real", "native"), ("real", "base"), ("real", "perm"))}
    result[label] = {"windows": len(y), "patients": split.n, "kappa": k, "loss": loss, "lam": lam, "difference": diff}
print("RESULT", dataset, name, json.dumps(result), flush=True)
