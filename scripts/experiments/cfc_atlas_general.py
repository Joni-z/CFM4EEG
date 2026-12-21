"""E12 and E13: is coupling worth more with few labels, and does it carry to another cohort?

    python cfc_atlas_general.py ROOT OUT scarce COHORT
    python cfc_atlas_general.py ROOT OUT cross SOURCE TARGET

OUT is the atlas data folder; candidate features sit beside it. Reads private features only. Candidate
cohorts contribute development patients only.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch

if __package__:
    from . import cfc_atlas_candidates as cand, cfc_atlas_probe as probe, cfc_atlas_report as rep
else:
    import cfc_atlas_candidates as cand
    import cfc_atlas_probe as probe
    import cfc_atlas_report as rep

vf, MAIN = probe.vf, probe.MAIN
SEED, DRAWS, SHARES = 20261221, 5, (.02, .06, .2, 1.)
GRID = (1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1)
SLEEP = ("hmc", "sleepedf", "isruc")
# Common classes: other, lateralized and generalized periodic discharges.
SHARED = dict(tuev={5: 0, 2: 1, 1: 2}, iiic={0: 0, 2: 1, 3: 2})


def source():
    return {**probe.source(), **{Path(m.__file__).name: vf.sha(m.__file__) for m in (rep, cand)},
            Path(__file__).name: vf.sha(__file__)}


def arms(gamma=True):
    def add(kinds, a):
        return [probe.strength(t, a, tuple(p for p in probe.named(t) if gamma or "gamma" not in p)) for t in kinds]
    out = {"F": probe.F, "M": probe.M, "W": probe.W}
    for base, kinds in (("M", MAIN), ("W", MAIN), ("M", ("PAC",)), ("M", ("AAC",))):
        for a in ("real", "perm"):
            out[f"{base}|{'four' if len(kinds) == 4 else kinds[0]}|{a}"] = out[base] + add(kinds, a)
    return out


class Rows:
    """Raw feature columns of one cohort; missing values take the cohort's own median."""

    def __init__(self, root, out, name, part, device="cuda"):
        self.device, self.names, self.cache = device, {k: [c.split("|") for c in v] for k, v in probe.af.names().items()}, {}
        self.names["spectrum"] = [["F", str(i)] for i in range(96)]
        if name in cand.UPPER:
            data = cand.Development(root, out.parent / "candidates", name, device)
            self.y, self.unit = data.y, data.split.g
            self.files = lambda k: [out.parent / "candidates" / name / f"{k}.npy"]
            self.c = json.loads((out.parent / "candidates" / name / "score.json").read_text())["C"]
            self.groups = "patient"
        else:
            splits = ("train",) if part == "source" else ("val", "test")
            data, _ = vf.paths(root, name)
            self.y = np.concatenate([np.load(data / f"{s}_labels.npy").reshape(-1).astype(int) for s in splits])
            if part == "source":
                self.unit = np.arange(len(self.y)) * 200 // len(self.y)
            else:
                held = rep.pool(rep.load(root, out, name))
                self.unit, self.groups = held.g, held.unit
            old = root / "CFM4EEG-v6-atlas-20261215/results" / name
            self.files = lambda k: [old / f"{s}_summaries.npy" if k == "spectrum" else out / name / f"{s}_{k}.npy" for s in splits]
            self.c = json.loads((out / name / "probe/recipe.json").read_text())["C"]

    def family(self, k):
        if k not in self.cache:
            x = np.concatenate([np.array(np.load(p, mmap_mode="r")[:, :96] if k == "spectrum" else np.load(p, mmap_mode="r"),
                                         dtype="f4") for p in self.files(k)])
            x = torch.as_tensor(x, device=self.device)
            bad = ~torch.isfinite(x)
            fill = torch.stack([v[~b].median() if (~b).any() else v.new_zeros(()) for v, b in zip(x.T, bad.T)])
            self.cache[k] = torch.where(bad, fill, x)
        return self.cache[k]

    def matrix(self, blocks, rows=None):
        out = []
        for k, rule in blocks:
            x = self.family(k)[:, [i for i, c in enumerate(self.names[k]) if rule(c)]]
            out.append((x if rows is None else x[rows]).double())
        return torch.cat(out, 1)


def scale(x):
    mean, sd = x.mean(0), x.std(0, unbiased=False)
    return mean, torch.where(sd > 1e-9 * (1 + mean.abs()), sd, 1.)


def compare(split, loss):
    """Gains of every coupling arm over its base and over its permuted twin."""
    out = {}
    for arm in loss:
        if arm.endswith("|real"):
            base, added, _ = arm.split("|")
            out[f"{base}|{added}"] = dict(total=split.gain(loss[base] - loss[arm]),
                                          specific=split.gain(loss[f"{base}|{added}|perm"] - loss[arm]))
    return out


def held_loss(z, split):
    return rep.calibrated_losses({"val": z}, {"val": split})["val"]


def bits(split, v):
    return float((split.table(v).sum(0) / split.point).mean())


