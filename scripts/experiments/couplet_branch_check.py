"""Validation-only replay of matched off / real / perm runs: branch on or off, and patient resampling.

Usage (on a GPU node, PYTHONPATH at the source root):
  couplet_branch_check.py <runs directory> <prefix with {d} and {a}> <processed data> <group labels> <output directory> --seeds 8 9 10 11 12
No update and no test file. The JSON holds aggregates only. Per-window scores stay in the private npz.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from paclock_bench.models.build import build_model
from paclock_bench.models.couplet import permutation_indices

ARMS = ("off", "real", "perm")


def kappa(c):
    n = c.sum((-1, -2))
    pe = (c.sum(-1) * c.sum(-2)).sum(-1) / n ** 2
    return (np.trace(c, axis1=-2, axis2=-1) / n - pe) / (1 - pe)


def paired(values):
    v = np.asarray(values, float)
    return {"per_seed": v.tolist(), "mean": float(v.mean()), "seeds_higher": int((v > 0).sum())}


def groups(folder):
    """TUEV has patients. IIIC keeps only the source block of 368 rows."""
    if (folder / "val_patient.npy").exists():
        return np.load(folder / "val_patient.npy"), "patient"
    with np.load(folder / "val_groups.npz") as z:
        return z["first"] // 368, "block"


def check(d, args):
    root = args.processed / d
    x, y = np.load(root / "val_signals.npy", mmap_mode="r"), np.load(root / "val_labels.npy").reshape(-1).astype(int)
    g, unit = groups(args.groups / d)
    if len(g) != len(x) or len(y) != len(x):
        raise ValueError("Group labels do not match the validation windows")
    g = np.unique(g, return_inverse=True)[1]
    n = g.max() + 1
    conf = lambda q: np.bincount((g * 6 + y) * 6 + q, minlength=n * 36).reshape(n, 6, 6).astype(float)
    batches = [torch.from_numpy(np.array(x[i:i + 256], dtype=np.float32)) for i in range(0, len(x), 256)]
    index = [permutation_indices(b) for b in batches]
    table, keep, runs, trunks = {}, {}, {}, {}
    for arm in ARMS:
        for s in args.seeds:
            folder = args.runs / args.prefix.format(d=d, a=arm) / f"seed{s}"
            saved = torch.load(folder / "terminal.pt", map_location="cpu", weights_only=False)
            model = build_model(saved["config"], tuple(x.shape[1:]))
            model.load_state_dict(saved["model"], strict=True)
            model.cuda().eval()
            trunks[arm, s] = {k: v for k, v in saved["model"].items() if not k.startswith("couplet.")}
            total, added = [], []
            with torch.no_grad():
                for b, i in zip(batches, index):
                    b = b.cuda()
                    cut = {"couplet_index": i.cuda()} if arm == "perm" else {}
                    z = model(b, **cut).float()
                    total.append(z.cpu().numpy())
                    if arm != "off":
                        added.append(model.couplet(torch.zeros_like(z), b, cut.get("couplet_index")).cpu().numpy())
            total = np.concatenate(total).astype(float)
            table[arm, s], keep[f"{arm}{s}"] = conf(total.argmax(1)), total.astype("f4")
            row = {"kappa": float(kappa(table[arm, s].sum(0)))}
            stored = json.loads((folder / "validation_result.json").read_text())["val_curve"][-1]
            if abs(row["kappa"] - stored) > 1e-8:
                raise ValueError(f"Replay differs from training: {folder}")
            if added:
                a = np.concatenate(added).astype(float)
                keep[f"add_{arm}{s}"] = a.astype("f4")
                rest, center = total - a, lambda v: v - v.mean(1, keepdims=True)
                row.update(branch_removed=float(kappa(conf(rest.argmax(1)).sum(0))),
                           branch_alone=float(kappa(conf(a.argmax(1)).sum(0))),
                           changed_predictions=float((rest.argmax(1) != total.argmax(1)).mean()),
                           size_ratio=float(center(a).std() / center(rest).std()),
                           trunk_identical_to_off=all(torch.equal(v, trunks["off", s][k]) for k, v in trunks[arm, s].items()))
            runs[f"{arm}-seed{s}"] = row
            print(d, arm, s, json.dumps(row), flush=True)
    gain = {a: [runs[f"{a}-seed{s}"]["kappa"] - runs[f"{a}-seed{s}"]["branch_removed"] for s in args.seeds]
            for a in ("real", "perm")}
    draws = np.random.default_rng(20261230).multinomial(n, np.ones(n) / n, size=2000)
    boot = {k: kappa(np.einsum("bp,pij->bij", draws, c)) for k, c in table.items()}
    mean = lambda a: np.mean([boot[a, s] for s in args.seeds], 0)
    interval = lambda v: np.nanpercentile(v, [2.5, 97.5]).tolist()
    np.savez_compressed(args.out / f"{d}.npz", y=y, g=g, **keep)
    return {"windows": len(y), "class_windows": np.bincount(y, minlength=6).tolist(), "group_unit": unit, "groups": int(n),
            "groups_with_class": (conf(y).sum(2) > 0).sum(0).tolist(), "runs": runs,
            "branch_gain": {"real": paired(gain["real"]), "perm": paired(gain["perm"]),
                            "real-perm": paired(np.subtract(gain["real"], gain["perm"]))},
            "group_bootstrap_95": {**{f"{a}-{b}": interval(mean(a) - mean(b))
                                      for a, b in (("real", "off"), ("real", "perm"), ("perm", "off"))},
                                   "off": interval(mean("off"))}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", type=Path)
    parser.add_argument("prefix")
    parser.add_argument("processed", type=Path)
    parser.add_argument("groups", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--datasets", nargs="+", default=["tuev", "iiic"])
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    result = {"seeds": args.seeds, "score": "last epoch", "test_evaluated": False,
              "datasets": {d: check(d, args) for d in args.datasets}}
    (args.out / "branch-check.json").write_text(json.dumps(result, indent=1) + "\n")
