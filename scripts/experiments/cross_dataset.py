"""Models trained on TUEV or IIIC, scored on the other cohort without its labels or any tuning.

    python cross_dataset.py score TUEV OUT tuev|iiic [FAMILY]    logits of the nine models trained on that cohort
    python cross_dataset.py report TUEV OUT [FAMILY]             the rule in the family's plan.md

FAMILY is recipe (cross-dataset-20261231, the default) or window (couplet-window-20261231).

TUEV is the processed folder. OUT/iiic holds the half-precision IIIC windows (validation in full,
training for the shared classes), OUT/tuev and OUT/iiic_patient the window-to-patient tables, OUT/models the
checkpoints.
Training and validation windows only.
"""
import functools
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import balanced_accuracy_score, cohen_kappa_score, roc_auc_score

ARMS, DRAWS, LEAST = ("off", "real", "perm"), 4000, .05
FAMILY = dict(
    recipe=dict(seeds=(3, 4, 5), name=lambda d, a: f"couplet-recipe-{d}-e3-{a}"),
    window=dict(seeds=(0, 1, 2), name=lambda d, a: f"couplet-window-{d}-{a}" if a != "off" else
                dict(tuev="couplet-split-tuev-unsplit", iiic="couplet-base-iiic")[d]))
# other, lateralized and generalized periodic discharges, in each cohort's own codes
SHARED = dict(tuev=(5, 2, 1), iiic=(0, 2, 3))
LENGTH, WINDOWS = dict(tuev=1000, iiic=2000), dict(tuev=71164, iiic=42751)


def labels(folder, s):
    return np.load(folder / f"{s}_labels.npy").reshape(-1).astype(int)


def shared(folder, name):
    """Rows of the shared classes in training then validation, with their three-class labels."""
    rows, y = {}, []
    for s in ("train", "val"):
        code = {c: i for i, c in enumerate(SHARED[name])}
        z = np.array([code.get(v, -1) for v in labels(folder, s)])
        rows[s] = np.flatnonzero(z >= 0)
        y.append(z[rows[s]])
    y = np.concatenate(y)
    assert len(y) == WINDOWS[name], len(y)
    return rows, y


def check_origin(state, source, arm):
    """The checkpoint and its coupling statistics must come from this cohort, window length and arm."""
    found = state["model"].get("couplet._extra_state")
    want = None if arm == "off" else (source, LENGTH[source], arm)
    if state["config"]["dataset"] != source or (found if found is None else tuple(found)) != want:
        raise ValueError(f"expected {source} {want}, checkpoint is {state['config']['dataset']} {found}")


def score(folders, out, source, family="recipe"):
    import torch
    from paclock_bench.models import couplet
    from paclock_bench.models.build import build_model

    couplet._cut = functools.lru_cache(maxsize=None)(couplet._cut)
    target = "iiic" if source == "tuev" else "tuev"

    def load(name, s):
        return np.load(folders[name] / f"{s}_signals.npy", mmap_mode="r").reshape(-1, 16, LENGTH[name])

    def run(net, x, rows):
        out = []
        with torch.no_grad():
            for i in range(0, len(rows), 256):
                b = torch.from_numpy(np.asarray(x[rows[i:i + 256]], dtype="f4"))
                out.append(net(b.cuda()).float().cpu())
        return torch.cat(out).numpy()

    def build(state, length):
        net, weights = build_model(state["config"], (16, length)), dict(state["model"])
        if net.couplet is not None:
            weights["couplet._extra_state"] = net.couplet.signature   # only the length differs, see check_origin
        net.load_state_dict(weights)
        return net.cuda().eval()

    y_val, val = labels(folders[source], "val"), load(source, "val")
    rows, _ = shared(folders[target], target)
    x = {s: load(target, s) for s in rows}
    logits, runs = {}, FAMILY[family]
    for arm in ARMS:
        for seed in runs["seeds"]:
            f = out / "models" / runs["name"](source, arm) / f"seed{seed}"
            state = torch.load(f / "best.pt", map_location="cpu", weights_only=False)
            check_origin(state, source, arm)
            result = json.loads((f / "validation_result.json").read_text())
            want = result["best_val"]
            assert result["seed"] == seed, f
            k = cohen_kappa_score(y_val, run(build(state, LENGTH[source]), val, np.arange(len(y_val))).argmax(1))
            assert abs(k - want) < 3e-3, (f, k, want)
            net = build(state, LENGTH[target])
            if target == "iiic":
                for s in rows:
                    exact = torch.from_numpy(np.load(folders[target] / f"{s}_probe32.npy"))
                    half = torch.from_numpy(np.asarray(x[s][:len(exact)], dtype="f4"))
                    # The control's reordering is keyed by the stored bytes, so both precisions share one here.
                    cut = {"couplet_index": couplet.permutation_indices(half).cuda()} if arm == "perm" else {}
                    with torch.no_grad():
                        gap = float((net(exact.cuda(), **cut) - net(half.cuda(), **cut)).abs().max())
                    assert gap < .02, (f, s, gap)
            z = np.concatenate([run(net, x[s], rows[s]) for s in rows])
            logits[f"{arm}{seed}"] = z[:, list(SHARED[source])].astype("f4")
            print(source, "->", target, arm, seed, "own validation kappa reproduced", round(k, 4), flush=True)
    np.savez(out / f"logits-{source}-{target}.npz", **logits)


