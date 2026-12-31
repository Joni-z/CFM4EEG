"""Apply couplet-singleband-20261231/plan.md to saved class scores.

    sb_report.py own NAME HELDOUT MINE      own validation and strict out-of-fold, six classes
    sb_report.py cross SOURCE MINE          transfer to the other cohort, three classes

Window kappa per seed, paired differences, 4,000 patient draws with seed 0 shared by all
arms and seeds, unrounded gates. The draws match heldout/metrics.py and L14.
"""
import argparse
import json
from pathlib import Path

import numpy as np

SEEDS, DRAWS, LEAST = (0, 1, 2), 4000, .05
ALL = ("off", "M", "Minv", "real", "perm", "M+real", "M+perm", "Minv+real", "Minv+perm")
# The second pair of each base also needs a positive interval.
GATES = dict(a=("M+real", "M", False), b=("M+real", "M+perm", True),
             c=("Minv+real", "Minv", False), d=("Minv+real", "Minv+perm", True))
LISTED = (("M", "off"), ("Minv", "off"), ("real", "off"), ("real", "perm"), ("real", "M"), ("real", "Minv"))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def load(path):
    with np.load(path, allow_pickle=False) as file:
        return dict(file)


def kappa(c):
    c = np.asarray(c, dtype=float)
    total = c.sum((-1, -2))
    observed = np.trace(c, axis1=-2, axis2=-1) / total
    expected = (c.sum(-1) * c.sum(-2)).sum(-1) / total ** 2
    require((expected < 1).all(), "undefined kappa")
    return (observed - expected) / (1 - expected)


def evaluate(y, group, scores):
    """scores[arm] is one array of class scores per seed, rows aligned with y and group."""
    require(set(scores) == set(ALL) and all(len(v) == len(SEEDS) for v in scores.values()), "arms or seeds")
    group = np.unique(group, return_inverse=True)[1].reshape(-1)
    n, classes = int(group.max()) + 1, int(y.max()) + 1
    require(len(group) == len(y) and np.array_equal(np.unique(y), np.arange(classes)), "labels")
    weights = np.random.default_rng(0).multinomial(n, np.ones(n) / n, size=DRAWS).astype(float)
    runs, boot = {}, {}
    for arm in ALL:
        runs[arm], draws = [], []
        for z in scores[arm]:
            require(z.shape == (len(y), classes) and np.isfinite(z).all(), "bad scores")
            cm = np.zeros((n, classes, classes))
            np.add.at(cm, (group, y, z.argmax(1)), 1.)
            ordinary = cm.sum(0)
            draws.append(kappa((weights @ cm.reshape(n, -1)).reshape(-1, classes, classes)))
            total, held = ordinary.sum(1), cm.sum(2)
            within = (cm / held.clip(min=1)[:, :, None]).sum(0) * (total / (held > 0).sum(0))[:, None]
            recall = ordinary.diagonal() / total
            runs[arm].append(dict(kappa=float(kappa(ordinary)), equal_patients=float(kappa(within)),
                                  balanced_acc=float(recall.mean()), recall=recall.tolist()))
        boot[arm] = np.array(draws)

    def pair(a, b):
        by_seed = [p["kappa"] - q["kappa"] for p, q in zip(runs[a], runs[b])]
        equal = [p["equal_patients"] - q["equal_patients"] for p, q in zip(runs[a], runs[b])]
        ci = np.quantile((boot[a] - boot[b]).mean(0), [.025, .975])
        return dict(mean=float(np.mean(by_seed)), by_seed=by_seed, ci=ci.tolist(),
                    equal_patients=float(np.mean(equal)))

    gates = {}
    for key, (a, b, interval) in GATES.items():
        p = pair(a, b)
        p["passed"] = bool(p["mean"] >= LEAST and min(p["by_seed"]) > 0 and (p["ci"][0] > 0 or not interval))
        p["interval_above_zero"] = bool(p["ci"][0] > 0)
        gates[key] = dict(pair=f"{a} - {b}", **p)
    if all(g["passed"] for g in gates.values()):
        verdict = "coupling"
    elif all(g["mean"] > 0 and g["ci"][0] > 0 for g in gates.values()):
        verdict = "present but small"
    else:
        verdict = "no evidence"
    mean = {arm: {k: np.mean([r[k] for r in runs[arm]], axis=0).tolist() for k in runs[arm][0]} for arm in ALL}
    return dict(windows=len(y), patients=n, counts=np.bincount(y).tolist(), verdict=verdict, gates=gates,
                listed={f"{a} - {b}": pair(a, b) for a, b in LISTED}, mean=mean, runs=runs)


