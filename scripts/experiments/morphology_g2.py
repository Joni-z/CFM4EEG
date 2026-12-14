"""Gate G2 of the morphology operators: checks around the frozen add-on runs.

Plan: experiments/audits/morphology-operators-plan-20261215.md.

  check    For each arm config: build the arm, load its reference checkpoint as
           the trainer does, and compare its logits on the first test batches
           with the reference model's (maximum absolute difference only; no
           metric is computed).
  test     Read the test split once for a finished run that was trained without
           it (a validation-only run that the recipe rule selected, or a
           reference without stored scores): writes test_scores.npz and
           result.json beside the checkpoint, or into --out. Refuses to run
           twice.
  weights  For each trained arm: checkpoint hash, size of the learned map, and
           that every tensor of the reference is unchanged.
"""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import torch
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from paclock_bench.data.datasets import build_dataloaders  # noqa: E402
from paclock_bench.models.build import build_model  # noqa: E402
from paclock_bench.paths import expand  # noqa: E402
from paclock_bench.training.addon import load_init_checkpoint  # noqa: E402
from paclock_bench.training.metrics import compute_metrics  # noqa: E402

TOLERANCE = 1e-5


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path, shape, device):
    saved = torch.load(path, map_location="cpu", weights_only=False)
    model = build_model(saved["config"], shape)
    model.load_state_dict(saved["model"], strict=True)
    return model.eval().to(device), saved


@torch.no_grad()
def check(args) -> None:
    out, cache = dict(tolerance=TOLERANCE, device=args.device, arms={},
                      gpu=torch.cuda.get_device_name() if args.device == "cuda" else None), {}
    for path in args.paths:
        arm_cfg = yaml.safe_load(path.read_text())
        reference = Path(expand(arm_cfg["init_checkpoint"]))
        if reference not in cache:
            ref_cfg = torch.load(reference, map_location="cpu", weights_only=False)["config"]
            _, _, test_loader, info = build_dataloaders(dict(ref_cfg, num_workers=0, preload=False, batch_size=32))
            shape = tuple(info["input_shape"])
            batches = [batch[0] for batch, _ in zip(test_loader, range(args.batches))]
            base, _ = load(reference, shape, args.device)
            expected = torch.cat([base(x.to(args.device)).float().cpu() for x in batches])
            recorded = reference.parent / "test_scores.npz"
            against = (float((expected - torch.from_numpy(np.load(recorded)["logits"][:len(expected)])).abs().max())
                       if recorded.exists() else None)
            cache[reference] = (shape, batches, expected, against)
        shape, batches, expected, against = cache[reference]
        model = build_model(arm_cfg, shape)
        report = load_init_checkpoint(model, str(reference), arm_cfg["init_new_parameters"])
        model.eval().to(args.device)
        logits = torch.cat([model(x.to(args.device)).float().cpu() for x in batches])
        out["arms"][arm_cfg["name"]] = dict(
            config=str(path), reference=str(reference), reference_sha256=sha256(reference),
            test_windows=len(expected), new_parameters=report["new"], loaded_tensors=report["loaded"],
            new_parameter_count=int(sum(model.state_dict()[n].numel() for n in report["new"])),
            max_abs_diff_vs_reference=float((logits - expected).abs().max()),
            reference_vs_recorded_max_abs_diff=against)
    out["passed"] = bool(all(a["max_abs_diff_vs_reference"] <= TOLERANCE
                             and (a["reference_vs_recorded_max_abs_diff"] is None
                                  or a["reference_vs_recorded_max_abs_diff"] <= 1e-3) for a in out["arms"].values()))
    args.out.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))
    if not out["passed"]:
        raise SystemExit("STEP-0 CHECK FAILED")
    print("STEP-0 CHECK PASSED")


@torch.no_grad()
def test(args) -> None:
    (run,) = args.paths
    out_dir = args.out or run
    if (out_dir / "test_scores.npz").exists() or (out_dir / "result.json").exists():
        raise FileExistsError(f"{out_dir} already holds test scores")
    cfg = torch.load(run / "best.pt", map_location="cpu", weights_only=False)["config"]
    _, _, test_loader, info = build_dataloaders(dict(cfg, num_workers=4, preload=False, evaluate_test=True))
    model, saved = load(run / "best.pt", tuple(info["input_shape"]), args.device)
    logits, labels = [], []
    for batch in test_loader:
        logits.append(model(batch[0].to(args.device).float()).float().cpu().numpy())
        labels.append(np.asarray(batch[1]).reshape(-1))
    logits, labels = np.concatenate(logits), np.concatenate(labels)
    metrics = compute_metrics(labels, logits, int(cfg["num_classes"]))
    out_dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out_dir / "test_scores.npz", logits=logits.astype(np.float32), y=labels)
    validation = run / "validation_result.json"
    result = json.loads(validation.read_text()) if validation.exists() else dict(
        name=cfg["name"], seed=cfg.get("seed"), best_val=saved.get("best_val"), config=cfg)
    result.setdefault("primary_metric", result.get("selection_metric"))
    result.update(dataset=cfg["dataset"], model=cfg["model"], group=cfg.get("group"), test=metrics,
                  test_evaluated=True, test_evaluated_by="scripts/experiments/morphology_g2.py test",
                  checkpoint=str(run / "best.pt"), checkpoint_sha256=sha256(run / "best.pt"),
                  test_windows=int(len(labels)), device=args.device,
                  gpu=torch.cuda.get_device_name() if args.device == "cuda" else None)
    (out_dir / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print("test | " + " ".join(f"{k}={v:.4f}" for k, v in metrics.items()))
    print(f"-> {out_dir}/result.json")


def weights(args) -> None:
    out = {}
    for run in args.paths:
        path = run / "best.pt"
        saved = torch.load(path, map_location="cpu", weights_only=False)
        state, cfg = saved["model"], saved["config"]
        base = torch.load(expand(cfg["init_checkpoint"]), map_location="cpu", weights_only=False)["model"]
        w = state["frontend.repetition_weight"].double()                     # (D, 4 * max_lag)
        lag = w.shape[1] // 4
        out[cfg["name"]] = dict(
            sha256=sha256(path), tag=saved.get("tag"), best_val=saved.get("best_val"),
            new=sorted(set(state) - set(base)),
            reference_tensors_unchanged=bool(all(torch.equal(state[k], v) for k, v in base.items())),
            frobenius=float(w.norm()),
            norm_by_lag=dict(zip([str(t) for t in list(range(-lag, 0)) + list(range(1, lag + 1))],
                                 (w[:, : 2 * lag].square() + w[:, 2 * lag:].square()).sum(dim=0).sqrt().tolist())),
            real_part_frobenius=float(w[:, : 2 * lag].norm()), imaginary_part_frobenius=float(w[:, 2 * lag:].norm()))
    args.out.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["check", "test", "weights"])
    parser.add_argument("--out", type=Path, help="check, weights: output JSON; test: output directory (default: the run)")
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--batches", type=int, default=8)
    parser.add_argument("paths", nargs="+", type=Path, help="check: arm configs; test: one run directory; weights: run directories")
    args = parser.parse_args()
    if args.mode != "test" and (args.out is None or args.out.exists()):
        raise FileExistsError(args.out)
    torch.manual_seed(0)
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    {"check": check, "test": test, "weights": weights}[args.mode](args)


if __name__ == "__main__":
    main()
