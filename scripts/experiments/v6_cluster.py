"""S3: label-blind TUEV profiles. Run from repo root, see v6-cluster-plan.md."""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

import numpy as np
import sklearn
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mechanism_indicators import BANDS, FS, PATCH, ROWS, analytic, assign, indicators

BASE = Path(".local/workspace/maintenance")
AUDIT = Path("experiments/audits")
NAMES = ("persistence", "broadband", "carrier_length", "recurrence")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def patch_statistics(x):
    """Aligned-patch persistence in the grid, and normalized lag recurrence."""
    n = x.shape[1]
    ft = np.fft.fft(x.astype(float), axis=1)
    freq = np.fft.fftfreq(n, 1 / FS)
    phase = np.angle(analytic(ft, freq, BANDS["delta"], n))
    amp = np.abs(analytic(ft, freq, BANDS["beta"], n))
    z = ((amp - amp.mean(1, keepdims=True)) * np.exp(1j * phase))
    total = z.sum(1, keepdims=True)
    patches = z.reshape(len(x), -1, PATCH).sum(2)
    unit = total / np.maximum(abs(total), 1e-300)
    pos = np.maximum((patches * unit.conj()).real, 0)
    persistence = pos.sum(1)**2 / np.maximum((pos**2).sum(1), 1e-300)
    energy = (abs(patches)**2).sum(1)
    dots = np.stack([(patches[:, lag:] * patches[:, :-lag].conj()).real.sum(1)
                     for lag in range(2, 9)])
    return persistence, dots.max(0) / np.maximum(energy, 1e-300)


def fit(x, k, idx, starts, seed):
    """Fit strictly on the selected rows. Apply fitted transforms to all units."""
    impute = np.nanmedian(x[idx], axis=0)
    clean = np.where(np.isnan(x), impute, x)
    mu, scale = clean[idx].mean(0), clean[idx].std(0)
    scaled = (clean - mu) / scale
    model = KMeans(n_clusters=k, random_state=seed, n_init=starts).fit(scaled[idx])
    rank = np.argsort(np.argsort(model.cluster_centers_[:, 0]))
    return rank[model.predict(scaled)], scaled, impute


def partition(x, wave, k):
    """Resample whole waveforms. Evaluate prediction agreement on unused ones."""
    ref, scaled, impute = fit(x, k, np.arange(len(x)), 30, 1215)
    rng = np.random.default_rng(1215)
    _, inverse = np.unique(wave, return_inverse=True)
    n = inverse.max() + 1
    ari = []
    for i in range(100):
        counts = np.bincount(rng.integers(n, size=n), minlength=n)[inverse]
        held = counts == 0
        pred, _, _ = fit(x, k, np.repeat(np.arange(len(x)), counts), 10, 1216 + i)
        ari.append(adjusted_rand_score(ref[held], pred[held]))
    lo, mid, hi = np.quantile(ari, [.025, .5, .975])
    silhouette = float(silhouette_score(scaled, ref))
    size = np.bincount(ref, minlength=k)
    stats = []
    for c in range(k):
        sub = x[ref == c]
        stats.append(dict(n=len(sub), missing_carrier=int(np.isnan(sub[:, 2]).sum()),
                          mean_imputed=np.where(np.isnan(sub), impute, sub).mean(0).tolist(),
                          observed_quartiles=np.nanquantile(sub, [.25, .5, .75], axis=0).T.tolist()))
    return ref, dict(ari_median=float(mid), ari_range=[float(lo), float(hi)],
                     silhouette=silhouette, counts=size.tolist(), profiles=stats,
                     impute_carrier=float(impute[2]),
                     stable=bool(mid >= .80 and lo >= .60 and size.min()/len(x) >= .05 and silhouette >= .20))


def shares(group, multiplicity, label, row, profile, classes):
    """Use inverse annotation multiplicity. Resample waveform clusters jointly."""
    n = len(multiplicity)
    sel = {name: label == i for i, name in enumerate(classes)}
    sel.update(pathological=label < 3, nonbrain=np.isin(label, [3, 4]),
               normal=label == 5, all=np.ones(len(group), bool),
               pathological_unassigned=(label < 3) & (row == 3))
    weights = 1. / multiplicity[group]
    bins = np.zeros((n, len(sel), 3))
    for i, keep in enumerate(sel.values()):
        np.add.at(bins[:, i], (group[keep], profile[keep]), weights[keep])
    rng = np.random.default_rng(20261215)
    draws = np.concatenate([rng.multinomial(n, np.full(n, 1/n), size=100) @ bins.reshape(n, -1)
                            for _ in range(20)]).reshape(2000, len(sel), 3)
    out = {}
    for i, (name, keep) in enumerate(sel.items()):
        boot = draws[:, i]
        boot = boot[boot.sum(1) > 0]
        totals = bins[:, i].sum(0)
        raw = np.bincount(profile[keep], minlength=3)
        out[name] = dict(n_waves=int(np.count_nonzero(bins[:, i].sum(1))),
                         annotation_counts=raw.tolist(), weighted_counts=totals.tolist(),
                         weighted_share=(totals/totals.sum()).tolist(), valid_draws=len(boot),
                         ci=np.quantile(boot/boot.sum(1, keepdims=True), [.025, .975], axis=0).T.tolist())
    return out


