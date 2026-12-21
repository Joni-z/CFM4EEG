"""E11: carry one fixed pair of couplings to cohorts that did not choose it.

    python cfc_atlas_transfer.py ROOT OUT COHORT

The pair is what forward selection inside the training splits of TUEV, IIIC and
ISRUC had in common. TUSZ, TUAB, CHB-MIT and Siena played no part in the choice.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import torch

if __package__:
    from . import cfc_atlas_probe as probe, cfc_atlas_report as rep
else:
    import cfc_atlas_probe as probe
    import cfc_atlas_report as rep

vf = probe.vf
PAIR = (("PAC", "delta-beta"), ("AAC", "theta-beta"))
CHOSEN_BY = ("tuev", "iiic", "isruc")


def leads(a):
    return [probe.cross(t, a, None, "orth", p) for t, p in PAIR]


def local(a):
    return [probe.strength(t, a, (p,)) for t, p in PAIR]


def plan():
    """name -> base blocks and the added blocks as a function of the arrangement."""
    return {"M+leads": (probe.M, leads), "W+leads": (probe.W, leads), "S+leads": (probe.S, leads),
            "M+local": (probe.M, local), "M+local+leads": (probe.M + local("real"), leads),
            **{f"M+{t} leads": (probe.M, lambda a, t=t, p=p: [probe.cross(t, a, None, "orth", p)]) for t, p in PAIR}}


def main(root, out, dataset):
    cohort = probe.Cohort(root, out, dataset)
    splits = rep.load(root, out, dataset)
    pooled = rep.pool(splits)
    c = json.loads((out / dataset / "probe/recipe.json").read_text())["C"]
    y = {s: torch.as_tensor(cohort.labels(s), device=cohort.device) for s in cohort.y}
    cache = {}

    def arm(key, blocks):
        if key not in cache:
            _, z = probe.evaluate(cohort, y, blocks, c)
            z = {s: z[s][v.keep].astype(float) for s, v in splits.items()}
            cache[key] = z, rep.calibrated_losses(z, splits)
            print(dataset, key, {s: round(rep.metric(dataset, v.y, z[s])[0], 4) for s, v in splits.items()}, flush=True)
        return cache[key]

    def gain(a, b):
        delta = {s: b[1][s] - a[1][s] for s in splits}
        return {**{s: v.gain(delta[s]) for s, v in splits.items()},
                "pooled": pooled.gain(np.r_[delta["val"], delta["test"]])}

    def metric_gain(a, b):
        result = {}
        for s, v in splits.items():
            value = {k: rep.metric(dataset, v.y, z[0][s]) for k, z in (("a", a), ("b", b))}
            name = value["a"][2]
            boot = rep.va.boot_scores(v.y, {k: q[1] for k, q in value.items()}, name, v.g, v.draws)
            result[s] = rep.va.interval(value["a"][0] - value["b"][0], boot["a"] - boot["b"])
            if v.n <= 2:
                result[s]["ci"] = None
        return result

    rows = {}
    for name, (base, add) in plan().items():
        zero = arm(f"base {name.split('+')[0]}{'+local' if name == 'M+local+leads' else ''}", base)
        real, perm = (arm(f"{name}|{a}", base + add(a)) for a in ("real", "perm"))
        rows[name] = dict(total=gain(real, zero), specific=gain(real, perm), metric_total=metric_gain(real, zero),
                          metric_specific=metric_gain(real, perm),
                          scores={k: {s: rep.metric(dataset, v.y, z[0][s])[0] for s, v in splits.items()}
                                  for k, z in (("base", zero), ("real", real), ("perm", perm))},
                          uncertainty={s: float((v.table(zero[1][s]).sum(0) / v.point).mean()) for s, v in splits.items()})
    vf.write_json(out / dataset / "transfer.json", dict(
        dataset=dataset, pair=PAIR, chosen_by=CHOSEN_BY, independent=dataset not in CHOSEN_BY, C=c,
        job=os.getenv("SLURM_JOB_ID"), rows=rows,
        source={**probe.source(), Path(rep.__file__).name: vf.sha(rep.__file__), Path(__file__).name: vf.sha(__file__)}))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
