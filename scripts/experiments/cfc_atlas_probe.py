"""Fixed-recipe probes for the CFC atlas. Predictions stay private.

    python cfc_atlas_probe.py ROOT OUT COHORT fit|select

fit     every planned arm, trained on the full training split
select  forward selection on held-out training blocks, then one check of the path
"""
import argparse
import json
import os
import time
from itertools import combinations
from pathlib import Path

import numpy as np
import torch
from scipy.optimize import minimize

if __package__:
    from . import cfc_atlas_data as ad, cfc_atlas_features as af, v6_atlas_features as vf
else:
    import cfc_atlas_data as ad
    import cfc_atlas_features as af
    import v6_atlas_features as vf

C_GRID = (1e-4, 1e-3, 1e-2, 1e-1)
OLD_C = {"tuev": .01, "iiic": .1, "tusz": .01, "isruc": .1, "tuab": .1, "chbmit": .1}
MAIN = af.MAIN
STEPS = 5


# ------------------------------------------------------------------- arms

def named(kind, far=True):
    """Band pairs that do not touch (far), or the four that do."""
    return tuple(af._name(p) for p in af.specs(kind) if af.distant(p) == far)


def strength(kind, arrangement, pairs=None):
    """Modulus of a complex relation, signed coefficient of a real one.

    Six distant band pairs by default: 36 columns for every relation.
    """
    part = "abs" if kind in af.COMPLEX else "signed"
    pairs = named(kind) if pairs is None else pairs
    return f"local_{arrangement}", lambda c: c[0] == kind and c[2] == part and c[1] in pairs


def direction(kind, arrangement):
    parts = ("axis1", "axis2") if kind in af.COMPLEX else ("abs",)
    return f"local_{arrangement}", lambda c: c[0] == kind and c[2] in parts and c[1] in named(kind)


def cross(kind, arrangement, group=None, family="cross", pair=None):
    pairs = named(kind) if pair is None else (pair,)
    return f"{family}_{arrangement}", lambda c: c[0] == kind and group in (None, c[2]) and c[1] in pairs


def temporal(kind, arrangement, group="all", pair=None):
    keep = {"all": lambda v: True, "P": lambda v: v == "P", "K": lambda v: v == "K",
            "lags": lambda v: v.startswith("lag")}[group]
    return f"temporal_{arrangement}", lambda c: c[0] == kind and keep(c[2]) and pair in (None, c[1])


def whole(family):
    return family, lambda c: True


F = [whole("spectrum")]
M = F + [whole("marginal")]
W = M + [whole("shape")]
S = M + [whole("same")]


def subsets():
    for r in range(len(MAIN) + 1):
        yield from combinations(MAIN, r)


def arms():
    """name -> list of (family, column rule). Names read base|added|arrangement."""
    out = {"F": F, "M": M, "W": W, "S": S}
    for t in af.TYPES:
        for a in af.ARRANGEMENTS:
            out[f"M|{t}|{a}"] = M + [strength(t, a)]
    for base, blocks in (("F", F), ("W", W)):
        for t in MAIN:
            for a in ("real", "perm"):
                out[f"{base}|{t}|{a}"] = blocks + [strength(t, a)]
    for t in MAIN:
        for a in ("real", "perm"):
            out[f"M|{t}+direction|{a}"] = M + [strength(t, "real"), direction(t, a)]
            out[f"M|{t}:adjacent|{a}"] = M + [strength(t, a, named(t, False))]
    for name, kinds in (("four", MAIN), ("six", af.TYPES)):
        for a in af.ARRANGEMENTS:
            out[f"M|{name}|{a}"] = M + [strength(t, a) for t in kinds]
    for base, blocks in (("F", F), ("W", W)):
        for a in ("real", "perm"):
            out[f"{base}|four|{a}"] = blocks + [strength(t, a) for t in MAIN]
    for t in MAIN:
        for pair in map(af._name, af.specs(t)):
            for a in ("real", "perm"):
                out[f"M|{t}:{pair}|{a}"] = M + [strength(t, a, (pair,))]
    for t in MAIN:
        out[f"S|{t}|real"] = S + [strength(t, "real")]
        for family in ("cross", "orth"):
            for group in (None, *af.CLASSES):
                for a in ("real", "perm"):
                    out[f"S+{t}|{family}:{group or 'all'}|{a}"] = (
                        S + [strength(t, "real"), cross(t, a, group, family)])
        for group in ("all", "P", "K", "lags"):
            for a in ("real", "perm"):
                out[f"M+{t}|time:{group}|{a}"] = M + [strength(t, "real"), temporal(t, a, group)]
    # Same width everywhere: relations outside the subset stay present but permuted.
    for kept in subsets():
        if 0 < len(kept) < len(MAIN):
            out["M|swap:" + "+".join(kept) + "|mixed"] = M + [
                strength(t, "real" if t in kept else "perm") for t in MAIN]
    return out


