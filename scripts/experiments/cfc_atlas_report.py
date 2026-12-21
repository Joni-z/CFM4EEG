"""Aggregate atlas predictions into intervals, evidence levels and Shapley shares.

    python cfc_atlas_report.py ROOT OUT COHORT

Reads private predictions, writes one aggregate JSON per cohort. Intervals of gains
are clustered on patients (368-row blocks for IIIC) with a small-sample correction;
task metrics use a Bayesian bootstrap over the same units. Holm correction over
cohorts is applied when the public summary is assembled.
"""
import json
import os
import sys
from itertools import combinations
from math import factorial
from pathlib import Path

import numpy as np
import torch
from scipy.stats import t as student

if __package__:
    from . import cfc_atlas_features as af, cfc_atlas_probe as probe, v6_atlas as va
else:
    import cfc_atlas_features as af
    import cfc_atlas_probe as probe
    import v6_atlas as va

vf = va.vf
NBOOT, SEED = 1000, 20261221
MAIN = af.MAIN


def softmax_loss(z, y):
    top = z.max(1, keepdims=True)
    return (np.log(np.exp(z - top).sum(1)) + top[:, 0] - z[np.arange(len(y)), y]) / np.log(2)


class Split:
    def __init__(self, y, patient, unit, keep=None):
        keep = np.ones(len(y), bool) if keep is None else keep
        self.keep, self.y, self.unit = keep, y[keep], unit
        self.k = int(y.max()) + 1
        _, g = np.unique(patient[keep], return_inverse=True)
        self.g = g.ravel()
        self.n = int(self.g.max()) + 1
        # Bayesian bootstrap: random positive weights, so a class held by two patients never drops out.
        self.draws = np.random.default_rng(SEED).dirichlet(np.ones(self.n), size=NBOOT) * self.n
        self.count = self.table(np.ones(len(self.y)))
        self.point = self.count.sum(0)
        self.half = self.halves()

    def halves(self):
        """Two patient halves that both contain every class, for calibration."""
        for seed in range(200):
            side = np.random.default_rng([SEED, seed]).permutation(self.n) < self.n / 2
            if all((self.count[v].sum(0) > 0).all() for v in (side, ~side)):
                return side[self.g]
        return None

    def table(self, v):
        return np.bincount(self.g * self.k + self.y, weights=v, minlength=self.n * self.k).reshape(self.n, self.k)

    def small_sample(self):
        """Per class: Bell-McCaffrey variance factor and degrees of freedom, patients exchangeable."""
        factor, dof = np.full(self.k, np.inf), np.zeros(self.k)
        for j in range(self.k):
            p = self.count[:, j][self.count[:, j] > 0]
            if len(p) < 2:
                continue
            p = p / p.sum()
            two, three, four, five = (float((p ** e).sum()) for e in (2, 3, 4, 5))
            # Squared residual shares form x'Ax with A = D - pq' - qp' + two pp', D = diag(p^2), q = p^2.
            trace = two - 2 * three + two ** 2
            square = four - 4 * five + 4 * two * four + 2 * three ** 2 - 4 * two ** 2 * three + two ** 4
            factor[j], dof[j] = two / trace, trace ** 2 / square
        return factor, dof

    def gain(self, delta):
        """Class-balanced mean of per-row bits, with a t interval clustered on patients.

        Each class mean carries its own small-sample correction, so a class seen in
        two patients widens the interval instead of being treated as well measured.
        """
        s = self.table(delta)
        mean = s.sum(0) / self.point
        with np.errstate(divide="ignore", invalid="ignore"):
            each = np.nanmean(s / np.where(self.count > 0, self.count, np.nan), 1)
        out = dict(value=float(mean.mean()), ci=None, p=None, groups=[int((each > 0).sum()), self.n])
        factor, dof = self.small_sample()
        if self.n > 2 and np.isfinite(factor).all():
            e = (s - mean * self.count) / self.point * np.sqrt(factor)
            total, single = float((e.sum(1) ** 2).sum()), (e ** 2).sum(0)
            if total > 0:
                # Estimated class variances can be small by chance, which inflates the degrees of
                # freedom. Never use more than equal patient variance in every class would give.
                size = ((self.count / self.point) ** 2).sum(0)
                df = min(float(v.sum() ** 2 / (v ** 2 / dof).sum()) for v in (single, size))
                se = np.sqrt(total) / self.k
                half = student.ppf(.975, df) * se
                out.update(ci=[out["value"] - half, out["value"] + half], df=df,
                           p=float(2 * student.sf(abs(out["value"]) / se, df)))
        return out