def kappa(c):
    c = c.reshape(*c.shape[:-1], 3, 3).astype(float)
    t = c.sum((-1, -2))
    po, pe = np.trace(c, axis1=-2, axis2=-1) / t, (c.sum(-1) * c.sum(-2)).sum(-1) / t ** 2
    return (po - pe) / (1 - pe)


def direction(folders, out, source, target, seeds, *, logits=None, comparators=("off", "perm")):
    """Use the same class mapping, clusters and paired draws for comparisons to real."""
    rows, y = shared(folders[target], target)
    if target == "tuev":
        g = np.concatenate([np.load(out / "tuev" / f"{s}_patient.npy")[rows[s]] for s in rows])
    else:
        where = {s: np.load(folders[target] / f"{s}_rows.npy")[rows[s]] for s in rows}
        known = (out / "iiic_patient").is_dir()  # rebuilt 2026-12-31; blocks of 368 rows before that
        g = np.concatenate([np.load(out / "iiic_patient" / f"{s}_patient.npy")[where[s]] for s in rows] if known else
                           [where["train"] // 368, 10000 + where["val"] // 368])
    g = np.unique(g, return_inverse=True)[1]
    n = g.max() + 1
    z = dict(np.load(out / f"logits-{source}-{target}.npz")) if logits is None else logits
    arms = ARMS if comparators == ("off", "perm") else ("real", *comparators)
    assert set(z) == {f"{a}{s}" for a in arms for s in seeds}
    assert all(v.shape == (len(y), 3) and np.isfinite(v).all() for v in z.values())
    pred = {k: v.argmax(1) for k, v in z.items()}
    c = {k: np.stack([np.bincount((y * 3 + p)[g == i], minlength=9) for i in range(n)]) for k, p in pred.items()}
    w = np.random.default_rng(0).multinomial(n, np.ones(n) / n, size=DRAWS)
    boot = {k: kappa(w @ v) for k, v in c.items()}
    # Every patient (or block) weighs the same within a class; class totals stay as they are.
    held = np.stack([v.reshape(n, 3, 3).sum(2) for v in c.values()])[0]
    total, share = held.sum(0), (held > 0).sum(0)
    level = {k: kappa(((v.reshape(n, 3, 3) / np.maximum(held, 1)[:, :, None]).sum(0) * (total / share)[:, None]).reshape(9)) for k, v in c.items()}
    each = {k: v.reshape(n, 3, 3) / np.maximum(held, 1)[:, :, None] for k, v in c.items()}

    def without(b, count):
        """Equal-cluster gain after removing, one at a time, the clusters that help real most. Sensitivity only."""
        keep, gains = np.ones(n, bool), []

        def gain(m):
            present = np.maximum((held[m] > 0).sum(0), 1)
            k = {a: [kappa((each[f"{a}{s}"][m].sum(0) * (total / present)[:, None]).reshape(9)) for s in seeds] for a in ("real", b)}
            return float(np.mean(np.subtract(k["real"], k[b])))
        for _ in range(min(count, n - 1)):
            i = min(np.flatnonzero(keep), key=lambda j: gain(np.where(np.arange(n) == j, False, keep)))
            keep[i] = False
            gains.append(round(gain(keep), 4))
        return gains
    # Sensitivity only: every patient (or block) weighs the same over all of its windows.
    even = {k: kappa((v / v.sum(1, keepdims=True)).sum(0)) for k, v in c.items()}

    def auroc(v):
        p = np.exp(v - v.max(1, keepdims=True))
        return roc_auc_score(y, p / p.sum(1, keepdims=True), multi_class="ovo", average="macro")

    runs = {k: dict(kappa=round(float(cohen_kappa_score(y, p)), 4), balanced_acc=round(float(balanced_accuracy_score(y, p)), 4),
                    auroc=round(float(auroc(z[k])), 4), recall=[round(float((p[y == i] == i).mean()), 3) for i in range(3)])
            for k, p in pred.items()}
    mean = {a: {m: round(float(np.mean([runs[f"{a}{s}"][m] for s in seeds])), 4) for m in ("kappa", "balanced_acc", "auroc")} for a in arms}
    pairs, exact = {}, {}
    for b in comparators:
        d = [float(kappa(c[f"real{s}"].sum(0)) - kappa(c[f"{b}{s}"].sum(0))) for s in seeds]
        ci = np.quantile(np.mean([boot[f"real{s}"] - boot[f"{b}{s}"] for s in seeds], 0), [.025, .975])
        exact[b] = dict(mean=float(np.mean(d)), least=min(d), low=float(ci[0]),
                        equal=float(np.mean([level[f"real{s}"] - level[f"{b}{s}"] for s in seeds])))
        pairs[f"real-{b}"] = dict(mean=round(float(np.mean(d)), 4), by_seed=[round(v, 4) for v in d], ci=[round(float(v), 4) for v in ci],
                                 equal_clusters=round(exact[b]["equal"], 4),
                                 equal_clusters_without_best=without(b, 5),
                                 equal_patients_overall=round(float(np.mean([even[f"real{s}"] - even[f"{b}{s}"] for s in seeds])), 4))
    if arms != ARMS:
        # A cross-model comparison has no real-vs-permutation coupling gate.
        return dict(windows=len(y), clusters=int(n), unit="patient" if target == "tuev" or known else "368-row block",
                    per_class=np.bincount(y).tolist(), runs=runs, mean=mean, pairs=pairs,
                    kappa_mean={a: float(np.mean([kappa(c[f"{a}{s}"].sum(0)) for s in seeds])) for a in arms},
                    delta={b: e["mean"] for b, e in exact.items()})
    # Decided on unrounded values.
    ok = all(e["mean"] >= LEAST and e["least"] > 0 for e in exact.values()) and exact["perm"]["low"] > 0
    equal_ok = all(e["equal"] >= LEAST for e in exact.values())
    return dict(windows=len(y), clusters=int(n), unit="patient" if target == "tuev" or known else "368-row block",
                per_class=np.bincount(y).tolist(), runs=runs, mean=mean, pairs=pairs, passed=bool(ok), equal_clusters_passed=bool(equal_ok))


def own_cohort(out, family):
    """Mean best validation kappa of the training cohort's own task, all classes, per arm."""
    runs = FAMILY[family]
    best = {(d, a): [json.loads((out / "models" / runs["name"](d, a) / f"seed{s}" / "validation_result.json").read_text())["best_val"]
                     for s in runs["seeds"]] for d in SHARED for a in ARMS}
    return {d: {a: float(np.mean(best[d, a])) for a in ARMS} for d in SHARED}


def judge_window(main, own):
    """couplet-window-20261231/plan.md: all three conditions, IIIC -> TUEV only for the first two."""
    checks = dict(gain=main["passed"], equal_clusters=main["equal_clusters_passed"],
                  own_cohort=all(k["real"] - k["off"] >= -.01 for k in own.values()))
    return dict(checks=checks, passed=all(checks.values()))


def report(folders, out, family="recipe"):
    result = {f"{a}->{b}": direction(folders, out, a, b, FAMILY[family]["seeds"]) for a, b in (("tuev", "iiic"), ("iiic", "tuev"))}
    if family == "window":
        # Never fall back to the 368-row blocks: they split patients.
        assert (result["tuev->iiic"]["unit"], result["tuev->iiic"]["clusters"]) == ("patient", 859), "IIIC patient table missing"
        own = own_cohort(out, family)
        result["own_validation"] = {d: {a: round(v, 4) for a, v in k.items()} for d, k in own.items()}
        result.update(judge_window(result["iiic->tuev"], own))
    else:
        result["passed"] = all(r["passed"] for r in result.values())
    (out / "cross-dataset.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    stage, tuev, out, *rest = sys.argv[1:]
    out = Path(out)
    dict(score=score, report=report)[stage](dict(tuev=Path(tuev), iiic=out / "iiic"), out, *rest)
