"""Validate TUEV inputs and replay the saved classifications and probes, CPU only."""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

if __package__:
    from . import mechanism_indicators as mi
else:
    import mechanism_indicators as mi

AUDIT = Path(__file__).resolve().parents[2] / "experiments" / "audits"
CLASSES = ("SPSW", "GPED", "PLED", "EYEM", "ARTF", "BCKG")
SEEDS = (0, 2)
N = 29421
BLOCK = 368
RECORDS = {
    "rot-s0": ("491c3b552f8c14fbfcad", .6846),
    "id-s0": ("b9ede9479bf51f079902", .6164),
    "rot-s2": ("55ab79f81fa6a6377b3e", .7134),
    "id-s2": ("b2b022d79e77cb132bfd", .6991),
}
PLAN_HASH = "6c538a965ca5f4df07af317d1336609655a2dcb9bf627c2f1e20012ad0017bc0"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_text())


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for piece in iter(lambda: f.read(8 << 20), b""):
            digest.update(piece)
    return digest.hexdigest()


def waveform_groups(signals):
    """Group the stored C-order bytes, ignoring labels and model outputs."""
    hashes = [hashlib.sha256(row.tobytes(order="C")).hexdigest() for row in signals]
    _, first, group, count = np.unique(hashes, return_index=True, return_inverse=True,
                                       return_counts=True)
    return group, first, count, first[group] // BLOCK


def kappa(y, pred):
    expected = np.bincount(y, minlength=6) @ np.bincount(pred, minlength=6) / len(y) ** 2
    return float(((pred == y).mean() - expected) / (1 - expected))


def replay_logits(root, labels, source, profile, provenance):
    """Require all four unmodified prediction arrays to match the audits and ledger."""
    previous = csv.field_size_limit(sys.maxsize)
    try:
        with (AUDIT.parent / "runs.csv").open(encoding="utf-8-sig", newline="") as f:
            ledger = {row["record_id"]: row for row in csv.DictReader(f)}
    finally:
        csv.field_size_limit(previous)
    logits = {}
    for tag, (record, expected) in RECORDS.items():
        row = ledger[record]
        mode = "measured" if tag.startswith("rot") else "identity"
        seed = int(tag[-1])
        sub = root / "logits" / f"{tag}-real"
        receipt = read(sub / "result.json")
        require(row["protocol"] == "shared16_29421" and row["dataset"] == "tuev" and
                int(row["seed"]) == seed and int(row["test_windows"]) == N and
                row["encoder_axes"].startswith("双轴") and
                row["run_name"] == f"tuev-range_twoaxis_{mode}_20260917", f"ledger {tag}")
        require(receipt["status"] == "completed" and receipt["coupling"] == "real" and
                receipt["n"] == N and receipt["trained_mode"] == mode and
                receipt["job"]["tag"] == tag and receipt["job"]["seed"] == seed and
                receipt["labels_sha256"] == provenance["data"]["test_labels.npy"],
                f"receipt {tag}")
        digest = sha(sub / "test_logits.npy")
        require(digest == receipt["logits_sha256"] ==
                source["compute"]["logits_runs"][f"{tag}-real"]["logits_sha256"], f"logits {tag}")
        weights = sha(root / "weights" / f"{tag}.pt")
        key = "real" if mode == "measured" else "identity"
        require(weights == receipt["job"]["checkpoint_sha256"] ==
                source["use"][f"s{seed}"]["checkpoints"][key] ==
                profile["models"][tag]["checkpoint_sha256"], f"weights {tag}")
        z = np.load(sub / "test_logits.npy")
        require(z.shape == (N, 6) and np.isfinite(z).all(), f"shape {tag}")
        pred = z.argmax(1)
        score = kappa(labels, pred)
        require(round(score, 4) == expected and abs(score - float(row["cohen_kappa"])) < 1.e-12
                and abs(score - source["recorded_kappa"][tag]) < 1.e-12, f"κ {tag}")
        for c, name in enumerate(CLASSES):
            recall = (pred[labels == c] == c).mean()
            ref = source["use"][f"s{seed}"]["classes"][name]["recall"][key]["value"]
            require(abs(recall - ref) < 1.e-12, f"recall {tag} {name}")
        logits[tag] = z
        provenance["models"][tag] = dict(record_id=record, kappa=score, logits_sha256=digest,
                                          weights_sha256=weights,
                                          historical_inference_sha256=receipt["code_sha256"])
    return logits


