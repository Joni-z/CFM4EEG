"""Learn how to add the 72 coupling columns on validation patients only, then score the test patients. No network is trained.

    python couplet_trunk_transfer.py ROOT OUT FOLDER...

free: z = a z0 + b + W f.   fixed: z = z0 + W f (class balance of validation cannot leak into b).
alone: z = b + W f learned on the training patients, no network at all.
"""
import json, sys
from pathlib import Path
import numpy as np, torch
import cfc_atlas_probe as probe, cfc_atlas_report as rep, cfc_atlas_tokens as tok

source = Path(__file__).with_name("couplet_head_check.py").read_text()
GRID = (1e-4, 1e-3, 1e-2, 1e-1, 1)
torch.set_default_dtype(torch.float64)
exec(source[source.index("def kappa("):source.index("saved = torch.load")])
ce = torch.nn.functional.cross_entropy


def fit(z0, f, y, lam, mode):
    k = 6
    a, b = torch.ones(1), torch.zeros(k)
    w = torch.zeros(f.shape[1], k, requires_grad=True) if f is not None else None
    p = [] if w is None else [w]
    if mode != "fixed":
        b.requires_grad_(True); p.append(b)
    if mode == "free":
        a.requires_grad_(True); p.append(a)
    g = lambda z, x: a * z + b + (0 if w is None else x @ w)
    if p:
        opt = torch.optim.LBFGS(p, max_iter=60, history_size=10, line_search_fn="strong_wolfe")
        def closure():
            opt.zero_grad()
            loss = ce(g(z0, f), y) + (0 if w is None else lam * w.square().sum())
            loss.backward()
            return loss
        opt.step(closure)
    return lambda z, x: g(z, x).detach()


root, out = Path(sys.argv[1]), Path(sys.argv[2])
files = [p for d in sys.argv[3:] for p in sorted(Path(d).glob("*.npz")) if "val" in np.load(p).files]
for dataset in sorted({p.stem.split("-", 1)[0] for p in files}):
    cohort = probe.Cohort(root, out, dataset, device="cpu")
    splits = rep.load(root, out, dataset)
    arms = {a: [probe.strength("PAC", a), probe.strength("AAC", a)] for a in ("real", "perm")}
    rows = {s: torch.as_tensor(np.flatnonzero(splits[s].keep)) for s in ("val", "test")}
    f = {a: {s: cohort.matrix(m, s, rows[s]) for s in rows} for a, m in arms.items()}
    y = {s: torch.as_tensor(splits[s].y) for s in rows}
    fold = torch.as_tensor(tok.groups(splits["val"]))
    n = splits["test"].n
    draws = np.random.default_rng(20261229).multinomial(n, np.ones(n) / n, size=2000)
    def report(name, conf, extra):
        boot = {k: kappa(np.einsum("bp,pij->bij", draws, c)) for k, c in conf.items()}
        k = {a: round(float(kappa(c.sum(0))), 4) for a, c in conf.items()}
        d = {f"{p}-{q}": [k[p] - k[q], *np.nanpercentile(boot[p] - boot[q], [2.5, 97.5]).tolist()] for p, q in extra if p in k and q in k}
        print("TRANSFER", dataset, name, json.dumps({"kappa": k, "difference": d}), flush=True)
    conf = {}
    ytr = torch.as_tensor(np.asarray(cohort.y["train"])).long()
    for a in arms:
        xtr = cohort.matrix(arms[a], "train", torch.arange(len(ytr)))
        best = min(GRID[:4], key=lambda v: float(ce(fit(torch.zeros(len(ytr), 6), xtr, ytr, v, "alone")(torch.zeros(len(y["val"]), 6), f[a]["val"]), y["val"])))
        s = fit(torch.zeros(len(ytr), 6), xtr, ytr, best, "alone")(torch.zeros(len(y["test"]), 6), f[a]["test"])
        conf[a] = confusion(splits["test"], s.argmax(1).numpy())
    report("columns-alone", conf, [("real", "perm")])
    for path in files:
        if not path.stem.startswith(dataset + "-"):
            continue
        saved = np.load(path)
        z = {}
        for s in rows:
            assert np.array_equal(np.asarray(cohort.y[s]), saved["y_" + s])
            z[s] = torch.log_softmax(torch.as_tensor(saved[s]).double(), 1)[rows[s]]
        conf = {"native": confusion(splits["test"], z["test"].argmax(1).numpy())}
        for mode in ("free", "fixed"):
            for a in (("base",) if mode == "free" else ()) + ("real", "perm"):
                x = None if a == "base" else f[a]
                def cv(v):
                    s = torch.empty_like(z["val"])
                    for q in fold.unique():
                        tr, te = fold != q, fold == q
                        s[te] = fit(z["val"][tr], None if x is None else x["val"][tr], y["val"][tr], v, mode)(z["val"][te], None if x is None else x["val"][te])
                    return float(ce(s, y["val"]))
                lam = 0 if x is None else min(GRID, key=cv)
                s = fit(z["val"], None if x is None else x["val"], y["val"], lam, mode)(z["test"], None if x is None else x["test"])
                conf[f"{mode}|{a}"] = confusion(splits["test"], s.argmax(1).numpy())
        report(path.stem.split("-", 1)[1], conf, [("fixed|real", "native"), ("fixed|real", "fixed|perm"), ("free|real", "free|base"), ("free|real", "free|perm")])