def run(root, audit):
    src, grid = root / "op-source-attribution-20261213", root / "op-mechanism-grid-20261214"
    paths = dict(signals=src/"data/tuev/test_signals.npy", labels=src/"data/tuev/test_labels.npy",
                 features=src/"features/tuev/test_cross_frequency.npy", indicators=grid/"test_indicators.npz",
                 archive=audit/"tuev-mechanism-grid-20261214.json", plan=audit/"v6-cluster-plan.md",
                 source=Path(__file__), indicators_source=Path(__file__).with_name("mechanism_indicators.py"))
    archive = json.loads(paths["archive"].read_text())
    prior = archive["grid"]
    q90 = prior["gate"]["gate"][0]
    q75 = archive["sensitivity_gate_q75"]["gate"]["gate"][0]
    x = np.load(paths["signals"], mmap_mode="r")
    labels = np.load(paths["labels"])
    data = np.load(paths["features"])
    with np.load(paths["indicators"]) as f:
        ind = {k: f[k][..., 0] for k in f.files}
    classes = archive["classes"]
    assert x.shape == (29421, 16, 1000)
    assert np.array_equal(data[..., 0], ind["mi"])
    assert np.bincount(labels).tolist() == [prior["n"][c] for c in classes]
    hashes = [hashlib.sha256(a.tobytes(order="C")).hexdigest() for a in x]
    _, first, group, count = np.unique(hashes, return_index=True, return_inverse=True, return_counts=True)
    assert len(first) == 3243
    for v in ind.values():
        assert np.array_equal(v, v[first][group], equal_nan=True)
    # Cross-check one channel of each sampled signal independent of gating.
    subset = first[::17]
    check = indicators(x[subset, 0])
    for name, values in ind.items():
        np.testing.assert_allclose(check[name][:, 0], values[subset, 0], rtol=1e-5, atol=1e-6)
    rows = assign(ind, prior["gate"]["thresholds"])
    a, b = np.where(data[..., 0] >= q90)
    original_row = rows[a, b]
    for i, name in enumerate(classes):
        ref = prior["occupancy"]["delta-beta"][name]
        freq = np.bincount(original_row[labels[a] == i], minlength=4)
        assert ref["coupled_units"] == freq.sum()
        np.testing.assert_allclose(freq / freq.sum(), [ref["rows"][r]["value"] for r in ROWS])
    assert len(a) == 52202
    # Fit only unique units. Fit q75 separately and compare on its q90 subset.
    w, ch = np.where(data[first, :, 0] >= q75)
    ri = first[w]
    mask = data[ri, ch, 0] >= q90
    per, rec = np.concatenate([np.stack(patch_statistics(x[ri[s:s+256], ch[s:s+256]]), axis=1)
                               for s in range(0, len(w), 256)]).T
    gap = np.max(np.abs(per - ind["persistence"][ri, ch]))
    assert gap < 1e-4 and np.max(abs(rec)) <= 1.000001
    all_x = np.column_stack([ind[k][ri, ch] for k in ("persistence", "broadband", "harmonicity")] + [rec])
    z = all_x[mask]
    assert np.array_equal(np.isnan(z[:, 2]), ind["cycles"][ri[mask], ch[mask]] < 4)
    assert np.isfinite(z[:, [0, 1, 3]]).all()
    print("Aligned", len(a), "annotation units,", len(z), "distinct gated channel-waveforms", flush=True)
    results = {}
    for k in (3, 2, 4):
        lab, results[str(k)] = partition(z, w[mask], k)
        if k == 3:
            profile = lab
        print(k, results[str(k)]["counts"], results[str(k)]["ari_median"], flush=True)
    refit75 = fit(all_x, 3, np.arange(len(w)), 30, 1215)[0]
    no_carrier = fit(z[:, [0, 1, 3]], 3, np.arange(len(z)), 30, 1215)[0]
    matrix = np.full((len(first), x.shape[1]), -1)
    matrix[w[mask], ch[mask]] = profile
    assigned = matrix[group[a], b]
    assert np.all(assigned >= 0)
    summary = shares(group[a], count, labels[a], original_row, assigned, classes)
    np.testing.assert_allclose(summary["all"]["weighted_counts"], np.bincount(profile))
    return dict(sha256={k: digest(p) for k, p in paths.items()},
                versions=dict(python=platform.python_version(), numpy=np.__version__, sklearn=sklearn.__version__),
                n_annotations=len(x), n_unique=len(first), q90=q90, q75=q75,
                annotation_units=len(a), unique_units=len(z), q75_unique_units=len(w),
                n_unique_gated=int(len(np.unique(w[mask]))), max_persistence_error=float(gap),
                carrier_missing=int(np.isnan(z[:, 2]).sum()), columns=NAMES, partitions=results,
                ari_without_carrier=adjusted_rand_score(profile, no_carrier),
                ari_refit_q75=adjusted_rand_score(profile, refit75[mask]), composition=summary)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=BASE)
    cli.add_argument("--audit", type=Path, default=AUDIT)
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    with threadpool_limits(limits=1):
        result = run(args.root, args.audit)
    payload = json.dumps(result, allow_nan=False, indent=2)
    with args.output.open("x") as f:
        f.write(payload + "\n")
