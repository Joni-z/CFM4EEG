"""Synthetic validation of the mechanism indicators (nested, waveform, transient, noise).

Plan: experiments/audits/mechanism-grid-plan-20261214.md. Signals are 5 s at
200 Hz on 1/f noise, as in paclock_bench/probing/synthetic.py (low + envelope *
carrier, 1/sqrt(1+f) noise, smooth phase drift). Classes:
  N  a slow oscillation whose phase modulates the amplitude of a separate fast
     oscillation (delta-beta, theta-gamma or alpha-gamma);
  W  one non-sinusoidal rhythm with no separate fast oscillation: sawtooth,
     arch-shaped (mu-like) or a periodic sharp wave;
  T  one or two isolated transients (spike, biphasic sharp wave, step with
     exponential decay) on background with an uncoupled alpha rhythm;
  noise  1/f noise with uncoupled slow and fast oscillations.
`calibrate` picks thresholds on the calibration split; `evaluate` applies the
frozen thresholds to an independent split and writes the confusion matrix.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mechanism_indicators import FS, PAIR_NAMES, ROWS, assign, indicators  # noqa: E402

N_T = 1000
CLASSES = ("N", "W", "T", "noise")
SLOW = ((1.0, 3.5), (4.5, 7.5), (8.5, 12.5))
FAST = ((15.0, 28.0), (32.0, 43.0), (32.0, 43.0))


def colored(rng):
    f = np.fft.rfftfreq(N_T, 1 / FS)
    noise = np.fft.irfft(np.fft.rfft(rng.normal(size=N_T)) / np.sqrt(1 + f), n=N_T)
    return (noise - noise.mean()) / noise.std()


def drift_phase(rng, hz, t):
    return 2 * np.pi * hz * t + rng.uniform(-np.pi, np.pi) + 0.5 * np.sin(
        2 * np.pi * rng.uniform(0.3, 0.6) * t + rng.uniform(-np.pi, np.pi))


def record(rng, family):
    t = np.arange(N_T) / FS
    pair = int(rng.integers(3))
    meta = dict(pair=pair, kind=family)
    if family == "N":
        phi = drift_phase(rng, rng.uniform(*SLOW[pair]), t)
        depth = rng.uniform(0.5, 1.0)
        carrier = np.cos(2 * np.pi * rng.uniform(*FAST[pair]) * t + rng.uniform(-np.pi, np.pi))
        clean = np.cos(phi) + rng.uniform(0.4, 1.0) * (1 + depth * np.cos(phi - rng.uniform(-np.pi, np.pi))) * carrier
    elif family == "W":
        phi = drift_phase(rng, rng.uniform(*SLOW[pair]), t)
        kind = str(rng.choice(["sawtooth", "arch", "sharp"]))
        meta["kind"] = kind
        if kind == "sawtooth":
            width = rng.uniform(0.02, 0.2)                 # fraction of the cycle taken by the fast flank
            u = (phi / (2 * np.pi)) % 1
            clean = np.where(u < width, u / width, (1 - u) / (1 - width)) * 2 - 1
        elif kind == "arch":
            clean = np.abs(np.cos(phi / 2)) ** rng.uniform(0.3, 0.6)
        else:
            clean = np.exp(rng.uniform(8, 40) * (np.cos(phi) - 1))
        clean = clean - clean.mean()
    elif family == "T":
        clean = 0.3 * np.cos(drift_phase(rng, rng.uniform(8.5, 12.5), t))
        kind = str(rng.choice(["spike", "biphasic", "step"]))
        meta["kind"] = kind
        for centre in rng.uniform(0.5, 4.5, int(rng.integers(1, 3))):
            sign = rng.choice([-1, 1])
            if kind == "spike":
                clean = clean + sign * 4 * np.exp(-0.5 * ((t - centre) / rng.uniform(0.008, 0.03)) ** 2)
            elif kind == "biphasic":
                w = rng.uniform(0.01, 0.035)
                clean = clean + sign * 6 * (-(t - centre) / w) * np.exp(-0.5 * ((t - centre) / w) ** 2)
            else:
                clean = clean + sign * 4 * (t >= centre) * np.exp(-(t - centre) / rng.uniform(0.1, 0.5))
        clean = clean - clean.mean()
    else:
        clean = (np.cos(drift_phase(rng, rng.uniform(*SLOW[pair]), t))
                 + rng.uniform(0.4, 1.0) * (1 + rng.uniform(0.5, 1.0) * np.cos(drift_phase(rng, rng.uniform(*SLOW[pair]), t)))
                 * np.cos(2 * np.pi * rng.uniform(*FAST[pair]) * t + rng.uniform(-np.pi, np.pi)))
        if rng.random() < 0.5:
            clean = np.zeros(N_T)
    snr_db = rng.uniform(0, 20)
    noise = colored(rng)
    power = np.mean(clean ** 2)
    signal = clean + noise * np.sqrt(power / 10 ** (snr_db / 10)) if power > 0 else noise
    meta["snr_db"] = snr_db
    return signal, meta


def generate(seed, per_class):
    signals, family, pair, kind, snr = [], [], [], [], []
    for c, name in enumerate(CLASSES):
        for i in range(per_class):
            x, meta = record(np.random.default_rng(np.random.SeedSequence([seed, c, i])), name)
            signals.append(x), family.append(c), pair.append(meta["pair"]), kind.append(meta["kind"]), snr.append(meta["snr_db"])
    return np.stack(signals), np.array(family), np.array(pair), np.array(kind), np.array(snr)


def units(seed, per_class):
    x, family, pair, kind, snr = generate(seed, per_class)
    ind = indicators(x)
    return ind, family, pair, kind, snr


def confusion(ind, family, pair, thresholds, gate, only=None):
    """Rows true class; columns N, W, T, unassigned, below gate. N and noise are
    judged on their generating pair, W and T on every pair. `only` keeps one pair."""
    row = assign(ind, thresholds)
    table = np.zeros((len(CLASSES), 5), int)
    for c, name in enumerate(CLASSES):
        for p in range(3) if only is None else (only,):
            keep = (family == c) & ((pair == p) | (name in ("W", "T")))
            gated = ind["mi"][keep, p] >= gate[p]
            table[c, 4] += int((~gated).sum())
            table[c, :4] += np.bincount(row[keep, p][gated], minlength=4)
    return table


def scores(table):
    return dict(confusion=table.tolist(),
                recall_among_gated={n: float(table[c, c] / max(table[c, :4].sum(), 1)) for c, n in enumerate(CLASSES[:3])},
                precision_among_assigned={n: float(table[c, c] / max(table[:, c].sum(), 1)) for c, n in enumerate(CLASSES[:3])},
                accuracy_among_assigned=float(np.trace(table[:3, :3]) / max(table[:, :3].sum(), 1)),
                noise_gated_share=float(table[3, :4].sum() / max(table[3].sum(), 1)))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["describe", "evaluate"])
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--per-class", type=int, default=600)
    parser.add_argument("--thresholds", type=Path, help="JSON with thresholds and gate (evaluate)")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    ind, family, pair, kind, snr = units(args.seed, args.per_class)
    if args.command == "describe":
        np.savez(args.out, family=family, pair=pair, kind=kind, snr=snr,
                 **{k: v for k, v in ind.items() if k != "patch"})
        return
    frozen = json.loads(args.thresholds.read_text())
    table = confusion(ind, family, pair, frozen["thresholds"], frozen["gate"])
    row = assign(ind, frozen["thresholds"])
    by_kind = {}
    for c, name in enumerate(CLASSES):
        for k in np.unique(kind[family == c]):
            for p in range(3):
                keep = (family == c) & (kind == k) & ((pair == p) | (name in ("W", "T")))
                gated = ind["mi"][keep, p] >= frozen["gate"][p]
                by_kind.setdefault(f"{name}/{k}", {})[PAIR_NAMES[p]] = dict(
                    units=int(keep.sum()), gated=int(gated.sum()),
                    rows=dict(zip(ROWS, np.bincount(row[keep, p][gated], minlength=4).tolist())))
    result = dict(seed=args.seed, per_class=args.per_class, classes=list(CLASSES),
                  columns=list(ROWS) + ["below_gate"], pooled=scores(table),
                  by_pair={PAIR_NAMES[p]: scores(confusion(ind, family, pair, frozen["thresholds"], frozen["gate"], p))
                           for p in range(3)},
                  by_kind=by_kind, thresholds=frozen)
    args.out.write_text(json.dumps(result, indent=1, allow_nan=False))


if __name__ == "__main__":
    main()