def own(name, heldout, mine):
    f = load(heldout / "folds.npz")
    val = load(heldout / "columns-val.npz")
    base = [load(heldout / f"oof-seed{s}.npz") for s in SEEDS]
    z = dict(val=dict(off=[b["val"] for b in base]), strict=dict(off=[b["logits"] for b in base]))
    fits = {}
    for arm in ALL[1:]:
        pred = [load(mine / f"pred-{arm}-seed{s}.npz") for s in SEEDS]
        for mode in z:
            z[mode][arm] = [p[mode] for p in pred]
        logs = [json.loads((mine / f"fit-{arm}-seed{s}.json").read_text()) for s in SEEDS]
        fits[arm] = dict(ridge=[v["val"]["ridge"] for v in logs], scale=[v["val"]["scale"] for v in logs],
                         parity=[v.get("parity") for v in logs])
    require(all(np.array_equal(b["val_y"], val["y"]) and np.array_equal(b["y"], f["y"]) for b in base), "labels")
    return dict(source=name, fits=fits, validation=evaluate(val["y"], val["unit"], z["val"]),
                strict=evaluate(f["y"], f["unit"], z["strict"]))


def cross(source, mine):
    target = "tuev" if source == "iiic" else "iiic"
    data = load(mine / f"cross-{source}-{target}.npz")
    z = {arm: [data[f"{arm}{s}"] for s in SEEDS] for arm in ALL}
    result = dict(source=source, target=target, parity=json.loads((mine / f"cross-{source}-{target}.json").read_text()),
                  all=evaluate(data["y"], data["group"], z))
    if target == "iiic":
        # Scoring only: drop windows with a substituted or flat lead. Nothing is refitted.
        keep = ~data["mark"][:, :3].any(1)
        result["unmarked"] = evaluate(data["y"][keep], data["group"][keep], {a: [v[keep] for v in vs] for a, vs in z.items()})
        result["marked_windows"] = int((~keep).sum())
    return result


def table(title, r):
    lines = [f"### {title}", "", f"{r['windows']} windows, {r['patients']} patients. Verdict: **{r['verdict']}**.", "",
             "| | comparison | mean | by seed | 95% interval | equal patients | passed |", "|---|---|---:|---|---|---:|---|"]
    rows = [(k, g["pair"], g, "yes" if g["passed"] else "no") for k, g in r["gates"].items()]
    rows += [("", k, g, "") for k, g in r["listed"].items()]
    for key, name, g, ok in rows:
        seeds = ", ".join(f"{v:+.4f}" for v in g["by_seed"])
        lines.append(f"| {key} | {name} | {g['mean']:+.4f} | {seeds} | [{g['ci'][0]:+.4f}, {g['ci'][1]:+.4f}] | "
                     f"{g['equal_patients']:+.4f} | {ok} |")
    lines += ["", "| arm | kappa | equal patients | balanced accuracy |", "|---|---:|---:|---:|"]
    lines += [f"| {a} | {m['kappa']:.4f} | {m['equal_patients']:.4f} | {m['balanced_acc']:.4f} |" for a, m in r["mean"].items()]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("own", "cross"))
    ap.add_argument("name", choices=("tuev", "iiic"))
    ap.add_argument("folders", type=Path, nargs="+")
    args = ap.parse_args()
    if args.stage == "own":
        heldout, mine = args.folders
        result = own(args.name, heldout, mine)
        text = table(f"{args.name}, own validation", result["validation"]) + "\n" + \
            table(f"{args.name}, training patients out of fold", result["strict"])
    else:
        mine, = args.folders
        result = cross(args.name, mine)
        text = table(f"{result['source']} to {result['target']}", result["all"])
        if "unmarked" in result:
            text += "\n" + table(f"{result['source']} to {result['target']}, unmarked windows", result["unmarked"])
    stem = f"report-{args.stage}-{args.name}"
    with (mine / f"{stem}.json").open("x") as file:
        json.dump(result, file, allow_nan=False, indent=1)
    with (mine / f"{stem}.md").open("x") as file:
        file.write(text)
    print(text)
