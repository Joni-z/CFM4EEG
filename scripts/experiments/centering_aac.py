"""Disrupted envelope pairings with a common lead mask. L1 post hoc only."""
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np

if __package__:
    from . import centering_followup as cu, centering_compare as cc
else:
    import centering_followup as cu
    import centering_compare as cc

cs, cf, digest, require = cu.cs, cu.cf, cu.digest, cu.require
PLAN = "b678ae5677270eb19265b508328756220a9f49b205925eb472555434d45973cf"
PRIOR = "f4fbee96baa86c33829420f7708e18595cc806988924ce0ff630922edddd23ac"
ARMS = ("marginals", "simultaneous", "shifted", "mirrored")
MIRROR = np.arange(16) ^ 4  # K1 pairs (0,4), ..., (8,12), ..., (11,15)


def features(x, taps, waves, flat):
    levels = [np.abs(v).reshape(len(x), 16, 40, 50).mean(-1) for v in cf.learned(x, taps)]
    columns = []
    for a in levels:
        roughness = np.sqrt((np.diff(a, axis=-1)**2).mean(-1))
        columns.extend([a.mean(-1), a.std(-1), a.max(-1), roughness])
    marginal = np.stack(columns, axis=-1)
    marginal[flat] = np.nan
    slow, fast = [a - a.mean(-1, keepdims=True) for a in levels]
    u, v = [np.linalg.norm(a, axis=-1) for a in (slow, fast)]
    good = ~flat & (u > 0) & (v > 0)
    valid = good & good[:, MIRROR]
    offset = np.array([10 + int.from_bytes(h[:8], "big") % 21 for h in waves])
    ix = (np.arange(40) - offset[:, None]) % 40
    shifted = np.take_along_axis(slow, ix[:, None], axis=-1)
    require(np.allclose(np.linalg.norm(shifted, axis=-1), u), "Shift norm")
    same = cf.ratio(np.abs((slow * fast).sum(-1)), u * v)
    same[flat] = np.nan
    controls = np.stack([same, cf.ratio(np.abs((shifted * fast).sum(-1)), u * v),
                         cf.ratio(np.abs((slow[:, MIRROR] * fast).sum(-1)), u[:, MIRROR] * v)], -1)
    controls[~valid] = np.nan
    require(np.isfinite(controls[valid]).all() and (controls[valid] <= 1 + 1e-10).all(), "AAC")
    return np.concatenate((marginal, controls), axis=-1), same


def source(work, idx):
    folder = work / f"aac-{idx}"
    r = json.loads((folder / "report.json").read_text())
    require(r["plan"] == PLAN and r["prior"] == PRIOR, "AAC plan mismatch")
    digest(folder / "arrays.npz", r["sha256"])
    with np.load(folder / "arrays.npz") as archive:
        return r, dict(archive)


def extract(root, work, index):
    split, a, b = cf.bounds(cf.spec("iiic"), index)
    report = json.loads((work / "stats-0/report.json").read_text())
    data, _ = cf.folders(root, "iiic")
    raw = np.load(data / f"{split}_signals.npy", mmap_mode="r")
    kernels = work / "inputs-0/kernels.npy"
    digest(kernels, report["inputs"]["frozen"]["filters_sha256"])
    taps = np.load(kernels)
    prev = work / f"features-{index}/features.npz"
    digest(prev, report["qc"]["shards"][index]["sha256"])
    with np.load(prev) as f:
        ref, hashes, flat = f["sinc"][:, :, 10], f["wave"], f["flat"]
    blocks = []
    for start in range(a, b, 32):
        batch = raw[start:min(b, start+32)]
        sl = slice(start-a, start-a+len(batch))
        waves = [hashlib.sha256(x).digest() for x in batch]
        require(np.array_equal(np.array(waves, dtype="V32"), hashes[sl]), "Row digest")
        z, same = features(batch.astype("f8"), taps, waves, flat[sl])
        np.testing.assert_allclose(same, ref[sl], atol=1e-10, rtol=0, equal_nan=True)
        blocks.append(z)
    z = np.concatenate(blocks)
    return dict(index=index, split=split, start=a, end=b, masked=int(np.isnan(z[:, :, 8]).sum())), dict(z=z)


