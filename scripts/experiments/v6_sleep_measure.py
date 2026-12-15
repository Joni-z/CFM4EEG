"""S2 ISRUC measurements and training-quantile gates. See v6-sleep-plan.md."""
import argparse
import hashlib
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

if __package__:
    from . import mechanism_indicators as grid
else:
    import mechanism_indicators as grid

PLAN = "16b25e5f8d4bc660cd7ae92b9664f636980252570d82b3f6bba9a3e7b18085ed"
MANIFEST = "bb08a6596a766d4ced275edeb9a6ce362703092198f2ad1967ee1ea2f53063d8"
GRID = "8a48ae8bb349ea08dfbf9fe98efb9764d3d18db39e15290f590a02c038442ce4"
SUBJECT_LENGTHS = np.array([49, 43, 43, 42, 43, 42, 45, 44, 41, 43]) * 20
DB, SS, FULL = "delta_beta_5s", "slow_sigma_5s", "slow_sigma_30s"
PROTOCOLS = (DB, SS, FULL)
BANDS = {DB: ((0.5, 4), (13, 30)), SS: ((0.5, 1.25), (11, 16)), FULL: ((0.5, 1.25), (11, 16))}
COUNTS = {"train": [16493, 9147, 21310, 13234, 9236], "test": [1348, 1031, 3120, 1808, 1393]}


