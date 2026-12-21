"""Score candidate cohorts with the atlas protocol, on development patients only.

    python cfc_atlas_candidates.py ROOT OUT NAME extract|score

ROOT/CFM4EEG-cohorts-20261221/NAME holds uniform arrays from cfc_atlas_cohorts.py.
Rows with split 1 (held-out patients) are never read here. Features, permutations,
baselines and intervals are those of the atlas; there is no official split, so
every arm is read out in ten patient-disjoint folds.
"""
import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import torch

if __package__:
    from . import cfc_atlas_classes as cls, cfc_atlas_probe as probe, cfc_atlas_report as rep, cfc_atlas_transfer as move, v6_atlas_features as vf
else:
    import cfc_atlas_classes as cls
    import cfc_atlas_probe as probe
    import cfc_atlas_report as rep
    import cfc_atlas_transfer as move
    import v6_atlas_features as vf

af, MAIN = probe.af, probe.MAIN
FOLDER = "CFM4EEG-cohorts-20261221"
SEED = 20261221
# Highest usable frequency found when the releases were checked.
UPPER = dict(adfd=45, unm_pd=45, ucsd_pd=45, helsinki=45, propofol=40, mumtaz=35, hmc=35, sleepedf=45, repod=40)
WAVE_ONE = sorted(UPPER)  # fixes their permutation seeds
UPPER.update(tusz_type=45, tuep=45, vepiset=45, dod=35, cap=35, icare=45, seizeit2=45)
# Mastoids are A1/A2 in the atlas. Sleep-EDF has two midline leads without a common
# electrode; they are written as one hemisphere so that the pair counts as "ipsi".
CHANNELS = dict(hmc=("F4-A1", "C4-A1", "O2-A1", "C3-A2"), sleepedf=("F3-C3", "P3-O1"),
                cap=("F4-C4", "C4-P4", "P4-O2"),
                dod=("C3-A2", "F3-F4", "F3-A2", "F4-O2", "F3-O1"),
                # Behind-the-ear leads, one along the head and one across it, from a common electrode.
                seizeit2=("T3-T5", "T3-T4"))
FAMILIES = ("marginal", "shape", "same", "local_real", "local_perm", "orth_real", "orth_perm")
GRID = (1e-5, 1e-4, 1e-3, 1e-2, 1e-1)


def configure(name):
    af.UPPER[name] = UPPER[name]
    af.channels = lambda dataset: CHANNELS.get(dataset, af.TUH)


def source():
    return {**probe.source(), **{Path(m.__file__).name: vf.sha(m.__file__) for m in (rep, move, cls)},
            Path(__file__).name: vf.sha(__file__)}


def rows(folder):
    return np.flatnonzero(np.load(folder / "split.npy") == 0)


def extract(root, out, name):
    configure(name)
    folder, dest = root / FOLDER / name, out / name
    dest.mkdir(parents=True, exist_ok=True)
    x, use = np.load(folder / "signals.npy", mmap_mode="r"), rows(folder)
    vf.require(x.shape[1] == len(af.channels(name)), (name, x.shape))
    columns = af.names()
    arrays = {k: np.lib.format.open_memmap(dest / f"{k}.npy", mode="w+", dtype="f4", shape=(len(use), len(columns[k])))
              for k in FAMILIES}
    # The spectral baseline takes its upper edge from a cohort name.
    alias = {35: "isruc", 40: "iiic", 45: "tuev"}[UPPER[name]]
    spectrum = np.empty((len(use), 96), "f4")
    device, begin = "cuda" if torch.cuda.is_available() else "cpu", time.time()
    for a in range(0, len(use), 64):
        part = np.asarray(x[use[a:a + 64]]) / 100
        values = af.extract(part, name, start=a, seed=SEED + 100 + (WAVE_ONE + [k for k in UPPER if k not in WAVE_ONE]).index(name), device=device)
        for k in FAMILIES:
            arrays[k][a:a + len(part)] = values[k]
        raw = vf.extract(part, alias)[..., :16]
        flat = ~np.isfinite(raw)
        raw = np.where(flat, np.nan_to_num(np.nanmedian(np.where(flat, np.nan, raw), axis=1, keepdims=True)), raw)
        spectrum[a:a + len(part)] = vf.summarize(raw)
        if a // 64 % 200 == 0:
            print(name, a + len(part), len(use), round(time.time() - begin), flush=True)
    for v in arrays.values():
        v.flush()
    np.save(dest / "spectrum.npy", spectrum)
    vf.write_json(dest / "extract.json", dict(name=name, n=len(use), upper=UPPER[name], source=source(),
                                              seconds=time.time() - begin, job=os.getenv("SLURM_JOB_ID"),
                                              signals=vf.sha(folder / "signals.npy"), split=vf.sha(folder / "split.npy")))