# ------------------------------------------------------------------- data

class Cohort:
    """Standardized float32 columns on the GPU, one family at a time."""

    def __init__(self, root, out, dataset, device="cuda"):
        self.root, self.folder, self.dataset, self.device = root, out / dataset, dataset, device
        self.names = {k: [c.split("|") for c in v] for k, v in af.names().items()}
        self.names["spectrum"] = [["F", str(i)] for i in range(96)]
        data, _ = vf.paths(root, dataset)
        self.external = out / "siena" if dataset == "tusz" else None
        self.y = {s: np.load(data / f"{s}_labels.npy").reshape(-1).astype(int) for s in vf.SPLITS}
        self.records = {}
        for s in vf.SPLITS:
            self.records[s] = json.loads((self.folder / f"{s}.json").read_text())
            vf.require(self.records[s]["n"] == len(self.y[s]), (dataset, s))
            vf.require(self.records[s]["source"][Path(af.__file__).name] == vf.sha(af.__file__), "feature version")
        if self.external is not None:
            old = root / "CFM4EEG-structure-cohorts-20261219"
            with np.load(old / "audited.npz") as z:
                self.keep, self.y["siena"] = z["keep"], z["y"].astype(int)
            self.records["siena"] = json.loads((self.external / "all.json").read_text())
        self.k = int(self.y["train"].max()) + 1
        self.cache = {}

    def path(self, split, family):
        if family == "spectrum":
            if split == "siena":
                return self.root / "CFM4EEG-structure-cohorts-20261219" / "siena_X.npy"
            return self.root / "CFM4EEG-v6-atlas-20261215/results" / self.dataset / f"{split}_summaries.npy"
        if split == "siena":
            return self.external / f"all_{family}.npy"
        return self.folder / f"{split}_{family}.npy"

    def family(self, name):
        if name not in self.cache:
            parts, center, scale, fill = {}, None, None, None
            for s in self.y:
                raw = np.load(self.path(s, name), mmap_mode="r")
                raw = np.array(raw[:, :96] if name == "spectrum" else raw, dtype="f4")
                if s == "siena":
                    raw = raw[self.keep]
                x = torch.as_tensor(raw, device=self.device)
                bad = ~torch.isfinite(x)
                if s == "train":
                    # Lower median, a column at a time to bound memory. All-missing columns become 0.
                    fill = torch.stack([v[~b].median() if (~b).any() else v.new_zeros(())
                                        for v, b in zip(x.T, bad.T)])
                x = torch.where(bad, fill, x)
                if s == "train":
                    wide = [x[:, i:i + 64].double() for i in range(0, x.shape[1], 64)]
                    center = torch.cat([v.mean(0) for v in wide])
                    scale = torch.cat([v.std(0, unbiased=False) for v in wide])
                    scale = torch.where(scale > 1e-9 * (1 + center.abs()), scale, 1.)
                    del wide
                parts[s] = ((x.double() - center) / scale).float() if x.shape[1] <= 200 else torch.cat(
                    [((x[:, i:i + 200].double() - center[i:i + 200]) / scale[i:i + 200]).float()
                     for i in range(0, x.shape[1], 200)], 1)
                del x, bad
            self.cache[name] = parts
        return self.cache[name]

    def matrix(self, blocks, split, rows=None):
        out = []
        for family, rule in blocks:
            cols = [i for i, c in enumerate(self.names[family]) if rule(c)]
            vf.require(cols, (family, "no columns"))
            x = self.family(family)[split]
            x = x if len(cols) == x.shape[1] else x[:, cols]
            out.append((x if rows is None else x[rows]).double())
        return torch.cat(out, 1)

    def labels(self, split):
        y = self.y[split]
        return y[self.keep] if split == "siena" else y

    def folds(self):
        """Fold of each training row: 50 contiguous blocks dealt to five folds."""
        return np.arange(len(self.y["train"])) * 50 // len(self.y["train"]) % 5

    def inner(self, held=4):
        """Training rows without one fold, and that fold."""
        fold = self.folds() == held
        for y in (self.y["train"][fold], self.y["train"][~fold]):
            vf.require(len(np.unique(y)) == self.k, "inner split misses a class")
        return [torch.as_tensor(np.flatnonzero(v), device=self.device) for v in (~fold, fold)]


