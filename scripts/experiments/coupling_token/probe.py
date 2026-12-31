"""Blind, training-only patient-fold probes for the coupling tokens.

From ROOT/token-20261231 with this file, features.py and extra.py in src-probe:
    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
    CUDA_VISIBLE_DEVICES=$GPU_UUID python src-probe/probe.py ROOT extract
    python src-probe/probe.py ROOT fit
    python src-probe/probe.py ROOT report
Export only probe.json. All intermediate arrays stay on the source machine.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import torch

import extra
import features as ft

DATA = {"tuev": "data/processed/tuev", "iiic": "alignment-20261231/data/processed/iiic"}
TABLE = {"tuev": "tuev", "iiic": "iiic-patient"}
PATIENT = {"tuev": "cross-20261230/tuev", "iiic": "iiic-patients-20261231"}
LABELS = {"tuev": "SPSW GPED PLED EYEM ARTF BCKG".split(), "iiic": "Other Seizure LPD GPD LRDA GRDA".split()}
REVERSE = ("ppcpfc", "local1", "local025", "ratio", "adjacent", "leadmean")
ADDED = ("support", "partial", "burst")
NAMES = ("share", "phase", "excess", "both") + ADDED + REVERSE
GRID = (1e-4, 1e-3, 1e-2, 1e-1)
DRAWS = 4000
HERE = Path(__file__).resolve().parent


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def summarize(x):
    """[window, 16 leads, quantity] to atlas summaries, linearly interpolated quantiles."""
    v = x.sort(1).values
    median = (v[:, 7] + v[:, 8]) / 2
    iqr = (.75 * v[:, 11] + .25 * v[:, 12]) - (.25 * v[:, 3] + .75 * v[:, 4])
    return torch.cat([x.mean(1), x.std(1, unbiased=False), v[:, 0], v[:, -1], median, iqr], -1)


def baseline(x, z):
    amp = z.abs()
    sd = amp.std(-1, unbiased=False)
    env = (amp - amp.mean(-1, keepdim=True)) / sd.clamp_min(1e-12)[..., None]
    lag = [(env[..., t:] * env[..., :-t]).mean(-1) for t in (50, 100, 200)]
    level = torch.log(ft.seconds(amp.square()).sqrt() + 1e-3).mean(-1)
    tapered = x.unfold(-1, 200, 200) * torch.hann_window(200, device=x.device)
    spectrum = torch.log(torch.fft.rfft(tapered)[..., :41].abs() + 1e-2).mean(2)
    return torch.cat([level, sd, *lag, spectrum], -1)


def reduce_token(name, token):
    if name in ("local1", "local025"):
        re, im, a = token.flatten(2).unflatten(-1, (-1, 18)).chunk(3, -1)
        return torch.cat([torch.hypot(re, im), a.abs(), a], -1).mean(2)
    v = token.mean(2)
    if name in ("share", "excess", "support"):
        return v
    if name == "ppcpfc":
        r, i, s, j = v.chunk(4, -1)
        return torch.cat([torch.hypot(r, i), torch.hypot(s, j)], -1)
    if name == "both":
        # Mean phase already gives the same |Z| and AAC, retain each only once.
        return v[..., 18:]
    r, i, a = v.chunk(3, -1)
    return torch.cat([torch.hypot(r, i), a], -1)


@torch.no_grad()
def pack(x, pick):
    z, zf = ft.bands(x, True)
    values = {"M": baseline(x, z)}
    for arm, idx in (("real", None), ("perm", pick)):
        out = ft.coupling(z, idx, [n for n in NAMES if n not in ADDED], zf)
        for n in NAMES:
            v = getattr(extra, n)(z, idx) if n in ADDED else out[n]
            values[n + ":" + arm] = reduce_token(n, v)
    sizes = [v.size(-1) * 6 for v in values.values()]
    packed = summarize(torch.cat(list(values.values()), -1))
    return packed.unflatten(-1, (6, -1)), dict(zip(values, sizes))


def sample(unit, cap):
    rng = np.random.default_rng(20261231)
    rows = [rng.permutation(np.flatnonzero(unit == p))[:cap] for p in np.unique(unit)]
    return np.sort(np.concatenate(rows))


def read_folds(root, name):
    base = root / "heldout-20261231" / TABLE[name]
    f = dict(np.load(base / "folds.npz"))
    gone = dict(np.load(base / "removed.npz"))
    patients = np.load(root / PATIENT[name] / "train_patient.npy").reshape(-1)
    y = np.load(root / DATA[name] / "train_labels.npy").reshape(-1)
    assert np.array_equal(f["y"], y)
    pairs = np.unique(np.column_stack([np.unique(patients, return_inverse=True)[1], f["unit"]]), axis=0)
    assert len(pairs) == len(np.unique(patients)) == len(np.unique(f["unit"]))
    return f, gone


def extract(root, name, device, batch, cap):
    start = time.monotonic()
    raw = np.load(root / DATA[name] / "train_signals.npy", mmap_mode="r")
    cut = root / "token-20261231" / f"cut-{name}.npy"
    idx = np.load(cut, mmap_mode="r")
    check = np.linspace(0, len(raw) - 1, 32, dtype=int)
    assert np.array_equal(idx[check], ft.cut(check, raw.shape[-1], 1 if name == "tuev" else 2))
    f, _ = read_folds(root, name)
    rows = sample(f["unit"], cap)
    cache = HERE / f"{name}-{cap}-columns.npz"
    assert not cache.exists()
    if device == "cuda":
        torch.cuda.set_per_process_memory_fraction(1600 * 2**20 / torch.cuda.get_device_properties(0).total_memory)
    x = torch.zeros(batch, 16, raw.shape[-1], device=device)
    p = torch.arange(x.size(-1), device=device).repeat(batch, 1)
    for s in range(0, len(rows), batch):
        r = rows[s:s + batch]
        x[:len(r)].copy_(torch.from_numpy(raw[r]))
        p[:len(r)].copy_(torch.from_numpy(idx[r]))
        packed, widths = pack(x, p)
        block = packed[:len(r)].cpu().numpy()
        if s == 0:
            out = np.empty((len(rows), *block.shape[1:]), np.float32)
        out[s:s + len(r)] = block
        if s % (batch * 64) == 0:
            mb = torch.cuda.max_memory_reserved() // 2**20 if device == "cuda" else 0
            print(name, s + len(r), "/", len(rows), round(time.monotonic() - start, 1), "s", mb, "MiB reserved", flush=True)
        if device == "cuda":
            time.sleep(.015)
    blocks = np.split(out, np.cumsum(list(widths.values()))[:-1] // 6, axis=-1)
    out = {k: b.reshape(len(rows), -1) for k, b in zip(widths, blocks)}
    assert all(np.isfinite(v).all() for v in out.values())
    for a in ("real", "perm"):
        delta = abs(out["phase:" + a] - out["share:" + a]).max()
        print(name, a, "phase-share max", delta, flush=True)
        assert delta < 1e-5
    np.savez(cache, rows=rows, **out)
    print(name, "extracted", len(rows), round(time.monotonic() - start, 1), flush=True)


def standardize(raw, take):
    x = raw[take].astype(np.float64)
    m, s = x.mean(0), x.std(0)
    s[s <= 1e-9 * (1 + abs(m))] = 1.
    return (raw - m) / s


def balanced_loss(z, y):
    from scipy.special import logsumexp
    loss = logsumexp(z, axis=1) - z[np.arange(len(y)), y]
    return (np.bincount(y, loss) / np.bincount(y)).mean()


def logistic(x, y, c):
    """Balanced multinomial logistic regression with unpenalized intercept, as in cfc_atlas_probe."""
    from scipy.linalg import solve_triangular
    from scipy.optimize import minimize
    n, d = x.shape
    rows = np.arange(n)
    weight = 1 / (6 * np.bincount(y)[y])
    penalty = 1 / (c * n)

    # Initial Hessian approximation changes coordinates only. All rows enter every objective.
    ids = np.linspace(0, n - 1, min(2048, n), dtype=int)
    a = np.column_stack([x[ids], np.ones(len(ids))]) * np.sqrt(weight[ids, None] * n / (6 * len(ids)))
    h = a.T @ a + np.diag([penalty] * d + [0.])
    pre = solve_triangular(np.linalg.cholesky(h).T, np.eye(d + 1))

    def fun(t):
        theta = pre @ t.reshape(d + 1, 6)
        w = theta[:-1]
        z = x @ w + theta[-1]
        z -= z.max(1, keepdims=True)
        true = z[rows, y]
        np.exp(z, out=z)
        den = z.sum(1)
        loss = weight @ (np.log(den) - true) + .5 * penalty * np.square(w).sum()
        z /= den[:, None]
        z[rows, y] -= 1
        z *= weight[:, None]
        grad = np.vstack([x.T @ z + penalty * w, z.sum(0)])
        return loss, (pre.T @ grad).ravel()

    fit = minimize(fun, np.zeros((d + 1) * 6), jac=True, method="L-BFGS-B",
                   options=dict(gtol=1e-6, ftol=1e-12, maxiter=2000, maxls=50))
    assert fit.success, fit.message
    return pre @ fit.x.reshape(d + 1, 6), int(fit.nit)


def predict(x, y, take, held, c):
    w, steps = logistic(x[take], y[take], c)
    return x[held] @ w[:-1] + w[-1], steps


def split(f, gone, rows, fold):
    outer, inner = f["outer"][rows], f["inner"][rows]
    held = np.flatnonzero(outer == fold)
    take = np.flatnonzero((outer != fold) & ~np.isin(rows, gone[f"fold{fold}"]))
    a, b = take[inner[take] != 0], take[inner[take] == 0]
    wave = f.get("wave", f["component"])[rows]
    a = a[~np.isin(wave[a], wave[b])]
    for i, j in ((take, held), (a, b)):
        assert not np.intersect1d(wave[i], wave[j]).size
        assert not np.intersect1d(f["unit"][rows[i]], f["unit"][rows[j]]).size
        assert len(np.unique(f["y"][rows[i]])) == len(np.unique(f["y"][rows[j]])) == 6
    return take, held, a, b


def fit_fold(fold):
    name, f, gone, raw, rows, cap = JOB
    y = f["y"][rows]
    take, held, a, b = split(f, gone, rows, fold)
    path = HERE / f"{name}-{cap}-f{fold}.npz"
    assert not path.exists()
    start = time.monotonic()
    inner = standardize(raw["M"], a)
    losses = [balanced_loss(predict(inner, y, a, b, c)[0], y[b]) for c in GRID]
    c = GRID[int(np.argmin(losses))]
    base = standardize(raw["M"], take)
    pred, iterations = {}, {}
    for k, v in raw.items():
        x = base if k == "M" else np.concatenate([base, standardize(v, take)], axis=1)
        pred[k], iterations[k] = predict(x, y, take, held, c)
        if len(pred) in (1, 7, 14, 21, 27):
            print(name, fold, k, "C", c, "iterations", iterations[k], "elapsed", round(time.monotonic() - start, 1), flush=True)
    info = dict(fold=fold, train=len(take), held=len(held), removed=len(rows)-len(take)-len(held),
                inner_train=len(a), inner_hold=len(b), C=c, inner_nats=losses, iterations=iterations)
    np.savez(path, held=held, info=json.dumps(info), **pred)


def fit(root, name, cap):
    from multiprocessing import get_context
    global JOB
    f, gone = read_folds(root, name)
    raw = dict(np.load(HERE / f"{name}-{cap}-columns.npz"))
    rows = raw.pop("rows")
    assert np.array_equal(rows, sample(f["unit"], cap))
    JOB = name, f, gone, raw, rows, cap
    with get_context("fork").Pool(4) as pool:
        pool.map(fit_fold, range(4))
    del JOB


def interval(v):
    v = np.asarray(v)
    boot = v[1:][np.isfinite(v[1:])]
    return dict(estimate=float(v[0]), ci95=np.quantile(boot, [.025, .975]).tolist(), draws=len(boot))


def measure(z, y, unit, weights):
    from scipy.special import logsumexp
    assert np.isfinite(z).all()
    ng = weights.shape[1]
    loss = (logsumexp(z, axis=1) - z[np.arange(len(y)), y]) * (1000 / np.log(2))
    col = unit * 6 + y
    terms = np.bincount(col, loss, minlength=6 * ng).reshape(ng, 6)
    cm = np.bincount(col * 6 + z.argmax(1), minlength=36 * ng).reshape(ng, 36)
    counts = (weights @ cm).reshape(-1, 6, 6)
    actual, guessed = counts.sum(2), counts.sum(1)
    n = actual.sum(1)
    observed = np.trace(counts, axis1=1, axis2=2) / n
    chance = (actual * guessed).sum(1) / n**2
    with np.errstate(invalid="ignore", divide="ignore"):
        kappa = (observed - chance) / (1 - chance)
        by_class = (weights @ terms) / actual
    return by_class.mean(1), kappa, by_class


def evaluate(root, name, cap):
    f, gone = read_folds(root, name)
    rows = sample(f["unit"], cap)
    y = f["y"][rows]
    unit = np.unique(f["unit"][rows], return_inverse=True)[1]
    ng = unit.max() + 1
    draws = np.random.default_rng(0).multinomial(ng, np.ones(ng) / ng, size=DRAWS)
    weights = np.vstack([np.ones(ng), draws])
    keys = ["M"] + [n + ":" + a for n in NAMES for a in ("real", "perm")]
    logits = {k: np.full((len(rows), 6), np.nan) for k in keys}
    folds = []
    for fold in range(4):
        with np.load(HERE / f"{name}-{cap}-f{fold}.npz") as z:
            held = z["held"]
            assert np.array_equal(held, split(f, gone, rows, fold)[1])
            folds.append(json.loads(str(z["info"])))
            for k in keys:
                logits[k][held] = z[k]
    h, kappa, by_class = {}, {}, {}
    for k in keys:
        h[k], kappa[k], by_class[k] = measure(logits[k], y, unit, weights)
    gain, signal, versions = {}, {}, {}
    for v in NAMES:
        a, b = v + ":real", v + ":perm"
        gain[v] = h["M"] - h[a]
        signal[v] = h[b] - h[a]
        versions[v] = dict(real_mbit=interval(h[a]), perm_mbit=interval(h[b]),
                           gain_mbit=interval(gain[v]), specific_mbit=interval(signal[v]),
                           kappa_M=interval(kappa["M"]), kappa_real=interval(kappa[a]), kappa_perm=interval(kappa[b]),
                           kappa_gain=interval(kappa[a] - kappa["M"]), kappa_specific=interval(kappa[a] - kappa[b]))
        if v in ("phase", "excess"):
            versions[v]["class_specific_mbit"] = {c: interval(t) for c, t in zip(LABELS[name], (by_class[b] - by_class[a]).T)}
    contrasts = {}
    for v in REVERSE:
        diff = signal["phase"] - signal[v]
        contrasts[v] = dict(specific_mbit=interval(diff), gain_mbit=interval(gain["phase"] - gain[v]),
                            kappa_real=interval(kappa["phase:real"] - kappa[v + ":real"]),
                            phase_higher=bool(diff[0] > 0))
    # Averaging removes the algebraic distinction between phase and share.
    order = {v: signal["phase" if v == "share" else v][0] for v in NAMES}
    for v in NAMES:
        versions[v]["rank"] = 1 + sum(int(t > order[v]) for t in order.values())
    ranking = sorted(NAMES, key=lambda v: -order[v])
    print(name, "specific mbit", [(v, round(signal[v][0], 2)) for v in ranking])
    with np.load(HERE / f"{name}-{cap}-columns.npz") as raw:
        widths = {k: raw[k].shape[1] for k in keys}
        err = {a: float(abs(raw["phase:" + a] - raw["share:" + a]).max()) for a in ("real", "perm")}
    base = root / "heldout-20261231" / TABLE[name]
    paths = [base / "folds.npz", base / "removed.npz", root / "token-20261231" / f"cut-{name}.npy"]
    return dict(windows=len(rows), available=len(f["y"]), patients=int(ng), classes=LABELS[name],
                class_counts=np.bincount(y).tolist(), folds=folds, widths=widths,
                sha256={p.name: digest(p) for p in paths}, share_phase_maxdiff=err,
                M_mbit=interval(h["M"]), kappa_M=interval(kappa["M"]), versions=versions,
                rank_specific_mbit=ranking, phase_minus_reverse=contrasts)


def report(root, cap):
    output = root / "token-20261231" / "probe.json"
    result = dict(
        method=dict(
            prediction="Probe only. Ranking fixed before consulting trained-model outputs.",
            sampling=f"Training only. Seed 20261231, up to {cap} windows per patient without replacement, before outer exclusions.",
            columns="Average seconds per lead, take modulus of complex pairs, retain signed real values. Six atlas summaries across 16 leads.",
            local="Mean of within-piece |PAC|, |AAC| and signed AAC, 1 s or 0.25 s. All pieces equally weighted.",
            collapse="share equals phase after aggregation. Verify column error below 1e-5, fit separately and tie ranks. The both version retains |Z|, AAC, excess once each.",
            M="Mean per-second log RMS per band, envelope SD and standardized lag products at 0.25/0.5/1 s, mean per-second Hann log magnitude 0-40 Hz.",
            fit="Balanced multinomial logistic regression, unpenalized intercept, no calibration. Fold-specific z scores. Pick C by M alone on inner=0 within the three training folds, then refit each arm.",
            grid_C=list(GRID), loss="Class-balanced pooled OOF cross entropy, mbit per window. Gain = M minus real. Specific = perm minus real. Higher is better.",
            kappa="Unweighted pooled OOF Cohen kappa. Gain = real minus M. Specific = real minus perm.",
            guide="Phase minus reversed, ranked by specific gain. Also report gain over M and kappa differences.",
            bootstrap="4000 paired patient resamples, seed 0. Pointwise percentile 95% intervals, fixed fits. Omit draws missing a required class, report valid count.",
            code_sha256={f: digest(HERE / f) for f in ("probe.py", "features.py", "extra.py")}),
        **{d: evaluate(root, d, cap) for d in DATA})
    with output.open("x") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("step", choices=("extract", "fit", "report"))
    ap.add_argument("--cohorts", nargs="+", default=list(DATA))
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--cap", type=int, default=64)
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    args = ap.parse_args()
    if args.step == "extract":
        for name in args.cohorts:
            extract(args.root, name, args.device, args.batch, args.cap)
    elif args.step == "fit":
        for name in args.cohorts:
            fit(args.root, name, args.cap)
    else:
        report(args.root, args.cap)
