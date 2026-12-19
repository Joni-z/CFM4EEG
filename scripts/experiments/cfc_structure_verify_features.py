"""Audit the six-cohort feature shards and imputed summary matrices.

Run after prepare, from the same source directory as the frozen extraction.
Only aggregate diagnostics leave the process. No imports of the new extractor
or preparation routines. Input file hashes are checked against their receipts,
not re-read from the full EEG arrays. Sample references use the old mechanism
grid (last broadband bin clipped to cohort bandwidth), v6 cluster statistics,
and independent calculations of controls and envelope correlations.
"""
import argparse
import json
import os
from pathlib import Path

import numpy as np

if __package__:
    from . import mechanism_indicators as grid, v6_atlas_features as atlas, v6_cluster as cluster
else:
    import mechanism_indicators as grid
    import v6_atlas_features as atlas
    import v6_cluster as cluster

SRC = Path(__file__).resolve().parent
COLUMNS = (
    "P B H R Rshuffle Rorder Renv Rphase Hppc cycles active Bnorm "
    "fine1 fine2 fine3 fine4 env1 env2 env3 env4 AACdg AACtg AACsync AACshift "
    "AACmirror PLV PLVnull lag2 lag3 lag4 lag5 lag6 lag7 lag8 Hmissing"
).split()
PAIR = ("AACsync", "AACshift", "AACmirror")
STEP = 4000
require = atlas.require


def read(path):
    return json.loads(path.read_text())


def mirror(c):
    # Explicit homologues in the two acquisition orders.
    if c == 6:
        return np.array([3, 4, 5, 0, 1, 2])
    require(c == 16, c)
    return np.array([4, 5, 6, 7, 0, 1, 2, 3, 12, 13, 14, 15, 8, 9, 10, 11])


def curve(v):
    power = np.vdot(v, v).real
    return np.array([np.vdot(v[:-j], v[j:]).real / power for j in range(2, 9)])


