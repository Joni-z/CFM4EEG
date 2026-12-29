"""Replay validation before one test pass. Run as a module with the seed directory."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader, Subset

from ..data.contracts import describe_contract, resolve_signal_transform
from ..data.datasets import WindowDataset, load_manifest
from ..models.build import build_model
from ..paths import expand
from .losses import build_loss
from .metrics import primary_metric
from .train import evaluate, set_seed


def _split(root, manifest, cfg, split):
    """Open a single split. Never hash or preload a shared signal payload."""
    protocol = manifest["protocol"]
    indexed = protocol.get("layout") == "shared_signals_with_split_rows"
    if indexed or (root / f"{split}_rows.npy").exists():
        if protocol.get("normalization") == "q95" and cfg.get("loader_signal_mode") == "uv_div100":
            raise ValueError("No split-local q95 transform for indexed signals")
        for suffix in ("rows", "labels"):
            path = root / f"{split}_{suffix}.npy"
            digest = manifest.get("packed_sha256", {}).get(path.name)
            if not path.is_file() or (indexed and not digest) or (
                    digest and hashlib.sha256(path.read_bytes()).hexdigest() != digest):
                raise ValueError(f"Missing or changed split index/labels: {path.name}")
    scales, multiplier = resolve_signal_transform(root, split, cfg, manifest)
    dataset = WindowDataset(root, split, preload=False, flatten_sequences=cfg.get("flatten_sequences", False),
                            normalization_scales=scales, input_multiplier=multiplier)
    selected = dataset
    cap = cfg.get("val_subsample", 0)
    if split == "val" and 0 < cap < len(dataset):
        # Same sorted, seed-0 subset as training.train, including TUSZ.
        indices = np.sort(np.random.default_rng(0).choice(len(dataset), cap, replace=False))
        selected = Subset(dataset, indices.tolist())
    return dataset, DataLoader(selected, batch_size=cfg["batch_size"], shuffle=False)


def score_once(run, device):
    run = Path(run)
    out = run / "score-once"
    if any((run / name).exists() for name in (out.name, "result.json", "test_scores.npz")):
        raise FileExistsError(f"Refusing to repeat test scoring in {run}")
    record = json.loads((run / "validation_result.json").read_text())
    provenance = json.loads((run / "provenance.json").read_text())
    with (run / "best.pt").open("rb") as f:
        checkpoint_hash = hashlib.file_digest(f, "sha256").hexdigest()
        f.seek(0)
        saved = torch.load(f, map_location="cpu", weights_only=True)
    cfg = saved["config"]
    key = primary_metric(cfg["dataset"])
    metric = cfg.get("select_metric", key)
    if (cfg != record["config"] or cfg.get("evaluate_test") is not False
            or record["test_evaluated"] is not False or cfg.get("checkpoint_selection") != "validation_best"
            or cfg["model"] not in ("paclock", "cbramod_host", "wave_patch_twoaxis") or cfg.get("loader")
            or cfg.get("binary_threshold") or cfg.get("prior_features")
            or saved["tag"] != record["best_val_tag"] or metric != record["selection_metric"]
            or saved["best_val"] != record["best_val"] or saved["best_val"] != record["best_val_metrics"][metric]):
        raise ValueError("Checkpoint does not match the validation-only selection record")

    root = Path(expand(cfg["data_root"]))
    manifest = load_manifest(root)
    contract = describe_contract(cfg, manifest, root, "shared")
    original = provenance["input_contract"]
    if (contract["manifest_sha256"] != original["manifest_sha256"]
            or cfg.get("loader_signal_mode", "stored") != original["loader_signal_mode"]):
        raise ValueError("Manifest or signal units differ from training")
    set_seed(cfg["seed"])
    val, loader = _split(root, manifest, cfg, "val")
    model = build_model(cfg, val.shape)
    model.load_state_dict(saved["model"], strict=True)
    if model.couplet is not None and model.couplet.train_windows.item() <= 0:
        raise ValueError("Missing training statistics")
    model.to(device)
    criterion = build_loss(cfg)
    loss, replay = evaluate(model, loader, device, criterion, cfg["num_classes"], cfg)
    if not math.isfinite(loss) or not math.isfinite(replay[metric]) or not math.isclose(
            replay[metric], saved["best_val"], abs_tol=1e-8, rel_tol=0.):
        raise ValueError(f"Validation mismatch for {metric}: {replay[metric]} vs {saved['best_val']}")

    # Exclusive claim before even opening test sidecars. An interruption leaves
    # the directory in place so a partial evaluation cannot be silently retried.
    out.mkdir(mode=0o700)
    test, loader = _split(root, manifest, cfg, "test")
    if val.shape != test.shape:
        raise ValueError("Validation and test window shapes differ")
    _, metrics, logits, labels = evaluate(model, loader, device, criterion, cfg["num_classes"], cfg,
                                          return_raw=True)
    rows = test.rows if test.rows is not None else np.arange(len(test))
    with (out / "test_scores.npz").open("xb") as f:
        np.savez_compressed(f, logits=logits, y=labels, rows=rows)
    result = dict(record, test_evaluated=True, test=metrics, primary_metric=key, test_windows=len(labels),
                  model=cfg["model"], dataset=cfg["dataset"], checkpoint_sha256=checkpoint_hash,
                  input_contract=original, validation_replay=replay, selected_checkpoint="best.pt")
    with (out / "result.json").open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="directory containing best.pt and validation_result.json")
    parser.add_argument("--device", default="cuda", choices=["cpu", "cuda"])
    args = parser.parse_args()
    print(json.dumps(score_once(args.run, args.device)["test"]))