def replay_features(signals, first, group, features, grid, provenance):
    """Recreate the inputs of each row using the first copy of each distinct waveform."""
    pac = np.load(features / "test_cross_frequency.npy")[:, :, :3]
    freq = np.load(features / "test_frequency.npy")[:, :, :5]
    with np.load(grid / "test_indicators.npz") as z:
        saved = {key: z[key] for key in ("mi", "persistence", "cycles")}
    require(pac.shape == (N, 16, 3) and freq.shape == (N, 16, 5), "test feature dimensions")
    require(np.array_equal(pac, saved["mi"]), "X001–003 differ from saved indicator rows")
    restored = {name: np.empty((len(first), 16, 3), np.float32) for name in saved}
    bands = np.empty((len(first), 16, 5), np.float32)
    bins = np.fft.rfftfreq(1000, d=1 / 200)
    for start in range(0, len(first), 32):
        sl = slice(start, start + 32)
        x = np.asarray(signals[first[sl]], dtype=np.float64)
        spectrum = np.fft.rfft(x)
        power = spectrum.real ** 2 + spectrum.imag ** 2
        for j, (lo, hi) in enumerate(mi.BANDS.values()):
            bands[sl, :, j] = np.log(power[:, :, (bins >= lo) & (bins < hi)].sum(-1))
        raw = mi.indicators(x.reshape(-1, 1000))
        for name in restored:
            restored[name][sl] = raw[name].reshape(len(x), 16, 3)
    gaps = {name: float(np.max(np.abs(raw[group] - saved[name]))) for name, raw in restored.items()}
    gaps["F001-F005"] = float(np.max(np.abs(freq - bands[group])))
    require(gaps["cycles"] == 0 and gaps["mi"] < 1.e-6 and gaps["persistence"] < 1.e-5 and
            gaps["F001-F005"] < 1.e-5, f"row replay mismatch {gaps}")
    provenance["max_abs_replay_gap"] = gaps
    return pac, freq.astype(float).mean(axis=1), saved


def summarize(x):
    """Repeat the channel aggregation and scaling used by feature_profile_ridge.py."""
    x = x.astype(float)
    lo, median, hi = np.quantile(x, [.25, .5, .75], axis=1)
    summaries = np.stack([x.mean(1), x.std(1), x.min(1), x.max(1), median, hi - lo], axis=-1)
    return summaries.reshape(len(x), -1)


def standardize(train, test):
    lo, center, hi = np.quantile(train, [.25, .5, .75], axis=0)
    std = train.std(0)
    scale = np.where(hi - lo > 1.e-8, hi - lo, np.where(std > 1.e-8, std, 1.))
    center = np.where(hi - lo > 1.e-8, center, train.mean(0))
    return ((test - center) / scale).astype(np.float32).astype(float)


def replay_readout(root, profile, train, pac, first, group, provenance):
    target = standardize(summarize(train), summarize(pac))
    variance = target.var(0)
    require(np.all(variance > 0), "constant PAC target")
    outputs, errors, clipped, header = {}, {}, {}, {}
    for tag in RECORDS:
        p = root / "readout" / tag
        meta = read(p / "result.json")
        original = profile["models"][tag]
        require(meta["status"] == "completed" and
                meta["extraction"]["checkpoint_sha256"] == original["checkpoint_sha256"] and
                meta["extraction"]["files"] == original["representation_sha256"] and
                meta["targets"]["hashes"] == profile["targets"]["hashes"], f"probe identity {tag}")
        digest = sha(p / "test_predictions.npz")
        require(digest == meta["prediction_sha256"] == original["prediction_sha256"],
                f"probe predictions {tag}")
        header[tag] = sha(p / "test_targets.npy")
        columns = np.concatenate([6 * i + np.arange(6)
                                  for i in meta["families"]["cross_frequency"][:3]])
        saved = np.load(p / "test_targets.npy", mmap_mode="r")[:, columns]
        require(np.array_equal(target, saved), f"probe target order {tag}")
        with np.load(p / "test_predictions.npz") as z:
            pred = z["tokenizer"][:, columns].astype(float)
        gap = float(np.max(np.abs(pred - pred[first[group]])))
        require(np.isfinite(pred).all() and gap < 1.e-3, f"duplicated probe rows {tag} {gap}")
        provenance["models"][tag].update(probe_sha256=digest, duplicate_probe_max_abs=gap)
        errors[tag] = (pred - target) ** 2 / variance
        clipped[tag] = float(np.maximum(0., 1 - errors[tag].mean(0)).mean())
    require(len(set(header.values())) == 1, "target arrays differ")
    provenance["test_targets_sha256"] = header["rot-s0"]
    for seed in SEEDS:
        rot, identity = f"rot-s{seed}", f"id-s{seed}"
        ref = profile["compare"][f"s{seed}"]["scopes"]["tokenizer"]["groups"]["PAC (X001-X003)"]
        for tag, key in ((rot, "a"), (identity, "b")):
            require(abs(clipped[tag] - ref[key]) < 1.e-6, f"clipped PAC readout {tag}")
        outputs[seed] = (errors[identity] - errors[rot]).mean(1)
        provenance["probe_replay"][f"s{seed}"] = dict(
            rotation_clipped_r2=clipped[rot], identity_clipped_r2=clipped[identity],
            clipped_delta_r2=clipped[rot] - clipped[identity],
            unclipped_delta_r2=float(outputs[seed].mean()))
    return np.column_stack(list(outputs.values()))


