"""Replay the two fixed IIIC models and export private, ordered train/val arrays.

Only the validation split goes through the classifier. Tokens are captured before
positional embeddings. The measured carrier is read before complex rotation and
verified against the same frontend with a unit phase on the first batch.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time
from unittest.mock import patch

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from paclock_bench.models.build import build_model  # noqa: E402

PLAN = "81be45abf5d4e23cc516e92779f323f9ebe5b13199222663a2571ac02bb2fc74"
# Ordered arrays pinned to experiments/audits/v6-atlas.json.
MANIFEST = "3c9d3e148c6cb3f07d4e7861d321bf5a47bbba9327897850b265b6f2d71ab715"
COUNTS = {"train": [13536, 14426, 10460, 11212, 11236, 12767],
          "val": [2901, 3092, 2240, 2402, 2407, 2736]}
SIGNALS = {"train": "25e5483f8da38157046e47becc0e4a8e51a7afa9061f7b41c4238b77ffd49f6e",
           "val": "83c566a523ac994972fa3fb3a12f89a6f4764d5e4000c72828dea56e589aa167"}
LABELS = {"train": "f4f8015283d08161eeb68768945a921053e7e5afa18a6bc17e2af77d3665cac8",
          "val": "8d99fa4c8b22d5f9de3de4079b7c7f0273ca88bab05cf7bcc5d5fe50b7adf16e"}

# Config hash = SHA-256 of the canonical config_json field in runs.csv.
ARMS = {
    "measured": {
        "record_id": "5debb59344678e8d4308",
        "checkpoint_sha256": "0cf6c9e5bd4241a49a3f2da6337570be607bf91eae86eb4494565cf9c901a269",
        "config_sha256": "b86ecb23cdbcf9d3abe2455ad7ea760bfa67593da415c11e75ffda114b1f4f92",
        "best_val": 0.5387612547710378,
    },
    "identity": {
        "record_id": "5c70a5e64af509aed8be",
        "checkpoint_sha256": "cd7a1d9717be7e99173a8fa494c8d033b3b348f7c21d9dfb8b674fc2fb8b42e8",
        "config_sha256": "e94360f3a6e283e808755578b5926373dceed48b072af7712274f03eebc60c27",
        "best_val": 0.5629051374990394,
    },
}
BATCH = 32


def sha(path):
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inputs(data, output):
    require(sha(data / "manifest.json") == MANIFEST, "manifest mismatch")
    arrays = {}
    for split, expected in COUNTS.items():
        xfile, yfile = (data / f"{split}_{kind}.npy" for kind in ("signals", "labels"))
        require(sha(xfile) == SIGNALS[split], f"{split} signals mismatch")
        require(sha(yfile) == LABELS[split], f"{split} labels mismatch")
        x = np.load(xfile, mmap_mode="r", allow_pickle=False)
        y = np.load(yfile, allow_pickle=False)
        require(x.shape == (sum(expected), 16, 2000) and x.dtype == np.float32,
                f"unexpected {split} input")
        require(y.shape == (len(x),) and np.bincount(y).tolist() == expected,
                f"{split} classes mismatch")
        copy = output / yfile.name
        shutil.copyfile(yfile, copy)
        require(sha(copy) == LABELS[split], f"{split} label copy mismatch")
        arrays[split] = (x, y)
    return arrays


def restore(path, arm, device):
    spec = ARMS[arm]
    require(sha(path) == spec["checkpoint_sha256"], f"{arm} checkpoint mismatch")
    state = torch.load(path, map_location="cpu", weights_only=False)
    cfg = state["config"]
    config_bytes = json.dumps(cfg, sort_keys=True, separators=(",", ":")).encode()
    require(hashlib.sha256(config_bytes).hexdigest() == spec["config_sha256"],
            f"{arm} ledger config mismatch")
    require(state["best_val"] == spec["best_val"], f"{arm} selected score mismatch")
    model = build_model(cfg, (16, 2000))
    model.load_state_dict(state["model"], strict=True)
    model.eval().requires_grad_(False).to(device)
    require(model.frontend.pac_token_mode == arm and not model.learned_montage,
            f"{arm} frontend mismatch")
    return model, {**spec, "run": cfg["name"], "tag": state["tag"], "seed": cfg["seed"],
                   "state_entries": len(state["model"])}


def pool(grid):
    """[sample, channel, band, patch, interleaved coordinate] -> [sample, band*128]."""
    require(grid.shape[1:] == (16, 16, 40, 128) and grid.dtype == torch.float32,
            "unexpected token grid")
    return grid.mean((1, 3)).flatten(1)


@torch.no_grad()
def extract_batch(model, x, validation, verify=False):
    """Observe one unmodified forward, including the carrier of the measured arm."""
    front = model.frontend
    require(not model.training and not front.training, "model must be frozen in eval mode")
    measured = front.pac_token_mode == "measured"
    interaction = front._pac_interaction
    batch = {}

    def observe(phase_feat, amplitude_feat, pac_vector, waveform_feat=None):
        # _interaction_tokens uses B,C,P,F,K before interleaving and swapping P,F.
        require("content" not in batch and waveform_feat is not None, "unexpected interaction")
        content = torch.stack((amplitude_feat, waveform_feat), -1).flatten(-2)
        batch["content"] = pool(content.transpose(2, 3).contiguous())
        return interaction(phase_feat, amplitude_feat, pac_vector, waveform_feat=waveform_feat)

    def hook(_module, _args, output):
        batch[front.pac_token_mode] = pool(output[0])

    capture = patch.object(front, "_pac_interaction", observe) if measured else nullcontext()
    with capture, front.register_forward_hook(hook):
        if validation:
            batch[f"logits_{front.pac_token_mode}"] = model(x)
        else:
            front(x)
    if verify:
        if measured:
            # Unit phase on exactly the same weights, never passed to the encoder.
            with patch.object(front, "pac_token_mode", "identity"):
                require(torch.equal(batch["content"], pool(front(x)[0])), "carrier mismatch")
        if validation:
            require(torch.equal(batch[f"logits_{front.pac_token_mode}"], model(x)),
                    "logits changed during capture")
    return {key: value.cpu().numpy() for key, value in batch.items()}


def validate(y, logits, expected):
    require(logits.shape == (len(y), 6) and np.isfinite(logits).all(), "invalid logits")
    cm = np.bincount(y.astype(np.int64) * 6 + logits.argmax(1), minlength=36).reshape(6, 6)
    chance = cm.sum(0) @ cm.sum(1) / len(y) ** 2
    score = float((np.trace(cm) / len(y) - chance) / (1 - chance))
    require(f"{score:.4f}" == f"{expected:.4f}",
            f"validation kappa mismatch: got {score}, expected {expected}")
    return score


def extract(model, arm, split, x, y, output, device):
    start = time.monotonic()
    widths = {arm: 2048}
    if arm == "measured":
        widths["content"] = 2048
    if split == "val":
        widths[f"logits_{arm}"] = 6
    arrays = {
        key: np.lib.format.open_memmap(output / f"{split}_{key}.npy", mode="w+",
                                      dtype=np.float32, shape=(len(x), width))
        for key, width in widths.items()
    }
    for i in range(0, len(x), BATCH):
        # The saved IIIC configs use the stored float32 signal with no extra transforms.
        xb = torch.from_numpy(x[i:i + BATCH].copy()).to(device)
        values = extract_batch(model, xb, validation=split == "val", verify=i == 0)
        require(values.keys() == widths.keys(), "missing or unexpected feature")
        for key, v in values.items():
            require(v.shape == (len(xb), widths[key]) and np.isfinite(v).all(),
                    f"bad shape or nonfinite {split} {key} near {i}")
            arrays[key][i:i + len(v)] = v
        if i % (BATCH * 200) == 0 or i + BATCH >= len(x):
            print(f"{arm} {split} {i + len(xb)}/{len(x)} {time.monotonic() - start:.1f}s", flush=True)
    for a in arrays.values():
        a.flush()
    if split == "val":
        return validate(y, arrays[f"logits_{arm}"], ARMS[arm]["best_val"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("data", "measured", "identity", "out"):
        parser.add_argument(f"--{key}", type=Path, required=True)
    args = parser.parse_args()
    require(sha(ROOT / "experiments/audits/iiic-shape-plan-20261215.md") == PLAN, "plan mismatch")
    start = time.monotonic()
    args.out.mkdir(mode=0o700, parents=True, exist_ok=False)
    torch.manual_seed(0)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    device = torch.device("cuda")
    data = inputs(args.data, args.out)
    models, arms = {}, {}
    for arm in ARMS:
        models[arm], arms[arm] = restore(getattr(args, arm), arm, device)
    for split in ("val", "train"):
        for arm, model in models.items():
            result = extract(model, arm, split, *data[split], args.out, device)
            if split == "val":
                arms[arm]["val_kappa"] = result
                print(f"{arm} reproduced kappa {result:.12f}", flush=True)

    receipt = dict(
        manifest_sha256=MANIFEST, label_sha256=LABELS, signal_sha256=SIGNALS,
        output_sha256={p.name: sha(p) for p in sorted(args.out.glob("*.npy"))},
        class_counts=COUNTS, models=arms, batch_size=BATCH, test_evaluated=False,
        rows="Stored order, all train + validation, no shuffle or augmentation",
        features="Frontend before positional encoding, mean over channels and patches, 16 x 128",
        content="Measured weights before rotation, checked against same-weight identity frontend",
        checks="Strict state loading, config and data digests, unhooked validation first batch",
        software={"torch": str(torch.__version__), "numpy": np.__version__,
                  "python": sys.version.split()[0], "cuda": torch.version.cuda},
        plan_sha256=PLAN, extractor_sha256=sha(__file__), gpu=torch.cuda.get_device_name(),
        slurm_script_sha256=sha(Path(__file__).with_suffix(".slurm")),
        slurm_job_id=os.getenv("SLURM_JOB_ID"), source_sha256=os.getenv("IIIC_SOURCE_SHA256"),
        elapsed_sec=time.monotonic() - start, completed_utc=datetime.now(timezone.utc).isoformat(),
    )
    (args.out / "receipt.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
    print("IIIC validation replay and ordered feature extraction passed", flush=True)


if __name__ == "__main__":
    main()