# ------------------------------------------------------------------- model

def balanced(y, k):
    n = torch.bincount(y, minlength=k).double()
    return (len(y) / (k * n))[y]


def rows_loss(logits, y):
    """Per-row cross entropy in nats."""
    return torch.nn.functional.cross_entropy(logits, y, reduction="none")


def fit(x, y, k, c, offset=None, tol=1e-5):
    """scikit-learn's balanced L2 logistic regression, evaluated on the GPU.

    offset adds fixed logits, so that only new columns are fitted.
    """
    n, d = x.shape
    w = balanced(y, k)
    outputs = 1 if k == 2 else k
    penalty = 1 / (c * float(w.sum()))
    target = y.double() if k == 2 else torch.nn.functional.one_hot(y, k).double()

    def objective(v):
        theta = torch.as_tensor(v, device=x.device).view(d + 1, outputs)
        z = x @ theta[:-1] + theta[-1]
        if offset is not None:
            z = z + offset
        if k == 2:
            z = z[:, 0]
            loss = torch.nn.functional.softplus(z) - target * z
            r = (w * (torch.sigmoid(z) - target))[:, None]
        else:
            loss = torch.logsumexp(z, 1) - (z * target).sum(1)
            r = w[:, None] * (torch.softmax(z, 1) - target)
        g = torch.cat([x.T @ r / n + penalty * theta[:-1], r.sum(0, keepdim=True) / n])
        value = (w * loss).sum() / n + .5 * penalty * theta[:-1].square().sum()
        return float(value), g.reshape(-1).cpu().numpy()

    done = minimize(objective, np.zeros((d + 1) * outputs), jac=True, method="L-BFGS-B",
                    options=dict(maxiter=8000, maxfun=20000, maxls=50, gtol=tol, ftol=64 * np.finfo(float).eps))
    vf.require(done.status == 0, done.message)
    return torch.as_tensor(done.x, device=x.device).view(d + 1, outputs), int(done.nit)


def logits(theta, x):
    z = x @ theta[:-1] + theta[-1]
    return torch.cat([torch.zeros_like(z), z], 1) if z.shape[1] == 1 else z


def calibrate(z, y, k, penalty=1e-3):
    """One scale and one offset per class that minimize the balanced log loss."""
    z = z - z.mean(1, keepdim=True)
    w = balanced(y, k)

    def objective(v):
        v = torch.tensor(v, dtype=torch.float64, device=z.device, requires_grad=True)
        value = (w * rows_loss(z * v[0].exp() + v[1:], y)).mean() + penalty * v[1:].square().sum()
        value.backward()
        return float(value.detach()), v.grad.cpu().numpy()

    done = minimize(objective, np.zeros(k + 1), jac=True, method="L-BFGS-B", options=dict(gtol=1e-7))
    return done.x


