"""Extract CPU-only train features and verify the original patient and duplicate boundaries."""
import hashlib
import json
import os
from pathlib import Path
from time import monotonic

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = Path("/data2/zz5070/CFM4EEG-rebuild-20261021")
DATA = dict(tuev="data/processed/tuev", iiic="alignment-20261231/data/processed/iiic")
PATIENT = dict(tuev="cross-20261230/tuev", iiic="iiic-patients-20261231")
TABLE = dict(tuev="heldout-20261231/tuev", iiic="heldout-20261231/iiic-patient")
EXPECTED = dict(tuev=(68445, 232, 1000), iiic=(73637, 862, 2000))
TABLE_SHA = {
    "tuev": ("e8e08f7ab19dab4ddc268684cfdbdd50df6f58e66f92cb64ebfc8200e6460f31",
             "7820c56346cdc449b4d951db1a5ff793c5615ac8505690b0e2a36412eb2f2700"),
    "iiic": ("940d121415842436bfb67a1a5cd169c0f1316ab6e9926aa4ed67bc18ff3b9a36",
             "df39830a99fe815892219c211c017103afdde05b7ae7d28521b84d3f0a948f7b")}
PLAN_SHA = "596685c6f4931854cf7dba32fae745ec6e6315cc3f166c2ecfddfe0f5a2392c6"
WORKERS = 6
WIDTH = 936


