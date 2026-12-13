"""Test logits of a frozen CfFT checkpoint with real or shuffled coupling.

Plan: experiments/audits/source-attribution-plan-20261213.md (Q3).

`--coupling shuffled` sets `pac_token_mode="sample_shuffle"`: test windows are
placed in one fixed random order and run in batches, and the frontend gives
each window the coupling tensor Z of the preceding window of its batch. The
logits are stored in the original window order. Before shuffling, the first
windows of that order are also run with the real coupling so the order change
alone can be checked against a natural-order run.
"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from paclock_bench.probing.real_eeg_models import FrozenReadout  # noqa: E402

SEED = 20261213
CHECK_ROWS = 1024


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 24), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(model, signals, order, batch):
    logits = np.empty((len(order), model_classes(model)), np.float32)
    for start in range(0, len(order), batch):
        index = order[start:start + batch]
        x = torch.from_numpy(np.stack([signals[i] for i in index]).astype(np.float32))
        logits[start:start + batch] = model.task_logits(x).float().cpu().numpy()
    return logits


def model_classes(model) -> int:
    return model.spec_classes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path, help="feature-profile job JSON (checkpoint, data_root)")
    parser.add_argument("--coupling", choices=["real", "shuffled"], required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--device", default="cpu", choices=["cuda", "cpu"])
    parser.add_argument("--batch", type=int, default=32)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if (args.out / "result.json").exists():
        raise FileExistsError("Preserving completed run " + str(args.out))
    job = json.loads(args.job.read_text())
    if sha256(Path(job["checkpoint"])) != job["checkpoint_sha256"]:
        raise ValueError("Checkpoint changed")
    root = Path(job["data_root"])
    signals = np.load(root / "test_signals.npy", mmap_mode="r")
    started = time.monotonic()
    model = FrozenReadout(job, tuple(signals.shape[1:]), args.device)
    model.spec_classes = job["num_classes"]
    frontend = model.model.frontend
    trained_mode = frontend.pac_token_mode
    if hasattr(frontend, "relation_weight"):
        raise ValueError("relation_weight reads Z outside the interaction; shuffle would be partial")
    n = len(signals)
    receipt = dict(job=job, coupling=args.coupling, trained_mode=trained_mode, batch=args.batch,
                   device=args.device, n=n, threads=torch.get_num_threads())
    if args.coupling == "real":
        logits = run(model, signals, np.arange(n), args.batch)
    else:
        if trained_mode != "measured":
            raise ValueError("Shuffled coupling is defined for the rotation checkpoint only")
        if n % args.batch == 1:
            raise ValueError("Last batch would hold a single window")
        order = np.random.default_rng(SEED).permutation(n)
        check = run(model, signals, order[:CHECK_ROWS], args.batch)
        np.save(args.out / "order_check_logits.npy", check)
        np.save(args.out / "order_check_rows.npy", order[:CHECK_ROWS])
        frontend.pac_token_mode = "sample_shuffle"
        permuted = run(model, signals, order, args.batch)
        frontend.pac_token_mode = trained_mode
        logits = np.empty_like(permuted)
        logits[order] = permuted
        receipt.update(permutation_seed=SEED, order_sha256=hashlib.sha256(order.astype(np.int64).tobytes()).hexdigest())
    np.save(args.out / "test_logits.npy", logits)
    receipt.update(status="completed", elapsed_sec=time.monotonic() - started,
                   logits_sha256=sha256(args.out / "test_logits.npy"),
                   labels_sha256=sha256(root / "test_labels.npy"),
                   code_sha256=sha256(Path(__file__)), source_hashes=model.source_hashes)
    (args.out / "result.json").write_text(json.dumps(receipt, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