def controls(row, seed, raw, upper):
    """Per-lead FFT, scalar pair calculations, and lag controls."""
    c, t = raw.shape
    m = t // 50
    rng = np.random.default_rng([seed, int(row)])
    orders = np.argsort(rng.uniform(size=(8, m)), axis=1)
    phase = rng.uniform(-np.pi, np.pi, (c, m))
    freq = np.fft.fftfreq(t, d=.005)
    spectrum = np.fft.fft(raw)
    delta, theta, beta, gamma = [
        grid.analytic(spectrum, freq, b, t)
        for b in [(.5, 4), (4, 8), (13, 30), (30, upper)]]
    narrow = np.array([grid.analytic(spectrum, freq, b, t) for b in grid.NARROW])
    elevated = np.abs(narrow) >= 2 * np.median(np.abs(narrow), axis=-1, keepdims=True)
    narrow_unit = np.divide(narrow, np.abs(narrow), out=np.zeros_like(narrow), where=np.abs(narrow) > 0)
    for i, j in enumerate(mirror(c)):
        d, b, g = np.abs(delta[i]), np.abs(beta[i]), np.abs(gamma[i])
        slow, fast = [v.reshape(m, 50).mean(1) for v in (d, b)]
        shifted = np.roll(fast, m // 2)
        other = np.abs(beta[j]).reshape(m, 50).mean(1)
        same = np.corrcoef(slow, fast)[0, 1]
        other_ok = np.isfinite(np.corrcoef(np.abs(delta[j]).reshape(m, 50).mean(1), other)[0, 1])
        aac = [abs(same), abs(np.corrcoef(slow, shifted)[0, 1]),
               abs(np.corrcoef(slow, other)[0, 1])]
        if not (np.isfinite(same) and other_ok):
            aac = [np.nan] * 3
        values = dict(zip(PAIR, aac))
        values.update(AACdg=np.corrcoef(d, g)[0, 1],
                      AACtg=np.corrcoef(np.abs(theta[i]), g)[0, 1],
                      env1=d.std()/d.mean(), env2=b.std()/b.mean())
        for k, v in enumerate((slow, fast), 3):
            v = v - v.mean()
            values[f"env{k}"] = np.dot(v[:-1], v[1:]) / np.dot(v, v)
        for k, (lo, hi) in enumerate([(13, 17), (17, 21), (21, 25), (25, 30)], 1):
            bins = spectrum[i, (freq >= lo) & (freq < hi)]
            values[f"fine{k}"] = np.log(np.vdot(bins, bins).real)
        dp = np.angle(delta[i])
        tp = np.where(np.abs(theta[i]) > 0, np.exp(1j * np.angle(theta[i])), 0)
        values["PLV"] = abs(np.mean(tp * np.exp(-2j * dp)))
        shuffled = tp.reshape(m, 50)[orders[0]].ravel()
        values["PLVnull"] = abs(np.mean(shuffled * np.exp(-2j * dp)))
        u = (b - b.mean()) * np.exp(1j * dp)
        w = np.maximum((u * u.sum().conjugate()).real, 0)
        count = elevated[:, i].sum(0)
        congruency = abs((narrow_unit[:, i] * elevated[:, i]).sum(0))
        values["active"] = np.dot(w, count) / w.sum()
        values["Bnorm"] = np.dot(w, congruency / count.clip(min=1)) / w.sum()
        z = u.reshape(m, 50).sum(1)
        peaks = np.array([curve(z[p]).max() for p in orders])
        values.update(Rshuffle=peaks[0], Rorder=curve(z).max() - peaks.mean(),
                      Rphase=curve(abs(z)*np.exp(1j * phase[i])).max(),
                      Renv=curve(fast - fast.mean()).max())
        # Mean of all ordered distinct pairs, with no algebraic simplification.
        products = np.outer(z, z.conj()).real
        np.fill_diagonal(products, 0.)
        pair_mean = products.sum() / (m*(m-1)) / np.vdot(z, z).real
        for lag, value in enumerate(curve(z), 2):
            values[f"lag{lag}"] = value - (m-lag)*pair_mean
        yield i, values


@np.errstate(invalid="ignore", divide="ignore")
def reference(row, seed, raw, upper):
    raw = np.asarray(raw, dtype="f8")
    good = np.isfinite(raw).all(1) & (np.ptp(raw, axis=1) > 0)
    ref = {key: np.full(len(raw), np.nan) for key in COLUMNS}
    if good.any():
        hist = grid.indicators(raw[good])
        for key, original in [("P", "persistence"), ("B", "broadband"),
                              ("H", "harmonicity"), ("cycles", "cycles")]:
            ref[key][good] = hist[original][:, 0]
        p, r = cluster.patch_statistics(raw[good])
        require(np.allclose(p, ref["P"][good], atol=1e-6, rtol=1e-6), "historical P")
        ref["R"][good] = r
        n = ref["cycles"]
        ref["Hppc"] = (n*ref["H"]**2-1)/(n-1)
        for i, values in controls(row, seed, raw, upper):
            if good[i]:
                for key, value in values.items():
                    ref[key][i] = value
        # Old code floors zero denominators, frozen extraction marks undefined.
        ref["P"][ref["P"] == 0] = np.nan
    ref["Hmissing"] = (~np.isfinite(ref["H"])).astype(float)
    return np.column_stack([ref[k] for k in COLUMNS]), good


def compare(a, b, atol=1e-6):
    finite = np.isfinite(a) & np.isfinite(b)
    return dict(finite=int(finite.sum()), max_abs=float(np.abs(a[finite]-b[finite]).max(initial=0)),
                mismatch=int((~np.isclose(a, b, equal_nan=True, atol=atol, rtol=1e-6)).sum()))


def audit_split(data, folder, d, split, n, receipt, medians, upper):
    c = 6 if d == "isruc" else 16
    seed = 20261219 + 10*tuple(atlas.COHORTS).index(d) + atlas.SPLITS.index(split)
    eeg = np.load(data / f"{split}_signals.npy", mmap_mode="r")
    eeg = eeg.reshape(-1, *eeg.shape[-2:])
    require(eeg.shape[:2] == (n, c), "EEG shape")
    x = np.empty((n, c, len(COLUMNS)), "f4")
    jobs = []
    for start in range(0, n, STEP):
        src = folder / f"{split}_{start:07d}.npy"
        info = read(src.with_suffix(".json"))
        stop = min(n, start + STEP)
        require((d, split, start, stop, seed, atlas.sha(src), receipt["code"]) ==
                tuple(info[k] for k in ("d", "split", "start", "stop", "seed", "sha", "code")),
                "shard receipt")
        jobs.append([info["job"], info["sha"]])
        block = np.load(src)
        require(block.shape == (stop-start, c, len(COLUMNS)) and block.dtype == np.float32,
                "shard shape or dtype")
        x[start:stop] = block
    require(jobs == receipt["shards"][split], "shard list")

    cycles = x[..., COLUMNS.index("cycles")]
    invalid = ~np.isfinite(cycles)
    opposite = invalid[:, mirror(c)]
    absent = invalid | (cycles < 4)
    require(np.array_equal(x[..., -1], absent), "Hmissing vs cycle count")
    for key in ("H", "Hppc"):
        require(np.array_equal(~np.isfinite(x[..., COLUMNS.index(key)]), absent), key)
    require(not np.isfinite(x[invalid, :-1]).any(), "finite value on invalid lead")
    require(not np.isinf(x).any(), "infinite values")
    leaks = {}
    missing = {}
    sample = set(np.linspace(0, n-1, 25, dtype=int))
    sample.update(i for i in (3999, 4000) if i < n)
    for mask in (invalid, absent & ~invalid):
        if mask.any():
            sample.add(np.argmax(mask) // c)
    for key in PAIR:
        finite = np.isfinite(x[..., COLUMNS.index(key)])
        leak = opposite & finite
        leaks[key] = int(leak.sum())
        if leak.any():
            sample.add(np.argmax(leak) // c)
    for i, key in enumerate(COLUMNS):
        missing[key] = int(np.isnan(x[..., i]).sum())

    sample = np.asarray(sorted(sample))
    ref, good = zip(*(reference(j, seed, eeg[j], upper) for j in sample))
    require(np.array_equal(np.array(good), ~invalid[sample]), "invalid EEG vs cycles")
    ref, got = np.stack(ref), x[sample]
    parity = {}
    for i, key in enumerate(COLUMNS):
        # Pairs with flat partners are counted separately above.
        use = ~opposite[sample] if key in PAIR else np.ones(got.shape[:2], dtype=bool)
        parity[key] = compare(got[..., i][use], ref[..., i][use])

    # Recover whether missing homologues were jointly masked before imputation.
    expected = receipt["missing"][split]
    masked = {k: count + leaks.get(k, 0) for k, count in missing.items()}
    require(expected in (missing, masked), "missing count mismatch")
    if expected == masked:
        for key in PAIR:
            x[..., COLUMNS.index(key)][opposite] = np.nan
    if split == "train":
        for i in range(len(COLUMNS)):
            v = x[..., i]
            medians.append(float(np.median(v[np.isfinite(v)])))
        require(medians == receipt["medians"], "training medians")
    small = x[sample]
    filled = np.where(np.isnan(small), np.asarray(medians, "f4"), small).astype(float)
    q1, q2, q3 = np.percentile(filled, [25, 50, 75], axis=1)
    stats = np.stack([filled.mean(1), filled.std(1), filled.min(1), filled.max(1),
                      q2, q3-q1], axis=-1).reshape(len(sample), -1)
    path = folder / f"{split}_X.npy"
    require(atlas.sha(path) == receipt[split], "X digest")
    actual = np.load(path, mmap_mode="r")
    require(actual.shape == (n, 6*len(COLUMNS)) and actual.dtype == np.float64, "X shape or dtype")
    require(all(np.isfinite(actual[i:i+4096]).all() for i in range(0, n, 4096)), "nonfinite X")
    summary = compare(stats, actual[sample], atol=2e-6)
    return dict(rows=n, leads=c, shards=len(jobs), sampled=len(sample), raw_missing=missing,
                cycles_missing=int(invalid.sum()), short_cycles=int((absent & ~invalid).sum()),
                unmasked_partner=leaks, partner_masked_in_summary=(expected == masked),
                parity=parity, X=summary,
                passed=not (summary["mismatch"] or any(v["mismatch"] for v in parity.values())))


def verify(root, out, index):
    require(0 <= index < len(atlas.COHORTS), "index")
    d = tuple(atlas.COHORTS)[index]
    data, _ = atlas.paths(root, d)
    atlas.check_manifest(data, d)
    folder = out / d
    receipt = read(folder / "summary.json")
    inputs = read(folder / "input.json")
    require(receipt["dataset"] == inputs["dataset"] == d, "dataset")
    require(receipt["names"] == COLUMNS, "feature order")
    require(inputs["code"] == receipt["code"], "release binding")
    for file in ("cfc_structure_features.py", "cfc_structure_data.py", "v6_atlas_features.py",
                 "plan.md", "v6-atlas.json"):
        require(atlas.sha(SRC / file) == inputs["code"][file], file)
    spec = read(SRC / "v6-atlas.json")["datasets"][d]["inputs"]["splits"]
    for s in atlas.SPLITS:
        name = f"{s}_signals.npy"
        require(inputs["files"][name] == spec[s]["source_sha256"][name], "signal receipt")
    upper = {"isruc": 35, "iiic": 40}.get(d, 45)
    result = dict(dataset=d, job=os.getenv("SLURM_JOB_ID", "local"), upper_hz=upper,
                  input_sha256=atlas.sha(folder / "input.json"),
                  summary_sha256=atlas.sha(folder / "summary.json"), code=receipt["code"],
                  verification={Path(p).name: atlas.sha(p) for p in
                                (__file__, grid.__file__, cluster.__file__)}, splits={})
    bands = grid.NARROW
    try:
        grid.NARROW = bands[:-1] + ((28, upper),)
        medians = []
        for s, n in zip(atlas.SPLITS, atlas.COHORTS[d][0]):
            check = audit_split(data, folder, d, s, n, receipt, medians, upper)
            result["splits"][s] = check
            print(d, s, check["sampled"], check["unmasked_partner"], check["passed"], flush=True)
    finally:
        grid.NARROW = bands
    result["passed"] = all(x["passed"] for x in result["splits"].values())
    atlas.write_json(folder / "feature_check.json", result)
    require(result["passed"], "feature parity mismatch, inspect feature_check.json")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("index", type=int)
    args = parser.parse_args()
    verify(args.root, args.out, args.index)
