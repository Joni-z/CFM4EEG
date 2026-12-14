"""Gate G1, step 2: does the repetition descriptor add information to the frozen embedding?

Plan: experiments/audits/morphology-operators-plan-20261215.md. Reads the file
written by morphology_g1_extract.py. Logistic readouts are fitted on the train
sample and scored on the validation split; the test split is not involved.

Readout: features standardized with the train sample's mean and spread;
multinomial logistic regression, class-balanced weights; the L2 strength C is
taken from {0.01, 0.1, 1, 10} by macro one-vs-rest AUC on the last fifth of the
train sample (fitted on the first four fifths), then refitted on the whole
sample. The same procedure for every feature set.

Intervals: paired block bootstrap over contiguous validation windows (blocks of
368, 2,000 resamples, the same rows for every feature set), percentile 95%.
The processed arrays carry no recording identifier, so blocks are contiguous.

Pass rule: mean over the target classes of AUC(embedding + descriptor) minus
AUC(embedding + scrambled descriptor) is above 0 with an interval excluding 0.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import rankdata
from sklearn.linear_model import LogisticRegression

SEED, RESAMPLES, BLOCK = 20261215, 2000, 368
GRID = (0.01, 0.1, 1.0, 10.0)
DATASETS = {
    "tuev": dict(classes=["SPSW", "GPED", "PLED", "EYEM", "ARTF", "BCKG"], target=[1, 2]),
    "iiic": dict(classes=["Other", "SZ", "LPD", "GPD", "LRDA", "GRDA"], target=[2, 3]),
}
SETS = {
    "embedding": ["embedding"],
    "embedding+descriptor": ["embedding", "rep"],
    "embedding+scrambled": ["embedding", "rep_scrambled"],
    "embedding+modulus": ["embedding", "rep_modulus"],
    "embedding+power": ["embedding", "power"],
    "descriptor": ["rep"],
    "scrambled": ["rep_scrambled"],
    "modulus": ["rep_modulus"],
    "power": ["power"],
}
PAIRS = [("embedding+descriptor", "embedding+scrambled"), ("embedding+descriptor", "embedding"),
         ("embedding+descriptor", "embedding+modulus"), ("embedding+scrambled", "embedding"),
         ("embedding+modulus", "embedding"), ("embedding+power", "embedding"),
         ("descriptor", "scrambled"), ("descriptor", "modulus")]


def auc(positive, score):
    ranks = rankdata(score)
    n_pos = positive.sum()
    if n_pos == 0 or n_pos == len(score):
        return np.nan
    return (ranks[positive].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * (len(score) - n_pos))


def class_aucs(y, prob):
    return np.array([auc(y == k, prob[:, k]) for k in range(prob.shape[1])])


def fit_predict(x_train, y_train, x_val):
    mean, spread = x_train.mean(axis=0), x_train.std(axis=0)
    spread = np.where(spread < 1e-8, 1.0, spread)
    x_train, x_val = (x_train - mean) / spread, (x_val - mean) / spread
    cut = int(0.8 * len(y_train))
    scores = {}
    for c in GRID:
        model = LogisticRegression(C=c, class_weight="balanced", max_iter=1000).fit(x_train[:cut], y_train[:cut])
        held = class_aucs(y_train[cut:], model.predict_proba(x_train[cut:]))
        scores[c] = float(np.nanmean(held))                      # a class absent from the held part is skipped
    best = max(GRID, key=lambda c: (scores[c], -c))
    model = LogisticRegression(C=best, class_weight="balanced", max_iter=1000).fit(x_train, y_train)
    return model.predict_proba(x_val), best, scores


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--dataset", choices=sorted(DATASETS), required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    data = np.load(args.features)
    spec = DATASETS[args.dataset]
    y_train, y_val = data["train_labels"], data["val_labels"]
    prob, chosen = {}, {}
    for name, parts in SETS.items():
        x_train = np.concatenate([data[f"train_{p}"] for p in parts], axis=1).astype(np.float64)
        x_val = np.concatenate([data[f"val_{p}"] for p in parts], axis=1).astype(np.float64)
        prob[name], best, scores = fit_predict(x_train, y_train, x_val)
        chosen[name] = dict(C=best, selection_macro_auc=scores, features=int(x_train.shape[1]))
        print(name, chosen[name], flush=True)

    def quantities(rows):
        y = y_val[rows]
        a = {name: class_aucs(y, p[rows]) for name, p in prob.items()}
        out = {}
        for name, v in a.items():
            out[f"{name}|macro"] = v.mean()
            out[f"{name}|target"] = v[spec["target"]].mean()
            for k, c in enumerate(spec["classes"]):
                out[f"{name}|{c}"] = v[k]
        for hi, lo in PAIRS:
            d = a[hi] - a[lo]
            out[f"{hi} - {lo}|macro"] = d.mean()
            out[f"{hi} - {lo}|target"] = d[spec["target"]].mean()
            for k, c in enumerate(spec["classes"]):
                out[f"{hi} - {lo}|{c}"] = d[k]
        return out

    n = len(y_val)
    point = quantities(np.arange(n))
    blocks = [np.arange(s, min(s + BLOCK, n)) for s in range(0, n, BLOCK)]
    rng = np.random.default_rng(SEED)
    draws, discarded = [], 0
    for _ in range(RESAMPLES):
        rows = np.concatenate([blocks[i] for i in rng.integers(len(blocks), size=len(blocks))])
        if len(np.unique(y_val[rows])) < len(spec["classes"]):
            discarded += 1
            continue
        draws.append(quantities(rows))
    result = {k: dict(value=float(v), low=float(np.quantile([d[k] for d in draws], 0.025)),
                      high=float(np.quantile([d[k] for d in draws], 0.975))) for k, v in point.items()}
    rule = result["embedding+descriptor - embedding+scrambled|target"]
    out = dict(dataset=args.dataset, features=str(args.features), classes=spec["classes"],
               target_classes=[spec["classes"][k] for k in spec["target"]],
               train_windows=int(len(y_train)), val_windows=int(n), blocks=len(blocks), block=BLOCK,
               resamples=RESAMPLES, discarded_resamples=discarded, seed=SEED, readout=chosen,
               pass_rule=dict(quantity="embedding+descriptor - embedding+scrambled|target", **rule,
                              passed=bool(rule["value"] > 0 and rule["low"] > 0)),
               quantities=result)
    args.out.write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    print(json.dumps(out["pass_rule"], indent=1))
    for k in ("embedding|macro", "embedding+descriptor|macro", "embedding+scrambled|macro", "descriptor|macro",
              "scrambled|macro", "power|macro", "embedding|target", "embedding+descriptor|target"):
        print(k, {a: round(b, 4) for a, b in result[k].items()})


if __name__ == "__main__":
    main()
