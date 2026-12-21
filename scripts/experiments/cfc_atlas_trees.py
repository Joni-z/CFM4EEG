"""E8: repeat the main comparison with boosted trees instead of a linear readout.

    python cfc_atlas_trees.py ROOT OUT COHORT
"""
import argparse
import json
import os
import time
from pathlib import Path

import numpy as np
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.utils.class_weight import compute_sample_weight

if __package__:
    from . import cfc_atlas_probe as probe, cfc_atlas_report as rep
else:
    import cfc_atlas_probe as probe
    import cfc_atlas_report as rep

vf = probe.vf
RECIPE = dict(learning_rate=.05, max_iter=300, max_leaf_nodes=31, min_samples_leaf=200, l2_regularization=1.,
              max_features=.3, early_stopping=False, random_state=0)


def main(root, out, dataset):
    cohort = probe.Cohort(root, out, dataset, device="cpu")
    folder = out / dataset / "trees"
    folder.mkdir(exist_ok=True)
    y = {s: cohort.labels(s) for s in cohort.y}
    weight = compute_sample_weight("balanced", y["train"])
    plan = probe.arms()
    names = ["M", *(f"M|{t}|{a}" for t in (*probe.MAIN, "four") for a in ("real", "perm"))]
    losses, infos = {}, {}
    splits = rep.load(root, out, dataset)
    for name in names:
        path = folder / (name.replace("|", "__") + ".npz")
        begin = time.time()
        if not path.exists():
            x = {s: cohort.matrix(plan[name], s).float().numpy() for s in y}
            model = HistGradientBoostingClassifier(**RECIPE).fit(x["train"], y["train"], sample_weight=weight)
            z = {s: np.log(np.clip(model.predict_proba(x[s]), 1e-9, 1)).astype("f4") for s in y if s != "train"}
            np.savez(path, **z)
        with np.load(path) as raw:
            z = {s: raw[s][v.keep].astype(float) for s, v in splits.items()}
        losses[name] = rep.calibrated_losses(z, splits)
        infos[name] = dict(sha256=vf.sha(path),
                           **{s: dict(metric=rep.metric(dataset, v.y, z[s])[0],
                                      bits=float((v.table(losses[name][s]).sum(0) / v.point).mean()))
                              for s, v in splits.items()})
        print(dataset, name, round(time.time() - begin), infos[name], flush=True)

    def gain(a, b):
        return {s: v.gain(losses[b][s] - losses[a][s]) for s, v in splits.items()}

    result = dict(dataset=dataset, recipe=RECIPE, sklearn=sklearn.__version__, job=os.getenv("SLURM_JOB_ID"),
                  source={**probe.source(), Path(__file__).name: vf.sha(__file__)}, scores=infos,
                  relations={t: dict(total=gain(f"M|{t}|real", "M"), specific=gain(f"M|{t}|real", f"M|{t}|perm"))
                             for t in (*probe.MAIN, "four")})
    vf.write_json(out / dataset / "trees.json", result)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("dataset", choices=tuple(vf.COHORTS))
    a = p.parse_args()
    main(a.root, a.out, a.dataset)