def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write_json(path, obj):
    with Path(path).open("x") as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write("\n")


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def guard():
    require(HERE == ROOT / "shape-20270101" and Path.cwd() == HERE, "private CPU folder only")
    require(os.nice(0) >= 10 and os.environ.get("CUDA_VISIBLE_DEVICES") == "", "CPU restrictions")
    require(all(os.environ.get(k) == "1" for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS")), "thread cap")
    require(sha("plan.md") == PLAN_SHA, "plan changed")
    require(sum(p.stat().st_size for p in HERE.rglob("*") if p.is_file()) < 1_900_000_000, "storage cap")


def load_design(d):
    n, npatients, length = EXPECTED[d]
    table = ROOT / TABLE[d]
    require(tuple(sha(table / k) for k in ("folds.npz", "removed.npz")) == TABLE_SHA[d], "wrong fold table")
    y = np.load(ROOT / DATA[d] / "train_labels.npy", allow_pickle=False).reshape(-1).astype("i8")
    patient = np.load(ROOT / PATIENT[d] / "train_patient.npy", allow_pickle=False).reshape(-1)
    g = np.unique(patient, return_inverse=True)[1].reshape(-1)
    with np.load(table / "folds.npz", allow_pickle=False) as file:
        require(np.array_equal(y, file["y"]), "train label order mismatch")
        f, inner, u = (file[k].astype("i8") for k in ("outer", "inner", "unit"))
    require(len(y) == len(g) == n and np.array_equal(np.unique(y), np.arange(6)), "wrong training rows")
    require(npatients == len(np.unique(u)) == len(np.unique(g)) ==
            len(np.unique(np.column_stack((g, u, f, inner)), axis=0)), "patient mapping mismatch")
    require(all(np.array_equal(np.unique(a), np.arange(4)) for a in (f, inner)), "expected four folds")
    with np.load(table / "removed.npz", allow_pickle=False) as file:
        removed = [file[f"fold{h}"].astype("i8") for h in range(4)]
    return y, g, f, inner, removed


def split_folds(design, wave):
    y, g, outer, inner, removed = design
    parts = []
    summary = []
    for h in range(4):
        held = np.flatnonzero(outer == h)
        take = outer != h
        purge = np.flatnonzero(take & np.isin(wave, wave[held]))
        require(np.array_equal(purge, np.sort(removed[h])), "raw waveform and outer purge table disagree")
        take[purge] = False
        cal = np.flatnonzero(take & (inner == 0))
        train = np.flatnonzero(take & (inner != 0))
        repeated = np.isin(wave[train], wave[cal])
        fit = train[~repeated]
        pack = fit, cal, held
        stats = {}
        for i, (k, a) in enumerate(zip(("fit", "calibrate", "held"), pack)):
            for b in pack[:i]:
                require(not np.intersect1d(g[a], g[b]).size, "patient overlap")
                require(not np.intersect1d(wave[a], wave[b]).size, "waveform overlap")
            counts = np.bincount(y[a], minlength=6)
            require(counts.min() > 0, "missing class")
            stats[k] = dict(n=len(a), patients=len(np.unique(g[a])), class_n=counts.tolist())
        parts.append(pack)
        summary.append(dict(fold=h, removed_outer=len(purge), removed_inner=int(repeated.sum()),
                            patient_overlap=0, waveform_overlap=0, **stats))
    require(np.array_equal(np.sort(np.concatenate([p[2] for p in parts])), np.arange(len(g))), "OOF coverage")
    return parts, summary


def paths(d):
    return Path(d + "_features.npy"), Path(d + "_wave.npy"), Path(d + "_audit.json")


def source():
    return {k: sha(k) for k in ("prepare.py", "shape_features.py", "cfc_atlas_features.py", "plan.md")}


def extract_one(d):
    from shape_features import extract, DIMS, SLICES
    guard()
    design = load_design(d)
    y, g = design[:2]
    n, ng, length = EXPECTED[d]
    x = np.load(ROOT / DATA[d] / "train_signals.npy", mmap_mode="r", allow_pickle=False)
    require(x.shape == (n, 16, length) and x.dtype == np.float32, "wrong waveform layout")
    target, waves, audit = paths(d)
    require(not any(p.exists() for p in paths(d)), "existing cache")
    require(sum(DIMS.values()) == WIDTH, "column count")
    arr = np.lib.format.open_memmap(target, mode="w+", dtype="f4", shape=(n, WIDTH))
    hashes = np.lib.format.open_memmap(waves, mode="w+", dtype="V32", shape=(n,))
    zeros = np.zeros(n, dtype=bool)
    # The parent hashes exact float32 rows and counts zeros. Six single-thread
    # children write disjoint feature ranges only. No signal leaves the machine.
    began = monotonic()
    ids = []
    for worker, bounds in enumerate(np.array_split(np.arange(n), WORKERS)):
        pid = os.fork()
        if not pid:
            try:
                start, stop = int(bounds[0]), int(bounds[-1]) + 1
                for a in range(start, stop, 16):
                    b = min(a + 16, stop)
                    arr[a:b] = extract(x[a:b], d, a)
                    if worker == 0 and ((a-start) % 2048 == 0 or b == stop):
                        print(d, "worker 1/6", b-start, "/", stop-start, round(monotonic()-began, 1), flush=True)
                os._exit(0)
            except BaseException:
                import traceback
                traceback.print_exc()
                os._exit(1)
        ids.append(pid)
    for i in range(0, n, 512):
        batch = np.array(x[i:i+512], order="C")
        zeros[i:i+len(batch)] = ~(batch != 0).any(axis=(1, 2))
        batch[batch == 0] = 0  # canonicalize signed zero
        for j, row in enumerate(batch):
            hashes[i+j] = np.void(hashlib.sha256(row).digest())
    status = [os.waitpid(pid, 0)[1] for pid in ids]
    require(not any(status), f"failed extraction {status}")
    arr.flush()
    hashes.flush()
    wave = np.unique(hashes, return_inverse=True)[1].reshape(-1)
    _, summary = split_folds(design, wave)
    require(np.isnan(arr[zeros]).all(), "all-zero window produced usable columns")
    require(np.isfinite(arr).any(0).all() and not np.isinf(arr).any(), "invalid feature range")
    # Check a small deterministic replay across shard boundaries.
    for i in np.linspace(0, n - 1, 8, dtype=int):
        ref = extract(x[i:i+1], d, int(i))
        require(np.allclose(arr[i:i+1], ref, rtol=2e-5, atol=2e-5, equal_nan=True), "cache replay mismatch")
    stats = dict(dataset=d, train_windows=n, patients=ng, train_class_n=np.bincount(y).tolist(),
                 class_patients=[len(np.unique(g[y == k])) for k in range(6)],
                 zero_n=int(zeros.sum()), unique_waveforms=len(np.unique(wave)), folds=summary,
                 missing_windows={k:int(np.isnan(arr[:, s]).any(1).sum()) for k, s in SLICES.items()},
                 columns=DIMS, fold_hashes=TABLE_SHA[d], source=source(), cache_sha=sha(target),
                 wave_file_sha=sha(waves), replay_n=8, seconds=round(monotonic() - began, 1))
    write_json(audit, stats)
    print(d, "complete", n, "zero", stats["zero_n"], "seconds", stats["seconds"], flush=True)


def reopen(d):
    guard()
    target, waves, audit = paths(d)
    stats = json.loads(audit.read_text())
    require(stats["source"] == source() and stats["cache_sha"] == sha(target)
            and stats["wave_file_sha"] == sha(waves), "source/cache changed")
    design = load_design(d)
    hashes = np.load(waves, allow_pickle=False)
    wave = np.unique(hashes, return_inverse=True)[1].reshape(-1)
    folds, summary = split_folds(design, wave)
    require(summary == stats["folds"], "fold recheck")
    return np.load(target, mmap_mode="r", allow_pickle=False), design[0], design[1], folds, stats


if __name__ == "__main__":
    import torch
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    guard()
    for dataset in ("tuev", "iiic"):
        extract_one(dataset)
    guard()