def scarce(root, out, name):
    begin = time.time()
    if name in cand.UPPER:
        data = Rows(root, out, name, "all")
        fold = cand.folds(rep.Split(data.y, data.unit, "patient"))
        train, test = np.flatnonzero(fold >= 3), np.flatnonzero(fold < 3)
        x_test, y, unit, y_test, g_test = data, data.y, data.unit, data.y[test], data.unit[test]
    else:
        data, x_test = Rows(root, out, name, "source"), Rows(root, out, name, "target")
        train, test, y, unit, y_test, g_test = np.arange(len(data.y)), None, data.y, data.unit, x_test.y, x_test.unit
    split, k = rep.Split(y_test, g_test, x_test.groups), int(y.max()) + 1
    units, todo = np.unique(unit[train]), arms()
    rows = None if test is None else torch.as_tensor(test, device=data.device)
    mean = {}
    for share in SHARES:
        total, used = {}, []
        for draw in range(DRAWS if share < 1 else 1):
            for seed in range(500):
                rng = np.random.default_rng([SEED, draw, seed])
                part = rng.choice(units, max(2, round(share * len(units))), replace=False)
                a = train[np.isin(unit[train], part)]
                if (np.bincount(y[a], minlength=k) >= 5).all():
                    break
            else:
                raise ValueError("a class is missing in every draw")
            rest = np.setdiff1d(train, a)
            if share == 1:
                a, rest = train[unit[train] % 5 != 0], train[unit[train] % 5 == 0]
            rest = torch.as_tensor(rng.permutation(rest)[:20000], device=data.device)
            a = torch.as_tensor(a, device=data.device)
            label = torch.as_tensor(y, device=data.device)
            x = data.matrix(probe.M, a)
            m, s = scale(x)
            x, inner = (x - m) / s, {}
            for c in GRID:
                theta, _ = probe.fit(x, label[a], k, c, tol=1e-4)
                inner[c] = probe.balanced_loss(probe.logits(theta, (data.matrix(probe.M, rest) - m) / s), label[rest], k)
            c = min(inner, key=inner.get)
            if share == 1:
                a = torch.as_tensor(train, device=data.device)
            for arm, blocks in todo.items():
                x = data.matrix(blocks, a)
                m, s = scale(x)
                theta, _ = probe.fit((x - m) / s, label[a], k, c, tol=1e-4)
                z = probe.logits(theta, (x_test.matrix(blocks, rows) - m) / s).cpu().numpy()
                total[arm] = total.get(arm, 0) + held_loss(z, split)
            used.append(dict(units=int(len(part)), rows=len(a), C=c))
            print(name, share, draw, used[-1], round(time.time() - begin), flush=True)
        mean[share] = {a: v / len(used) for a, v in total.items()}
        mean[share]["used"] = used
    result = {}
    for share, loss in mean.items():
        used = loss.pop("used")
        result[str(share)] = dict(used=used, bits={a: bits(split, v) for a, v in loss.items()}, gains=compare(split, loss))
    few, all_ = mean[SHARES[0]], mean[1.]
    more = {q: split.gain((few[f"{q}|perm"] - few[f"{q}|real"]) - (all_[f"{q}|perm"] - all_[f"{q}|real"]))
            for q in ("M|four", "W|four", "M|PAC", "M|AAC")}
    vf.write_json(out / "general" / f"scarce-{name}.json", dict(
        cohort=name, patients=split.n, shares=result, more_with_few=more, source=source(), job=os.getenv("SLURM_JOB_ID")))
    print(json.dumps(dict(more=more, **{s: r["gains"]["M|four"] for s, r in result.items()}), indent=1))


def cross(root, out, a, b):
    train, test = Rows(root, out, a, "source"), Rows(root, out, b, "target")
    picks = []
    for name, data in ((a, train), (b, test)):
        code = SHARED.get(name)
        y = data.y if code is None else np.array([code.get(j, -1) for j in range(6)])[data.y]
        rows = np.flatnonzero(y >= 0)
        picks.append((torch.as_tensor(rows, device=data.device), y[rows], data.unit[rows]))
    (ra, ya, _), (rb, yb, gb) = picks
    vf.require(ya.max() == yb.max(), "class sets differ")
    split, k = rep.Split(yb, gb, test.groups), int(ya.max()) + 1
    target = torch.as_tensor(ya, device=train.device)
    result = {}
    for mode in ("own", "source", "own-no-gamma"):
        loss, score = {}, {}
        for arm, blocks in arms(mode != "own-no-gamma").items():
            x, v = train.matrix(blocks, ra), test.matrix(blocks, rb)
            m, s = scale(x)
            theta, _ = probe.fit((x - m) / s, target, k, train.c, tol=1e-4)
            if mode != "source":
                m, s = scale(v)
            z = probe.logits(theta, (v - m) / s).cpu().numpy()
            loss[arm], score[arm] = held_loss(z, split), rep.va.score(yb, z.argmax(1), "cohen_kappa")
            print(a, b, mode, arm, round(bits(split, loss[arm]), 4), round(score[arm], 4), flush=True)
        result[mode] = dict(gains=compare(split, loss), bits={q: bits(split, v) for q, v in loss.items()}, kappa=score)
    vf.write_json(out / "general" / f"cross-{a}-{b}.json", dict(
        source_cohort=a, target_cohort=b, C=train.c, rows=[len(ya), len(yb)], patients=split.n,
        patients_per_class=(split.count > 0).sum(0).tolist(), unit=split.unit, chance=float(np.log2(k)), modes=result,
        source=source(), job=os.getenv("SLURM_JOB_ID")))
    print(json.dumps({m: r["gains"]["M|four"] for m, r in result.items()}, indent=1))


if __name__ == "__main__":
    root, out, stage = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    (out / "general").mkdir(exist_ok=True)
    (scarce if stage == "scarce" else cross)(root, out, *sys.argv[4:])
