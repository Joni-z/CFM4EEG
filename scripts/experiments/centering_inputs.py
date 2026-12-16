"""Bind L1 inputs and export two selected frozen Sinc kernels privately."""
import argparse
import hashlib
import json
import os
from pathlib import Path

import numpy as np

PLAN = "84722ba3fb8eb2bd1fbf1e20e6850a4c7d66f78b94f9a92acddfcf36e8281ed2"
ATLAS = "6e5d4f9d2ac53e03d94a8eb99df3a21eb9f70200c1d7e6c2906bcd0add3baad3"
REFS = {
    "iiic": ("CFM4EEG-morph-20261215/reference/iiic-range_twoaxis_measured_20260917/seed0",
             "0cf6c9e5bd4241a49a3f2da6337570be607bf91eae86eb4494565cf9c901a269"),
    "tuev": ("CFM4EEG-select-20261214/runs/tuev-select_reference_torch_20261214/seed2",
             "f59490a8162b1fcb0c6aab6214bf74bd2bac5ab5e9e5c5fce10f4776c9f116e7"),
}
SPLITS = ("train", "val")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path, expected=None):
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    require(expected is None or actual == expected, f"Digest mismatch: {path.name}")
    return actual


def spec(dataset):
    audit = Path("experiments/audits")
    digest(audit / "cfc-centering-plan-20261216.md", PLAN)
    atlas = audit / "v6-atlas.json"
    digest(atlas, ATLAS)
    return json.loads(atlas.read_text())["datasets"][dataset]["inputs"]


def folders(root, dataset):
    return (root / "CFM4EEG-rebuild-20261021/data/processed" / dataset,
            root / "CFM4EEG-v6-atlas-20261215/results" / dataset)


def frozen(root, dataset, out):
    import torch
    from paclock_bench.models.build import build_model
    ref, sha = REFS[dataset]
    path = root / ref / "best.pt"
    digest(path, sha)
    state = torch.load(path, map_location="cpu", weights_only=False)
    model = build_model(state["config"], (16, 2000 if dataset == "iiic" else 1000))
    model.load_state_dict(state["model"], strict=True)
    model.eval().requires_grad_(False)
    f = model.frontend
    require(f.patch_len == 50 and f.pac_token_mode == "measured", "Unexpected tokenizer")
    bank = f.sinc
    low = bank.min_low_hz + bank.low_hz_.abs().flatten()
    high = (low + bank.min_band_hz + bank.band_hz_.abs().flatten()).clamp(max=100)
    centers = (low + high) / 2
    idx = [int((centers - hz).abs().argmin()) for hz in (2.25, 21.5)]
    require(idx[0] < idx[1] and bank.sample_rate == 200, "Invalid band order or sampling")
    kernels = bank.filters()[idx, 0].numpy()
    require(np.array_equal(kernels, kernels[:, ::-1]), "Asymmetric Sinc tap")
    taps = out / "kernels.npy"
    np.save(taps, kernels)
    return dict(indices=idx, edges_hz=torch.stack((low, high), dim=1)[idx].tolist(),
                checkpoint_sha256=sha, filters_sha256=digest(taps), torch=torch.__version__)


def prepare(root, dataset, out):
    data, atlas = folders(root, dataset)
    meta = spec(dataset)
    receipt = dict(dataset=dataset, plan=PLAN, job=os.getenv("SLURM_JOB_ID"),
                   manifest=digest(data / "manifest.json", meta["manifest"]), splits={})
    for split in SPLITS:
        d = meta["splits"][split]
        files = [data / f"{split}_{key}.npy" for key in ("signals", "labels")]
        inputs = {p.name: digest(p, d["source_sha256"][p.name]) for p in files}
        summary = atlas / f"{split}_summaries.npy"
        inputs[summary.name] = digest(summary, d["summary_sha256"])
        raw, y = [np.load(p, mmap_mode="r") for p in files]
        require(raw.shape == (d["n"], 16, 2000 if dataset == "iiic" else 1000)
                and raw.dtype == np.float32 and y.shape == (d["n"],), "Signal contract")
        counts = {str(i): int(c) for i, c in enumerate(np.bincount(y))}
        require(counts == d["counts"], "Unexpected classes")
        receipt["splits"][split] = dict(n=len(y), counts=counts, sha256=inputs)
        print(dataset, split, len(y), "verified")
    receipt["frozen"] = frozen(root, dataset, out)
    print(receipt["frozen"])
    (out / "inputs.json").write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("dataset", choices=REFS)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    prepare(args.root, args.dataset, args.out)
