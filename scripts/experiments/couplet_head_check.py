"""Does coupling added to a trained network's own class scores raise kappa? No network is trained.

    python couplet_head_check.py ROOT OUT DATASET ARM

z = a * z_native + b + W f, with f the 72 whole-window columns (PAC modulus, signed AAC).
Fitted and scored in ten patient-disjoint folds. base has a and b only, so all arms share
the same recalibration. Decision on validation; val+test is the set of the earlier screen.
"""
import json
import sys
from pathlib import Path

import numpy as np
import torch

import cfc_atlas_probe as probe
import cfc_atlas_report as rep
import cfc_atlas_tokens as tok
import cfc_method_screen as screen

root, out, dataset, arm = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
torch.set_default_dtype(torch.float64)
GRID = (1e-4, 1e-3, 1e-2, 1e-1)


def fit(z0, f, y, weight, lam):
    k = z0.shape[1]
    a, b = torch.ones(1, requires_grad=True), torch.zeros(k, requires_grad=True)
    params = [a, b]
    w = None
    if f is not None:
        w = torch.zeros(f.shape[1], k, requires_grad=True)
        params.append(w)
    opt = torch.optim.LBFGS(params, max_iter=60, history_size=10, line_search_fn="strong_wolfe")

    def closure():
        opt.zero_grad()
        s = a * z0 + b + (0 if w is None else f @ w)
        loss = (torch.nn.functional.cross_entropy(s, y, reduction="none") * weight).sum() / weight.sum()
        if w is not None:
            loss = loss + lam * w.square().sum()
        loss.backward()
        return loss

    opt.step(closure)
    return lambda z, g: (a * z + b + (0 if w is None else g @ w)).detach()


def kappa(c):
    n = c.sum((-1, -2))
    po = np.trace(c, axis1=-2, axis2=-1) / n
    pe = (c.sum(-1) * c.sum(-2)).sum(-1) / n ** 2
    return (po - pe) / (1 - pe)


def confusion(split, pred):
    k = split.k
    return np.bincount((split.g * k + split.y) * k + pred, minlength=split.n * k * k).reshape(split.n, k, k).astype(float)


saved = torch.load(root / screen.MODELS[dataset][arm] / "best.pt", map_location="cpu", weights_only=False)
keys = [k for k in saved["model"] if k.endswith("head.proj.weight")]
assert len(keys) == 1, keys
W = saved["model"][keys[0]].double()
B = saved["model"][keys[0].replace("weight", "bias")].double()
cohort = probe.Cohort(root, out, dataset, device="cpu")
splits = rep.load(root, out, dataset)
folder = out / dataset / "screen"
record = json.loads((folder / f"embed-{arm}.json").read_text())
z0, f = {}, {"real": {}, "perm": {}}
for s in ("val", "test"):
    z = torch.as_tensor(np.load(folder / f"embed-{arm}-{s}.npy")).double() @ W.T + B
    got = rep.metric(dataset, cohort.y[s], z.numpy())[0]
    assert abs(got - record[s]["metric"]) < 2e-3, (s, got, record[s]["metric"])
    rows = torch.as_tensor(np.flatnonzero(splits[s].keep))
    z0[s] = z[rows]
    for a in f:
        f[a][s] = cohort.matrix([probe.strength("PAC", a), probe.strength("AAC", a)], s, rows)

result = {}
for name, parts, split in (("val", ("val",), splits["val"]), ("val+test", ("val", "test"), rep.pool(splits))):
    z = torch.cat([z0[s] for s in parts])
    x = {a: torch.cat([f[a][s] for s in parts]) for a in f}
    y = torch.as_tensor(split.y)
    fold = torch.as_tensor(tok.groups(split))
    share = torch.bincount(y, minlength=split.k).double()
    row = {"windows": len(y), "patients": split.n, "columns": x["real"].shape[1]}
    conf = {"native": confusion(split, z.argmax(1).numpy())}
    for weighting, weight in (("natural", torch.ones(len(y))), ("balanced", (len(y) / split.k / share)[y])):
        def cv(g, lam):
            s = torch.empty_like(z)
            for q in fold.unique():
                tr, te = fold != q, fold == q
                s[te] = fit(z[tr], None if g is None else g[tr], y[tr], weight[tr], lam)(z[te], None if g is None else g[te])
            loss = (torch.nn.functional.cross_entropy(s, y, reduction="none") * weight).sum() / weight.sum()
            return float(loss), s
        loss, s = cv(None, 0)
        conf[f"{weighting}|base"] = confusion(split, s.argmax(1).numpy())
        row[f"{weighting}|base|loss"] = loss
        for a in ("real", "perm"):
            tries = {lam: cv(x[a], lam) for lam in GRID}
            lam = min(tries, key=lambda v: tries[v][0])
            conf[f"{weighting}|{a}"] = confusion(split, tries[lam][1].argmax(1).numpy())
            row[f"{weighting}|{a}|loss"], row[f"{weighting}|{a}|lam"] = tries[lam][0], lam
    row["kappa"] = {k: float(kappa(c.sum(0))) for k, c in conf.items()}
    draws = np.random.default_rng(20261229).multinomial(split.n, np.ones(split.n) / split.n, size=2000)
    boot = {k: kappa(np.einsum("bp,pij->bij", draws, c)) for k, c in conf.items()}
    row["difference"] = {}
    for w in ("natural", "balanced"):
        for p, q in ((f"{w}|real", "native"), (f"{w}|real", f"{w}|base"), (f"{w}|real", f"{w}|perm")):
            d = boot[p] - boot[q]
            row["difference"][f"{p} - {q}"] = [row["kappa"][p] - row["kappa"][q], *np.nanpercentile(d, [2.5, 97.5]).tolist()]
    result[name] = row
print("RESULT", dataset, arm, json.dumps(result))