def probes(root, work, index):
    model, hashes = cu.k1_files(root)
    data, _ = cs.gather(root, "iiic", work)
    parts = {s: [] for s in cf.SPLITS}
    parents = []
    for i in range(8):
        r, d = source(work, i)
        split, a, b = cf.bounds(cf.spec("iiic"), i)
        require((r["index"], r["split"], r["start"], r["end"]) == (i, split, a, b)
                and d["z"].shape == (b-a, 16, 11), "Wrong shard")
        parts[split].append(d["z"])
        parents.append(r["sha256"])
    pooled = cs.pooled(*(np.concatenate(parts[s]) for s in cf.SPLITS))
    designs = []
    for s, z in zip(cf.SPLITS, pooled):
        path = model / f"{s}_measured.npy"
        digest(path, hashes[path.name])
        base = (data[s]["F"], np.load(path, mmap_mode="r"), z[:, :8].reshape(len(z), -1))
        designs.append([base] + [(*base, z[:, j]) for j in (8, 9, 10)])
    j, half = divmod(index, 2)
    name, pos, neg = cs.PAIRS["iiic"][j]
    fits, values = {}, {}
    for i in (half*2, half*2+1):
        key = ARMS[i]
        values[key], fits[key] = cs.train_pair(data["train"], data["val"], pos, neg,
                                               designs[0][i], designs[1][i])
        print(name, key, fits[key])
    return dict(pair=name, fits=fits, parents=parents), values


def summarize(work):
    records = [source(work, i)[0] for i in range(8)]
    private = work / "stats-0/private.npz"
    digest(private, json.loads((work / "stats-0/report.json").read_text())["private_sha256"])
    with np.load(private) as f:
        y, flat = f["val_y"], f["flat"]
    group, _, counts = cs.k1.resampling(np.arange(len(y)) // 368, cs.NBOOT)
    draws = np.vstack([np.ones(counts.shape[1]), counts])
    results = dict(shards=records, fits=[], checks=0)
    panels = {"main": {}, "no_flat": {}}
    for j, (name, pos, neg) in enumerate(cs.PAIRS["iiic"]):
        ix = np.flatnonzero(np.isin(y, (*pos, neg)))
        scores = {}
        for i in (2*j, 2*j+1):
            folder = work / f"aac_fit-{i}"
            r = json.loads((folder / "report.json").read_text())
            require(r["plan"] == PLAN and r["prior"] == PRIOR and r["pair"] == name
                    and r["parents"] == [t["sha256"] for t in records], "Fit mismatch")
            digest(folder / "arrays.npz", r["sha256"])
            with np.load(folder / "arrays.npz") as f:
                scores.update(f)
            results["fits"].append(r)
        for scope, keep in (("main", np.ones(len(ix), bool)), ("no_flat", ~flat[ix])):
            ids = ix[keep]
            target = y[ids] != neg
            values = {}
            for arm in ARMS:
                score = scores[arm][keep]
                v = cs.auc_draws(target, score, group[ids], draws, np.ones(len(score)))
                require(abs(cs.roc_auc_score(target, score) - v[0]) < 1e-10, "AUC")
                results["checks"] += 1
                values[arm] = v
            for arm in ("marginals", "shifted", "mirrored"):
                values["simultaneous_minus_" + arm] = values["simultaneous"] - values[arm]
            panels[scope][name] = values
    for scope, panel in panels.items():
        pairs = list(panel.values())
        for name, (a, b) in (("waveform", pairs[:2]), ("spatial", pairs[2:])):
            panel[name] = {k: (v + b[k]) / 2 for k, v in a.items()}
        results[scope] = {n: {k: cc.interval(v) for k, v in d.items()} for n, d in panel.items()}
    return results, None


if __name__ == "__main__":
    stage, root, work, out, idx = sys.argv[1:]
    root, work, out = map(Path, (root, work, out))
    digest(Path("experiments/audits/cfc-centering-aac-20261216.md"), PLAN)
    digest(work / "stats-0/report.json", cu.MAIN)
    digest(work / "compare-0/report.json", PRIOR)
    if stage == "aac_collect":
        result, arrays = summarize(work)
    else:
        result, arrays = {"aac": extract, "aac_fit": probes}[stage](root, work, int(idx))
    if arrays is not None:
        np.savez(out / "arrays.npz", **arrays)
        result["sha256"] = digest(out / "arrays.npz")
    result.update(job=os.environ["SLURM_JOB_ID"], plan=PLAN, prior=PRIOR)
    (out / "report.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