def digest(path):
    with open(path, "rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def save(path, data):
    with path.open("x") as fp:
        json.dump(data, fp, allow_nan=False, indent=2)
        fp.write("\n")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(plan, data, split):
    """Check binding, shapes, counts and sequence order metadata before any measurements."""
    require(digest(plan) == PLAN, "Unexpected S2 plan")
    require(digest(grid.__file__) == GRID, "Wrong mechanism indicator version")
    manifest = data / "manifest.json"
    require(digest(manifest) == MANIFEST, "Unexpected ISRUC manifest")
    d = json.loads(manifest.read_text())
    require(list(map(int, sorted(d["splits"]["test"]["subjects"], key=int))) == list(range(91, 101)),
            "Wrong held-out cohort")
    a = json.loads((data / "ACCEPTED.json").read_text())
    require(a["status"] == "accepted" and a["manifest_sha256"] == MANIFEST, "Wrong acceptance receipt")
    hashes = {}
    for nm in ("signals", "labels"):
        name = f"{split}_{nm}.npy"
        hashes[name] = digest(data / name)
        require(hashes[name] == a["files"][name]["sha256"], f"Mismatch on {name}")
    labels = np.load(data / f"{split}_labels.npy")
    x = np.load(data / f"{split}_signals.npy", mmap_mode="r")
    n = sum(COUNTS[split])
    require(x.shape == (n // 20, 20, 6, 6000) and labels.shape == x.shape[:2],
            f"Unexpected {split} arrays")
    require(np.bincount(labels.ravel()).tolist() == COUNTS[split], "Stage counts differ")
    require(SUBJECT_LENGTHS.sum() == sum(COUNTS["test"]), "Subject boundaries disagree")
    return labels.ravel(), dict(manifest=MANIFEST, plan=PLAN, grid=GRID, arrays=hashes,
                                measurement=digest(__file__), numpy=np.__version__,
                                python=sys.version.split()[0], slurm=os.getenv("SLURM_JOB_ID"))


def packet(phase, amplitude):
    """Resultant length of slow phase at six strongest separated sigma maxima."""
    pad = int(grid.FS * 0.25)
    mid = amplitude[pad:-pad]
    peaks = np.flatnonzero((mid > amplitude[pad - 1:-pad - 1]) &
                           (mid >= amplitude[pad + 1:-pad + 1])) + pad
    keep = []
    for i in peaks[np.argsort(-amplitude[peaks], kind="stable")]:
        if all(abs(i - j) >= int(grid.FS * 0.75) for j in keep):
            keep.append(i)
            if len(keep) == 6:
                return float(np.abs(np.exp(1j * phase[keep]).mean()))
    return np.nan


def measure(records, protocol, *, gate_only=False):
    """Per 200 Hz window indicators. Invalid MI units are NaN for exclusion counts."""
    x = np.asarray(records, dtype=np.float64)
    n = 6000 if protocol == FULL else 1000
    require(x.ndim == 2 and x.shape[-1] == n and np.isfinite(x).all(), "Invalid signal array")
    spec = np.fft.fft(x, axis=-1)
    f = np.fft.fftfreq(n, 1 / grid.FS)
    low, high = BANDS[protocol]
    slow = grid.analytic(spec, f, low, n)
    fast = grid.analytic(spec, f, high, n)
    phase, amp = np.angle(slow), np.abs(fast)
    mi, _ = grid.tort_mi(phase, amp)
    bins = np.minimum(((phase + np.pi) / (2 * np.pi) * 18).astype(int), 17)
    present = np.zeros((len(x), 18), bool)
    present[np.arange(len(x))[:, None], bins] = True
    good = present.all(1) & (np.abs(slow).max(1) > 0) & (amp.max(1) > 0)
    mi[~good] = np.nan
    if gate_only:
        return {"mi": mi}
    if protocol == FULL:
        # Same wrap convention as the earlier carrier-envelope locking calculation.
        cycles = np.maximum((np.diff(phase, axis=1) < -np.pi).sum(1) - 1, 0)
        r = np.array([packet(p, a) for p, a in zip(phase, amp)])
        energy = lambda ab: (np.abs(spec[:, (f >= ab[0]) & (f < ab[1])]) ** 2).sum(1)
        s = np.sqrt(energy(high) / np.maximum((energy((6, 11)) + energy((16, 21))) / 2, 1e-300))
        return {"mi": mi, "cycles": cycles, "r": r, "s": s}

    # Replicate mechanism_indicators for one pair, allowing the slow-sigma adaptation.
    b = np.zeros_like(slow)
    for edges in grid.NARROW:
        band = grid.analytic(spec, f, edges, n)
        a = np.abs(band)
        elevated = a >= grid.ELEVATED * np.median(a, axis=1, keepdims=True)
        b += np.where(elevated, band / np.maximum(a, 1e-300), 0)
    z = (amp - amp.mean(1, keepdims=True)) * np.exp(1j * phase)
    total = z.sum(1, keepdims=True)
    proj = (z * np.conj(total / np.maximum(np.abs(total), 1e-300))).real
    patch = np.maximum(proj.reshape(len(x), -1, grid.PATCH).sum(2), 0)
    persistence = patch.sum(1) ** 2 / np.maximum((patch ** 2).sum(1), 1e-300)
    positive = np.maximum(proj, 0)
    broadband = (positive * np.abs(b)).sum(1) / np.maximum(positive.sum(1), 1e-300)
    h, cycles = np.array([grid._cep(p, w) for p, w in zip(phase, fast)]).T
    ind = dict(rayleigh=cycles * h**2, persistence=persistence, broadband=broadband)
    return {"mi": mi, "cycles": cycles.astype(int), "row": grid.assign(ind)}


def combine(parts):
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


def shard(args):
    data, split, start, end = args
    x = np.load(data / f"{split}_signals.npy", mmap_mode="r").reshape(-1, 6, 6000)[start:end]
    out = {}
    for protocol in PROTOCOLS:
        length = 6000 if protocol == FULL else 1000
        xx = x.reshape(-1, length)
        batch = 120000 // length
        out[protocol] = combine([measure(xx[i:i+batch], protocol, gate_only=split == "train")
                                 for i in range(0, len(xx), batch)])
    return out


def collect(data, split, workers):
    n = sum(COUNTS[split])
    requests = [(data, split, i, min(i+60, n)) for i in range(0, n, 60)]
    parts = []
    with ProcessPoolExecutor(workers) as pool:
        for i, item in enumerate(pool.map(shard, requests)):
            parts.append(item)
            if (i+1) % 100 == 0 or i+1 == len(requests):
                print(f"{split} {min(n, 60*(i+1))}/{n}", flush=True)
    return {p: combine([s[p] for s in parts]) for p in PROTOCOLS}


def gate_stats(x):
    valid = np.isfinite(x)
    q75, q90 = np.quantile(x[valid], [0.75, 0.90])
    return dict(q75=float(q75), q90=float(q90), valid=int(valid.sum()), excluded=int((~valid).sum()))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--plan", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()
    _, receipt = verify(args.plan, args.data, "train")
    train = collect(args.data, "train", args.workers)
    gates = {p: gate_stats(train[p]["mi"]) for p in PROTOCOLS}
    save(args.out, dict(receipt=receipt, gates=gates))


if __name__ == "__main__":
    main()