def load_inputs(maintenance):
    """Revalidate frozen receipts, replay all inputs and return compact, paired arrays."""
    root = maintenance / "op-source-attribution-20261213"
    grid = maintenance / "op-mechanism-grid-20261214"
    data = root / "data/tuev"
    feature = root / "features/tuev"
    require(sha(AUDIT / "v6-bridge-plan.md") == PLAN_HASH, "plan changed")
    source = read(AUDIT / "tuev-source-attribution-20261213.json")
    profile = read(AUDIT / "feature-profile-tuev-20261213.json")
    mechanism = read(AUDIT / "tuev-mechanism-grid-20261214.json")
    provenance = dict(data={}, models={}, features={}, probe_replay={}, plan_sha256=PLAN_HASH)
    accepted = read(data / "ACCEPTED.json")
    require(accepted["status"] == "accepted", "unaccepted cache")
    for name in ("test_signals.npy", "test_labels.npy", "manifest.json"):
        digest = sha(data / name)
        require(digest == accepted["files"][name]["sha256"], f"cache {name}")
        provenance["data"][name] = digest
    require(provenance["data"]["manifest.json"] == profile["data"]["manifest_sha256"] and
            provenance["data"]["test_signals.npy"] == profile["data"]["signal_sha256"]["test_signals.npy"]
            and provenance["data"]["test_labels.npy"] == source["signal"]["inputs"]["test_labels.npy"],
            "cross-audit data identity")
    y = np.load(data / "test_labels.npy")
    signals = np.load(data / "test_signals.npy", mmap_mode="r")
    require(y.shape == (N,) and signals.shape == (N, 16, 1000), "cache shape")
    logits = replay_logits(root, y, source, profile, provenance)
    group, first, count, block = waveform_groups(signals)
    require(len(first) == 3243, "waveform count changed")
    conflict = np.unique(group[y != y[first[group]]])
    provenance["waveforms"] = dict(rows=N, distinct=len(first), max_copies=int(count.max()),
                                    singletons=int((count == 1).sum()), conflicting=len(conflict),
                                    conflicting_rows=int(count[conflict].sum()),
                                    reassigned_rows=int((block != np.arange(N) // BLOCK).sum()),
                                    blocks=int(np.unique(block).size))
    for tag, z in logits.items():
        gap = float(np.max(np.abs(z - z[first[group]])))
        require(gap < 1.e-3, f"logit order {tag} {gap}")
        provenance["models"][tag]["duplicate_logit_max_abs"] = gap
    for name in ("test_frequency.npy", "test_cross_frequency.npy", "train_cross_frequency.npy"):
        digest = sha(feature / name)
        require(digest == profile["targets"]["hashes"][name] == source["signal"]["inputs"][name],
                f"target feature {name}")
        provenance["features"][name] = digest
    train = np.load(feature / "train_cross_frequency.npy")[:, :, :3]
    frozen = read(grid / "thresholds.json")
    gate = float(frozen["gate"][0])
    require(frozen == mechanism["grid"]["gate"] and
            abs(float(np.quantile(train[:, :, 0].astype(float), .9)) - gate) < 1.e-10 and
            gate == .023871256038546562, "training gate mismatch")
    require(sha(Path(mi.__file__)) == mechanism["code_sha256"]["mechanism_indicators.py"],
            "mechanism implementation changed")
    provenance["features"]["test_indicators.npz"] = sha(grid / "test_indicators.npz")
    provenance["gate"] = gate
    pac, power, saved = replay_features(signals, first, group, feature, grid, provenance)
    probe = replay_readout(root, profile, train, pac, first, group, provenance)
    mask = pac[:, :, 0].astype(float) >= gate
    present = mask.any(1)
    require(int(mask.sum()) == 52202 and int((~present).sum()) == 21098,
            "coupled count differs from grid")

    def channel_median(name):
        out = np.full(N, np.nan)
        vals = saved[name][present, :, 0].astype(float)
        out[present] = np.nanmedian(np.where(mask[present], vals, np.nan), axis=1)
        require(np.isfinite(out[present]).all(), f"missing {name}")
        return out

    hit = {k: (z.argmax(1) == y).astype(float) for k, z in logits.items()}
    rot = np.column_stack([hit[f"rot-s{s}"] for s in SEEDS])
    identity = np.column_stack([hit[f"id-s{s}"] for s in SEEDS])
    arrays = dict(y=y, group=group, first=first, count=count, block=block, power=power,
                  persistence=channel_median("persistence"), cycles=channel_median("cycles"),
                  probe=probe, rot=rot, identity=identity)
    return provenance, arrays