def calibrated_losses(raw, splits):
    """Scale and class offsets come from the other half of the validation patients.
    Test and external rows use the calibration of the whole validation split."""
    def apply(z, v):
        return probe.calibrated(torch.as_tensor(z, dtype=torch.float64), v).numpy()

    def learn(z, y, k):
        return probe.calibrate(torch.as_tensor(z, dtype=torch.float64), torch.as_tensor(y), k)

    val = splits["val"]
    everything = learn(raw["val"], val.y, val.k)
    out = {s: softmax_loss(apply(raw[s], everything), v.y) for s, v in splits.items() if s != "val"}
    out["val"] = np.empty(len(val.y))
    for side in ((val.half, ~val.half) if val.half is not None else ()):
        out["val"][side] = softmax_loss(apply(raw["val"][side], learn(raw["val"][~side], val.y[~side], val.k)),
                                        val.y[side])
    if val.half is None:
        out["val"] = softmax_loss(apply(raw["val"], everything), val.y)
    return out


def load(root, out, dataset):
    data, _ = vf.paths(root, dataset)
    old = root / "CFM4EEG-structure-20261219/data" / dataset
    result = {}
    for s in ("val", "test"):
        y = np.load(data / f"{s}_labels.npy").reshape(-1).astype(int)
        path = old / f"{s}_patient.npy"
        if path.exists():
            patient, unit = np.load(path), "patient"
        else:
            with np.load(old / f"{s}_groups.npz") as z:
                patient, unit = z["first"] // 368, "block"
        keep = np.load(old / "val_noleak.npy") if dataset == "tuab" and s == "val" else None
        result[s] = Split(y, patient, unit, keep)
    if dataset == "tusz":
        folder = root / "CFM4EEG-structure-cohorts-20261219"
        with np.load(folder / "audited.npz") as z:
            y, keep = z["y"].astype(int), z["keep"]
        result["siena"] = Split(y[keep], np.load(folder / "siena_groups.npy")[keep], "patient")
    return result


def pool(splits):
    """Validation and test patients together. Supplementary: no gate uses it."""
    a, b = splits["val"], splits["test"]
    return Split(np.r_[a.y, b.y], np.r_[a.g, b.g + a.n], a.unit)


def metric(dataset, y, z):
    name = va.METRICS.get(dataset, "cohen_kappa")
    pred = z.argmax(1) if name == "cohen_kappa" else z[:, 1] - z[:, 0]
    return va.score(y, pred, name), pred, name


class Report:
    def __init__(self, root, out, dataset):
        self.folder, self.dataset = out / dataset / "probe", dataset
        self.splits = load(root, out, dataset)
        self.pooled = pool(self.splits)
        self.cache = {}

    def read(self, stem, info):
        file = self.folder / f"{stem}.npz"
        vf.require(vf.sha(file) == info["predictions"], stem)
        with np.load(file) as raw:
            z = {s: raw[s][split.keep].astype(float) for s, split in self.splits.items()}
        loss = calibrated_losses(z, self.splits)
        return dict(info=info, z={s: v.astype("f4") for s, v in z.items()},
                    loss={s: v.astype("f4") for s, v in loss.items()})

    def arm(self, name):
        if name not in self.cache:
            stem = name.replace("|", "__").replace(":", "~")
            self.cache[name] = self.read(stem, json.loads((self.folder / f"{stem}.json").read_text()))
        return self.cache[name]

    def gain(self, a, b):
        """Bits saved by arm a over arm b."""
        x, y = self.arm(a), self.arm(b)
        delta = {s: y["loss"][s].astype(float) - x["loss"][s] for s in self.splits}
        return {**{s: split.gain(delta[s]) for s, split in self.splits.items()},
                "pooled": self.pooled.gain(np.r_[delta["val"], delta["test"]])}

    def scores(self, name):
        entry = self.arm(name)
        out = dict(width=entry["info"]["width"])
        for s, split in self.splits.items():
            out[s] = dict(metric=metric(self.dataset, split.y, entry["z"][s])[0],
                          bits=float((split.table(entry["loss"][s]).sum(0) / split.point).mean()))
        return out

    def metric_gain(self, a, b):
        out = {}
        for s, split in self.splits.items():
            pred = {}
            for key in (a, b):
                value, pred[key], name = metric(self.dataset, split.y, self.arm(key)["z"][s])
                pred[key] = (value, pred[key])
            boot = va.boot_scores(split.y, {k: v[1] for k, v in pred.items()}, name, split.g, split.draws)
            out[s] = va.interval(pred[a][0] - pred[b][0], boot[a] - boot[b])
            if split.n <= 2:
                out[s]["ci"] = None
        return out


