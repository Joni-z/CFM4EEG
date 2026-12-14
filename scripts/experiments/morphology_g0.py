"""Gate G0: do the two morphology operators respond to their mechanism on synthetic signals?

Plan: experiments/audits/morphology-operators-plan-20261215.md. CPU only.
Signals are 5 s at 200 Hz on 1/f noise at 0-20 dB, from the generators of
mechanism_synthetic.py plus periodic discharges. They pass through the Sinc
bank of the trained TUEV reference (16 learned bands), the analytic signal and
the 0.25 s moment, exactly as in the model. Statistics use the interior patches
2..17 only: the 201-tap filters are zero-padded, so the outer 0.5 s is an edge.

The criteria below were written before the first run and are not tuned.

Concordance (A9.1). K(signal) = max over interior patches of mean_{j>=2} |kappa_j|
(j = 1 has a single term, so |kappa_1| = 1 by construction and is left out).
  C1  AUC of K, sharp transients against nested single-pair coupling   >= 0.90
  C2  AUC of K, sharp transients against the same signals with Fourier
      phases scrambled (identical power spectrum)                       >= 0.90
Repetition (A9.2). R(tau) = mean over interior patch pairs of Re r(tau);
M(signal) = max_{tau=2..8} R(tau) (lag 1 is left out: one event can straddle
two neighbouring patches).
  R1  AUC of M, periodic discharges against one isolated transient      >= 0.90
  R2  AUC of M, periodic discharges against their own phase-scrambled
      pattern (moduli of v repeat, arguments are random)                >= 0.90
  R3  periods of 1 s or longer: the first lag in 2..8 whose R reaches
      0.8 of the maximum is within one patch of the true period, in at
      least 0.80 of the signals
An operator passes G0 when all of its criteria hold.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import roc_auc_score

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mechanism_synthetic import FS, N_T, colored, drift_phase, record  # noqa: E402
from morphology_operators import MAX_LAG, concordance, normalized_moment, repetition, scramble_phase  # noqa: E402
from paclock_bench.models.build import build_model  # noqa: E402
from paclock_bench.models.paclock.frontend.analytic import hilbert, phase_amplitude  # noqa: E402

CRITERIA = dict(C1=0.90, C2=0.90, R1=0.90, R2=0.90, R3=0.80)
PATCH, INTERIOR = 50, slice(2, 18)
SEED = 20261215


def bank(checkpoint: Path):
    saved = torch.load(checkpoint, map_location="cpu", weights_only=False)
    model = build_model(saved["config"], (16, N_T))
    model.load_state_dict(saved["model"], strict=True)
    return model.frontend.eval()


@torch.no_grad()
def moment(front, signals: np.ndarray) -> torch.Tensor:
    """(N, T) signals -> Z~ (N, 1, P, nb, nb), one channel each."""
    x = torch.from_numpy(signals).float()
    x = (x - x.mean(dim=1, keepdim=True)) / x.std(dim=1, keepdim=True)
    filtered = front.sinc(x[:, None, :])[:, None]                    # (N,1,nb,T)
    phase_unit, amplitude = phase_amplitude(hilbert(filtered))
    return normalized_moment(phase_unit, amplitude, N_T // PATCH)


def fourier_scramble(rng, x):
    spectrum = np.fft.rfft(x)
    phase = rng.uniform(-np.pi, np.pi, spectrum.shape)
    phase[0] = 0.0
    return np.fft.irfft(np.abs(spectrum) * np.exp(1j * phase), n=len(x))


def discharge(t, centre, kind, width, sign):
    u = (t - centre) / width
    if kind == "spike":
        return sign * 4 * np.exp(-0.5 * u ** 2)
    if kind == "biphasic":
        return sign * 6 * (-u) * np.exp(-0.5 * u ** 2)
    slow = (t - centre - 4 * width) / (6 * width)                    # sharp wave followed by a slow wave
    return sign * (4 * np.exp(-0.5 * u ** 2) - 1.5 * np.exp(-0.5 * slow ** 2))


def events(rng, period, alternate=False):
    """Clean signal: discharges at `period` (None = one isolated event), shape varying per cycle."""
    t = np.arange(N_T) / FS
    clean = 0.3 * np.cos(drift_phase(rng, rng.uniform(8.5, 12.5), t))
    kind = str(rng.choice(["spike", "biphasic", "sharp_slow"]))
    width, sign = rng.uniform(0.01, 0.03), rng.choice([-1, 1])
    centres = [rng.uniform(1.0, 4.0)] if period is None else np.arange(rng.uniform(0, period), 5.0, period)
    for k, centre in enumerate(centres):
        jitter = 0.0 if period is None else rng.normal(0, 0.03 * period)
        flip = -1 if (alternate and k % 2) else 1
        clean = clean + rng.uniform(0.8, 1.2) * discharge(t, centre + jitter, kind, width * rng.uniform(0.8, 1.2), sign * flip)
    return clean - clean.mean(), kind


def noisy(rng, clean):
    snr_db = rng.uniform(0, 20)
    return clean + colored(rng) * np.sqrt(np.mean(clean ** 2) / 10 ** (snr_db / 10)), snr_db


def concordance_stat(z):
    _, kappa = concordance(z)
    return kappa.abs()[:, 0, INTERIOR, 2:].mean(dim=-1).max(dim=-1).values.numpy()


def lag_profile(z):
    """R(tau), tau = 1..MAX_LAG: mean over interior patch pairs of Re r."""
    r = repetition(z[:, :, INTERIOR], MAX_LAG)[:, 0, :, MAX_LAG:].real      # (N, P', tau)
    P = r.shape[1]
    return np.stack([r[:, : P - tau, tau - 1].mean(dim=1).numpy() for tau in range(1, MAX_LAG + 1)], axis=1)


def first_peak(profile):
    """First lag in 2..MAX_LAG whose R reaches 0.8 of the maximum over those lags."""
    body = profile[:, 1:]
    return 2 + np.argmax(body >= 0.8 * body.max(axis=1, keepdims=True), axis=1)


def auc(positive, negative):
    return float(roc_auc_score(np.r_[np.ones(len(positive)), np.zeros(len(negative))], np.r_[positive, negative]))


def summary(values):
    return dict(median=float(np.median(values)), p05=float(np.quantile(values, 0.05)), p95=float(np.quantile(values, 0.95)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reference", type=Path, required=True, help="TUEV reference best.pt (its Sinc bank is used)")
    parser.add_argument("--per-class", type=int, default=600)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    torch.manual_seed(SEED)
    front = bank(args.reference)
    n = args.per_class

    def rng(group, i):
        return np.random.default_rng(np.random.SeedSequence([SEED, group, i]))

    # Concordance.
    sharp, nested, scrambled, noise, snr = [], [], [], [], []
    for i in range(n):
        x, meta = record(rng(0, i), "T")
        sharp.append(x), snr.append(meta["snr_db"])
        scrambled.append(fourier_scramble(rng(1, i), x))
        nested.append(record(rng(2, i), "N")[0])
        noise.append(record(rng(3, i), "noise")[0])
    k = {name: concordance_stat(moment(front, np.stack(group)))
         for name, group in dict(sharp=sharp, nested=nested, scrambled=scrambled, noise=noise).items()}
    snr = np.array(snr)
    high = snr >= 10
    con = dict(statistic={name: summary(v) for name, v in k.items()},
               C1=auc(k["sharp"], k["nested"]), C2=auc(k["sharp"], k["scrambled"]),
               sharp_vs_noise=auc(k["sharp"], k["noise"]), nested_vs_noise=auc(k["nested"], k["noise"]),
               C1_snr_below_10=auc(k["sharp"][~high], k["nested"]), C1_snr_from_10=auc(k["sharp"][high], k["nested"]),
               C2_snr_below_10=auc(k["sharp"][~high], k["scrambled"][~high]),
               C2_snr_from_10=auc(k["sharp"][high], k["scrambled"][high]))
    con["passed"] = bool(con["C1"] >= CRITERIA["C1"] and con["C2"] >= CRITERIA["C2"])

    # Repetition.
    periodic, isolated, alternating, period, snr_p = [], [], [], [], []
    for i in range(n):
        g = rng(4, i)
        T0 = g.uniform(1 / 3, 2.0)
        x, s = noisy(g, events(g, T0)[0])
        periodic.append(x), period.append(T0), snr_p.append(s)
        g = rng(5, i)
        isolated.append(noisy(g, events(g, None)[0])[0])
        g = rng(6, i)
        alternating.append(noisy(g, events(g, T0, alternate=True)[0])[0])
    period, snr_p = np.array(period), np.array(snr_p)
    z_periodic = moment(front, np.stack(periodic))
    generator = torch.Generator().manual_seed(SEED)
    profiles = dict(periodic=lag_profile(z_periodic),
                    periodic_scrambled=lag_profile(scramble_phase(z_periodic, generator)),
                    isolated=lag_profile(moment(front, np.stack(isolated))),
                    alternating=lag_profile(moment(front, np.stack(alternating))),
                    noise=lag_profile(moment(front, np.stack(noise))))
    m = {name: p[:, 1:].max(axis=1) for name, p in profiles.items()}
    long = period >= 1.0
    true_lag = np.rint(period / 0.25).astype(int)
    hit = np.abs(first_peak(profiles["periodic"]) - true_lag) <= 1
    at_true = profiles["alternating"][np.arange(n), np.clip(true_lag, 1, MAX_LAG) - 1]
    high = snr_p >= 10
    rep = dict(statistic={name: summary(v) for name, v in m.items()},
               mean_profile={name: p.mean(axis=0).tolist() for name, p in profiles.items()},
               R1=auc(m["periodic"], m["isolated"]), R2=auc(m["periodic"], m["periodic_scrambled"]),
               R3=float(hit[long].mean()), R3_signals=int(long.sum()),
               R3_chance=float(np.mean([np.mean(np.abs(np.arange(2, MAX_LAG + 1) - lag) <= 1) for lag in true_lag[long]])),
               periodic_vs_noise=auc(m["periodic"], m["noise"]), isolated_vs_noise=auc(m["isolated"], m["noise"]),
               R1_snr_below_10=auc(m["periodic"][~high], m["isolated"]), R1_snr_from_10=auc(m["periodic"][high], m["isolated"]),
               R1_by_period={f"{a}-{b}s": auc(m["periodic"][(period >= a) & (period < b)], m["isolated"])
                             for a, b in ((1 / 3, 0.5), (0.5, 1.0), (1.0, 1.5), (1.5, 2.01))},
               R3_by_period={f"{a}-{b}s": float(hit[(period >= a) & (period < b)].mean())
                             for a, b in ((0.5, 1.0), (1.0, 1.5), (1.5, 2.01))},
               alternating_re_r_at_period=summary(at_true[(period >= 0.5)]),
               periodic_re_r_at_period=summary(profiles["periodic"][np.arange(n), np.clip(true_lag, 1, MAX_LAG) - 1][period >= 0.5]))
    rep["passed"] = bool(rep["R1"] >= CRITERIA["R1"] and rep["R2"] >= CRITERIA["R2"] and rep["R3"] >= CRITERIA["R3"])

    out = dict(seed=SEED, per_class=n, criteria=CRITERIA, max_lag=MAX_LAG, interior_patches=[2, 17],
               band_hz=[[float(a), float(b)] for a, b in front.band_hz().tolist()] if front.band_hz().ndim == 2 else front.band_hz().tolist(),
               concordance=con, repetition=rep)
    args.out.write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