def calibrated(z, v):
    z = z - z.mean(1, keepdim=True)
    return z * float(np.exp(v[0])) + torch.as_tensor(v[1:], dtype=z.dtype, device=z.device)


def balanced_loss(z, y, k):
    return float((balanced(y, k) * rows_loss(z, y)).mean())


# ------------------------------------------------------------------- stages

def source():
    return {p.name: vf.sha(p) for p in map(Path, (__file__, ad.__file__, af.__file__, vf.__file__))}


def choose(cohort, y):
    """Regularization for every comparison, picked with baseline M inside training."""
    a, b = cohort.inner()
    x, v = (cohort.matrix(M, "train", rows) for rows in (a, b))
    scores = {}
    for c in C_GRID:
        theta, _ = fit(x, y[a], cohort.k, c)
        z = logits(theta, v)
        scores[c] = balanced_loss(z, y[b], cohort.k)
    return min(scores, key=scores.get), scores


def prepare(root, out, dataset):
    cohort = Cohort(root, out, dataset)
    y = {s: torch.as_tensor(cohort.labels(s), device=cohort.device) for s in cohort.y}
    folder = out / dataset / "probe"
    folder.mkdir(exist_ok=True)
    path = folder / "recipe.json"
    if not path.exists():
        c, scores = choose(cohort, y["train"])
        vf.write_json(path, dict(source=source(), C=c, inner={str(k): v for k, v in scores.items()},
                                 k=cohort.k, records={s: vf.sha((cohort.folder if s != "siena" else cohort.external)
                                                      / ("all.json" if s == "siena" else f"{s}.json"))
                                                      for s in cohort.y}))
    recipe = json.loads(path.read_text())
    vf.require(recipe["source"] == source(), "probe release changed")
    return cohort, y, folder, recipe["C"]


def evaluate(cohort, y, blocks, c):
    x = cohort.matrix(blocks, "train")
    theta, steps = fit(x, y["train"], cohort.k, c)
    width = x.shape[1]
    del x
    z = {s: logits(theta, cohort.matrix(blocks, s)) for s in y if s != "train"}
    info = dict(width=width, iterations=steps, C=c,
                raw={s: balanced_loss(v, y[s], cohort.k) / np.log(2) for s, v in z.items()})
    return info, {s: v.float().cpu().numpy() for s, v in z.items()}


def run(root, out, dataset, pattern=None):
    cohort, y, folder, c = prepare(root, out, dataset)
    todo = {"replay": (F, OLD_C[dataset]), **{k: (v, c) for k, v in arms().items()}}
    begin = time.time()
    for i, (name, (blocks, strength_c)) in enumerate(todo.items()):
        path = folder / (name.replace("|", "__").replace(":", "~") + ".json")
        if path.exists() or (pattern and pattern not in name):
            continue
        info, z = evaluate(cohort, y, blocks, strength_c)
        np.savez(path.with_suffix(".npz"), **z)
        info.update(name=name, dataset=dataset, job=os.getenv("SLURM_JOB_ID"), source=source(),
                    predictions=vf.sha(path.with_suffix(".npz")))
        vf.write_json(path, info)
        print(f"{i + 1}/{len(todo)} {round(time.time() - begin)}s", name, info["width"], info["iterations"],
              {s: round(v, 4) for s, v in info["raw"].items()}, flush=True)


def candidates():
    """Groups a method could implement: one relation, one distant pair, one aspect."""
    for t in MAIN:
        for pair in named(t):
            yield f"{t}:{pair}|strength", lambda a, t=t, p=pair: strength(t, a, (p,))
            yield f"{t}:{pair}|leads", lambda a, t=t, p=pair: cross(t, a, None, "orth", p)
        for pair in map(af._name, af.specs(t, True)):
            yield f"{t}:{pair}|lags", lambda a, t=t, p=pair: temporal(t, a, "lags", p)


