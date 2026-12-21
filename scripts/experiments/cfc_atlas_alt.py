"""E10: repeat the main comparison with published estimators and fine passbands.

    python cfc_atlas_alt.py ROOT OUT COHORT extract|score

extract  cfc_atlas_estimators.py on every split, same windows, seeds and permutations
score    M plus one estimator, measured against permuted, with the atlas recipe:
         M|KIND~method         36 columns, distant pairs
         M+KIND|KIND~method    the same columns on top of the atlas measure
         M|KIND~fine           channel means on the fine grid
         cell                  one fine cell at a time, fitted on top of fixed M logits
"""
import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import torch

if __package__:
    from . import cfc_atlas_data as ad, cfc_atlas_estimators as est, cfc_atlas_probe as probe, cfc_atlas_report as rep
else:
    import cfc_atlas_data as ad
    import cfc_atlas_estimators as est
    import cfc_atlas_probe as probe
    import cfc_atlas_report as rep

vf = probe.vf


def source():
    return {**probe.source(), **{Path(m.__file__).name: vf.sha(m.__file__) for m in (est, rep)},
            Path(__file__).name: vf.sha(__file__)}


def extract(root, out, dataset, limit=None):
    folder = out / dataset / "alt"
    folder.mkdir(parents=True, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    columns, parts = est.names(dataset), ad.splits(dataset)
    for split in parts:
        done = folder / f"{split}.json"
        if done.exists():
            continue
        read, n = ad.signals(root, dataset, split)
        total = n if limit is None else min(n, limit)
        arrays = {k: np.lib.format.open_memmap(folder / f"{split}_{k}.npy", mode="w+", dtype="f4",
                                                shape=(total, len(v))) for k, v in columns.items()}
        seed = ad.SEED + 10 * ad.COHORTS.index(dataset) + parts.index(split)
        size, begin, check = ad.BATCH.get(dataset, 64), time.time(), None
        for a in range(0, total, size):
            b = min(a + size, total)
            x = read(a, b)
            values = est.extract(x, dataset, start=a, seed=seed, device=device)
            if a == 0 and device == "cuda":
                exact = est.extract(x[:8], dataset, start=0, seed=seed, device="cpu", dtype=torch.float64)
                check = {k: float(np.nanmax(np.abs(values[k][:8] - v))) for k, v in exact.items()}
                print("gpu float32 against cpu float64", check, flush=True)
                vf.require(max(check.values()) < .02, check)
            for key, value in values.items():
                arrays[key][a:b] = value
            if a // size % 200 == 0:
                print(dataset, split, b, total, round(time.time() - begin), flush=True)
        for value in arrays.values():
            value.flush()
        vf.write_json(done, dict(source=source(), dataset=dataset, split=split, n=total, seed=seed, check=check,
                                 job=os.getenv("SLURM_JOB_ID"), seconds=time.time() - begin,
                                 missing={k: int((~np.isfinite(v)).sum()) for k, v in arrays.items()}))
        print(dataset, split, "done", round(time.time() - begin), flush=True)


class Cohort(probe.Cohort):
    def __init__(self, root, out, dataset, **kw):
        super().__init__(root, out, dataset, **kw)
        self.names.update({k: [c.split("|") for c in v] for k, v in est.names(dataset).items()})
        for s in self.y:
            home, name = (self.external, "all") if s == "siena" else (self.folder, s)
            record = json.loads((home / "alt" / f"{name}.json").read_text())
            vf.require(record["source"][Path(est.__file__).name] == vf.sha(est.__file__), "estimator version")
            vf.require(record["n"] == self.records[s]["n"], (dataset, s, "rows"))

    def path(self, split, family):
        path = super().path(split, family)
        return path.parent / "alt" / path.name if family.startswith(("alt", "fine")) else path


def published(kind, method, arrangement):
    return f"alt_{arrangement}", lambda c: c[0] == kind and c[2] == method


def fine(kind, arrangement, cell=None):
    return f"fine_{arrangement}", lambda c: c[0] == kind and cell in (None, c[1])


def score(root, out, dataset):
    cohort, begin = Cohort(root, out, dataset), time.time()
    splits = rep.load(root, out, dataset)
    recipe = json.loads((out / dataset / "probe/recipe.json").read_text())
    c, k = recipe["C"], cohort.k
    y = {s: torch.as_tensor(cohort.labels(s), device=cohort.device) for s in cohort.y}
    rows = {s: torch.as_tensor(np.flatnonzero(v.keep), device=cohort.device) for s, v in splits.items()}

    def losses(blocks, offset=None):
        x = cohort.matrix(blocks, "train")
        theta, _ = probe.fit(x, y["train"], k, c, offset=None if offset is None else offset["train"])
        del x
        z = {s: cohort.matrix(blocks, s, rows[s]) @ theta[:-1] + theta[-1] for s in rows}
        if offset is not None:
            z = {s: v + offset[s] for s, v in z.items()}
        full = {s: (torch.cat([torch.zeros_like(v), v], 1) if k == 2 else v).cpu().numpy() for s, v in z.items()}
        value = rep.calibrated_losses(full, splits)
        return value, {s: dict(metric=rep.metric(dataset, v.y, full[s])[0],
                               bits=float((v.table(value[s]).sum(0) / v.point).mean())) for s, v in splits.items()}

    def gain(a, b):
        return {s: v.gain(b[s] - a[s]) for s, v in splits.items()}

    def pair(base, blocks, reference, offset=None):
        got = {a: losses(base + [blocks(a)], offset) for a in ("real", "perm")}
        return dict(scores=got["real"][1], total=gain(got["real"][0], reference),
                    specific=gain(got["real"][0], got["perm"][0]))

    result = dict(dataset=dataset, C=c, job=os.getenv("SLURM_JOB_ID"), source=source(), methods={}, above={}, cells={})
    reference, result["base"] = losses(probe.M)
    path = out / dataset / "alt.json"
    for kind, methods in est.METHODS.items():
        own = probe.M + [probe.strength(kind, "real")]
        atlas, _ = losses(own)
        result["methods"][f"{kind}~atlas"] = pair(probe.M, lambda a: probe.strength(kind, a), reference)
        for method in methods:
            block = lambda a, m=method: published(kind, m, a)
            result["methods"][f"{kind}~{method}"] = pair(probe.M, block, reference)
            result["above"][f"{kind}~{method}"] = pair(own, block, atlas)
            print(dataset, kind, method, round(time.time() - begin),
                  {s: round(1000 * v["value"], 1) for s, v in result["methods"][f"{kind}~{method}"]["specific"].items()},
                  flush=True)
        if kind in ("PAC", "AAC"):
            result["methods"][f"{kind}~fine"] = pair(probe.M, lambda a: fine(kind, a), reference)
    vf.write_json(path, result)

    theta, _ = probe.fit(cohort.matrix(probe.M, "train"), y["train"], k, c)
    fixed = {"train": cohort.matrix(probe.M, "train") @ theta[:-1] + theta[-1],
             **{s: cohort.matrix(probe.M, s, rows[s]) @ theta[:-1] + theta[-1] for s in rows}}
    for name in est.names(dataset)["fine_real"]:
        kind, cell = name.split("|")[:2]
        out_ = pair([], lambda a: fine(kind, a, cell), reference, fixed)
        result["cells"][f"{kind}|{cell}"] = {q: {s: {m: v[m] for m in ("value", "ci", "p")}
                                                 for s, v in out_[q].items()} for q in ("total", "specific")}
    vf.write_json(path, result)
    print(dataset, "done", round(time.time() - begin), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("dataset", choices=ad.COHORTS)
    p.add_argument("stage", choices=("extract", "score"))
    p.add_argument("--limit", type=int)
    a = p.parse_args()
    if a.stage == "extract":
        extract(a.root, a.out, a.dataset, a.limit)
    else:
        score(a.root, a.out, a.dataset)
