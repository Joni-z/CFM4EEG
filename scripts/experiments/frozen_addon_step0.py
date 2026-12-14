"""Frozen add-on, before training: checks at step 0 and the band-power twin's constants.

Plan: experiments/audits/frozen-addon-plan-20261215.md. Computes no metric.

  calibrate  On a fixed sample of train windows, with the reference model's
             filters: mean and spread of the coupling scalar of arm B and of the
             band-power statistic of its twin, and the affine map that gives the
             twin B's mean and spread.
  check      For each arm config: build the arm, load the reference checkpoint
             as the trainer does, and compare its logits on the first test
             batches with the reference model's and with the reference run's
             recorded test scores (maximum absolute difference only).
  weights    For each trained arm (run directories): checkpoint hash and tag,
             size of the learned additions, and that every tensor of the
             reference is unchanged in the selected checkpoint.
"""
import argparse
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
from paclock_bench.models.paclock.frontend.analytic import hilbert, phase_amplitude  # noqa: E402
from paclock_bench.models.paclock.frontend.triaxial import patch_pac_vector  # noqa: E402
from paclock_bench.paths import expand  # noqa: E402
from paclock_bench.training.addon import load_init_checkpoint  # noqa: E402

SEED, SAMPLE, TOLERANCE = 20261215, 512, 1e-5


def reference(run: Path, device):
    saved = torch.load(run / "best.pt", map_location="cpu", weights_only=False)
    cfg = saved["config"]
    model = build_model(cfg, (16, 1000))
    model.load_state_dict(saved["model"], strict=True)
    return model.eval().to(device), cfg


@torch.no_grad()
def calibrate(args) -> None:
    model, cfg = reference(args.reference, args.device)
    # Memory-mapped reads: only the sampled windows are loaded.
    cfg = dict(cfg, num_workers=0, preload=False)
    train_loader, _, _, _ = build_dataloaders(cfg, include_test=False)
    dataset = train_loader.dataset
    rows = np.sort(np.random.default_rng(SEED).choice(len(dataset), SAMPLE, replace=False))
    front = model.frontend
    coupling, power = [], []
    for start in range(0, SAMPLE, 32):
        x = torch.stack([dataset[int(i)][0] for i in rows[start:start + 32]]).to(args.device).float()
        B, C, T = x.shape
        filtered = front.sinc(x.reshape(B * C, 1, T)).reshape(B, C, front.n_bands, T)
        phase_unit, amplitude = phase_amplitude(hilbert(filtered))
        P = T // front.patch_len
        z = patch_pac_vector(phase_unit, amplitude, P, front.normalize)
        coupling.append(front._broadband_alignment(amplitude, z, P).double().cpu())
        power.append(front._band_power(amplitude, P).double().cpu())
    coupling, power = torch.cat(coupling).flatten(), torch.cat(power).flatten()
    scale = float(coupling.std() / power.std())
    shift = float(coupling.mean() - scale * power.mean())
    out = dict(seed=SEED, train_windows=SAMPLE, values=int(coupling.numel()),
               rows_sha256=__import__("hashlib").sha256(rows.astype(np.int64).tobytes()).hexdigest(),
               coupling_scalar=dict(mean=float(coupling.mean()), std=float(coupling.std()),
                                    p05=float(coupling.quantile(0.05)), p95=float(coupling.quantile(0.95))),
               band_power=dict(mean=float(power.mean()), std=float(power.std()),
                               p05=float(power.quantile(0.05)), p95=float(power.quantile(0.95))),
               pearson=float(torch.corrcoef(torch.stack([coupling, power]))[0, 1]),
               alignment_affine=[scale, shift], reference=str(args.reference))
    args.out.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


@torch.no_grad()
def check(args) -> None:
    base, cfg = reference(args.reference, args.device)
    _, _, test_loader, _ = build_dataloaders(dict(cfg, num_workers=0, preload=False))
    batches = [x for (x, *_), _ in zip(test_loader, range(args.batches))]
    expected = torch.cat([base(x.to(args.device)).float().cpu() for x in batches])
    recorded = torch.from_numpy(np.load(args.reference / "test_scores.npz")["logits"][:len(expected)])
    out = dict(reference=str(args.reference), test_windows=len(expected), device=args.device,
               gpu=torch.cuda.get_device_name() if args.device == "cuda" else None,
               reference_vs_recorded_max_abs_diff=float((expected - recorded).abs().max()),
               tolerance=TOLERANCE, arms={})
    for path in args.configs:
        arm_cfg = yaml.safe_load(path.read_text())
        model = build_model(arm_cfg, (16, 1000))
        report = load_init_checkpoint(model, expand(arm_cfg["init_checkpoint"]), arm_cfg["init_new_parameters"])
        model.eval().to(args.device)
        logits = torch.cat([model(x.to(args.device)).float().cpu() for x in batches])
        out["arms"][arm_cfg["name"]] = dict(
            config=str(path), new_parameters=report["new"], loaded_tensors=report["loaded"],
            new_parameter_count=int(sum(model.state_dict()[n].numel() for n in report["new"])),
            max_abs_diff_vs_reference=float((logits - expected).abs().max()),
            max_abs_diff_vs_recorded=float((logits - recorded).abs().max()))
    out["passed"] = bool(all(a["max_abs_diff_vs_reference"] <= TOLERANCE for a in out["arms"].values())
                         and out["reference_vs_recorded_max_abs_diff"] <= 1e-3)
    args.out.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))
    if not out["passed"]:
        raise SystemExit("STEP-0 CHECK FAILED")
    print("STEP-0 CHECK PASSED")


def weights(args) -> None:
    import hashlib
    base = torch.load(args.reference / "best.pt", map_location="cpu", weights_only=False)["model"]
    out = {}
    for run in args.configs:
        path = run / "best.pt"
        saved = torch.load(path, map_location="cpu", weights_only=False)
        state = saved["model"]
        entry = dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), tag=saved.get("tag"),
                     best_val=saved.get("best_val"), new=sorted(set(state) - set(base)),
                     reference_tensors_unchanged=bool(all(torch.equal(state[k], v) for k, v in base.items())))
        if "frontend.scale_proj.weight" in state:
            w, d = state["frontend.scale_proj.weight"].double(), state["frontend.scale_proj.weight"].shape[0]
            entry["scale_proj"] = dict(
                short_half_frobenius=float(w[:, :d].norm()), long_half_frobenius=float(w[:, d:].norm()),
                short_half_change_from_identity=float((w[:, :d] - torch.eye(d, dtype=w.dtype)).norm()),
                bias_norm=float(state["frontend.scale_proj.bias"].double().norm()))
        if "frontend.alignment_weight" in state:
            entry["alignment_weight_norm_per_band"] = state["frontend.alignment_weight"].double().norm(dim=1).tolist()
        out[saved["config"]["name"]] = entry
    args.out.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mode", choices=["calibrate", "check", "weights"])
    parser.add_argument("--reference", type=Path, required=True, help="reference run directory (best.pt, test_scores.npz)")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--batches", type=int, default=8)
    parser.add_argument("configs", nargs="*", type=Path, help="check: arm configs; weights: arm run directories")
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    torch.manual_seed(0)
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    {"calibrate": calibrate, "check": check, "weights": weights}[args.mode](args)


if __name__ == "__main__":
    main()
