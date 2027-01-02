"""Independent aggregate replay from private OOF logits. Only print counts and worst errors."""
from pathlib import Path
import hashlib
import json

import numpy as np
from sklearn.metrics import cohen_kappa_score

from prepare import guard

ROOT = Path.cwd().parent
ROOTS = {"tuev":"heldout-20261231/tuev", "iiic":"heldout-20261231/iiic-patient"}
PATIENTS = {"tuev":"cross-20261230/tuev", "iiic":"iiic-patients-20261231"}
errors = []


def check(actual, expected):
    diff = np.max(np.abs(np.asarray(actual) - np.asarray(expected)))
    if not np.isfinite(diff) or diff > 1e-7:
        raise ValueError(f"replay error {diff}")
    errors.append(float(diff))


def compare(block, x):
    keep = np.isfinite(x[1:])
    assert int(keep.sum()) == block["valid"]
    check([block["point"],block["lo"],block["hi"]], np.r_[x[0], np.percentile(x[1:][keep], [2.5,97.5])])


def repeat(dataset, result):
    with np.load(ROOT / ROOTS[dataset] / "folds.npz") as f:
        y, fold = f["y"].astype(int), f["outer"]
    patient = np.load(ROOT / PATIENTS[dataset] / "train_patient.npy").ravel()
    unique, g = np.unique(patient, return_inverse=True)
    n = len(unique)
    assert n == result["audit"]["patients"]
    draws = np.random.default_rng(0).multinomial(n, [1/n]*n, size=4000)
    w = np.r_[np.ones((1, n)), draws]
    losses = {}
    guesses = {}
    for i in range(4):
        where = np.flatnonzero(fold==i)
        with np.load(f"{dataset}_fold{i}.npz") as raw:
            for arm, logits, cal in zip(raw["arms"], raw["logits"], raw["calibrators"]):
                if i == 0:
                    losses[arm] = np.full((len(y), 2), np.nan)
                    guesses[arm] = np.full(len(y), -1)
                guesses[arm][where] = np.argmax(logits, axis=1)
                for j, z in enumerate([logits * np.exp(cal[0]) + cal[1:], logits]):
                    # No centering across classes here. The probabilities must agree.
                    right = z[np.arange(len(z)), y[where]]
                    losses[arm][where, j] = (np.logaddexp.reduce(z, axis=1) - right) * 1000/np.log(2.)
    keys = sorted(losses)
    assert all(np.isfinite(losses[k]).all() and min(guesses[k]) >= 0 for k in keys)
    # Compute per-class losses by averaging over reweighted patients for each class separately.
    combined = np.column_stack([losses[k] for k in keys])
    class_means = []
    for cls in range(6):
        at = y == cls
        totals = np.zeros((n, combined.shape[1]))
        np.add.at(totals, g[at], combined[at])
        counts = np.bincount(g[at], minlength=n)
        class_means.append((w @ totals) / (w @ counts)[:, None])
    for scope, label in zip(("overall","lateralized","generalized"), (None, 2, 1 if dataset=="tuev" else 3)):
        block = result[scope]
        data = np.mean(class_means, axis=0) if label is None else class_means[label]
        loss = {a:data[:, 2*i] for i,a in enumerate(keys)}
        gold = y if label is None else y == label
        for i, a in enumerate(keys):
            raw = block["loss_mbit_and_kappa"][a]
            compare(raw["mbit"], loss[a])
            compare(raw["raw_mbit"], data[:, 2*i+1])
            guess = guesses[a] if label is None else guesses[a]==label
            check(raw["kappa"]["point"], cohen_kappa_score(gold, guess))
            # Direct window weights for the first bootstrap replicate as a sanity check.
            assert np.isfinite(cohen_kappa_score(gold, guess, sample_weight=draws[0][g]))
        shape0 = loss["W/off"] - loss["WS/off"]
        compare(block["shape"]["on_W"]["mbit"], shape0)
        compare(block["shape"]["vs_shuffled"]["mbit"], loss["WSp/off"] - loss["WS/off"])
        for rel, measures in block["relations"].items():
            def gain(base):
                return loss[f"{base}/{rel}_perm"] - loss[f"{base}/{rel}"]
            for b in ("M", "W", "WS", "WSp"):
                compare(measures["specific"][b]["mbit"], gain(b))
                compare(measures["total"][b]["mbit"], loss[b+"/off"] - loss[f"{b}/{rel}"])
            s1 = loss[f"W/{rel}"] - loss[f"WS/{rel}"]
            compare(measures["S_on_W_plus_real"]["mbit"], s1)
            compare(measures["S_gain_reduction"]["mbit"], shape0 - s1)
            ratios = measures["fraction_of_W_mbit"]
            for b in ("W", "WSp"):
                drop = gain(b) - gain("WS")
                compare(measures["drop_"+b]["mbit"], drop)
                if np.percentile(gain("W")[1:], 2.5) > 0:
                    compare(ratios[b+"_to_WS"], drop / gain("W"))
                else:
                    assert ratios is None
        # Independently recompute every paired bootstrap kappa from pooled agreement and marginals.
        options = range(6) if label is None else [False, True]
        def pool(v):
            return np.bincount(g, weights=v.astype(float), minlength=n)
        row = w @ np.column_stack([pool(gold==v) for v in options])
        nobs = row.sum(axis=1)
        kappas = {}
        for a in keys:
            guess = guesses[a] if label is None else guesses[a]==label
            col = w @ np.column_stack([pool(guess==v) for v in options])
            pexp = (col*row).sum(1) / nobs**2
            pobs = (w @ pool(gold==guess)) / nobs
            kappas[a] = (pobs-pexp)/(1-pexp)
            compare(block["loss_mbit_and_kappa"][a]["kappa"], kappas[a])
        for rel, measures in block["relations"].items():
            tr = kappas["WS/"+rel]
            spec = tr - kappas["WS/"+rel+"_perm"]
            total = tr - kappas["WS/off"]
            compare(measures["specific"]["WS"]["kappa"], spec)
            compare(measures["total"]["WS"]["kappa"], total)
            assert measures["practical_WS"] == bool(min(spec[0], total[0]) >= .05 and np.percentile(spec[1:],2.5)>0)
    print(dataset, len(y), "OOF windows", len(keys), "arms", flush=True)


if __name__ == "__main__":
    guard()
    with open("results.json") as f:
        results = json.load(f)
    for file, expected in results["source"].items():
        assert hashlib.sha256(Path(file).read_bytes()).hexdigest() == expected
    for name in ROOTS:
        repeat(name, results[name])
    print(len(errors), "comparisons verified, maximum absolute difference", max(errors), flush=True)
    guard()
