"""Paired patient bootstrap, with explicit marginal and conditional comparisons."""
import platform
from pathlib import Path
import numpy as np
import scipy
from scipy.special import log_softmax

import probe
from prepare import guard, reopen, require, sha, write_json
from probe import ARMS, BASES, COUPLING, K, calibrated, target

CLASSES = {"iiic": "Other Seizure LPD GPD LRDA GRDA".split(),
           "tuev": "SPSW GPED PLED EYEM ARTF BCKG".split()}
TARGETS = {"iiic": (2, 3), "tuev": (2, 1)}
DRAWS = 4000
MEASURES = ("mbit", "raw_mbit", "kappa")
SCOPE = ("overall", "lateralized", "generalized")


def interval(values):
    point, boot = values[0], values[1:]
    keep = boot[np.isfinite(boot)]
    require(np.isfinite(point) and len(keep) > 0, "undefined interval")
    lo, hi = np.quantile(keep, [.025, .975])
    return {"point": float(point), "lo": float(lo), "hi": float(hi), "valid": len(keep)}


def divide(x, y):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(y != 0, x / y, np.nan)


def score_draws(y, g, pred, losses, draws, targets):
    """Per draw, shape [3 scopes, 3 metrics]. A positive score difference is better."""
    people = draws.shape[1]
    code = g * K + y
    conf = np.bincount(code*K + pred, minlength=people*K*K).reshape(people, K*K)
    sums = np.column_stack([np.bincount(code, weights=q, minlength=people*K).reshape(people, K) for q in losses])
    totals = draws @ np.column_stack([conf, sums])
    matrix = totals[:, :K*K].reshape(-1, K, K)
    true = matrix.sum(2)
    guess = matrix.sum(1)
    n = true.sum(1)
    diag = matrix.diagonal(axis1=1, axis2=2)
    correct, chance = diag.sum(1) * n, np.sum(true * guess, 1)
    kappa = divide(correct - chance, n**2 - chance)
    class_scores = -divide(totals[:, K*K:].reshape(-1, 2, K), true[:, None, :])
    overall = np.column_stack((class_scores.mean(2), kappa))
    out = [overall]
    for j in targets:
        # Binary kappa after collapsing both the argmax and gold label.
        pos, called, hit = true[:, j], guess[:, j], diag[:, j]
        num = 2 * (n * hit - pos * called)
        den = n * (pos + called) - 2 * pos * called
        out.append(np.column_stack((class_scores[:, :, j], divide(num, den))))
    return np.stack(out, axis=1)


def stats(a):
    return {key: interval(a[:, k]) for k, key in enumerate(MEASURES)}


def comparisons(a):
    """a: raw scores with first row the point estimate, others bootstrap replicates."""
    def gain(base, rel):
        return a[base + "/" + rel] - a[base + "/" + rel + "_perm"]
    s0 = a["WS/off"] - a["W/off"]
    shape = {"on_W":stats(s0), "vs_shuffled":stats(a["WS/off"] - a["WSp/off"])}
    results = {}
    for rel in COUPLING:
        effect = {b:gain(b, rel) for b in BASES}
        total = {b:a[b + "/" + rel] - a[b + "/off"] for b in BASES}
        drop = effect["W"] - effect["WS"]
        drop_control = effect["WSp"] - effect["WS"]
        reverse = a["WS/" + rel] - a["W/" + rel]
        rev_drop = s0 - reverse
        require(np.allclose(rev_drop, total["W"] - total["WS"], equal_nan=True), "direction check")
        key = {b:stats(effect[b]) for b in BASES}
        reference = key["W"]["mbit"]
        ratios = None
        if reference["lo"] > 0:
            ratios = {"W_to_WS":interval(divide(drop[:, 0], effect["W"][:, 0])),
                      "WSp_to_WS":interval(divide(drop_control[:, 0], effect["W"][:, 0]))}
        practical = (effect["WS"][0, 2] >= .05 and total["WS"][0, 2] >= .05
                     and key["WS"]["kappa"]["lo"] > 0.)
        results[rel] = {
            "specific":key, "total":{b:stats(total[b]) for b in BASES},
            "drop_W":stats(drop), "drop_WSp":stats(drop_control),
            "fraction_of_W_mbit":ratios, "S_on_W_plus_real":stats(reverse),
            "S_gain_reduction":stats(rev_drop), "practical_WS":bool(practical)}
    # The sign of information is flipped back here so absolute values are losses.
    absolute = {k:stats(v * np.array([-1, -1, 1])) for k, v in a.items()}
    return {"loss_mbit_and_kappa":absolute, "shape":shape, "relations":results}