class Development:
    def __init__(self, root, out, name, device="cuda"):
        folder, self.home, self.device = root / FOLDER / name, out / name, device
        use = rows(folder)
        self.y, patient = np.load(folder / "labels.npy")[use].astype(int), np.load(folder / "patient.npy")[use]
        self.split = rep.Split(self.y, patient, "patient")
        self.names = {k: [c.split("|") for c in v] for k, v in af.names().items()}
        self.names["spectrum"] = [["F", str(i)] for i in range(96)]
        self.cache = {}

    def family(self, name):
        if name not in self.cache:
            x = torch.as_tensor(np.load(self.home / f"{name}.npy"), device=self.device)
            bad = ~torch.isfinite(x)
            fill = torch.stack([v[~b].median() if (~b).any() else v.new_zeros(()) for v, b in zip(x.T, bad.T)])
            self.cache[name] = torch.where(bad, fill, x)
        return self.cache[name]

    def matrix(self, blocks):
        out = []
        for family, rule in blocks:
            cols = [i for i, c in enumerate(self.names[family]) if rule(c)]
            out.append(self.family(family)[:, cols].double())
        return torch.cat(out, 1)


def folds(split, count=10):
    """Patient folds, balanced over classes, that keep every class in training."""
    main = split.count.argmax(1)
    for seed in range(200):
        rng, fold = np.random.default_rng([SEED, seed]), np.empty(split.n, int)
        for j in np.unique(main):
            who = rng.permutation(np.flatnonzero(main == j))
            fold[who] = (np.arange(len(who)) + rng.integers(count)) % count
        if all((split.count[fold != f].sum(0) > 0).all() for f in range(count)):
            return fold[split.g]
    raise ValueError("no usable patient folds")


def arms():
    out = {"F": probe.F, "M": probe.M, "W": probe.W, "S": probe.S}
    for base in ("M", "W"):
        for t in (*MAIN, "four"):
            for a in ("real", "perm"):
                out[f"{base}|{t}|{a}"] = out[base] + [probe.strength(v, a) for v in (MAIN if t == "four" else (t,))]
    for base in ("M", "W", "S"):
        for a in ("real", "perm"):
            out[f"{base}|leads|{a}"] = out[base] + move.leads(a)
    for a in ("real", "perm"):
        out[f"M|local|{a}"] = probe.M + move.local(a)
    return out


def score(root, out, name):
    configure(name)
    data, begin = Development(root, out, name), time.time()
    split, k = data.split, data.split.k
    y, fold = torch.as_tensor(split.y, device=data.device), torch.as_tensor(folds(split), device=data.device)

    def readout(blocks, c):
        x = data.matrix(blocks)
        z = torch.empty(len(y), k, dtype=torch.float64, device=data.device)
        for f in fold.unique():
            a, b = fold != f, fold == f
            mean, sd = x[a].mean(0), x[a].std(0, unbiased=False)
            sd = torch.where(sd > 1e-9, sd, 1.)
            theta, _ = probe.fit((x[a] - mean) / sd, y[a], k, c)
            z[b] = probe.logits(theta, (x[b] - mean) / sd)
        return z.cpu().numpy()

    def person(z):
        """One averaged prediction per patient and class label."""
        key = split.g * k + split.y
        cells, code = np.unique(key, return_inverse=True)
        z = z - z.mean(1, keepdims=True)
        mean = np.stack([np.bincount(code, weights=v) for v in z.T], 1) / np.bincount(code)[:, None]
        return cells % k, mean

    def metric(truth, z):
        return rep.va.score(truth, z[:, 1] - z[:, 0], "auroc") if k == 2 else rep.va.score(truth, z.argmax(1), "cohen_kappa")

    grid = {c: readout(probe.M, c) for c in GRID}
    inner = {c: probe.balanced_loss(torch.as_tensor(z), y.cpu(), k) / np.log(2) for c, z in grid.items()}
    c = min(inner, key=inner.get)
    loss, scores = {}, {}
    for arm, blocks in arms().items():
        z = grid[c] if arm == "M" else readout(blocks, c)
        loss[arm] = rep.calibrated_losses({"val": z}, {"val": split})["val"]
        scores[arm] = dict(bits=float((split.table(loss[arm]).sum(0) / split.point).mean()), metric=metric(split.y, z),
                           patient_metric=metric(*person(z)))
        print(name, arm, round(time.time() - begin), {q: round(v, 4) for q, v in scores[arm].items()}, flush=True)

    result = {}
    for arm in loss:
        if arm.endswith("|real"):
            base, added, _ = arm.split("|")
            result[f"{base}|{added}"] = dict(total=split.gain(loss[base] - loss[arm]),
                                             specific=split.gain(loss[f"{base}|{added}|perm"] - loss[arm]),
                                             classes=cls.by_class(split, loss[f"{base}|{added}|perm"] - loss[arm]))
    vf.write_json(out / name / "score.json", dict(
        name=name, patients=split.n, windows=len(split.y), classes=split.point.astype(int).tolist(),
        patients_per_class=(split.count > 0).sum(0).tolist(), metric="auroc" if k == 2 else "cohen_kappa",
        C=c, grid={str(q): v for q, v in inner.items()}, chance=float(np.log2(k)), scores=scores, gains=result,
        base_gain={f"{a}-{b}": split.gain(loss[b] - loss[a]) for a, b in (("M", "F"), ("W", "M"), ("S", "M"))},
        source=source(), job=os.getenv("SLURM_JOB_ID")))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("name", choices=tuple(UPPER))
    p.add_argument("stage", choices=("extract", "score"))
    a = p.parse_args()
    (extract if a.stage == "extract" else score)(a.root, a.out, a.name)
