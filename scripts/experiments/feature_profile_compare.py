"""Paired block-bootstrap comparison of two feature-profile readouts.

Both readouts must share the same test targets. Test windows are split into
contiguous blocks; each resample draws blocks with replacement and applies the
same draw to both models. R2 per summary is clipped at zero before averaging
the six summaries of a descriptor, as in the readout itself.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

H2_MARGIN = 0.02
PAC = (0, 1, 2)
AAC = (3, 4)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def block_stats(target, prediction, block):
    starts = np.arange(0, len(target), block)
    stats = []
    for start in starts:
        y, p = target[start:start + block].astype(np.float64), prediction[start:start + block].astype(np.float64)
        stats.append(np.stack([np.full(y.shape[1], len(y)), y.sum(0), (y * y).sum(0),
                               ((y - p) ** 2).sum(0)]))
    return np.stack(stats)  # [blocks, 4, outputs]


def grouped_r2(totals):
    """totals [..., 4, outputs] -> clipped grouped R2 [..., descriptors]."""
    n, sy, yy, sse = (totals[..., i, :] for i in range(4))
    variance = np.maximum(yy - sy ** 2 / n, 1e-12)
    r2 = np.maximum(0., 1 - sse / variance)
    return r2.reshape(*r2.shape[:-1], -1, 6).mean(-1)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--a", type=Path, required=True, help="treatment readout (rotation)")
    parser.add_argument("--b", type=Path, required=True, help="reference readout (identity)")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--block", type=int, default=368)
    parser.add_argument("--n-boot", type=int, default=2000)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    meta = {k: json.loads((p / "result.json").read_text()) for k, p in (("a", args.a), ("b", args.b))}
    if sha256(args.a / "test_targets.npy") != sha256(args.b / "test_targets.npy"):
        raise ValueError("Readouts use different test targets")
    target = np.load(args.a / "test_targets.npy")
    names, families = meta["a"]["descriptors"], meta["a"]["families"]
    cross = families["cross_frequency"]
    groups = {"PAC (X001-X003)": [cross[i] for i in PAC], "AAC (X004-X005)": [cross[i] for i in AAC],
              **{f: idx for f, idx in families.items() if f != "cross_frequency"}}
    rng = np.random.default_rng(20261213)
    report = dict(block=args.block, n_boot=args.n_boot, margin=H2_MARGIN,
                  a=str(args.a), b=str(args.b), scopes={})
    for scope in ("tokenizer", "encoder_peak"):
        pa = np.load(args.a / "test_predictions.npz")[scope]
        pb = np.load(args.b / "test_predictions.npz")[scope]
        sa, sb = block_stats(target, pa, args.block), block_stats(target, pb, args.block)
        counts = rng.multinomial(len(sa), np.full(len(sa), 1 / len(sa)), size=args.n_boot)
        boot_a = grouped_r2(np.einsum("rk,kso->rso", counts, sa))
        boot_b = grouped_r2(np.einsum("rk,kso->rso", counts, sb))
        point_a, point_b = grouped_r2(sa.sum(0)), grouped_r2(sb.sum(0))
        rows = {}
        for group, idx in groups.items():
            delta = boot_a[:, idx].mean(1) - boot_b[:, idx].mean(1)
            rows[group] = dict(a=float(point_a[idx].mean()), b=float(point_b[idx].mean()),
                               delta=float(point_a[idx].mean() - point_b[idx].mean()),
                               ci=[float(np.quantile(delta, .025)), float(np.quantile(delta, .975))])
        per_descriptor = {}
        for d, name in enumerate(names):
            delta = boot_a[:, d] - boot_b[:, d]
            per_descriptor[name] = dict(a=float(point_a[d]), b=float(point_b[d]),
                                        delta=float(point_a[d] - point_b[d]),
                                        ci=[float(np.quantile(delta, .025)), float(np.quantile(delta, .975))])
        h2 = {f: rows[f]["ci"][0] > -H2_MARGIN for f in families if f != "cross_frequency"}
        report["scopes"][scope] = dict(groups=rows, descriptors=per_descriptor,
                                       H1_pac_lower_bound_above_zero=rows["PAC (X001-X003)"]["ci"][0] > 0,
                                       H2_noninferior=h2)
    (args.out / "compare.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    lines = [f"# {args.a.name} vs {args.b.name}", ""]
    for scope, value in report["scopes"].items():
        lines += [f"## {scope}", "", "| Group | A R² | B R² | ΔR² | 95% CI |", "|---|---:|---:|---:|---|"]
        for group, row in value["groups"].items():
            lines.append(f"| {group} | {row['a']:.3f} | {row['b']:.3f} | {row['delta']:+.3f} | "
                         f"[{row['ci'][0]:+.3f}, {row['ci'][1]:+.3f}] |")
        lines += ["", f"H1: {value['H1_pac_lower_bound_above_zero']}. H2: {value['H2_noninferior']}", ""]
    (args.out / "compare.md").write_text("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