def load_scores(d, y, folds):
    logits = np.empty((len(ARMS), len(y), K), dtype="f8")
    losses = np.empty((len(ARMS), 2, len(y)), dtype="f8")
    covered = np.zeros(len(y), dtype=int)
    diagnostics = []
    for h, (_, _, ids) in enumerate(folds):
        covered[ids] += 1
        with np.load(target(d, h), allow_pickle=False) as f:
            require(tuple(f["arms"]) == ARMS and str(f["source"]) == sha(probe.__file__), "probe artifact")
            z, cs = f["logits"], f["calibrators"]
            require(z.shape == (28, len(ids), 6) and cs.shape == (28, 7), "prediction shape")
            require(np.isfinite(z).all() and np.isfinite(cs).all(), "incomplete fold")
            require(max(f["max_gradient"]) < 1.e-5, "optimizer tolerance")
            logits[:, ids, :] = z
            for i, (v, c) in enumerate(zip(z, cs)):
                for j, scores in enumerate((calibrated(v, c), v)):
                    losses[i, j, ids] = -log_softmax(scores, axis=1)[np.arange(len(ids)), y[ids]] * 1000 / np.log(2)
            diagnostics.append(dict(fold=h, fits=len(z), iterations_range=[int(min(f["iterations"])), int(max(f["iterations"]))],
                                    max_gradient=float(max(f["max_gradient"])),
                                    calibration_scale_range=[float(np.exp(cs[:, 0].min())), float(np.exp(cs[:, 0].max()))]))
    require(np.all(covered == 1) and np.isfinite(losses).all(), "OOF coverage")
    return logits.argmax(-1), losses, diagnostics


def process(d):
    _, y, g, folds, audit = reopen(d)
    pred, loss, diagnostics = load_scores(d, y, folds)
    n = int(g.max() + 1)
    draws = np.random.default_rng(0).multinomial(n, np.full(n, 1/n), size=DRAWS)
    draws = np.vstack([np.ones(n), draws])
    points = {arm:score_draws(y, g, pred[i], loss[i], draws, TARGETS[d]) for i, arm in enumerate(ARMS)}
    out = {"audit":audit, "diagnostics":diagnostics, "class_names":CLASSES[d], "labels":list(TARGETS[d])}
    for j, key in enumerate(SCOPE):
        out[key] = comparisons({name:val[:, j, :] for name, val in points.items()})
    print(d, "scored", len(y), "windows,", n, "patients", flush=True)
    return out


def main():
    guard()
    results = {"design":{"split":"training patients only", "outer_folds":4, "inner_calibration":0,
                         "classes":6, "C":probe.C, "draws":DRAWS, "seed":0, "confidence":.95,
                         "interval":"pointwise paired percentile bootstrap, patients, fixed predictions",
                         "mbit":"1000 * decrease in calibrated log loss (base 2); equal-class average overall, true-class mean by target",
                         "raw_mbit":"same, without calibration", "kappa":"uncalibrated argmax; all windows for one-vs-rest",
                         "fraction":"paired decrease / W specific mbit if W lower endpoint > 0, null otherwise",
                         "practical":"WS total and specific delta kappa >= 0.05 and specific lower endpoint > 0",
                         "arm_widths":{arm:len(probe.columns(*arm.split('/')))-1 for arm in ARMS},
                         "WS":"W plus slow cycle shape and harmonic locking", "WSp":"W plus row-shuffled S"},
               "runtime":{"python":platform.python_version(), "numpy":np.__version__, "scipy":scipy.__version__,
                          "device":"cpu", "nice":10}, "source":{k:sha(k) for k in
                          ("plan.md","shape_features.py","prepare.py","probe.py","score.py","selftest.py","test_probe.py")}}
    for d in ("tuev", "iiic"):
        results[d] = process(d)
    write_json(Path("results.json"), results)
    guard()


if __name__ == "__main__":
    main()
