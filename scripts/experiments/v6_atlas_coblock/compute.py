"""Post hoc resampling of TUEV S1 probes. No refit or alteration of primary outputs."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score

SEED = 20261215
NBOOT = 10000
BLOCK = 368
PRIMARY = "64b73f33ec6019a008c4cabccc58d45aac02ae004545a4c9c72f92940974f82d"


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def summarize(scores):
    draws = scores[1:]
    valid = draws[np.isfinite(draws)]
    require(np.isfinite(scores[0]) and len(valid) >= .9 * NBOOT, "Insufficient support")
    return dict(value=float(scores[0]), ci=np.quantile(valid, [.025, .975]).tolist(),
                discarded=int(len(draws) - len(valid)))


def kappa(y, pred, weights, blocks, draws):
    """Each resampling draw is a weighted sum of original block confusion matrices."""
    table = np.zeros((draws.shape[1], 6, 6))
    np.add.at(table, (blocks, y, pred), weights)
    cm = (draws @ table.reshape(len(table), 36)).reshape(-1, 6, 6)
    n = cm.sum(axis=(1, 2))
    expected = (cm.sum(1) * cm.sum(2)).sum(1) / n
    return (cm.trace(axis1=1, axis2=2) - expected) / (n - expected)


def medians(mi, keep, group, first, blocks, weights, draws):
    """Pool the mass of labels belonging to each stratum at each exact MI value."""
    total = np.bincount(group[keep], weights=weights[keep], minlength=len(first))
    idx = np.flatnonzero(total)
    idx = idx[np.argsort(mi[first[idx]])]
    mass, grp = total[idx], blocks[first[idx]]
    values = mi[first[idx]]
    result = np.empty(len(draws))
    for start in range(0, len(draws), 128):
        rows = draws[start:start+128, grp] * mass
        cumul = np.cumsum(rows, 1)
        # Count exact half-mass ties at the lower median despite summation roundoff.
        chosen = (cumul >= cumul[:, -1:] * .5 - 1e-10).argmax(1)
        result[start:start+128] = np.where(cumul[:, -1] > 0, values[chosen], np.nan)
    return result


def direct_median(mi, mask, weight):
    idx = np.flatnonzero(mask & (weight > 0))
    order = idx[np.argsort(mi[idx])]
    cumulative = np.cumsum(weight[order], dtype=np.longdouble)
    return mi[order[np.searchsorted(cumulative, cumulative[-1] * .5 - 1e-12)]]


def run(data, fit):
    raw_report = fit / "report.json"
    require(digest(raw_report) == PRIMARY, "Frozen primary receipt mismatch")
    r = json.loads(raw_report.read_text())
    source = r["inputs"]["splits"]["test"]["source_sha256"]
    paths = [data / "test_signals.npy", data / "test_labels.npy", fit / "mi.npy", fit / "weights.npy"]
    for path in paths:
        require(digest(path) == source[path.name], path.name)
    require(digest(fit / "predictions.npz") == r["prediction_sha256"], "Prediction mismatch")
    signals = np.load(paths[0], mmap_mode="r")
    y = np.load(paths[1]).reshape(-1)
    mi = np.load(paths[2])[:, 0].astype(float)
    predictions = np.load(fit / "predictions.npz")
    hashes = [hashlib.sha256(row.tobytes(order="C")).hexdigest() for row in signals]
    _, first, group, counts = np.unique(hashes, return_index=True, return_inverse=True, return_counts=True)
    group = group.reshape(-1)
    firstrows = first[group]
    conflict = np.unique(group[y != y[firstrows]])
    raw_block = firstrows // BLOCK
    block_id, blocks = np.unique(raw_block, return_inverse=True)
    blocks = blocks.reshape(-1)
    changed = int(np.count_nonzero(raw_block != np.arange(len(y)) // BLOCK))
    k = len(block_id)
    provenance = [len(y), len(first), len(conflict), int(counts[conflict].sum()), changed, k]
    require(provenance == [29421, 3243, 144, 2156, 11890, 77], f"Mismatch against bridge {provenance}")
    for values in (mi, predictions["F"], predictions["F+P"]):
        np.testing.assert_array_equal(values, values[firstrows])
    per_copy = 1.0 / counts[group]
    np.testing.assert_array_equal(per_copy, np.load(paths[3]))
    rng = np.random.default_rng(SEED)
    samples = rng.multinomial(k, np.full(k, 1 / k), size=NBOOT)
    draws = np.vstack([np.ones(k), samples])
    output = dict(design="Exploratory post hoc TUEV S1 first-occurrence co-block check",
                  seed=SEED, draws=NBOOT, block=BLOCK, occupied=k,
                  rows=len(y), distinct=len(first), conflicts=len(conflict),
                  rows_with_conflicts=int(counts[conflict].sum()), reassigned=changed,
                  primary_report_sha256=PRIMARY, prediction_sha256=r["prediction_sha256"],
                  code_sha256=digest(Path(__file__)), draw_sha256=hashlib.sha256(samples.tobytes()).hexdigest())
    pd, bg = np.isin(y, [1, 2]), y == 5
    support = {}
    for key, keep in (("periodic", pd), ("background", bg)):
        support[key] = dict(annotations=int(keep.sum()), distinct=int(np.unique(group[keep]).size),
                            occupied=int(np.unique(blocks[keep]).size), inverse_mass=per_copy[keep].sum())
    output["support"] = support
    checks = []
    for key, weights in (("annotation", np.ones(len(y))), ("waveform", per_copy)):
        scores = {}
        for arm in ("F", "F+P"):
            s = kappa(y, predictions[arm], weights, blocks, draws)
            old = (r["test"]["scores"][arm]["value"] if key == "annotation"
                   else r["sensitivity"]["equal_waveform"]["scores"][arm])
            checks.append(abs(s[0] - old))
            scores[arm] = s
        numerator = medians(mi, pd, group, first, blocks, weights, draws)
        denominator = medians(mi, bg, group, first, blocks, weights, draws)
        ratio = numerator / denominator
        if key == "annotation":
            checks.append(abs(ratio[0] - r["mi"]["delta-beta"]["classes"]["periodic"]["ratio"]["value"]))
        for i in np.linspace(0, NBOOT, 21, dtype=int):
            w = weights * draws[i, blocks]
            for arm in scores:
                check = cohen_kappa_score(y, predictions[arm], sample_weight=w)
                checks.append(abs(scores[arm][i] - check))
            checks.append(abs(ratio[i] - direct_median(mi, pd, w) / direct_median(mi, bg, w)))
        output[key] = dict(scores={a: summarize(s) for a, s in scores.items()},
                           increment=summarize(scores["F+P"] - scores["F"]),
                           periodic_over_background=summarize(ratio))
    require(np.isfinite(checks).all() and max(checks) < 1e-11, f"Replay failed {max(checks)}")
    output["verification"] = dict(comparisons=len(checks), max_abs_error=float(max(checks)))
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path, help="Accepted TUEV cache directory")
    parser.add_argument("fit", type=Path, help="Original S1 results/tuev directory")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = run(args.data, args.fit)
    with args.output.open("x") as fp:
        json.dump(result, fp, allow_nan=False, indent=2)
        fp.write("\n")
    print(result)