def shapley(value):
    """Exact shares of four players from the 16 subset values."""
    n, out = len(MAIN), {}
    for t in MAIN:
        rest = [v for v in MAIN if v != t]
        out[t] = sum(factorial(r) * factorial(n - r - 1) / factorial(n) * (value[frozenset(c) | {t}] - value[frozenset(c)])
                     for r in range(n) for c in combinations(rest, r))
    return out


TARGET = {"tuev": ([1, 2], 5), "iiic": ([2, 3], 0), "isruc": ([3], 0)}


def describe(root, out, dataset, splits):
    """Median channel-mean strength per class, raw and minus both permutations."""
    names = [c.split("|") for c in af.names()["local_real"]]
    pos, ref = TARGET.get(dataset, ([1], 0))
    result = {}
    split = splits["val"]
    raw = {a: np.load(out / dataset / f"val_local_{a}.npy", mmap_mode="r") for a in ("real", "perm", "perm2")}
    for t in af.TYPES:
        part = "abs" if t in af.COMPLEX else "signed"
        for i, c in enumerate(names):
            if c[0] == t and c[2] == part and c[3] == "mean":
                real, one, two = (np.array(raw[a][:, i], dtype=float)[split.keep] for a in raw)
                excess = real - (one + two) / 2
                ok = np.isfinite(excess) & np.isin(split.y, [*pos, ref])
                result.setdefault(t, {})[c[1]] = dict(
                    real=[float(np.nanmedian(real[split.y == j])) for j in range(split.k)],
                    excess=[float(np.nanmedian(excess[split.y == j])) for j in range(split.k)],
                    auroc=dict(real=va.score((split.y[ok] != ref).astype(int), real[ok], "auroc"),
                               excess=va.score((split.y[ok] != ref).astype(int), excess[ok], "auroc")))
    return dict(split="val", target=pos, reference=ref, relations=result)