def thin(rows, labels, k, limit):
    """Keep rare classes whole and take an even subsample of the others."""
    if len(rows) <= limit:
        return rows
    cap = limit // k
    parts = [rows[labels == j] for j in range(k)]
    return torch.cat([v[:: max(1, len(v) // cap)] for v in parts]).sort().values


def select(root, out, dataset, limit=60000):
    """Forward selection inside training, scored on five held-out folds.

    A candidate is scored by fitting only its columns on top of the current
    model. The current model is refitted in full after every step.
    """
    cohort, y, folder, c = prepare(root, out, dataset)
    pool, chosen, path = dict(candidates()), [], []
    folds = []
    for held in range(5):
        a, b = cohort.inner(held)
        folds.append([thin(v, y["train"][v], cohort.k, limit) for v in (a, b)])

    def loss(z, labels):
        return balanced_loss(z, labels, cohort.k) / np.log(2)

    def free(theta, x):
        return x @ theta[:-1] + theta[-1]

    def both(z):
        return torch.cat([torch.zeros_like(z), z], 1) if cohort.k == 2 else z

    for step in range(STEPS):
        kept = M + [pool[k]("real") for k in chosen]
        base, table = [], {k: dict(total=[], specific=[]) for k in pool if k not in chosen}
        for a, b in folds:
            ya, yb = y["train"][a], y["train"][b]
            theta, _ = fit(cohort.matrix(kept, "train", a), ya, cohort.k, c, tol=1e-4)
            za, zb = (free(theta, cohort.matrix(kept, "train", v)) for v in (a, b))
            now = loss(both(zb), yb)
            base.append(now)
            for name in table:
                value = {}
                for arrangement in ("real", "perm"):
                    make = [pool[name](arrangement)]
                    w, _ = fit(cohort.matrix(make, "train", a), ya, cohort.k, c, offset=za, tol=1e-4)
                    value[arrangement] = loss(both(zb + free(w, cohort.matrix(make, "train", b))), yb)
                table[name]["total"].append(now - value["real"])
                table[name]["specific"].append(value["perm"] - value["real"])
        worth = {k: min(np.mean(v["total"]), np.mean(v["specific"])) for k, v in table.items()}
        best = max(worth, key=worth.get)
        votes = [max(table, key=lambda k: min(table[k]["total"][i], table[k]["specific"][i])) for i in range(5)]
        path.append(dict(step=step + 1, best=best, base=base, votes=votes, table=table))
        print(dataset, step + 1, best, table[best], votes, flush=True)
        # Keep going only while the gain holds in most folds.
        if worth[best] <= 0 or sum(min(p) > 0 for p in zip(*table[best].values())) < 4:
            break
        chosen.append(best)
    checks = {}
    for i in range(1, len(chosen) + 1):
        for arrangement in ("real", "perm"):
            info, z = evaluate(cohort, y, M + [pool[k](arrangement) for k in chosen[:i]], c)
            file = folder / f"selected-{i}-{arrangement}.npz"
            np.savez(file, **z)
            checks[f"{i}-{arrangement}"] = dict(info, predictions=vf.sha(file))
    vf.write_json(folder / "selection.json", dict(source=source(), dataset=dataset, C=c, chosen=chosen,
                                                  rows=[[len(a), len(b)] for a, b in folds], path=path, checks=checks))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("dataset", choices=tuple(vf.COHORTS))
    p.add_argument("stage", choices=("fit", "select"))
    p.add_argument("--only")
    args = p.parse_args()
    if args.stage == "fit":
        run(args.root, args.out, args.dataset, args.only)
    else:
        select(args.root, args.out, args.dataset)
