"""TUEV mechanism grid: nested / waveform / transient rows by source, and the same-class swap.

Plan: experiments/audits/mechanism-grid-plan-20261214.md. Subcommands:
  extract  mechanism indicators of every test (window, channel, pair);
  grid     occupancy, PAC share, row-level label information, token readout;
  swap     real / same-class swap / random swap / identity logits;
  merge    one JSON for the audit.
Intervals, blocks and draws are those of source_attribution.py.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mechanism_indicators import PAIR_NAMES, ROWS, assign, indicators  # noqa: E402
from source_attribution import BCKG, CLASSES, SOURCES, Auc, block_draws, interval, sha256, summaries  # noqa: E402

BINS = ROWS + ("uncoupled",)                      # unit bins
WINDOW_ROWS = ROWS + ("mixed", "uncoupled")       # window categories
FOLDS, C_FIXED, MIN_ROW = 5, 0.1, 50
GROUPS = {**{name: (i,) for i, name in enumerate(CLASSES)}, **SOURCES, "all": tuple(range(len(CLASSES)))}


def extract(args) -> None:
    signals = np.load(args.data / "test_signals.npy", mmap_mode="r")
    n, channels, _ = signals.shape
    keys = ("mi", "harmonicity", "rayleigh", "persistence", "broadband", "cycles")
    out = {k: np.empty((n, channels, len(PAIR_NAMES)), np.float32) for k in keys}
    for start in range(0, n, args.chunk):
        x = np.asarray(signals[start:start + args.chunk], np.float64)
        ind = indicators(x.reshape(-1, x.shape[-1]))
        for k in keys:
            out[k][start:start + args.chunk] = ind[k].reshape(len(x), channels, -1)
        if (start // args.chunk) % 20 == 0:
            print(start, flush=True)
    np.savez(args.out, **out)


def safe_interval(point, boot):
    """interval(), or None when the point or every resample is undefined."""
    if not np.isfinite(point) or not np.isfinite(boot).any():
        return None
    return interval(point, boot)


def ratio_interval(num, den, counts, scale=1.0):
    """Point and bootstrap interval of sum(num)/sum(den) from per-block sums."""
    with np.errstate(invalid="ignore", divide="ignore"):
        boot = (counts @ num) / (counts @ den)
        point = num.sum() / den.sum() if den.sum() else np.nan
    return safe_interval(point * scale, boot * scale)


def grid(args) -> None:
    from sklearn.linear_model import LogisticRegression

    frozen = json.loads(args.thresholds.read_text())
    y = np.load(args.data / "test_labels.npy").astype(int)
    ind = dict(np.load(args.indicators))
    feature = np.load(args.features / "test_cross_frequency.npy")[..., :3].astype(np.float64)
    n = len(y)
    block, counts = block_draws(n)
    counts = counts.astype(float)
    blocks = counts.shape[1]
    gate = np.asarray(frozen["gate"])
    row = assign({k: ind[k].astype(np.float64) for k in ("rayleigh", "persistence", "broadband")}, frozen["thresholds"])
    unit_bin = np.where(feature >= gate, row, 4)                       # [N, C, 3]
    onehot = unit_bin[..., None] == np.arange(5)                       # [N, C, 3, bin]
    count_w = onehot.sum(1).astype(float)                              # [N, 3, bin]
    mi_w = (onehot * feature[..., None]).sum(1)                        # [N, 3, bin]
    report = dict(gate=frozen, n={c: int((y == i).sum()) for i, c in enumerate(CLASSES)},
                  mi_check=dict(max_abs_gap=float(np.abs(ind["mi"] - feature).max()),
                                correlation=[float(np.corrcoef(ind["mi"][..., p].ravel(), feature[..., p].ravel())[0, 1])
                                             for p in range(3)]))

    def per_block(values, members):
        """[N, ...] -> [blocks, ...] sums over the windows of the listed classes."""
        keep = np.isin(y, members)
        flat = values[keep].reshape(keep.sum(), -1)
        out = np.zeros((blocks, flat.shape[1]))
        np.add.at(out, block[keep], flat)
        return out.reshape((blocks,) + values.shape[1:])

    pairs = {name: [p] for p, name in enumerate(PAIR_NAMES)}
    pairs["all-pairs"] = [0, 1, 2]
    total_count = {k: per_block(count_w, GROUPS["all"])[:, v].sum(1) for k, v in pairs.items()}      # [blocks, bin]
    total_mi = {k: per_block(mi_w, GROUPS["all"])[:, v].sum(1) for k, v in pairs.items()}
    occupancy, share = {}, {}
    for pair, columns in pairs.items():
        occupancy[pair], share[pair] = {}, {}
        for group, members in GROUPS.items():
            c = per_block(count_w, members)[:, columns].sum(1)         # [blocks, bin]
            m = per_block(mi_w, members)[:, columns].sum(1)
            coupled, everything = c[:, :4].sum(1), c.sum(1)
            entry = dict(units=int(everything.sum()), coupled_units=int(coupled.sum()),
                         coupled_share=ratio_interval(coupled, everything, counts),
                         rows={r: ratio_interval(c[:, b], coupled, counts) for b, r in enumerate(ROWS)},
                         joint={r: ratio_interval(c[:, b], total_count[pair][:, :4].sum(1), counts)
                                for b, r in enumerate(ROWS)})
            order = np.argsort(-c[:, :3].sum(0))
            top = int(order[0])
            gaps = {ROWS[o]: ratio_interval(c[:, top] - c[:, o], coupled, counts) for o in order[1:]}
            entry["top_row"] = ROWS[top]
            entry["top_minus"] = gaps
            entry["dominates"] = bool(all(g is not None and g["ci"][0] > 0 for g in gaps.values()))
            occupancy[pair][group] = entry
            share[pair][group] = dict(
                mi_sum=float(m.sum()),
                of_test_total={b: ratio_interval(m[:, k], total_mi[pair].sum(1), counts) for k, b in enumerate(BINS)},
                within_group={b: ratio_interval(m[:, k], m.sum(1), counts) for k, b in enumerate(BINS)})
    report["occupancy"], report["pac_share"] = occupancy, share
    # Post hoc description (not in the plan): which rule conditions the coupled units meet.
    t = frozen["thresholds"]
    z, s, b = (ind[k].astype(np.float64) for k in ("rayleigh", "persistence", "broadband"))
    states = dict(
        persistence=np.where(s <= t["persistence_brief"], 0, np.where(s >= t["persistence_sustained"], 2, 1)),
        locking=np.where(np.isnan(z), 3, np.where(z <= t["rayleigh_low"], 0, np.where(z >= t["rayleigh_high"], 2, 1))),
        broadband=np.where(b <= t["broadband_low"], 0, np.where(b >= t["broadband_high"], 2, 1)))
    names = dict(persistence=("brief", "intermediate", "sustained"),
                 locking=("not locked", "ambiguous", "locked", "too few cycles"),
                 broadband=("low", "intermediate", "high"))
    conditions = {}
    for p, pair in enumerate(PAIR_NAMES):
        conditions[pair] = {}
        for group, members in GROUPS.items():
            keep = (feature[..., p] >= gate[p]) & np.isin(y, members)[:, None]
            if not keep.any():
                continue
            entry = {k: dict(zip(names[k], (np.bincount(v[..., p][keep], minlength=len(names[k])) / keep.sum()).tolist()))
                     for k, v in states.items()}
            entry["median"] = dict(persistence=float(np.median(s[..., p][keep])), broadband=float(np.median(b[..., p][keep])),
                                   rayleigh=float(np.nanmedian(z[..., p][keep])) if np.isfinite(z[..., p][keep]).any() else None,
                                   slow_cycles=float(np.median(ind["cycles"][..., p][keep])))
            unassigned = keep & (row[..., p] == 3)
            code = states["persistence"][..., p] * 12 + states["locking"][..., p] * 3 + states["broadband"][..., p]
            tally = np.bincount(code[unassigned], minlength=36) / max(unassigned.sum(), 1)
            entry["unassigned_top"] = [dict(persistence=names["persistence"][c // 12], locking=names["locking"][c % 12 // 3],
                                            broadband=names["broadband"][c % 3], share_of_unassigned=float(tally[c]))
                                       for c in np.argsort(-tally)[:4] if tally[c] > 0]
            conditions[pair][group] = entry
    report["rule_conditions_post_hoc"] = conditions
    if args.occupancy_only:
        args.out.write_text(json.dumps(report, indent=1, allow_nan=False))
        return

    # Window rows: the row holding at least half of the MI of the window's coupled channels.
    coupled_mi = mi_w[..., :4]                                         # [N, 3, row]
    total = coupled_mi.sum(-1)
    best = coupled_mi.argmax(-1)
    window_row = np.where(total <= 0, 5, np.where(coupled_mi.max(-1) >= 0.5 * total, best, 4))       # [N, 3]
    fold = (np.arange(n) * FOLDS) // n
    x_all = summaries(feature)
    weights = [c[block] for c in counts]
    targets = {name: (i,) for i, name in enumerate(CLASSES) if i != BCKG}
    targets.update({k: v for k, v in SOURCES.items() if k != "normal"})
    label = {}
    for p, pair in enumerate(PAIR_NAMES):
        label[pair] = dict(window_rows={g: {r: ratio_interval(per_block((window_row[:, p] == k).astype(float), m),
                                                               per_block(np.ones(n), m), counts)
                                            for k, r in enumerate(WINDOW_ROWS)} for g, m in GROUPS.items()}, auc={})
        for name, members in targets.items():
            rows = {}
            for k, r in list(enumerate(WINDOW_ROWS)) + [(-1, "all-windows")]:
                keep = np.isin(y, members + (BCKG,)) & ((window_row[:, p] == k) | (k < 0))
                positive = np.isin(y, members)
                n_pos, n_neg = int((keep & positive).sum()), int((keep & ~positive).sum())
                if min(n_pos, n_neg) < MIN_ROW:
                    rows[r] = dict(n_positive=n_pos, n_bckg=n_neg, reported=False)
                    continue
                score = np.full(n, np.nan)
                for f in range(FOLDS):
                    train, test = keep & (fold != f), keep & (fold == f)
                    if not test.any() or positive[train].all() or not positive[train].any():
                        continue
                    mean, std = x_all[train].mean(0), x_all[train].std(0)
                    std[std < 1e-8] = 1
                    model = LogisticRegression(C=C_FIXED, class_weight="balanced", max_iter=5000)
                    model.fit((x_all[train] - mean) / std, positive[train])
                    score[test] = model.decision_function((x_all[test] - mean) / std)
                scored = keep & np.isfinite(score)
                scorer = Auc(score[scored], positive[scored])
                rows[r] = dict(n_positive=n_pos, n_bckg=n_neg, reported=True, unscored=int((keep & ~scored).sum()),
                               auc=interval(scorer(np.ones(scored.sum())), [scorer(w[scored]) for w in weights]))
                rows[r]["above_chance"] = bool(rows[r]["auc"]["ci"][0] > 0.5)
            label[pair]["auc"][name] = rows
    report["label_information"] = label

    # Optional: tokenizer readout R2 of X001-X003 within each delta-beta window row.
    if args.readout is not None:
        token = {}
        for seed in args.seeds:
            a, b = args.readout / f"rot-s{seed}", args.readout / f"id-s{seed}"
            meta = json.loads((a / "result.json").read_text())
            columns = np.concatenate([np.arange(6 * d, 6 * d + 6) for d in meta["families"]["cross_frequency"][:3]])
            target = np.load(a / "test_targets.npy")[:, columns].astype(np.float64)
            token[f"s{seed}"] = {}
            preds = {arm: np.load(path / "test_predictions.npz")["tokenizer"][:, columns].astype(np.float64)
                     for arm, path in (("rotation", a), ("identity", b))}
            for k, r in enumerate(WINDOW_ROWS):
                m = (window_row[:, 0] == k)[:, None].astype(float)
                stats = {}
                for arm, prediction in preds.items():
                    moments = np.stack([np.broadcast_to(m, target.shape), target * m, target ** 2 * m,
                                        (target - prediction) ** 2 * m], 1)            # [N, 4, outputs]
                    stats[arm] = per_block(moments, GROUPS["all"])                     # [blocks, 4, outputs]

                def r2(t):
                    count, sy, yy, sse = (t[..., q, :] for q in range(4))
                    with np.errstate(invalid="ignore", divide="ignore"):
                        value = np.maximum(0., 1 - sse / np.maximum(yy - sy ** 2 / count, 1e-12))
                    return np.where(count > 1, value, np.nan).mean(-1)
                point = {arm: r2(s.sum(0)) for arm, s in stats.items()}
                boot = {arm: r2(np.einsum("rk,kqo->rqo", counts, s)) for arm, s in stats.items()}
                token[f"s{seed}"][r] = dict(
                    windows=int(m.sum()),
                    rotation=safe_interval(point["rotation"], boot["rotation"]),
                    identity=safe_interval(point["identity"], boot["identity"]),
                    delta=safe_interval(point["rotation"] - point["identity"], boot["rotation"] - boot["identity"]))
        report["token_readout_delta_beta"] = token
    report["inputs"] = {p.name: sha256(p) for p in (args.indicators, args.features / "test_cross_frequency.npy",
                                                    args.data / "test_labels.npy", args.data / "test_signals.npy")}
    args.out.write_text(json.dumps(report, indent=1, allow_nan=False))


def swap(args) -> None:
    y = np.load(args.data / "test_labels.npy").astype(int)
    block, counts = block_draws(len(y))
    weights = [c[block].astype(float) for c in counts]
    ones = np.ones(len(y))
    k = len(CLASSES)
    contrasts = (("real", "same_class"), ("same_class", "shuffled"), ("same_class", "identity"), ("real", "shuffled"))
    report = {}
    for seed in args.seeds:
        folders = dict(real=args.logits / f"rot-s{seed}-real", shuffled=args.logits / f"rot-s{seed}-shuffled",
                       identity=args.logits / f"id-s{seed}-real", same_class=args.swap_logits / f"rot-s{seed}-same_class")
        receipts = {arm: json.loads((f / "result.json").read_text()) for arm, f in folders.items()}
        arms = {arm: np.load(f / "test_logits.npy").astype(np.float64) for arm, f in folders.items()}
        rows_checked = np.load(folders["same_class"] / "order_check_rows.npy")
        gap = float(np.abs(np.load(folders["same_class"] / "order_check_logits.npy") - arms["real"][rows_checked]).max())
        metrics = {}
        for arm, logits in arms.items():
            z = logits - logits.max(1, keepdims=True)
            prob = np.exp(z) / np.exp(z).sum(1, keepdims=True)
            hit = (logits.argmax(1) == y).astype(float)
            onehot_pred = np.eye(k)[logits.argmax(1)]
            scorers = [Auc(prob[:, i], y == i) for i in range(k)]

            def evaluate(w, hit=hit, onehot_pred=onehot_pred, scorers=scorers):
                recall = np.array([np.sum(w * hit * (y == i)) / np.sum(w * (y == i)) if np.sum(w * (y == i)) else np.nan
                                   for i in range(k)])
                auc = np.array([s(w) for s in scorers])
                confusion = np.stack([(w[:, None] * onehot_pred)[y == i].sum(0) for i in range(k)])
                total = confusion.sum()
                expected = (confusion.sum(0) * confusion.sum(1)).sum() / total ** 2
                return recall, auc, (np.trace(confusion) / total - expected) / (1 - expected), np.nanmean(recall)
            point = evaluate(ones)
            boot = [evaluate(w) for w in weights]
            metrics[arm] = dict(point=point, recall=np.array([b[0] for b in boot]), auc=np.array([b[1] for b in boot]),
                                kappa=np.array([b[2] for b in boot]), balanced=np.array([b[3] for b in boot]))
        out = dict(order_check_max_abs_logit_gap=gap, order_check_rows=int(len(rows_checked)), overall={}, classes={},
                   sources={}, checkpoints={arm: receipts[arm]["job"]["checkpoint_sha256"] for arm in receipts},
                   elapsed_sec=receipts["same_class"]["elapsed_sec"], threads=receipts["same_class"]["threads"],
                   logits_sha256=receipts["same_class"]["logits_sha256"],
                   code_sha256=receipts["same_class"]["code_sha256"])
        for arm, m in metrics.items():
            out["overall"][arm] = dict(kappa=interval(m["point"][2], m["kappa"]),
                                       balanced_accuracy=interval(m["point"][3], m["balanced"]))
        for a, b in contrasts:
            out["overall"][f"{a}_minus_{b}"] = dict(
                kappa=interval(metrics[a]["point"][2] - metrics[b]["point"][2], metrics[a]["kappa"] - metrics[b]["kappa"]),
                balanced_accuracy=interval(metrics[a]["point"][3] - metrics[b]["point"][3],
                                           metrics[a]["balanced"] - metrics[b]["balanced"]))
        for name, members in GROUPS.items():
            if name == "all":
                continue
            idx = list(members)
            entry = {}
            for j, metric in enumerate(("recall", "auc")):
                e = {arm: interval(m["point"][j][idx].mean(), m[metric][:, idx].mean(1)) for arm, m in metrics.items()}
                for a, b in contrasts:
                    e[f"{a}_minus_{b}"] = interval((metrics[a]["point"][j][idx] - metrics[b]["point"][j][idx]).mean(),
                                                   (metrics[a][metric][:, idx] - metrics[b][metric][:, idx]).mean(1))
                entry[metric] = e
            (out["sources"] if name in SOURCES else out["classes"])[name] = entry
        report[f"s{seed}"] = out
    seeds = [f"s{s}" for s in args.seeds]
    reading = {}
    for kind in ("classes", "sources"):
        for name in report[seeds[0]][kind]:
            reading[name] = {contrast: {metric: bool(all(report[s][kind][name][metric][contrast]["ci"][0] > 0 for s in seeds))
                                        for metric in ("recall", "auc")}
                             for contrast in ("real_minus_same_class", "same_class_minus_shuffled")}
    report["positive_in_both_seeds"] = reading
    report["kappa_positive_in_both_seeds"] = {
        c: bool(all(report[s]["overall"][c]["kappa"]["ci"][0] > 0 for s in seeds))
        for c in ("real_minus_same_class", "same_class_minus_shuffled")}
    args.out.write_text(json.dumps(report, indent=1, allow_nan=False))


def merge(args) -> None:
    result = dict(plan="experiments/audits/mechanism-grid-plan-20261214.md", classes=list(CLASSES),
                  sources={k: [CLASSES[i] for i in v] for k, v in SOURCES.items()}, rows=list(ROWS),
                  pairs=list(PAIR_NAMES), bootstrap=dict(block=368, resamples=2000, seed=20261213),
                  synthetic=dict(calibration=json.loads(args.synthetic[0].read_text()),
                                 evaluation=json.loads(args.synthetic[1].read_text())),
                  grid=json.loads(args.grid.read_text()),
                  sensitivity_gate_q75=json.loads(args.sensitivity.read_text()),
                  same_class_swap=json.loads(args.swap.read_text()) if args.swap else None,
                  code_sha256={p.name: sha256(p) for p in sorted(Path(__file__).parent.glob("mechanism_*.py"))})
    args.out.write_text(json.dumps(result, indent=1, allow_nan=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("extract")
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--chunk", type=int, default=128)
    p.add_argument("--out", type=Path, required=True)
    p.set_defaults(run=extract)
    p = sub.add_parser("grid")
    for name in ("data", "features", "indicators", "thresholds", "out"):
        p.add_argument(f"--{name}", type=Path, required=True)
    p.add_argument("--readout", type=Path)
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 2])
    p.add_argument("--occupancy-only", action="store_true")
    p.set_defaults(run=grid)
    p = sub.add_parser("swap")
    for name in ("data", "logits", "swap-logits", "out"):
        p.add_argument(f"--{name}", type=Path, required=True)
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 2])
    p.set_defaults(run=swap)
    p = sub.add_parser("merge")
    p.add_argument("--synthetic", type=Path, nargs=2, required=True)
    for name in ("grid", "sensitivity", "out"):
        p.add_argument(f"--{name}", type=Path, required=True)
    p.add_argument("--swap", type=Path)
    p.set_defaults(run=merge)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
