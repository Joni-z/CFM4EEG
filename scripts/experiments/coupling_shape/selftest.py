"""Synthetic-only checks; no cohort reader or paths. Run with ATLAS_SOURCE set."""
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import torch

from shape_features import (af, average_cycles, describe, extract, GRID, PAIRS, SEED,
                            SLICES, SHAPE_NAMES, spectrum)
import v6_atlas_features as vf

N = 128
NAMES = ("neither", "coupling", "sharp", "both")


def synthetic(dataset, n, start):
    """Matched draws across four scenarios, with the centre 5 or 10 s retained."""
    length = {"tuev": 1000, "iiic": 2000}[dataset]
    t = (np.arange(length) - length // 2) / 200
    rng = np.random.default_rng([20270101, int(dataset == "iiic"), start])
    def random(lo, hi):
        return rng.uniform(lo, hi, (n, 16, 1))
    def phase():
        return random(-np.pi, np.pi)
    f = random(2.45, 2.75)
    phi = 2 * np.pi * f * t + phase()
    envphase = 2 * np.pi * random(.45, .65) * t + phase()
    env = np.cos(envphase)
    slow = (1 + .55 * env) * np.cos(phi)
    # Pulse train is a deterministic function of the slow cycle, not a separate fast oscillator.
    pulse = (1 + .55 * env) * 5 * np.exp((np.cos(phi + .7) - 1) / .009)
    carrier = np.cos(2 * np.pi * (8.45 * f) * t + phase())
    coherent = .48 * (1 + .46 * env + .46 * np.cos(phi - .3)) * carrier
    unrelated = .48 * (1 + .46 * np.cos(2 * np.pi * random(.45, .65) * t + phase())
                       + .46 * np.cos(2 * np.pi * random(1.3, 3.5) * t + phase())) * carrier
    base = slow + .18 * rng.normal(size=slow.shape)
    return tuple(a.astype("f4") for a in (base + unrelated, base + coherent, base + pulse, base + pulse + coherent))


def analytic_checks():
    phase = .37
    a = 2 * np.pi * GRID + phase
    wave = np.cos(a) + .45 * np.cos(2*a + .7) + .27 * np.cos(3*a - .9)
    rows = describe(np.stack([wave, np.roll(wave, 11), 3 * wave, -wave, np.zeros_like(wave)]))
    np.testing.assert_allclose(rows[0], rows[1], atol=1e-12)
    np.testing.assert_allclose(rows[0], rows[2], atol=1e-12)
    assert np.isnan(rows[4]).all()
    for i, amp, angle in [(3, .45, .7), (6, .27, -.9)]:
        val = amp / np.sqrt(1 + .45**2 + .27**2)
        np.testing.assert_allclose(rows[0, i:i+3], val * np.array([1., np.cos(angle), np.sin(angle)]), atol=1e-12)
    np.testing.assert_allclose(rows[3], rows[0]*[-1,-1,-1,1,-1,-1,1,1,1], atol=1e-12)
    t = np.arange(650)
    for lo, hi, period in [(.5, 4, 40), (4, 8, 20), (8, 13, 10)]:
        ref = np.sin(2*np.pi*(t - .25)/period)
        wide = ref + .2*np.cos(4*np.pi*(t-.25)/period)
        direct = average_cycles(ref[None, :], wide[None, :], lo, hi)
        # Independent scalar interpolation and cycle accumulation.
        crossings = [j - ref[j] / (ref[j + 1] - ref[j]) for j in range(len(t)-1)
                     if ref[j] <= 0 < ref[j + 1]]
        expected = np.mean([np.interp(a + GRID * (b - a), t, wide)
                            for a, b in zip(crossings, crossings[1:])], 0)
        np.testing.assert_allclose(direct[0], expected, atol=1e-12)
        assert np.isnan(average_cycles(ref[None, :period+2], wide[None, :period+2], lo, hi)).all()


def atlas_checks(dataset):
    x = synthetic(dataset, 3, 469)[1]
    x[1, 2] = 0
    x[2] = 0
    feat, _, perm = extract(x, dataset, start=43, details=True)
    assert feat.shape == (3, 936) and np.isnan(feat[2]).all()
    np.testing.assert_array_equal(np.sort(perm, axis=1), np.broadcast_to(np.arange(perm.shape[1]), perm.shape))
    assert np.all(np.mean(perm != np.arange(perm.shape[1]), 1) > .6)
    split = np.concatenate([extract(x[:1], dataset, 43), extract(x[1:], dataset, 44)])
    np.testing.assert_allclose(feat, split, atol=2e-5, rtol=2e-5, equal_nan=True)
    np.testing.assert_allclose(spectrum(x[:1], dataset), vf.extract(x[:1], dataset)[..., :16], rtol=1e-6, atol=1e-6)
    base = af.extract(x, dataset, start=43, seed=SEED[dataset], orth=False, device="cpu")
    errors = {}
    for arm in ("single", "wide", "PAC", "PAC_perm", "AAC", "AAC_perm"):
        if arm in ("single", "wide"):
            expected = base[{"single":"marginal", "wide":"shape"}[arm]]
        else:
            key = "local_perm" if arm.endswith("perm") else "local_real"
            rel = arm[:3]
            prefixes = [f"{rel}|{af._name(pair)}|{'abs' if rel == 'PAC' else 'signed'}|" for pair in PAIRS]
            keep = [col.startswith(tuple(prefixes)) for col in af.names()[key]]
            expected = base[key][:, keep]
        got = feat[:, SLICES[arm]]
        np.testing.assert_allclose(got, expected, atol=2e-5, rtol=1e-5, equal_nan=True)
        errors[arm] = float(np.nanmax(np.abs(got-expected)))
    return errors


def measures(x, dataset, start):
    features, shape, perm = extract(x, dataset, start=start, details=True)
    assert np.isfinite(features).all()
    out = {}
    out["delta_cv"] = features[:, SLICES["single"]][:, 0]
    out["kurtosis"] = features[:, SLICES["wide"]][:, 6]
    for i in [0, 1, 2, 3, 6]:
        out[SHAPE_NAMES[i]] = np.nanmean(np.abs(shape[:, :, 0, i]), 1)
    for rel in ("PAC","AAC"):
        for name in (rel, rel + "_perm"):
            out[name] = features[:, SLICES[name]][:, 6 * PAIRS.index((0, 3))]
        out[rel + "_delta"] = out[rel] - out[rel + "_perm"]
    return out


def assess(dataset):
    rows = {name: [] for name in NAMES}
    for start in range(0, N, 8):
        for name, x in zip(NAMES, synthetic(dataset, 8, start)):
            rows[name].append(measures(x, dataset, start))
    agg = {}
    for name, batches in rows.items():
        agg[name] = {}
        for key in batches[0]:
            data = np.concatenate([batch[key] for batch in batches])
            assert len(data) == N
            agg[name][key] = dict(mean=float(data.mean(dtype="f8")), sd=float(data.std(dtype="f8", ddof=1)))
    return agg


def main():
    torch.set_num_threads(1)
    torch.set_num_interop_threads(1)
    analytic_checks()
    result = {"n_per_cell":N, "seed":20270101, "batch_size":8, "atlas_max_abs_error":{}, "means_sd":{}}
    for dataset in SEED:
        result["atlas_max_abs_error"][dataset] = atlas_checks(dataset)
        output = result["means_sd"][dataset] = assess(dataset)
        for name, summary in output.items():
            print(dataset, name, " ".join(f"{k}={s['mean']:.4f}" for k, s in summary.items()), flush=True)
        for name in ("sharp", "both"):
            for key in ("h2", "h3", "sharp"):
                assert output[name][key]["mean"] > 2 * output["neither"][key]["mean"]
        for key in ("PAC_delta", "AAC_delta"):
            assert output["coupling"][key]["mean"] - output["neither"][key]["mean"] > .12
    print("Analytic checks, atlas agreement, missing values, batch replay and signal checks passed.")
    if "--save" in __import__("sys").argv:
        with Path("synthetic.json").open("x") as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write("\n")


if __name__ == "__main__":
    main()
