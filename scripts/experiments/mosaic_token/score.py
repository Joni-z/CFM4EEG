"""Complete paired development scoring. Requires 36 first-stage or all 144 NPZ files. No waveform access."""
import argparse
import json
from pathlib import Path

import numpy as np

from data import Tables, require
import protocol as p
from train import check_result

DRAWS, MIN_GAIN = 4000, .05


def probabilities(z):
    ex = np.exp(z - z.max(-1, keepdims=True))
    return ex / ex.sum(-1, keepdims=True)


def collect(out, tables, source, first=False):
    count = 3 if first else 6
    a, b = tables[source], tables[p.OTHER[source]]
    own = np.full((count, 3, a.n, 6), np.nan, dtype="f4")
    cross = np.zeros((count, 3, len(b.shared), 3), dtype="f4")
    for job in p.jobs():
        if job["source"] != source or (first and job["stage"] != 1):
            continue
        arm, seed = p.ARMS.index(job["arm"]), job["seed"]
        with np.load(out / job["filename"]) as z:
            check_result(z, job, tables)
            own[arm, seed, z["rows"]] = z["oof"]
            cross[arm, seed] += probabilities(z["cross"]) / 4
    require(np.isfinite(own).all(), "Incomplete out-of-fold coverage")
    return own.argmax(-1), cross.argmax(-1)


def kappa(c, n):
    # Same flattened patient confusion matrices as coupling_token/score.py.
    c = c.reshape(*c.shape[:-1], n, n)
    t = c.sum((-1, -2))
    pe = (c.sum(-1) * c.sum(-2)).sum(-1) / t**2
    return (np.trace(c, axis1=-2, axis2=-1) / t - pe) / (1 - pe)


def patient_scores(pred, y, g, n, draws=DRAWS):
    """Cohen kappa by arm and seed for windows and equal patients within each class."""
    count = int(g.max() + 1)
    w = np.random.default_rng(0).multinomial(count, np.ones(count) / count, size=draws).astype(float)
    c = np.stack([np.bincount((g * n + y) * n + q, minlength=count * n * n)
                  for q in pred.reshape(-1, len(y))]).reshape(-1, count, n * n).astype(float)
    held = c[0].reshape(count, n, n).sum(2)
    there = (held > 0).astype(float)
    each = c / np.maximum(held, 1).repeat(n, 1)

    def level(e, total, share):
        return kappa(e * (total / np.maximum(share, 1)).repeat(n, -1), n)

    def pack(*values):
        return tuple(x.reshape(len(pred), 3, -1) for x in values)

    window = pack(kappa(c.sum(1), n), kappa(w @ c, n), kappa(c.sum(1, keepdims=True) - c, n))
    equal = pack(level(each.sum(1), held.sum(0), there.sum(0)), level(w @ each, w @ held, w @ there),
                 level(each.sum(1, keepdims=True) - each, held.sum(0) - held, there.sum(0) - there))
    require(all(np.isfinite(x).all() for x in (*window, *equal)), "Undefined kappa")
    return window, equal


def summary(scores, coeff):
    def estimate(x):
        return sum(m * x[p.ARMS.index(key)] for key, m in coeff.items())

    point, boot, loo = map(estimate, scores)
    return dict(mean=float(point.mean()), by_seed=point.ravel().tolist(),
                ci=np.quantile(boot.mean(0), [.025, .975]).tolist(),
                without_best=float(loo.mean(0).min()))


def positive(q):
    return min(q["by_seed"]) > 0 and q["ci"][0] > 0


def classify(pair):
    if all(positive(q) for q in pair):
        return "passed" if min(q["mean"] for q in pair) >= MIN_GAIN else "positive_below_threshold"
    if any(q["ci"][1] < 0 for q in pair):
        return "control_better"
    return "not_confirmed"


def summarize(pred, y, g, n, draws=DRAWS):
    window, equal = patient_scores(pred, y, g, n, draws)

    def contrast(coeff):
        return dict(**summary(window, coeff), equal=summary(equal, coeff))

    stats = {key: contrast({key: 1}) for key in p.ARMS[:len(pred)]}
    if len(pred) == 3:
        comparisons = {ctrl: dict(before=contrast({"real": 1, ctrl: -1})) for ctrl in ("perm", "amp")}
        pair = [v["before"] for v in comparisons.values()]
        return dict(windows=len(y), patients=int(g.max() + 1), arms=stats, comparisons=comparisons,
                    unadjusted=classify(pair), trigger=trigger(pair))
    comparisons = {}
    for ctrl in ("perm", "amp"):
        comparisons[ctrl] = dict(
            before=contrast({"real": 1, ctrl: -1}),
            after=contrast({"real25": 1, ctrl + "25": -1}),
            shrink=contrast({"real": 1, ctrl: -1, "real25": -1, ctrl + "25": 1}),
            over_half=contrast({"real": 1, ctrl: -1, "real25": -2, ctrl + "25": 2}),
            control_gain=contrast({ctrl + "25": 1, ctrl: -1}))
    before, after = (classify([v[k] for v in comparisons.values()]) for k in ("before", "after"))
    covered = (before == "passed" and all(v["after"]["ci"][1] < MIN_GAIN and positive(v["over_half"])
                                          and positive(v["control_gain"]) for v in comparisons.values()))
    return dict(windows=len(y), patients=int(g.max() + 1), arms=stats, comparisons=comparisons,
                real_gain=contrast({"real25": 1, "real": -1}),
                unadjusted=before, adjusted=after, supports_majority=covered)


def trigger(pair):
    """Budget gate only. The scientific verdict also requires every seed positive."""
    return all(q["mean"] >= MIN_GAIN and q["ci"][0] > 0 for q in pair)


def screening(out, tables, draws=DRAWS):
    a, b = tables["tuev"], tables["iiic"]
    own, cross = collect(out, tables, "tuev", first=True)
    cells = {"tuev": summarize(own, a.y[:a.n], a.unit, 6, draws),
             "tuev->iiic": summarize(cross, b.target_y, b.target_unit, 3, draws)}
    proceed = any(v["trigger"] for v in cells.values())
    decision = ("满足第二步启动条件。正式判定还须逐种子为正。" if proceed else
                "这种 token 在 TUEV 上没有可供解释的耦合增益。仅限当前门槛和 TUEV 训练，不能外推到 IIIC 训练。")
    return dict(cells=cells, proceed=proceed, decision=decision)


def require_trigger(out, tables):
    # Always re-evaluate authenticated first-stage outputs, never trust a hand-edited gate file.
    gate = screening(out, tables)
    require(gate["proceed"], "Stage 1 did not trigger stage 2")
    return gate


def report(out, tables, draws=DRAWS):
    result = {}
    for name in p.DATA:
        a, b = tables[name], tables[p.OTHER[name]]
        own, cross = collect(out, tables, name)
        result[name] = summarize(own, a.y[:a.n], a.unit, 6, draws)
        result[f"{name}->{b.name}"] = summarize(cross, b.target_y, b.target_unit, 3, draws)
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--stage", type=int, choices=(1, 2), required=True)
    args = ap.parse_args()
    tables = {name: Tables(args.root, name) for name in p.DATA}
    if args.stage == 1:
        results = screening(args.out, tables)
        filename = "stage1.json"
        print(results["decision"])
    else:
        require_trigger(args.out, tables)
        results = report(args.out, tables)
        filename = "summary.json"
        for cell, v in results.items():
            print(cell, v["adjusted"], v["supports_majority"])
    text = json.dumps(results, indent=2, allow_nan=False)
    with (args.out / filename).open("x") as f:
        f.write(text + "\n")
