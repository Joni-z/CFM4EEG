"""Gate G1, step 1: descriptors and embeddings from a frozen reference model.

Plan: experiments/audits/morphology-operators-plan-20261215.md. The test split
is not opened. For a fixed sample of train windows and for every validation
window: the penultimate embedding (the input of the classifier's linear layer),
the logits, the pooled repetition descriptor (A9.2) computed from the model's
own filters, its phase-scrambled twin, a modulus-only twin, and pooled band
power. Pooling is fixed in ``pool_repetition`` and ``pool_power``.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Subset

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from morphology_operators import MAX_LAG, normalized_moment, repetition, scramble_phase  # noqa: E402
from paclock_bench.data.datasets import build_dataloaders  # noqa: E402
from paclock_bench.models.build import build_model  # noqa: E402
from paclock_bench.models.paclock.frontend.analytic import hilbert, phase_amplitude  # noqa: E402
from paclock_bench.models.paclock.head import ClassificationHead  # noqa: E402

SEED, TRAIN_WINDOWS = 20261215, 30000


def pool_repetition(r: torch.Tensor) -> torch.Tensor:
    """(B, C, P, 2*MAX_LAG) complex -> (B, 5*MAX_LAG) real, positive lags only.

    Per lag tau, over the patches p with p + tau inside the window:
    mean over channels and patches of Re r, of Im r and of |r|; the maximum over
    patches of the channel mean of Re r; the spread over channels of the patch
    mean of Re r. (Negative lags are the conjugates of positive ones.)
    """
    P = r.shape[2]
    out = []
    for tau in range(1, MAX_LAG + 1):
        x = r[:, :, : P - tau, MAX_LAG + tau - 1]
        out += [x.real.mean(dim=(1, 2)), x.imag.mean(dim=(1, 2)), x.abs().mean(dim=(1, 2)),
                x.real.mean(dim=1).max(dim=1).values, x.real.mean(dim=2).std(dim=1)]
    return torch.stack(out, dim=1)


def pool_power(amplitude: torch.Tensor, P: int) -> torch.Tensor:
    """(B, C, nb, T) envelopes -> (B, 2*nb): per band, the mean over channels and
    patches of log mean envelope, and the spread over patches of its channel mean."""
    B, C, nb, T = amplitude.shape
    L = T // P
    level = torch.log(amplitude[..., : P * L].reshape(B, C, nb, P, L).mean(dim=-1) + 1e-6)
    return torch.cat([level.mean(dim=(1, 3)), level.mean(dim=1).std(dim=-1)], dim=1)


@torch.no_grad()
def run(model, loader, device, generator):
    front = model.frontend
    head = next(m for m in model.modules() if isinstance(m, ClassificationHead))
    if head.mode != "mean":
        raise ValueError("the penultimate embedding is defined for head mode 'mean'")
    caught = {}
    hook = head.proj.register_forward_pre_hook(lambda _, inputs: caught.__setitem__("x", inputs[0]))
    keys = ("embedding", "logits", "rep", "rep_scrambled", "rep_modulus", "power", "labels")
    out = {k: [] for k in keys}
    for batch in loader:
        x, y = batch[0].to(device).float(), batch[1]
        out["logits"].append(model(x).float().cpu())
        out["embedding"].append(caught["x"].float().cpu())
        B, C, T = x.shape
        filtered = front.sinc(x.reshape(B * C, 1, T)).reshape(B, C, front.n_bands, T)
        phase_unit, amplitude = phase_amplitude(hilbert(filtered))
        P = T // front.patch_len
        z = normalized_moment(phase_unit, amplitude, P)
        out["rep"].append(pool_repetition(repetition(z)).cpu())
        out["rep_scrambled"].append(pool_repetition(repetition(scramble_phase(z, generator))).cpu())
        out["rep_modulus"].append(pool_repetition(repetition(z.abs().to(z.dtype))).cpu())
        out["power"].append(pool_power(amplitude, P).cpu())
        out["labels"].append(torch.as_tensor(y).long().reshape(-1).cpu())
    hook.remove()
    return {k: torch.cat(v).numpy() for k, v in out.items()}


def kappa(y, pred, k):
    cm = np.bincount(y * k + pred, minlength=k * k).reshape(k, k).astype(np.float64)
    n = cm.sum()
    expected = (cm.sum(0) * cm.sum(1)).sum() / n ** 2
    return float((np.trace(cm) / n - expected) / (1 - expected))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True, help="output .npz; a .json summary is written beside it")
    parser.add_argument("--device", default="cuda" if torch.cuda.is_available() else "cpu")
    parser.add_argument("--train-windows", type=int, default=TRAIN_WINDOWS)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    saved = torch.load(args.checkpoint, map_location="cpu", weights_only=False)
    cfg = dict(saved["config"], num_workers=4, preload=False, batch_size=64)
    train_loader, val_loader, _, info = build_dataloaders(cfg, include_test=False)
    shape = tuple(info["input_shape"])
    model = build_model(cfg, shape)
    model.load_state_dict(saved["model"], strict=True)
    model.eval().to(args.device)
    train_set = train_loader.dataset
    rows = np.sort(np.random.default_rng(SEED).choice(len(train_set), min(args.train_windows, len(train_set)), replace=False))
    sample = DataLoader(Subset(train_set, rows.tolist()), batch_size=64, shuffle=False, num_workers=4)
    generator = torch.Generator(device=args.device).manual_seed(SEED)
    train = run(model, sample, args.device, generator)
    val = run(model, val_loader, args.device, generator)
    classes = int(cfg["num_classes"])
    summary = dict(checkpoint=str(args.checkpoint), sha256=hashlib.sha256(args.checkpoint.read_bytes()).hexdigest(),
                   run=cfg["name"], seed=cfg.get("seed"), dataset=cfg["dataset"], input_shape=list(shape),
                   recorded_best_val=saved.get("best_val"), tag=saved.get("tag"),
                   val_kappa=kappa(val["labels"], val["logits"].argmax(1), classes),
                   train_sample_kappa=kappa(train["labels"], train["logits"].argmax(1), classes),
                   train_windows=int(len(rows)), val_windows=int(len(val["labels"])),
                   train_rows_sha256=hashlib.sha256(rows.astype(np.int64).tobytes()).hexdigest(),
                   train_class_counts=np.bincount(train["labels"], minlength=classes).tolist(),
                   val_class_counts=np.bincount(val["labels"], minlength=classes).tolist(),
                   max_lag=MAX_LAG, device=args.device,
                   gpu=torch.cuda.get_device_name() if args.device == "cuda" else None)
    np.savez(args.out, train_rows=rows, **{f"train_{k}": v for k, v in train.items()},
             **{f"val_{k}": v for k, v in val.items()})
    args.out.with_suffix(".json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