def report(root, out, dataset):
    r = Report(root, out, dataset)
    result = dict(dataset=dataset, metric=va.METRICS.get(dataset, "cohen_kappa"), job=os.getenv("SLURM_JOB_ID"),
                  source={**probe.source(), Path(__file__).name: vf.sha(__file__)}, nboot=NBOOT,
                  recipe=json.loads((r.folder / "recipe.json").read_text()),
                  units={s: dict(unit=v.unit, groups=v.n, rows=len(v.y), classes=v.point.astype(int).tolist())
                         for s, v in r.splits.items()})
    replay = r.scores("replay")
    old = json.loads((Path(__file__).parent / "v6-atlas.json").read_text())["datasets"][dataset]
    result["replay"] = dict(score={s: replay[s]["metric"] for s in ("val", "test")},
                            expected=dict(val=old["validation"]["F"]["score"], test=old["test"]["scores"]["F"]["value"]))
    result["base"] = {k: r.scores(k) for k in ("F", "M", "W", "S")}
    result["base_gain"] = {f"{a}-{b}": r.gain(a, b) for a, b in (("M", "F"), ("W", "M"), ("S", "M"))}

    one = result["relations"] = {}
    for t in (*af.TYPES, "four", "six"):
        row = one[t] = {}
        for base in ("M", "F", "W"):
            if (base != "M" and t in ("AFC", "FFC", "six")):
                continue
            real = f"{base}|{t}|real"
            row[base] = dict(scores=r.scores(real), total=r.gain(real, base), specific=r.gain(real, f"{base}|{t}|perm"))
        row["M"]["shift"] = r.gain(f"M|{t}|real", f"M|{t}|shift")
        row["M"]["null"] = r.gain(f"M|{t}|perm", f"M|{t}|perm2")
        if t in (*MAIN, "four"):
            row["M"]["metric_total"] = r.metric_gain(f"M|{t}|real", "M")
            row["M"]["metric_specific"] = r.metric_gain(f"M|{t}|real", f"M|{t}|perm")
        if t in MAIN:
            row["direction"] = dict(total=r.gain(f"M|{t}+direction|real", f"M|{t}|real"),
                                    specific=r.gain(f"M|{t}+direction|real", f"M|{t}+direction|perm"))
            row["adjacent"] = dict(total=r.gain(f"M|{t}:adjacent|real", "M"),
                                   specific=r.gain(f"M|{t}:adjacent|real", f"M|{t}:adjacent|perm"))
    result["pairs"] = {t: {p: dict(total=r.gain(f"M|{t}:{p}|real", "M"),
                                   specific=r.gain(f"M|{t}:{p}|real", f"M|{t}:{p}|perm"))
                           for p in map(af._name, af.specs(t))} for t in MAIN}
    result["leads"] = {t: {f"{fam}:{g}": dict(total=r.gain(f"S+{t}|{fam}:{g}|real", f"S|{t}|real"),
                                              specific=r.gain(f"S+{t}|{fam}:{g}|real", f"S+{t}|{fam}:{g}|perm"))
                           for fam in ("cross", "orth") for g in ("all", *af.CLASSES)
                           if not (dataset == "isruc" and g == "ipsi")} for t in MAIN}
    result["time"] = {t: {g: dict(total=r.gain(f"M+{t}|time:{g}|real", f"M|{t}|real"),
                                  specific=r.gain(f"M+{t}|time:{g}|real", f"M+{t}|time:{g}|perm"))
                          for g in ("all", "P", "K", "lags")} for t in MAIN}

    def subset(kept):
        if len(kept) in (0, len(MAIN)):
            return "M|four|" + ("real" if kept else "perm")
        return "M|swap:" + "+".join(t for t in MAIN if t in kept) + "|mixed"

    result["shapley"], result["drop"] = {}, {}
    empty = r.arm(subset(()))
    for s, split in r.splits.items():
        value = {frozenset(c): split.gain(empty["loss"][s].astype(float) - r.arm(subset(c))["loss"][s])["value"]
                 for c in probe.subsets()}
        result["shapley"][s] = dict(share=shapley(value), all=value[frozenset(MAIN)],
                                    subsets={"+".join(t for t in MAIN if t in k) or "none": v for k, v in value.items()})
    for t in MAIN:
        result["drop"][t] = r.gain(subset(MAIN), subset([v for v in MAIN if v != t]))

    result["describe"] = describe(root, out, dataset, r.splits)
    chosen = r.folder / "selection.json"
    if chosen.exists():
        sel = json.loads(chosen.read_text())
        rows = {}
        for i in range(1, len(sel["chosen"]) + 1):
            for a in ("real", "perm"):
                info = sel["checks"][f"{i}-{a}"]
                r.cache[f"sel{i}{a}"] = r.read(f"selected-{i}-{a}", info)
            rows[str(i)] = dict(added=sel["chosen"][i - 1], scores=r.scores(f"sel{i}real"),
                                total=r.gain(f"sel{i}real", "M"), specific=r.gain(f"sel{i}real", f"sel{i}perm"))
        result["selection"] = dict(chosen=sel["chosen"], steps=[{k: v for k, v in p.items()} for p in sel["path"]],
                                   rows=sel["rows"], checks=rows)
    vf.write_json(out / dataset / "report.json", result)
    print(dataset, result["replay"], json.dumps(result["relations"]["four"]["M"]["specific"]))


if __name__ == "__main__":
    report(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
