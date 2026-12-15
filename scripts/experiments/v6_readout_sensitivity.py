"""Reweight paired, frozen TUEV readout and classification with copies kept together."""
import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import cohen_kappa_score, r2_score

if __package__:
    from . import v6_bridge_inputs as bi
else:
    import v6_bridge_inputs as bi

PLAN = "bec192bba3499f18b24ccaa2c2469bdf8afa6ecbc321b6c788ad23f4b398fdce"
DRAWS = 10000
RNG = 20261215


def traces(y, label, targets, pred, weights, blocks, counts):
    """Accumulate paired sufficient statistics once, then evaluate all block draws."""
    q = targets.shape[1]
    centered = targets - targets.mean(axis=0)
    rows = np.column_stack((np.ones(len(y)), centered, centered**2,
                            (pred - targets)**2, np.eye(6)[y], np.eye(6)[label], y == label))
    sums = np.zeros((counts.shape[1], rows.shape[1]))
    np.add.at(sums, blocks, rows * weights[:, None])
    means = counts @ sums
    means /= means[:, :1].copy()
    t, second, mse = np.split(means[:, 1:1 + 3*q], 3, axis=1)
    var = second - t*t
    observed = means[:, -1]
    expected = np.sum(means[:, -13:-7] * means[:, -7:-1], axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        r2 = np.maximum(0., 1. - mse / var).mean(axis=1)
        r2[(var <= 0).any(axis=1)] = np.nan
        kappa = (observed - expected) / (1 - expected)
    return np.column_stack((r2, kappa))


def verify(scores, y, label, targets, pred, weights, blocks, counts):
    """Use direct, row-weighted sklearn computations for the point and 10 fixed draws."""
    errors = []
    for row in np.linspace(0, len(counts) - 1, min(len(counts), 11), dtype=int):
        w = weights * counts[row, blocks]
        rs = r2_score(targets, pred, multioutput="raw_values", sample_weight=w)
        k = cohen_kappa_score(y, label, sample_weight=w)
        errors.append(np.abs(scores[row] - [np.maximum(0., rs).mean(), k]).max())
    bi.require(np.max(errors) < 1e-10, "row-wise check failed")
    return float(np.max(errors))


def summary(rot, identity):
    out = {}
    for i, metric in enumerate(("clipped_pac_r2", "kappa")):
        vals = np.column_stack((rot[:, i], identity[:, i], rot[:, i] - identity[:, i]))
        valid = vals[np.isfinite(vals).all(axis=1)]
        bi.require(np.isfinite(vals[0]).all() and len(valid) > 1, "missing estimate")
        out[metric] = {"invalid_draws": int(len(vals) - len(valid))}
        for j, arm in enumerate(("rotation", "identity", "difference")):
            out[metric][arm] = dict(value=float(vals[0, j]),
                                    ci95=np.quantile(valid[1:, j], [.025, .975]).tolist())
    return out


def compute(maintenance):
    bi.require(bi.sha(bi.AUDIT / "v6-readout-sensitivity-plan.md") == PLAN, "changed plan")
    receipts, a = bi.load_inputs(maintenance)
    root = maintenance / "op-source-attribution-20261213"
    block_names, blocks = np.unique(a["block"], return_inverse=True)
    k = len(block_names)
    bi.require(k == 77, "block count")
    draws = np.random.default_rng(RNG).multinomial(k, np.full(k, 1 / k), size=DRAWS)
    counts = np.vstack((np.ones(k), draws))
    weights = dict(annotation=np.ones(bi.N), waveform=1. / a["count"][a["group"]])
    scores = {name: {} for name in weights}
    checks = {}
    for tag in bi.RECORDS:
        folder = root / "readout" / tag
        metadata = bi.read(folder / "result.json")
        cols = np.concatenate([6 * j + np.arange(6)
                               for j in metadata["families"]["cross_frequency"][:3]])
        targets = np.load(folder / "test_targets.npy", mmap_mode="r")[:, cols].astype(float)
        logits = root / "logits" / f"{tag}-real" / "test_logits.npy"
        bi.require(bi.sha(logits) == receipts["models"][tag]["logits_sha256"] and
                   bi.sha(folder / "test_predictions.npz") == receipts["models"][tag]["probe_sha256"]
                   and bi.sha(folder / "test_targets.npy") == receipts["test_targets_sha256"],
                   f"prediction identity {tag}")
        label = np.load(logits).argmax(1)
        with np.load(folder / "test_predictions.npz") as cache:
            pred = cache["tokenizer"][:, cols].astype(float)
        for name, w in weights.items():
            args = a["y"], label, targets, pred, w, blocks, counts
            scores[name][tag] = traces(*args)
            checks[f"{tag}_{name}"] = verify(scores[name][tag], *args)
        ref = receipts["probe_replay"][tag[-2:]]
        key = "rotation_clipped_r2" if tag.startswith("rot") else "identity_clipped_r2"
        expected = [ref[key], receipts["models"][tag]["kappa"]]
        bi.require(np.allclose(scores["annotation"][tag][0], expected, atol=1e-10, rtol=0),
                   f"failed original score replay {tag}")
    report = dict(plan_sha256=PLAN, script_sha256=bi.sha(Path(__file__)),
                  loader_sha256=bi.sha(Path(bi.__file__)), inputs=receipts,
                  draws=DRAWS, seed=RNG, max_abs_errors=checks)
    for name, v in scores.items():
        report[name] = {f"s{s}": summary(v[f"rot-s{s}"], v[f"id-s{s}"]) for s in bi.SEEDS}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--maintenance", type=Path, default=Path(".local/workspace/maintenance"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    result = compute(args.maintenance)
    with args.out.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(args.out, bi.sha(args.out))
