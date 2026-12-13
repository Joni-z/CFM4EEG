"""TUEV source attribution: PAC in the signal, in the tokens and in use, per class.

Plan: experiments/audits/source-attribution-plan-20261213.md. Three
subcommands write one JSON each; `merge` joins them. Every interval is a
percentile interval from one block bootstrap over contiguous test windows whose
draws are shared by all statistics.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

CLASSES = ("SPSW", "GPED", "PLED", "EYEM", "ARTF", "BCKG")
SOURCES = {"pathological": (0, 1, 2), "non-brain": (3, 4), "normal": (5,)}
BCKG = 5
PAIRS = ("delta-beta", "theta-gamma", "alpha-gamma")
BLOCK, N_BOOT, SEED, MIN_N = 368, 2000, 20261213, 300
C_GRID = (0.001, 0.01, 0.1, 1.0)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def block_draws(n: int) -> tuple[np.ndarray, np.ndarray]:
    """Block index per window and resampled block counts [N_BOOT, blocks]."""
    block = np.arange(n) // BLOCK
    blocks = block.max() + 1
    counts = np.random.default_rng(SEED).multinomial(blocks, np.full(blocks, 1 / blocks), size=N_BOOT)
    return block, counts


def interval(point, boot) -> dict:
    boot = np.asarray(boot, float)
    kept = boot[np.isfinite(boot)]
    return dict(value=float(point), ci=[float(np.quantile(kept, .025)), float(np.quantile(kept, .975))],
                discarded=int(len(boot) - len(kept)))


def summaries(x: np.ndarray) -> np.ndarray:
    """[N, channel, feature] -> [N, feature * 6]: mean, SD, min, max, median, IQR."""
    q75, q25 = np.percentile(x, [75, 25], axis=1)
    s = np.stack([x.mean(1), x.std(1), x.min(1), x.max(1), np.median(x, 1), q75 - q25], -1)
    return s.reshape(len(x), -1).astype(np.float64)


def weighted_median(sorted_values, weights) -> float:
    total = weights.sum()
    if total == 0:
        return np.nan
    return float(sorted_values[np.searchsorted(np.cumsum(weights), total / 2)])


class Auc:
    """ROC AUC under window weights, with ties counted as one half."""
    def __init__(self, score, positive):
        order = np.argsort(score, kind="stable")
        s = score[order]
        self.order, self.positive = order, positive[order]
        self.group = np.cumsum(np.r_[True, s[1:] != s[:-1]]) - 1

    def __call__(self, weights) -> float:
        w = weights[self.order]
        wp, wn = w * self.positive, w * ~self.positive
        if wp.sum() == 0 or wn.sum() == 0:
            return np.nan
        gp, gn = np.bincount(self.group, wp), np.bincount(self.group, wn)
        return float((gp * (np.cumsum(gn) - gn + 0.5 * gn)).sum() / (wp.sum() * wn.sum()))


def signal(args) -> None:
    from sklearn.linear_model import LogisticRegression

    labels = {s: np.load(args.data / f"{s}_labels.npy").astype(int) for s in ("train", "val", "test")}
    pac_raw = {s: np.load(args.features / f"{s}_cross_frequency.npy")[..., :3] for s in labels}
    inputs = {"pac": {s: summaries(pac_raw[s]) for s in labels},
              "frequency": {s: summaries(np.load(args.features / f"{s}_frequency.npy")) for s in labels}}
    inputs["both"] = {s: np.concatenate([inputs["pac"][s], inputs["frequency"][s]], 1) for s in labels}
    for value in inputs.values():
        mean, std = value["train"].mean(0), value["train"].std(0)
        std[std < 1e-8] = 1
        for s in labels:
            value[s] = (value[s] - mean) / std
    y = labels["test"]
    block, counts = block_draws(len(y))
    ones = np.ones(len(y))
    report = dict(n_test={c: int((y == i).sum()) for i, c in enumerate(CLASSES)},
                  n_train={c: int((labels["train"] == i).sum()) for i, c in enumerate(CLASSES)},
                  strength={}, auc={})
    # Strength: class median of the channel-mean Tort MI over the BCKG median.
    mi = pac_raw["test"].mean(1).astype(np.float64)
    for p, pair in enumerate(PAIRS):
        order = np.argsort(mi[:, p])
        v, lab, blk = mi[order, p], y[order], block[order]
        rows = {}
        for i, name in enumerate(CLASSES):
            if i == BCKG:
                continue

            def ratio(w):
                return weighted_median(v[lab == i], w[lab == i]) / weighted_median(v[lab == BCKG], w[lab == BCKG])
            rows[name] = dict(class_median=weighted_median(v[lab == i], ones[lab == i]),
                              bckg_median=weighted_median(v[lab == BCKG], ones[lab == BCKG]),
                              ratio=interval(ratio(ones), [ratio(c[blk].astype(float)) for c in counts]))
        report["strength"][pair] = rows
    # Label information: one-vs-BCKG AUC from PAC, frequency, and both.
    targets = {name: (i,) for i, name in enumerate(CLASSES) if i != BCKG}
    targets.update({k: v for k, v in SOURCES.items() if k != "normal"})
    for name, members in targets.items():
        keep = {s: np.isin(labels[s], members + (BCKG,)) for s in labels}
        positive = {s: np.isin(labels[s][keep[s]], members) for s in labels}
        scorers, chosen = {}, {}
        for key, value in inputs.items():
            best = None
            for c in C_GRID:
                model = LogisticRegression(C=c, class_weight="balanced", max_iter=5000)
                model.fit(value["train"][keep["train"]], positive["train"])
                val = Auc(model.decision_function(value["val"][keep["val"]]), positive["val"])(np.ones(keep["val"].sum()))
                if best is None or val > best[0]:
                    best = (val, c, model)
            chosen[key] = dict(C=best[1], validation_auc=float(best[0]))
            scorers[key] = Auc(best[2].decision_function(value["test"][keep["test"]]), positive["test"])
        w_keep = [c[block][keep["test"]].astype(float) for c in counts]
        one = np.ones(keep["test"].sum())
        boot = {k: np.array([scorers[k](w) for w in w_keep]) for k in scorers}
        point = {k: scorers[k](one) for k in scorers}
        report["auc"][name] = dict(n_positive_test=int(positive["test"].sum()), selection=chosen,
                                   pac=interval(point["pac"], boot["pac"]),
                                   frequency=interval(point["frequency"], boot["frequency"]),
                                   both=interval(point["both"], boot["both"]),
                                   increment=interval(point["both"] - point["frequency"],
                                                      boot["both"] - boot["frequency"]))
    report["inputs"] = {p.name: sha256(p) for p in sorted(args.features.glob("*_cross_frequency.npy"))
                        + sorted(args.features.glob("*_frequency.npy")) + sorted(args.data.glob("*_labels.npy"))}
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False))


def token(args) -> None:
    y = np.load(args.data / "test_labels.npy").astype(int)
    block, counts = block_draws(len(y))
    blocks = counts.shape[1]
    report = {}
    for seed in args.seeds:
        a, b = args.readout / f"rot-s{seed}", args.readout / f"id-s{seed}"
        if sha256(a / "test_targets.npy") != sha256(b / "test_targets.npy"):
            raise ValueError("Readouts use different test targets")
        meta = json.loads((a / "result.json").read_text())
        pac = meta["families"]["cross_frequency"][:3]
        columns = np.concatenate([np.arange(6 * d, 6 * d + 6) for d in pac])
        target = np.load(a / "test_targets.npy")[:, columns].astype(np.float64)
        if len(target) != len(y):
            raise ValueError("Targets and labels differ in length")
        report[f"s{seed}"] = {}
        for scope in ("tokenizer", "encoder_peak"):
            rows = {}
            stats = {}
            for arm, path in (("rotation", a), ("identity", b)):
                prediction = np.load(path / "test_predictions.npz")[scope][:, columns].astype(np.float64)
                error = (target - prediction) ** 2
                per_class = []
                for i in range(len(CLASSES)):
                    m = (y == i)[:, None]
                    moments = np.stack([np.broadcast_to(m, target.shape).astype(float), target * m,
                                        target ** 2 * m, error * m])      # [4, N, outputs]
                    per_block = np.stack([np.bincount(block, moments[k, :, o], blocks)
                                          for k in range(4) for o in range(target.shape[1])])
                    per_class.append(per_block.reshape(4, target.shape[1], blocks))
                stats[arm] = np.stack(per_class)                         # [class, 4, outputs, blocks]

            def r2(totals):
                n, sy, yy, sse = (totals[..., k, :] for k in range(4))
                with np.errstate(invalid="ignore", divide="ignore"):
                    value = np.maximum(0., 1 - sse / np.maximum(yy - sy ** 2 / n, 1e-12))
                value = np.where(n > 1, value, np.nan)
                return value.mean(-1)                                     # 3 descriptors x 6 summaries

            point = {arm: r2(stats[arm].sum(-1)) for arm in stats}
            boot = {arm: r2(np.einsum("rk,csok->rcso", counts, stats[arm])) for arm in stats}
            for i, name in enumerate(CLASSES):
                n = int((y == i).sum())
                rows[name] = dict(n=n, unstable=n < MIN_N,
                                  rotation=interval(point["rotation"][i], boot["rotation"][:, i]),
                                  identity=interval(point["identity"][i], boot["identity"][:, i]),
                                  delta=interval(point["rotation"][i] - point["identity"][i],
                                                 boot["rotation"][:, i] - boot["identity"][:, i]))
            for source, members in SOURCES.items():
                idx = list(members)
                rows[source] = dict(
                    rotation=interval(point["rotation"][idx].mean(), boot["rotation"][:, idx].mean(1)),
                    identity=interval(point["identity"][idx].mean(), boot["identity"][:, idx].mean(1)),
                    delta=interval((point["rotation"][idx] - point["identity"][idx]).mean(),
                                   (boot["rotation"][:, idx] - boot["identity"][:, idx]).mean(1)))
            report[f"s{seed}"][scope] = rows
        report[f"s{seed}"]["checkpoints"] = {
            "rotation": meta["extraction"]["checkpoint_sha256"],
            "identity": json.loads((b / "result.json").read_text())["extraction"]["checkpoint_sha256"]}
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False))


def use(args) -> None:
    y = np.load(args.data / "test_labels.npy").astype(int)
    block, counts = block_draws(len(y))
    weights = [c[block].astype(float) for c in counts]
    ones = np.ones(len(y))
    k = len(CLASSES)
    report = {}
    for seed in args.seeds:
        arms, receipts = {}, {}
        for arm, folder in (("real", f"rot-s{seed}-real"), ("shuffled", f"rot-s{seed}-shuffled"),
                            ("identity", f"id-s{seed}-real")):
            receipts[arm] = json.loads((args.logits / folder / "result.json").read_text())
            arms[arm] = np.load(args.logits / folder / "test_logits.npy").astype(np.float64)
        rows_checked = np.load(args.logits / f"rot-s{seed}-shuffled" / "order_check_rows.npy")
        order_gap = float(np.abs(np.load(args.logits / f"rot-s{seed}-shuffled" / "order_check_logits.npy")
                                 - arms["real"][rows_checked]).max())
        metrics = {}
        for arm, logits in arms.items():
            z = logits - logits.max(1, keepdims=True)
            prob = np.exp(z) / np.exp(z).sum(1, keepdims=True)
            hit = (logits.argmax(1) == y).astype(float)
            onehot_pred = np.eye(k)[logits.argmax(1)]
            scorers = [Auc(prob[:, i], y == i) for i in range(k)]

            def evaluate(w, hit=hit, onehot_pred=onehot_pred, scorers=scorers):
                recall = np.array([np.sum(w * hit * (y == i)) / max(np.sum(w * (y == i)), 1e-12) if np.sum(w * (y == i)) else np.nan
                                   for i in range(k)])
                auc = np.array([s(w) for s in scorers])
                confusion = np.stack([(w[:, None] * onehot_pred)[y == i].sum(0) for i in range(k)])
                total = confusion.sum()
                expected = (confusion.sum(0) * confusion.sum(1)).sum() / total ** 2
                kappa = (np.trace(confusion) / total - expected) / (1 - expected)
                return recall, auc, kappa, np.nanmean(recall)
            point = evaluate(ones)
            boot = [evaluate(w) for w in weights]
            metrics[arm] = dict(point=point, recall=np.array([b[0] for b in boot]), auc=np.array([b[1] for b in boot]),
                                kappa=np.array([b[2] for b in boot]), balanced=np.array([b[3] for b in boot]))
        out = dict(order_check_max_abs_logit_gap=order_gap, n={c: int((y == i).sum()) for i, c in enumerate(CLASSES)},
                   overall={}, classes={}, sources={},
                   checkpoints={arm: receipts[arm]["job"]["checkpoint_sha256"] for arm in receipts},
                   elapsed_sec={arm: receipts[arm]["elapsed_sec"] for arm in receipts})
        for arm, m in metrics.items():
            out["overall"][arm] = dict(kappa=interval(m["point"][2], m["kappa"]),
                                       balanced_accuracy=interval(m["point"][3], m["balanced"]))
        for contrast, other in (("real_minus_shuffled", "shuffled"), ("rotation_minus_identity", "identity")):
            out["overall"][contrast] = dict(
                kappa=interval(metrics["real"]["point"][2] - metrics[other]["point"][2],
                               metrics["real"]["kappa"] - metrics[other]["kappa"]),
                balanced_accuracy=interval(metrics["real"]["point"][3] - metrics[other]["point"][3],
                                           metrics["real"]["balanced"] - metrics[other]["balanced"]))
        groups = {name: (i,) for i, name in enumerate(CLASSES)}
        for name, members in {**groups, **SOURCES}.items():
            idx = list(members)
            row = {}
            for j, metric in enumerate(("recall", "auc")):
                entry = {arm: interval(m["point"][j][idx].mean(), m[metric][:, idx].mean(1)) for arm, m in metrics.items()}
                for contrast, other in (("real_minus_shuffled", "shuffled"), ("rotation_minus_identity", "identity")):
                    entry[contrast] = interval(
                        (metrics["real"]["point"][j][idx] - metrics[other]["point"][j][idx]).mean(),
                        (metrics["real"][metric][:, idx] - metrics[other][metric][:, idx]).mean(1))
                row[metric] = entry
            (out["sources"] if name in SOURCES else out["classes"])[name] = row
        report[f"s{seed}"] = out
    # Interpretation rule: real - shuffled positive with CI excluding zero in both seeds, same metric.
    verdict = {}
    seeds = [f"s{s}" for s in args.seeds]
    for kind in ("classes", "sources"):
        for name in report[seeds[0]][kind]:
            passed = {metric: all(report[s][kind][name][metric]["real_minus_shuffled"]["ci"][0] > 0 for s in seeds)
                      for metric in ("recall", "auc")}
            verdict[name] = dict(uses_pac=any(passed.values()), by_metric=passed)
    report["uses_pac"] = verdict
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False))


def merge(args) -> None:
    result = dict(plan="experiments/audits/source-attribution-plan-20261213.md", classes=list(CLASSES),
                  sources={k: [CLASSES[i] for i in v] for k, v in SOURCES.items()},
                  bootstrap=dict(block=BLOCK, resamples=N_BOOT, seed=SEED), unstable_below_n=MIN_N,
                  signal=json.loads(args.signal.read_text()), token=json.loads(args.token.read_text()),
                  use=json.loads(args.use.read_text()), code_sha256=sha256(Path(__file__)))
    args.out.write_text(json.dumps(result, indent=1, allow_nan=False))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("signal")
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--features", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.set_defaults(run=signal)
    p = sub.add_parser("token")
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--readout", type=Path, required=True)
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 2])
    p.add_argument("--out", type=Path, required=True)
    p.set_defaults(run=token)
    p = sub.add_parser("use")
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--logits", type=Path, required=True)
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 2])
    p.add_argument("--out", type=Path, required=True)
    p.set_defaults(run=use)
    p = sub.add_parser("merge")
    for name in ("signal", "token", "use", "out"):
        p.add_argument(f"--{name}", type=Path, required=True)
    p.set_defaults(run=merge)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
