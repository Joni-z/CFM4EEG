"""Post hoc TUEV persistence / paired classification audit, per v6-bridge-plan.md.

Typical invocation from the repository root (CPU, NumPy only):
    python3 scripts/experiments/v6_bridge.py --out /tmp/bridge.json

Use --maintenance PATH for an alternative parent of the historical caches.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

if __package__:
    from . import v6_bridge_inputs as inputs
else:
    import v6_bridge_inputs as inputs

DRAWS, RNG = 10_000, 20261215
FOCAL = ("GPED", "PLED")


def interval(point, boot, focal=False):
    boot = boot[np.isfinite(boot)]
    result = dict(estimate=float(point) if np.isfinite(point) else None, valid=len(boot))
    for name, alpha in ([("ci95", .05), ("ci98_75", .0125)] if focal else [("ci95", .05)]):
        result[name] = (np.quantile(boot, [alpha / 2, 1 - alpha / 2]).tolist()
                        if len(boot) and np.isfinite(point) else None)
    return result


def resampled_totals(rows, block, draws):
    """First row is the full sample. All subsequent rows are joint block draws."""
    sums = np.zeros((draws.shape[1], rows.shape[1]), float)
    np.add.at(sums, block, rows)
    return np.vstack((sums.sum(0), draws @ sums))


def weighted_percentiles(values, weights):
    """Left-continuous empirical quantiles of the specified weighted distribution."""
    order = values.argsort()
    cdf = np.cumsum(weights[order])
    indices = cdf.searchsorted(cdf[-1] * np.array([.1, .25, .5, .75, .9]))
    return values[order[indices]].tolist()


def group_stats(arrays, selected, weights, block, draws):
    """Paired outcome changes on original rows. Probe scaling fixed globally."""
    group = arrays["group"][selected]
    b, w = block[selected], weights[selected]
    report = dict(rows=len(w), waveforms=len(np.unique(group)), blocks=len(np.unique(b)),
                  weight_sum=float(w.sum()))
    if not len(w):
        return report
    rot = arrays["rot"][selected]
    identity = arrays["identity"][selected]
    d = rot - identity
    rows = np.column_stack([w, d * 100, arrays["probe"][selected]])
    # The denominator already contains the requested annotation weights.
    rows[:, 1:] *= w[:, None]
    totals = resampled_totals(rows, b, draws)
    with np.errstate(divide="ignore", invalid="ignore"):
        estimates = totals[:, 1:] / totals[:, :1]
    for j, seed in enumerate(inputs.SEEDS):
        delta = estimates[:, j]
        error = estimates[:, j + len(inputs.SEEDS)]
        report[f"s{seed}"] = dict(
            rotation_correct=float(np.average(rot[:, j], weights=w)),
            identity_correct=float(np.average(identity[:, j], weights=w)),
            rotation_only_rows=int((d[:, j] == 1).sum()),
            identity_only_rows=int((d[:, j] == -1).sum()),
            discordant_waveforms=len(np.unique(group[d[:, j] != 0])),
            delta_pp=interval(delta[0], delta[1:]),
            pac_error_reduction=interval(error[0], error[1:]))
    return report


def slope_draws(design, outcome, weights, block, draws):
    """Paired slopes for both seeds by block sums of X'WX and X'WY.

    Scale all columns except the intercept before testing numerical rank, then
    return coefficients on the original persistence scale. Rank-deficient
    resamples (including those missing the class) remain NaN.
    """
    p = design.shape[1]
    scale = design.std(axis=0)
    scale[scale == 0] = 1
    x = design / scale
    xy = np.column_stack([x, outcome])
    cross = x[:, :, None] * xy[:, None, :] * weights[:, None, None]
    moments = resampled_totals(cross.reshape(len(x), -1), block, draws).reshape(
        len(draws) + 1, p, xy.shape[1])
    gram, rhs = moments[:, :, :p], moments[:, :, p:]
    eigen = np.linalg.eigvalsh(gram)
    full = eigen[:, 0] > 1.e-12 * eigen[:, -1]
    result = np.full((len(gram), outcome.shape[1]), np.nan)
    if full.any():
        result[full] = np.linalg.solve(gram[full], rhs[full])[:, 1, :] / scale[1]
    return result


def slope_report(arrays, selected, weights, block, draws, name, coupled):
    p = arrays["persistence"][selected]
    c = np.column_stack((arrays["power"][selected], arrays["cycles"][selected]))
    w, b = weights[selected], block[selected]
    delta = 100 * (arrays["rot"][selected] - arrays["identity"][selected])
    # Center continuous regressors to limit condition numbers. Centering is
    # unchanged across draws and never affects the slope with an intercept.
    c -= np.average(c, axis=0, weights=w)
    x = np.column_stack((np.ones(len(p)), (p - np.average(p, weights=w)) / 4, c))
    cov = np.column_stack((np.ones(len(p)), c))
    root = np.sqrt(w)
    coef = np.linalg.lstsq(cov * root[:, None], p * root, rcond=None)[0]
    residual = float(np.sqrt(np.average((p - cov @ coef) ** 2, weights=w)))
    report = dict(persistence_q10_25_50_75_90=weighted_percentiles(p, w),
                  residual_persistence_sd=residual)
    adj = slope_draws(x, delta, w, b, draws)
    raw = slope_draws(x[:, :2], delta, w, b, draws)
    for j, seed in enumerate(inputs.SEEDS):
        key = f"s{seed}"
        slope = interval(adj[0, j], adj[1:, j], name in FOCAL)
        failures = []
        for reason, ok in [
            ("rank deficient", slope["estimate"] is not None),
            ("<40 waveforms", coupled["waveforms"] >= 40),
            ("<10 blocks", coupled["blocks"] >= 10),
            ("<10 discordant waveforms", coupled[key]["discordant_waveforms"] >= 10),
            ("residual SD <0.5", residual >= .5),
            ("<95% valid draws", slope["valid"] >= .95 * len(draws)),
        ]:
            if not ok:
                failures.append(reason)
        report[key] = dict(adjusted=slope, unadjusted=interval(raw[0, j], raw[1:, j]),
                           support_failures=failures)
    return report


def verdict(reports):
    """Require primary and sensitivity intervals to agree in both seeds."""
    directions = []
    for weight, key in (("annotation", "ci98_75"), ("waveform", "ci95")):
        for seed in inputs.SEEDS:
            result = reports[weight]["slope"][f"s{seed}"]
            bounds = result["adjusted"][key]
            if result["support_failures"] or bounds is None:
                return "unresolved"
            directions.append(1 if bounds[0] > 0 else -1 if bounds[1] < 0 else 0)
    if all(d == 1 for d in directions):
        return "positive"
    if all(d == -1 for d in directions):
        return "negative"
    return "unresolved"


def summarize(arrays):
    original, block = np.unique(arrays["block"], return_inverse=True)
    k = len(original)
    draws = np.random.default_rng(RNG).multinomial(k, np.full(k, 1 / k), size=DRAWS).astype(float)
    p = arrays["persistence"]
    bins = dict(all=np.ones(len(p), bool), coupled=np.isfinite(p), uncoupled=~np.isfinite(p),
                brief=p <= 6, intermediate=(p > 6) & (p < 10), sustained=p >= 10)
    weights = dict(annotation=np.ones(len(p)), waveform=1. / arrays["count"][arrays["group"]])
    results = {}
    for c, name in enumerate(inputs.CLASSES):
        same_class = arrays["y"] == c
        reports = {}
        for title, w in weights.items():
            entries = {key: group_stats(arrays, same_class & mask, w, block, draws)
                       for key, mask in bins.items()}
            entries["slope"] = slope_report(arrays, same_class & bins["coupled"], w, block,
                                            draws, name, entries["coupled"])
            reports[title] = entries
        if name in FOCAL:
            reports["decision"] = verdict(reports)
        results[name] = reports
    verdicts = {results[name]["decision"] for name in FOCAL}
    return dict(
        protocol="exploratory post hoc, shared16 TUEV test, two-axis, seeds 0 and 2",
        estimand="Difference in correct prediction (rotation minus identity), percentage points "
                 "per four effective patches within true class on windows with >=1 gated channel",
        adjusted_for="Intercept, F001-F005 channel means and median slow cycles on gated channels",
        probe="Difference in squared error (identity minus rotation) divided by each target's "
              "full test variance and averaged over 18 X001-X003 tokenizer summary targets. "
              "Stratum means are not stratum R2 changes.",
        bootstrap=dict(rng=RNG, draws=DRAWS, block_rows=inputs.BLOCK, blocks=k,
                       group="All copies assigned to first occurrence, resample nonempty blocks",
                       intervals="Percentile of finite draws. 98.75% for four focal adjusted "
                                 "contrasts. 95% descriptive or sensitivity."),
        classes=results, overall_pattern=(verdicts.pop() if len(verdicts) == 1 else "unresolved"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--maintenance", type=Path,
                        default=inputs.AUDIT.parents[1] / ".local/workspace/maintenance")
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    provenance, arrays = inputs.load_inputs(args.maintenance)
    provenance.update(code={path.name: inputs.sha(path) for path in
                            (Path(__file__), Path(inputs.__file__), Path(inputs.mi.__file__))},
                      python=sys.version.split()[0], numpy=np.__version__)
    result = summarize(arrays)
    result["provenance"] = provenance
    content = json.dumps(result, allow_nan=False, ensure_ascii=False, indent=1)
    with args.out.open("x", encoding="utf-8") as f:
        f.write(content + "\n")
    print(args.out, inputs.sha(args.out))


if __name__ == "__main__":
    main()
