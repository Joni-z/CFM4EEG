"""Reproduce the frequency and PAC subset of the 2026-12-09 feature cache.

Run in a private output directory. Intermediate arrays and hashes of individual
waveforms must stay private. See experiments/audits/v6-atlas-plan.md.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy import fft, special

PLAN = "ca5485b96794a852ce8435733900414c14c34d37e121d8ec9c0ec4eb4bec54d4"
SPLITS = ("train", "val", "test")
# Use the archived train/validation partition of TUAB and enriched CHB-MIT.
COHORTS = {
    "tuev": ((68445, 15487, 29421), "5fd1f6a4162aecc165a53a9de38832f5e9c81e02c2e201704ee41032c184f661"),
    "iiic": ((73637, 15778, 15780), "3c9d3e148c6cb3f07d4e7861d321bf5a47bbba9327897850b265b6f2d71ab715"),
    "tusz": ((326668, 156395, 46091), "e751cc2012f4a47aa55ea77e24cab32e8d09c32e8609dcd817556338330947bf"),
    "isruc": ((69420, 9360, 8700), "bb08a6596a766d4ced275edeb9a6ce362703092198f2ad1967ee1ea2f53063d8"),
    "tuab": ((297103, 75407, 36945), "e8ba289fb18e6b9cea0330fcefafb5bd676bdc9384b2ea2ce5ac3f6e7faab292"),
    "chbmit": ((316205, 21184, 17386), "3c9979b8fb0a00e9f0d49fbe07bba7a6572b757c0a13ed21fa21438913e43842"),
}
FRESH = ("tuab", "chbmit")
CACHE = tuple(k for k in COHORTS if k not in FRESH)
SHARD = 8000


def sha(path):
    with Path(path).open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def write_json(path, content):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(content, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def paths(root, dataset):
    source = "data" if dataset in FRESH else "CFM4EEG-rebuild-20261021/data"
    return (root / source / "processed" / dataset,
            root / "CFM4EEG-priors-20261209" / "features" / dataset)


def check_manifest(data, dataset):
    path = data / "manifest.json"
    require(sha(path) == COHORTS[dataset][1], f"Manifest mismatch {dataset}")
    manifest = json.loads(path.read_text())
    for split, n in zip(SPLITS, COHORTS[dataset][0]):
        spec = manifest["splits"][split]
        require(spec.get("n_epochs", spec["n_windows"]) == n, (dataset, split, n))
        if dataset == "chbmit":
            require(spec["n_augmented_positive"] == dict(train=1781, val=90, test=162)[split],
                    "CHB-MIT must use the enriched split")
    return manifest


def entropy(p):
    return special.entr(p).sum(axis=-1) / np.log(p.shape[-1])


def tort(phase, amplitude):
    """Mean fast amplitude per slow-phase bin; empty bins contribute zero."""
    k = 18
    idx = np.floor((phase + np.pi) * (k / (2 * np.pi))).astype("i4").clip(0, k - 1)
    offsets = (np.arange(np.prod(idx.shape[:-1])) * k).reshape(*idx.shape[:-1], 1)
    code = (idx + offsets).ravel()
    size = k * offsets.size
    totals = np.bincount(code, weights=amplitude.ravel(), minlength=size)
    counts = np.bincount(code, minlength=size)
    means = (totals / np.maximum(counts, 1)).reshape(*idx.shape[:-1], k)
    return 1 - entropy(means / means.sum(-1, keepdims=True))


@np.errstate(divide="ignore", invalid="ignore", over="ignore")
def extract(raw, dataset):
    """Return [window, channel, 19]. Same FFT/slice/precision as step 1."""
    x = np.asarray(raw, dtype=np.float64)
    f = fft.rfftfreq(x.shape[-1], 1 / 200)
    z = fft.rfft(x)
    edges = np.searchsorted(f, [.5, 4, 8, 13, 30, {"isruc": 35, "iiic": 40}.get(dataset, 45)])
    bands = [slice(a, b) for a, b in zip(edges, edges[1:])]
    whole = slice(edges[0], edges[-1])
    powers = np.stack([(z[..., s].real**2 + z[..., s].imag**2).sum(-1) for s in bands], -1)
    logged = np.log(powers)
    total = powers.sum(-1, keepdims=True)
    psd = np.abs(z[..., whole])**2 / total
    freq = f[whole]
    edge = freq[(np.cumsum(psd, axis=-1) >= .95).argmax(-1)]
    edge = np.where(total[..., 0] > 0, edge, np.nan)
    output = [*logged.transpose(2, 0, 1), *(powers / total).transpose(2, 0, 1),
              logged[..., 1] - logged[..., 3], logged[..., 0] - logged[..., 2],
              logged[..., 1] - logged[..., 2], entropy(psd), psd @ freq, edge]
    source = np.zeros(x.shape, np.complex128)
    phases, amplitudes = [], []
    for i, band in enumerate(bands):
        source[..., band] = 2 * z[..., band]
        analytic = fft.ifft(source)
        source[..., band] = 0
        if i < 3:
            phases.append(np.angle(analytic))
        else:
            amplitudes.append(np.abs(analytic))
    output.extend(tort(p, amplitudes[min(i, 1)]) for i, p in enumerate(phases))
    return np.stack(output, axis=-1).astype("f4")


def summarize(x):
    q = np.quantile(x, [.25, .5, .75], axis=1)
    values = [x.mean(1, dtype="f8"), x.std(1, dtype="f8"), x.min(1), x.max(1), q[1], q[2] - q[0]]
    return np.stack(values, -1).reshape(len(x), -1)


def chunks():
    for dataset in FRESH:
        for split, n in zip(SPLITS, COHORTS[dataset][0]):
            for start in range(0, n, SHARD):
                yield dataset, split, start, min(n, start + SHARD)


def shard_path(folder, split, start):
    return folder / "shards" / f"{split}_{start:07}.npy"


def extract_shard(root, out, idx):
    dataset, split, start, end = list(chunks())[idx]
    data, _ = paths(root, dataset)
    check_manifest(data, dataset)
    x = np.load(data / f"{split}_signals.npy", mmap_mode="r")
    path = shard_path(out / dataset, split, start)
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.empty((end - start, 16, 19), dtype="f4")
    for j in range(start, end, 32):
        arr[j - start:j - start + 32] = extract(x[j:min(end, j + 32)], dataset)
    np.save(path, arr)
    receipt = dict(dataset=dataset, split=split, start=start, end=end, sha256=sha(path),
                   code=sha(__file__), plan=PLAN)
    write_json(path.with_suffix(".json"), receipt)
    print(receipt, flush=True)


def merge_shards(out, d, split, n, medians):
    x = np.empty((n, 16, 19), dtype="f4")
    for start in range(0, n, SHARD):
        path = shard_path(out / d, split, start)
        end = min(start + SHARD, n)
        expected = dict(dataset=d, split=split, start=start, end=end, sha256=sha(path),
                        code=sha(__file__), plan=PLAN)
        require(json.loads(path.with_suffix(".json").read_text()) == expected, path.name)
        values = np.load(path)
        require(values.shape == (end - start, 16, 19) and values.dtype == np.float32, path.name)
        x[start:end] = values
    missing = []
    for j in range(x.shape[-1]):
        vals = x[..., j]
        valid = np.isfinite(vals)
        if split == "train":
            medians.append(float(np.median(vals[valid])))
        missing.append(int((~valid).sum()))
        vals[~valid] = medians[j]
    return x, missing


def existing(features, split, qc):
    arrays, missing, medians = [], [], []
    for key, count in (("frequency", 16), ("cross_frequency", 3)):
        raw = np.load(features / f"{split}_{key}.npy", mmap_mode="r")
        stats = qc[key][split]
        require(list(raw.shape) == stats["shape"] and raw.dtype == np.float32, key)
        arrays.append(raw[..., :count])
        missing.extend([int(a + b) for a, b in zip(stats["nan"][:count], stats["inf"][:count])])
        medians.extend(qc[key]["train_median"][:count])
    return np.concatenate(arrays, -1), missing, medians


def check_sample(raw, d, x, medians):
    sampled = np.unique(np.linspace(0, len(x) - 1, 25, dtype=int))
    direct = extract(raw[sampled], d)
    direct = np.where(np.isfinite(direct), direct, np.array(medians, dtype="f4"))
    np.testing.assert_allclose(direct, x[sampled], rtol=1e-6, atol=1e-7)
    return dict(n=int(len(sampled)), max_error=float(np.max(np.abs(direct - x[sampled]))))


def prepare(root, out, d):
    data, features = paths(root, d)
    spec = check_manifest(data, d)
    folder = out / d
    folder.mkdir(parents=True, exist_ok=True)
    hashes = {}
    qc = {}
    if d in CACHE:
        accepted = json.loads((data / "ACCEPTED.json").read_text())
        require(accepted["status"] == "accepted" and accepted["manifest_sha256"] == COHORTS[d][1], d)
        hashes = {p: f["sha256"] for p, f in accepted["files"].items()}
        qc = json.loads((features / "qc.json").read_text())
    report = dict(plan=PLAN, code=sha(__file__), dataset=d, manifest=COHORTS[d][1],
                  origin="20261209 cache" if d in CACHE else "extracted", splits={})
    medians = []
    for split, n in zip(SPLITS, COHORTS[d][0]):
        labels = np.load(data / f"{split}_labels.npy").reshape(-1)
        signals = np.load(data / f"{split}_signals.npy", mmap_mode="r")
        meta = spec["splits"][split]
        require(list(signals.shape) == [meta["n_windows"], *meta["shape"]], (d, split))
        raw = signals.reshape(-1, *signals.shape[-2:])
        counts = {str(i): int(a) for i, a in enumerate(np.bincount(labels))}
        require(counts == meta["class_counts"] and len(raw) == len(labels) == n, (d, split))
        files = {}
        for key in ("signals", "labels"):
            name = f"{split}_{key}.npy"
            files[name] = sha(data / name)
            if d in CACHE:
                require(files[name] == hashes[name], name)
        if d in FRESH:
            x, missing = merge_shards(out, d, split, n, medians)
        else:
            x, missing, medians = existing(features, split, qc)
            for key in ("frequency", "cross_frequency"):
                name = f"{split}_{key}.npy"
                files[name] = sha(features / name)
        require(x.shape == (*raw.shape[:2], 19) and np.isfinite(x).all(), (d, split, x.shape))
        check = check_sample(raw, d, x, medians)
        m = np.empty((n, 114), dtype="f8")
        for i in range(0, n, 2048):
            # Slice frequency & PAC separately for bitwise replay of old training summaries.
            v = x[i:i + 2048]
            m[i:i + 2048, :96] = summarize(v[..., :16].copy())
            m[i:i + 2048, 96:] = summarize(v[..., 16:].copy())
        if d in CACHE and split != "test":
            for key, arr in (("frequency", m[:, :96]), ("cross_frequency", m[:, 96:])):
                old = np.load(features.parents[1] / "summary" / d / f"{split}_{key}.npy", mmap_mode="r")
                np.testing.assert_allclose(arr, old[:, :arr.shape[1]], atol=1e-10, rtol=1e-11)
        output = folder / f"{split}_summaries.npy"
        np.save(output, m)
        if split == "test":
            np.save(folder / "mi.npy", x[..., 16:].mean(axis=1))
            files["mi.npy"] = sha(folder / "mi.npy")
            if d == "tuev":
                # Aggregate weights only. No signal identifiers leave this process.
                keys = [hashlib.sha256(np.ascontiguousarray(w)).digest() for w in raw]
                _, ix, size = np.unique(keys, return_inverse=True, return_counts=True)
                np.save(folder / "weights.npy", 1.0 / size[ix])
                report["unique_waveforms"] = int(len(size))
                files["weights.npy"] = sha(folder / "weights.npy")
        report["splits"][split] = dict(n=n, counts=counts, subjects=meta["n_subjects"],
                                      missing_by_feature=missing, sample_check=check,
                                      source_sha256=files, summary_sha256=sha(output))
        print(d, split, n, check, flush=True)
    write_json(folder / "inputs.json", report)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, help="Torch scratch root")
    p.add_argument("--out", type=Path)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--shard-count", action="store_true")
    group.add_argument("--extract", type=int)
    group.add_argument("--prepare", choices=COHORTS)
    a = p.parse_args()
    if a.shard_count:
        print(len(list(chunks())))
        return
    require(a.root is not None and a.out is not None, "--root and --out required")
    if a.extract is not None:
        extract_shard(a.root, a.out, a.extract)
    else:
        prepare(a.root, a.out, a.prepare)


if __name__ == "__main__":
    main()
