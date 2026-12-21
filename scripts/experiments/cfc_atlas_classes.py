"""Which classes carry the coupling-specific gain? Post hoc, from saved predictions.

    python cfc_atlas_classes.py ROOT OUT COHORT

Splits the class-balanced gain of the atlas into its class terms on validation and
test patients together, and repeats it for every pair of classes with the softmax
restricted to those two.
"""
import json
import os
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
from scipy.stats import t as student

if __package__:
    from . import cfc_atlas_report as rep
else:
    import cfc_atlas_report as rep

vf = rep.vf
CLASSES = dict(tuev=("SPSW", "GPED", "PLED", "EYEM", "ARTF", "BCKG"), iiic=("Other", "SZ", "LPD", "GPD", "LRDA", "GRDA"),
               tusz=("background", "seizure"), isruc=("W", "N1", "N2", "N3", "REM"), tuab=("normal", "abnormal"),
               chbmit=("background", "seizure"))


def by_class(split, delta):
    """Mean gain inside each class with the class part of the clustered interval."""
    s, (factor, dof) = split.table(delta), split.small_sample()
    mean = s.sum(0) / split.point
    se = np.sqrt((((s - mean * split.count) / split.point) ** 2).sum(0) * factor)
    half = student.ppf(.975, dof) * se
    ok = np.isfinite(half) & ((split.count > 0).sum(0) > 2)
    return [dict(value=float(m), ci=[float(m - h), float(m + h)] if o else None, patients=int(n))
            for m, h, o, n in zip(mean, half, ok, (split.count > 0).sum(0))]


def main(root, out, dataset):
    r = rep.Report(root, out, dataset)
    pooled, names = r.pooled, CLASSES[dataset]
    arms = {"four": ("M|four|real", "M|four|perm")}
    chosen = r.folder / "selection.json"
    if chosen.exists():
        sel = json.loads(chosen.read_text())
        if len(sel["chosen"]) >= 2:
            for a in ("real", "perm"):
                r.cache[f"two|{a}"] = r.read(f"selected-2-{a}", sel["checks"][f"2-{a}"])
            arms["two"] = ("two|real", "two|perm")
    result = dict(dataset=dataset, classes=names, chosen=sel["chosen"][:2] if "two" in arms else None, arms={},
                  job=os.getenv("SLURM_JOB_ID"), source={p.name: vf.sha(p) for p in map(Path, (rep.__file__, __file__))})
    for key, (real, perm) in arms.items():
        a, b = r.arm(real), r.arm(perm)
        both = {s: b["loss"][s].astype(float) - a["loss"][s] for s in ("val", "test")}
        row = dict(classes=dict(zip(names, by_class(pooled, np.r_[both["val"], both["test"]]))), pairs={})
        for i, j in combinations(range(len(names)), 2):
            use = np.isin(pooled.y, (i, j))
            part = rep.Split((pooled.y[use] == j).astype(int), pooled.g[use], pooled.unit)
            loss = [rep.calibrated_losses({"val": np.r_[x["z"]["val"], x["z"]["test"]][use][:, [i, j]].astype(float)},
                                          {"val": part})["val"] for x in (a, b)]
            row["pairs"][f"{names[i]}-{names[j]}"] = part.gain(loss[1] - loss[0])
        result["arms"][key] = row
    vf.write_json(out / dataset / "classes.json", result)
    print(json.dumps(result["arms"], indent=1)[:3000])


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
