"""Ridge readout of Tang et al.'s 63 EEG descriptors from frozen representations.

Targets are the per-channel descriptors of Tang et al. (arXiv:2605.11410v2,
Appendix A), summarized across channels by mean, std, min, max, median and
IQR, then robust-scaled with train statistics. For every endpoint the ridge is
fit on train; alpha and endpoint are chosen per descriptor on validation; test
R2 clips each summary at zero before averaging (Tang et al., Appendix C.5).
A permuted-train-target fit gives a chance floor for every descriptor.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from paclock_bench.probing.real_eeg import ALPHAS, R2Moments, RidgeMoments, robust_scale  # noqa: E402

FAMILIES = dict(frequency=16, time_domain=10, time_frequency=11, complexity=7,
                cross_frequency=5, cross_channel=14)
CROSS_FREQUENCY = ("X001_PAC_delta_beta", "X002_PAC_theta_gamma", "X003_PAC_alpha_gamma",
                   "X004_AAC_theta_gamma", "X005_AAC_delta_gamma")
SPLITS = ("train", "val", "test")
CHUNK = 4096


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 24), b""):
            digest.update(chunk)
    return digest.hexdigest()


def feature_names() -> list[str]:
    names = []
    for family, width in FAMILIES.items():
        if family == "cross_frequency":
            names += list(CROSS_FREQUENCY)
        else:
            names += [f"{family}_{i:02d}" for i in range(width)]
    return names


def summarize(data: np.ndarray) -> np.ndarray:
    """(windows, channels, width) -> (windows, width * 6), descriptor-major."""
    quant = np.quantile(data, [.25, .5, .75], axis=1)
    values = [data.mean(1, dtype="f8"), data.std(1, dtype="f8"), data.min(1), data.max(1),
              quant[1], quant[2] - quant[0]]
    return np.stack(values, axis=-1).reshape(len(data), -1)


def load_targets(root: Path) -> tuple[dict, dict]:
    raw = {s: np.concatenate([summarize(np.load(root / f"{s}_{f}.npy").astype(np.float64))
                              for f in FAMILIES], 1) for s in SPLITS}
    median = np.nanmedian(raw["train"], axis=0)
    replaced = {}
    for split, value in raw.items():
        bad = ~np.isfinite(value)
        replaced[split] = int(bad.sum())
        value[bad] = np.broadcast_to(median, value.shape)[bad]
    center, scale = robust_scale(raw["train"])
    return {s: (v - center) / scale for s, v in raw.items()}, dict(
        imputed_elements=replaced, hashes={f"{s}_{f}.npy": sha256(root / f"{s}_{f}.npy")
                                           for s in SPLITS for f in FAMILIES})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reps", type=Path, required=True)
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if (args.out / "result.json").exists():
        raise FileExistsError("Preserving completed readout " + str(args.out))
    extraction = json.loads((args.reps / "result.json").read_text())
    endpoints = extraction["endpoints"]
    target, provenance = load_targets(args.features)
    names = feature_names()
    outputs = target["train"].shape[1]
    if outputs != len(names) * 6:
        raise ValueError("Unexpected descriptor width")
    reps = {s: np.load(args.reps / f"{s}_reps.npy", mmap_mode="r") for s in SPLITS}
    for split in SPLITS:
        if len(reps[split]) != len(target[split]):
            raise ValueError("Representation/target row mismatch in " + split)
    permutation = np.random.default_rng(4311).permutation(len(target["train"]))
    shuffled_train = target["train"][permutation]
    # Fit true and permuted-target ridges for every endpoint and alpha.
    fits = {}
    for e, name in enumerate(endpoints):
        moments = RidgeMoments(reps["train"].shape[2], 2 * outputs)
        for start in range(0, len(target["train"]), CHUNK):
            stop = start + CHUNK
            y = np.concatenate((target["train"][start:stop], shuffled_train[start:stop]), 1)
            moments.update(np.asarray(reps["train"][start:stop, e], np.float64), y)
        fits[name] = [moments.fit(alpha) for alpha in ALPHAS]

    def score(split: str, e: int, name: str) -> np.ndarray:
        """Grouped R2 [alpha, true/permuted, descriptor] on one split."""
        result = np.empty((len(ALPHAS), 2, len(names)))
        for a, (coef, intercept) in enumerate(fits[name]):
            moments = R2Moments(2 * outputs)
            for start in range(0, len(target[split]), CHUNK):
                stop = start + CHUNK
                y = target[split][start:stop]
                prediction = np.asarray(reps[split][start:stop, e], np.float64) @ coef + intercept
                moments.update(np.concatenate((y, y), 1), prediction)
            result[a] = moments.groups().reshape(2, len(names))
        return result

    validation = {name: score("val", e, name) for e, name in enumerate(endpoints)}
    scopes = {"tokenizer": ["tokenizer"], "encoder_peak": endpoints[1:]}
    selection, test_r2, predictions = {}, {}, {}
    for scope, candidates in scopes.items():
        chosen = []
        for d in range(len(names)):
            options = [(validation[n][a, 0, d], n, a) for n in candidates for a in range(len(ALPHAS))]
            best, endpoint, alpha = max(options, key=lambda item: item[0])
            chosen.append(dict(descriptor=names[d], endpoint=endpoint, alpha=ALPHAS[alpha],
                               alpha_index=alpha, validation_r2=float(best),
                               validation_permuted_max=float(max(validation[n][a, 1, d]
                                   for n in candidates for a in range(len(ALPHAS))))))
        prediction = np.empty((len(target["test"]), outputs), np.float32)
        for d, entry in enumerate(chosen):
            e = endpoints.index(entry["endpoint"])
            coef, intercept = fits[entry["endpoint"]][entry["alpha_index"]]
            columns = slice(6 * d, 6 * d + 6)
            prediction[:, columns] = (np.asarray(reps["test"][:, e], np.float64) @ coef[:, columns]
                                      + intercept[columns])
        moments = R2Moments(outputs)
        moments.update(target["test"], prediction)
        grouped = moments.groups()
        for d, entry in enumerate(chosen):
            entry["test_r2"] = float(grouped[d])
        selection[scope], test_r2[scope], predictions[scope] = chosen, grouped.tolist(), prediction
    np.savez(args.out / "test_predictions.npz", **predictions)
    np.save(args.out / "test_targets.npy", target["test"].astype(np.float32))
    families = {}
    cursor = 0
    for family, width in FAMILIES.items():
        families[family] = list(range(cursor, cursor + width))
        cursor += width
    result = dict(status="completed", descriptors=names, families=families, endpoints=endpoints,
                  alphas=list(ALPHAS), selection=selection, test_r2=test_r2,
                  validation_grid={k: v.tolist() for k, v in validation.items()},
                  extraction=dict(path=str(args.reps), files=extraction["files"],
                                  checkpoint_sha256=extraction["job"]["checkpoint_sha256"],
                                  training_mode=extraction.get("training_mode")),
                  targets=provenance, summaries=["mean", "std", "min", "max", "median", "iqr"],
                  code_sha256=sha256(Path(__file__)),
                  prediction_sha256=sha256(args.out / "test_predictions.npz"))
    (args.out / "result.json").write_text(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
