"""Exploratory filter swaps and existing IIIC token conditioning after L1."""
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np
from sklearn.metrics import roc_auc_score

if __package__:
    from . import centering_features as cf, centering_stats as cs
else:
    import centering_features as cf
    import centering_stats as cs

require, digest = cf.require, cf.digest
PLAN = "f270209ea5ed6472f35cf75b646827dc392ba08469db90ed1b9d1921e5cedf44"
K1 = "c561f55ee7b945856dc7036ec963946f1f87d41138bdefe69a7543c6cf8d2979"
MAIN = "099d2a14a798b54672a3b64b8611ae002b8ebbe1cd8dfdeddcd976ca5cbfb147"
TOKENS = ("base", "phase_FF", "shuffle_FF", "aac_SS", "joint")
CELLS = ("FF", "FS", "SF", "SS")


def write(out, result):
    result.update(job=os.environ["SLURM_JOB_ID"], plan=PLAN, main=MAIN)
    (out / "report.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")


def k1_files(root):
    base = root / "CFM4EEG-iiic-shape-20261215"
    model = base / "models/output"
    prior = base / "stats/output/report.json"
    digest(prior, K1)
    digest(model / "receipt.json", json.loads(prior.read_text())["model_receipt_sha256"])
    return model, json.loads((model / "receipt.json").read_text())["output_sha256"]


def cross(root, work, out, shard):
    record = json.loads((work / "stats-0/report.json").read_text())
    split, a, b = cf.bounds(cf.spec("iiic"), shard)
    data, _ = cf.folders(root, "iiic")
    raw = np.load(data / f"{split}_signals.npy", mmap_mode="r")
    kernels = work / "inputs-0/kernels.npy"
    digest(kernels, record["inputs"]["frozen"]["filters_sha256"])
    taps = np.load(kernels)
    prev = work / f"features-{shard}/features.npz"
    digest(prev, record["qc"]["shards"][shard]["sha256"])
    parts = {"FS": [], "SF": []}
    rng = np.random.default_rng([20261216, 1, shard])
    err = 0.
    with np.load(prev) as cache:
        hashes, lr = cache["wave"], cache["lateral"]
        diagonal = cache["fixed"]
    for start in range(a, b, 32):
        batch = raw[start:min(b, start + 32)]
        index = slice(start-a, start-a+len(batch))
        waves = np.array([hashlib.sha256(x).digest() for x in batch], dtype="V32")
        require(np.array_equal(waves, hashes[index]), "Cross row mismatch")
        x = batch.astype("f8")
        flat = np.ptp(x, axis=-1) == 0
        perm = rng.random((len(x), x.shape[-1] // cf.PATCH)).argsort(-1)
        (lo, hi), lateral = cf.fixed(x, flat)
        require(np.allclose(lateral, lr[index], equal_nan=True), "Feature mismatch")
        low, high = cf.learned(x, taps)
        if start == a or start + 32 >= b:
            test, _, _ = cf.features(lo, hi, flat, perm, 0.)
            require(np.allclose(test, diagonal[index], equal_nan=True), "Permutation replay mismatch")
        for key, slow, fast, eps in (("FS", lo, high, 0.), ("SF", low, hi, 1e-6)):
            feat, _, e = cf.features(slow, fast, flat, perm, eps)
            parts[key].append(feat)
            err = max(err, e)
        if (start-a) % 4096 == 0:
            print(start, b, err)
    file = out / "cross.npz"
    np.savez(file, **{k: np.concatenate(v) for k, v in parts.items()})
    write(out, dict(split=split, start=a, end=b, sha256=digest(file), error=err))


def run_tokens(root, work, out, index):
    # One pair per job. Recompute K1 features with the original probe recipe.
    model, hashes = k1_files(root)
    data, _ = cs.gather(root, "iiic", work)
    blocks = {}
    fixed, sinc = (cs.pooled(data["train"][key], data["val"][key]) for key in ("fixed", "sinc"))
    for i, split in enumerate(cf.SPLITS):
        path = model / f"{split}_measured.npy"
        digest(path, hashes[path.name])
        x = np.load(path, mmap_mode="r")
        f = data[split]["F"]
        require(x.shape == (len(f), 2048) and hashes[f"{split}_labels.npy"] == cs.k1.LABELS[split],
                "K1 input contract")
        phase, shuf, aac = fixed[i][:, 8], fixed[i][:, 9], sinc[i][:, 10]
        blocks[split] = [(f, x), (f, x, phase), (f, x, shuf), (f, x, aac), (f, x, phase, aac)]
    name, pos, neg = cs.PAIRS["iiic"][index]
    y = data["val"]["y"]
    target = y[np.isin(y, (*pos, neg))] != neg
    log, scores = {}, {}
    for arm, tr, va in zip(TOKENS, blocks["train"], blocks["val"]):
        u, info = cs.train_pair(data["train"], data["val"], pos, neg, tr, va)
        info["auroc"] = float(roc_auc_score(target, u))
        if arm == "base":
            require(abs(info["auroc"] - [.9030, .9743, .9542, .8451][index]) < .000051, "K1 token replay")
        scores[arm], log[arm] = u, info
        print(name, arm, info)
    np.savez(out / "scores.npz", **scores)
    write(out, dict(pair=name, scores_sha256=digest(out / "scores.npz"), fits=log))


if __name__ == "__main__":
    stage, root, work, out, index = sys.argv[1:]
    digest(Path("experiments/audits/cfc-centering-followup-20261216.md"), PLAN)
    digest(Path(work) / "stats-0/report.json", MAIN)
    {"cross": cross, "tokens": run_tokens}[stage](Path(root), Path(work), Path(out), int(index))
