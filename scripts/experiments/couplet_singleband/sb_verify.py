"""Second computation of the single-band report from row-wise decisions.

Written separately from sb_report.py: kappa from scikit-learn on the rows, equal-patient
kappa from explicit row weights, intervals from weighted row sums. It also adds one
comparison that is not in the plan (M+real minus off) and is labelled post hoc.

    sb_verify.py NAME HELDOUT MINE OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score, confusion_matrix

ARMS = ("off", "M", "Minv", "real", "perm", "M+real", "M+perm", "Minv+real", "Minv+perm")
PAIRS = dict(a=("M+real", "M"), b=("M+real", "M+perm"), c=("Minv+real", "Minv"), d=("Minv+real", "Minv+perm"))
PAIRS.update({f"{a} - {b}": (a, b) for a, b in (("M", "off"), ("Minv", "off"), ("real", "off"), ("real", "perm"),
                                               ("real", "M"), ("real", "Minv"))})
POST_HOC = {"M+real - off": ("M+real", "off")}


def weighted_kappa(y, pred, w, k):
    c = confusion_matrix(y, pred, labels=np.arange(k), sample_weight=w)
    n = c.sum()
    return (np.trace(c) / n - (c.sum(0) @ c.sum(1)) / n ** 2) / (1 - (c.sum(0) @ c.sum(1)) / n ** 2)


def scenario(y, patient, decisions):
    """decisions[arm][seed] is the chosen class of every row."""
    k = int(y.max()) + 1
    patient = np.unique(patient, return_inverse=True)[1].reshape(-1)
    n = patient.max() + 1
    # Within each class every patient who has it weighs the same; class totals are kept.
    w = np.empty(len(y))
    for c in range(k):
        rows = y == c
        per = np.bincount(patient[rows], minlength=n)
        w[rows] = rows.sum() / (per > 0).sum() / per[patient[rows]]
    draws = np.random.default_rng(0).multinomial(n, np.ones(n) / n, size=4000)
    point, equal, boot = {}, {}, {}
    for arm in ARMS:
        point[arm], equal[arm], boot[arm] = [], [], []
        for pred in decisions[arm]:
            point[arm].append(float(cohen_kappa_score(y, pred)))
            equal[arm].append(float(weighted_kappa(y, pred, w, k)))
            # Per-patient counts of each (truth, decision) cell, then one weighted sum per draw.
            cell = np.zeros((n, k * k))
            np.add.at(cell, (patient, y * k + pred), 1)
            t = (draws @ cell).reshape(-1, k, k)
            total = t.sum((1, 2))
            agree = np.einsum("dii->d", t) / total
            chance = np.einsum("di,di->d", t.sum(1), t.sum(2)) / total ** 2
            boot[arm].append((agree - chance) / (1 - chance))
    out = dict(windows=int(len(y)), patients=int(n), kappa={a: float(np.mean(v)) for a, v in point.items()},
               equal_patients={a: float(np.mean(v)) for a, v in equal.items()}, pairs={}, post_hoc={})
    for group, pairs in (("pairs", PAIRS), ("post_hoc", POST_HOC)):
        for key, (a, b) in pairs.items():
            seeds = [p - q for p, q in zip(point[a], point[b])]
            diff = np.mean(np.array(boot[a]) - np.array(boot[b]), axis=0)
            out[group][key] = dict(mean=float(np.mean(seeds)), by_seed=seeds,
                                   ci=np.quantile(diff, [.025, .975]).tolist(),
                                   equal_patients=float(np.mean(equal[a]) - np.mean(equal[b])))
    return out


def gaps(mine, report):
    """Largest absolute difference from sb_report.py over every shared number."""
    worst = 0.
    listed = dict(report["listed"], **report["gates"])
    for key, v in mine["pairs"].items():
        r = listed[key]
        worst = max(worst, abs(v["mean"] - r["mean"]), abs(v["equal_patients"] - r["equal_patients"]),
                    *np.abs(np.subtract(v["by_seed"], r["by_seed"])), *np.abs(np.subtract(v["ci"], r["ci"])))
    for arm in ARMS:
        worst = max(worst, abs(mine["kappa"][arm] - report["mean"][arm]["kappa"]),
                    abs(mine["equal_patients"][arm] - report["mean"][arm]["equal_patients"]))
    return float(worst)


def load(path):
    with np.load(path, allow_pickle=False) as f:
        return dict(f)


if __name__ == "__main__":
    name, heldout, mine, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
    target = "tuev" if name == "iiic" else "iiic"
    # A sixth argument "cross" skips the own-cohort part when its row files live on the other machine.
    result, check, verdict, passed = {}, {}, {}, {}
    if len(sys.argv) < 6:
        base = [load(heldout / f"oof-seed{s}.npz") for s in range(3)]
        pred = {a: [load(mine / f"pred-{a}-seed{s}.npz") for s in range(3)] for a in ARMS[1:]}
        val, folds = load(heldout / "columns-val.npz"), load(heldout / "folds.npz")
        for key, labels, unit, field, mode in (("validation", val["y"], val["unit"], "val", "val"),
                                               ("strict", folds["y"], folds["unit"], "logits", "strict")):
            d = {a: [p[mode].argmax(1) for p in pred[a]] for a in pred}
            d["off"] = [b[field].argmax(1) for b in base]
            result[key] = scenario(labels, unit, d)
        report = json.loads((mine / f"report-own-{name}.json").read_text())
        check = {k: gaps(result[k], report[k]) for k in ("validation", "strict")}
        verdict = {k: report[k]["verdict"] for k in ("validation", "strict")}
        passed = {k: {g: report[k]["gates"][g]["passed"] for g in "abcd"} for k in ("validation", "strict")}
    cross_file = mine / f"cross-{name}-{target}.npz"
    if cross_file.exists():
        data = load(cross_file)
        d = {a: [data[f"{a}{s}"].argmax(1) for s in range(3)] for a in ARMS}
        report = json.loads((mine / f"report-cross-{name}.json").read_text())
        parts = [("cross", np.ones(len(data["y"]), bool), "all")]
        if target == "iiic":
            parts.append(("cross_unmarked", ~data["mark"][:, :3].any(1), "unmarked"))
        for key, keep, theirs in parts:
            result[key] = scenario(data["y"][keep], data["group"][keep], {a: [v[keep] for v in vs] for a, vs in d.items()})
            check[key] = gaps(result[key], report[theirs])
            verdict[key] = report[theirs]["verdict"]
            passed[key] = {g: report[theirs]["gates"][g]["passed"] for g in "abcd"}
        result["cross_parity"] = report["parity"]
    fits = json.loads((mine / f"report-own-{name}.json").read_text())["fits"]
    summary = dict(source=name, plan="experiments/audits/couplet-singleband-20261231/plan.md, commit 40bca13e",
                   verdict=verdict, gates_passed=passed, largest_gap_from_first_computation=check,
                   ridge={a: v["ridge"] for a, v in fits.items()}, scale={a: v["scale"] for a, v in fits.items()},
                   heldout_parity={a: fits[a]["parity"] for a in ("real", "perm")}, scenarios=result)
    with out.open("x") as file:
        json.dump(summary, file, allow_nan=False, indent=1)
    print(json.dumps(dict(verdict=verdict, gaps=check, post_hoc={k: v["post_hoc"] for k, v in result.items()
                                                                 if isinstance(v, dict) and "post_hoc" in v}), indent=1))
