"""Test logits of one coupling-selection arm under the planned conditions.

Plan: experiments/audits/coupling-selection-plan-20261214.md.

Every arm: real coupling in natural order, checked against the trainer's
test_scores.npz. TUEV: shuffled coupling (`pac_token_mode="sample_shuffle"`
over one fixed random order of the test windows, original order restored).
TUSZ: the same test windows with a scaled TUEV EYEM/ARTF test-split window
added to a fixed 30% of them.
"""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from paclock_bench.data.artifact_mix import add_artifact, load_bank  # noqa: E402
from paclock_bench.models.build import build_model  # noqa: E402

SEED = 20261214
CHECK_ROWS = 1024
MIX = dict(labels=[3, 4], probability=0.3, scale=[0.5, 1.5])


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 24), b""):
            digest.update(chunk)
    return digest.hexdigest()


def injection_plan(n: int, length: int, bank_rows: int, bank_length: int) -> dict:
    """Which test windows receive which artifact; identical for every arm."""
    rng = np.random.default_rng(SEED)
    return dict(
        injected=rng.random(n) < MIX["probability"],
        bank_row=rng.integers(bank_rows, size=n),
        scale=rng.uniform(*MIX["scale"], size=n),
        offset=rng.integers(length - bank_length + 1, size=n),
    )


@torch.no_grad()
def run(model, signals, order, batch, device, plan=None, bank=None):
    logits, posterior = [], []
    for start in range(0, len(order), batch):
        rows = order[start:start + batch]
        x = torch.from_numpy(np.stack([signals[i] for i in rows]).astype(np.float32))
        if plan is not None:
            x = torch.stack([
                add_artifact(w, torch.from_numpy(bank[plan["bank_row"][i]]),
                             float(plan["scale"][i]), int(plan["offset"][i]))
                if plan["injected"][i] else w for w, i in zip(x, rows)])
        logits.append(model(x.to(device)).float().cpu().numpy())
        source = getattr(model.frontend, "last_source_logits", None)
        if source is not None:
            posterior.append(source.softmax(-1).mean(dim=(1, 2)).cpu().numpy())
    return np.concatenate(logits), (np.concatenate(posterior) if posterior else None)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="trainer output directory with best.pt and test_scores.npz")
    parser.add_argument("--device", default="cuda", choices=["cuda", "cpu"])
    parser.add_argument("--batch", type=int, default=32)
    parser.add_argument("--limit", type=int, default=0, help="smoke only: use the first N test windows")
    args = parser.parse_args()
    out = args.run / ("eval_smoke" if args.limit else "eval")
    if (out / "result.json").exists():
        raise FileExistsError("Preserving completed evaluation " + str(out))
    out.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    checkpoint = args.run / "best.pt"
    saved = torch.load(checkpoint, map_location="cpu", weights_only=False)
    cfg = saved["config"]
    cfg.pop("source_gate_checkpoint", None)   # the gate is part of the saved state
    root = Path(os.path.expandvars(cfg["data_root"]))
    signals = np.load(root / "test_signals.npy", mmap_mode="r")
    labels = np.load(root / "test_labels.npy")
    n = args.limit or len(signals)
    model = build_model(cfg, tuple(signals.shape[1:]))
    model.load_state_dict(saved["model"], strict=True)
    model.eval().to(args.device)
    frontend = model.frontend
    if frontend.pac_token_mode != "measured" or hasattr(frontend, "relation_weight"):
        raise ValueError("Defined for measured rotation without relation_weight")
    receipt = dict(run=str(args.run), name=cfg["name"], dataset=cfg["dataset"], seed=cfg.get("seed"),
                   checkpoint_sha256=sha256(checkpoint), checkpoint_tag=saved.get("tag"),
                   batch=args.batch, device=args.device, n=n, limit=args.limit,
                   labels_sha256=sha256(root / "test_labels.npy"), code_sha256=sha256(Path(__file__)))

    natural = np.arange(n)
    real, posterior = run(model, signals, natural, args.batch, args.device)
    np.save(out / "test_logits_real.npy", real)
    if posterior is not None:
        np.save(out / "test_source_posterior.npy", posterior)
    recorded = np.load(args.run / "test_scores.npz") if (args.run / "test_scores.npz").exists() else None
    if recorded is not None:
        if not np.array_equal(recorded["y"], labels):
            raise ValueError("Trainer test labels differ from the cache")
        receipt["max_abs_diff_vs_trainer"] = float(np.abs(recorded["logits"][:n] - real).max())
    elif not args.limit:
        raise FileNotFoundError("test_scores.npz missing")

    gates = {name.split(".", 1)[1].replace(".", "_"): value.cpu().numpy() for name, value in model.state_dict().items()
             if name in ("frontend.pair_gate_logit", "frontend.source_gate_table", "frontend.alignment_weight",
                         "frontend.scale_proj.weight")}
    if gates:
        np.savez(out / "gates.npz", **gates)

    if cfg["dataset"] == "tuev":
        if n % args.batch == 1:
            raise ValueError("Last batch would hold a single window")
        order = np.random.default_rng(SEED).permutation(n)
        check, _ = run(model, signals, order[:CHECK_ROWS], args.batch, args.device)
        receipt["max_abs_diff_order_check"] = float(np.abs(check - real[order[:CHECK_ROWS]]).max())
        frontend.pac_token_mode = "sample_shuffle"
        permuted, _ = run(model, signals, order, args.batch, args.device)
        frontend.pac_token_mode = "measured"
        shuffled = np.empty_like(permuted)
        shuffled[order] = permuted
        np.save(out / "test_logits_shuffled.npy", shuffled)
        receipt.update(permutation_seed=SEED,
                       order_sha256=hashlib.sha256(order.astype(np.int64).tobytes()).hexdigest())
    elif cfg["dataset"] == "tusz":
        tuev = root.parent / "tuev"
        bank = load_bank(str(tuev), "test", MIX["labels"])
        plan = injection_plan(n, signals.shape[-1], len(bank), bank.shape[-1])
        mixed, _ = run(model, signals, natural, args.batch, args.device, plan, bank)
        np.save(out / "test_logits_artifact.npy", mixed)
        np.savez(out / "injection_plan.npz", **plan)
        receipt.update(injection=dict(MIX, seed=SEED, bank_root=str(tuev), bank_split="test",
                                      bank_rows=len(bank), injected=int(plan["injected"].sum())),
                       plan_sha256=sha256(out / "injection_plan.npz"))
    else:
        raise ValueError("Unsupported dataset")
    receipt.update(status="completed", elapsed_sec=time.monotonic() - started,
                   files={p.name: sha256(p) for p in sorted(out.glob("*.np[yz]"))})
    (out / "result.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n")
    print(json.dumps({k: v for k, v in receipt.items() if k != "files"}, indent=2))


if __name__ == "__main__":
    main()
