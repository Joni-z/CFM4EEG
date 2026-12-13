"""Extract frozen, mean-pooled CfFT representations at every endpoint.

The feature-profile readout fits ridge probes for Tang et al.'s 63 EEG
descriptors on these representations. Extraction is separated from fitting so
that every probe, control and bootstrap reuses the same frozen arrays.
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

SPLITS = ("train", "val", "test")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 24), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: dict) -> None:
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(value, indent=2, allow_nan=False))
    temp.replace(path)


class Rows:
    """Sequential reads of a contiguous float32 [N, C, T] NPY file."""
    def __init__(self, path: Path):
        self.stream = path.open("rb")
        version = np.lib.format.read_magic(self.stream)
        reader = {(1, 0): np.lib.format.read_array_header_1_0,
                  (2, 0): np.lib.format.read_array_header_2_0}[version]
        self.shape, fortran, dtype = reader(self.stream)
        if fortran or dtype != np.dtype("float32") or len(self.shape) != 3:
            raise ValueError("Expected contiguous float32 [N,C,T] data")
        self.offset = self.stream.tell()
        self.row_bytes = int(np.prod(self.shape[1:])) * 4
        if path.stat().st_size != self.offset + self.row_bytes * self.shape[0]:
            raise ValueError("Truncated or appended NPY payload")

    def read(self, start: int, stop: int) -> np.ndarray:
        self.stream.seek(self.offset + start * self.row_bytes)
        payload = self.stream.read((stop - start) * self.row_bytes)
        return np.frombuffer(payload, np.float32).reshape(stop - start, *self.shape[1:]).copy()


def verify_data(root: Path) -> dict:
    accepted = json.loads((root / "ACCEPTED.json").read_text())
    hashes = {}
    for split in SPLITS:
        name = f"{split}_signals.npy"
        actual = sha256(root / name)
        if actual != accepted["files"][name]["sha256"]:
            raise ValueError("Accepted data changed: " + name)
        hashes[name] = actual
    return dict(manifest_sha256=accepted["manifest_sha256"], signal_sha256=hashes)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job", type=Path)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--device", default="cuda", choices=["cuda", "cpu"])
    args = parser.parse_args()
    job = json.loads(args.job.read_text())
    out = Path(job["out"])
    out.mkdir(parents=True, exist_ok=True)
    if not args.smoke and (out / "result.json").exists():
        raise FileExistsError("Preserving completed extraction " + str(out))
    device = args.device

    def cuda_peak():
        return torch.cuda.max_memory_allocated() / 2**30 if device == "cuda" else None
    root = Path(job["data_root"])
    started = time.monotonic()
    data = {} if args.smoke else verify_data(root)
    rows = Rows(root / "train_signals.npy")
    model = FrozenReadout(job, tuple(rows.shape[1:]), device)
    endpoints = list(model.endpoints)
    if args.smoke:
        x = torch.from_numpy(rows.read(0, 4))
        first, second = model(x), model(x)
        for key in first:
            np.testing.assert_allclose(first[key], second[key], rtol=1e-6, atol=1e-8)
        rows.close() if hasattr(rows, "close") else None
        write_json(out / "smoke.json", dict(status="passed", endpoints=endpoints,
                   shapes={k: list(v.shape) for k, v in first.items()},
                   checkpoint_sha256=job["checkpoint_sha256"],
                   training_mode=model.training_config["model_kwargs"].get("pac_token_mode"),
                   cuda_peak_GiB=cuda_peak()))
        return
    receipt = dict(job=job, device=device, endpoints=endpoints, data=data, files={}, rows={})
    batch = job.get("batch_size", 32)
    for split in SPLITS:
        rows = Rows(root / f"{split}_signals.npy")
        n = rows.shape[0]
        path = out / f"{split}_reps.npy"
        partial = out / f"{split}_reps.partial.npy"
        store = None
        for start in range(0, n, batch):
            stop = min(start + batch, n)
            features = model(torch.from_numpy(rows.read(start, stop)))
            stacked = np.stack([features[name] for name in endpoints], 1).astype(np.float32)
            if store is None:
                store = np.lib.format.open_memmap(partial, mode="w+", dtype=np.float32,
                                                  shape=(n, *stacked.shape[1:]))
            store[start:stop] = stacked
            if start % (batch * 200) == 0 or stop == n:
                write_json(out / "progress.json", dict(status="running", split=split,
                           completed=stop, total=n, elapsed_sec=time.monotonic() - started,
                           cuda_peak_GiB=cuda_peak()))
        store.flush()
        del store
        partial.replace(path)
        receipt["files"][path.name] = sha256(path)
        receipt["rows"][split] = n
    receipt.update(status="completed", elapsed_sec=time.monotonic() - started,
                   cuda_peak_GiB=cuda_peak(),
                   source_hashes=model.source_hashes,
                   training_mode=model.training_config["model_kwargs"].get("pac_token_mode"))
    write_json(out / "result.json", receipt)


if __name__ == "__main__":
    main()
