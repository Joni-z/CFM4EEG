"""Synthetic control calibration and holdout for the frozen S2 analysis."""
import argparse
import json
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

if __package__:
    from . import v6_sleep_measure as m
else:
    import v6_sleep_measure as m

POS = ("sustained", "packets")
NEG = ("random_packets", "sawtooth", "repeated_sharp", "isolated_sharp", "noise")
FAMILIES = POS + NEG
N = 600
CAL, EVAL = 20261215, 20261216


def record(rng, protocol, family):
    """A synthetic channel at matched sampling and nominal bandwidth."""
    secs = 30 if protocol == m.FULL else 5
    n = secs * 200
    t = np.arange(n) / 200
    f = np.fft.rfftfreq(n, 1 / 200)
    hz = rng.uniform(1.25, 3.25) if protocol == m.DB else rng.uniform(0.65, 1.10)
    carrier = rng.uniform(17, 26) if protocol == m.DB else rng.uniform(12.5, 14.5)
    phi = (2 * np.pi * hz * t + rng.uniform(0, 2 * np.pi)
           + 0.25 * np.sin(2 * np.pi * rng.uniform(0.1, 0.25) * t + rng.uniform(0, 2 * np.pi)))
    clean = np.cos(phi)
    if family == "sustained":
        depth = rng.uniform(0.55, 1.0)
        env = 1 + depth * np.cos(phi - rng.uniform(0, 2 * np.pi))
        clean += env * rng.uniform(0.4, 1.0) * np.cos(2*np.pi*carrier*t + rng.uniform(0, 2*np.pi))
    elif family in ("packets", "random_packets", "sparse"):
        count = 8 if secs == 30 and family != "sparse" else 2
        if family == "random_packets":
            times = np.sort(rng.uniform(0.4, secs - 0.4 - 0.75*(count-1), size=count)) + 0.75*np.arange(count)
        else:
            preferred = rng.uniform(0, 2*np.pi)
            cycles = np.arange(-1, 120) * (2 * np.pi) + preferred
            viable = cycles[(cycles >= phi[80]) & (cycles <= phi[-81])]
            centres = rng.choice(viable, size=count, replace=False) + rng.uniform(-0.15, 0.15, count)
            times = np.interp(centres, phi, t)
        for centre in times:
            width = rng.uniform(0.065, 0.11) if protocol == m.DB else rng.uniform(0.12, 0.20)
            envelope = np.exp(-0.5 * ((t - centre) / width) ** 2)
            clean += (rng.uniform(0.6, 1.8) * envelope
                      * np.cos(2*np.pi*carrier*t + rng.uniform(0, 2*np.pi)))
    elif family == "sawtooth":
        u = (phi / (2 * np.pi)) % 1
        width = rng.uniform(0.02, 0.2)
        clean = np.where(u < width, u / width, (1 - u) / (1 - width)) * 2 - 1
    elif family == "repeated_sharp":
        width = rng.uniform(0.01, 0.035)
        cycles = np.arange(-1, 120) * (2 * np.pi)
        peaks = np.interp(cycles[(cycles >= phi[0]) & (cycles <= phi[-1])], phi, t)
        for centre in peaks:
            clean += rng.uniform(1.0, 4.0) * np.exp(-0.5 * ((t - centre) / width) ** 2)
    elif family == "isolated_sharp":
        for centre in rng.uniform(0.4, secs-0.4, int(rng.integers(1, 3))):
            clean += (rng.choice([-1, 1])*4
                      * np.exp(-0.5*((t-centre) / rng.uniform(0.008, 0.035))**2))
    elif family == "noise":
        clean[:] = 0
    else:
        raise ValueError(family)
    clean -= clean.mean()
    noise = np.fft.irfft(np.fft.rfft(rng.normal(size=n)) / np.sqrt(1 + f), n=n)
    noise = (noise - noise.mean()) / noise.std()
    snr = rng.uniform(0, 20)
    x = clean + noise * (clean.std() * 10**(-snr / 20) if family != "noise" else 1)
    return np.fft.irfft(np.fft.rfft(x) * ((f >= 0.3) & (f < 35.0)), n=n)


def synthetic(args):
    seed, p, family = args
    family_id = (FAMILIES + ("sparse",)).index(family)
    z = []
    for start in range(0, N, 20):
        records = [record(np.random.default_rng([seed, m.PROTOCOLS.index(p), family_id, i]),
                          p, family) for i in range(start, start + 20)]
        z.append(m.measure(np.stack(records), p))
    return p, family, m.combine(z)


def make_set(seed, workers):
    cases = [(seed, p, fam) for p in m.PROTOCOLS
             for fam in (FAMILIES + ("sparse",) if p == m.FULL else FAMILIES)]
    out = {p: {} for p in m.PROTOCOLS}
    with ProcessPoolExecutor(workers) as pool:
        for p, fam, measures in pool.map(synthetic, cases):
            out[p][fam] = measures
    return out


def packet_hits(z, gate, r, s):
    return ((z["mi"] >= gate) & (z["cycles"] >= 8) & (z["r"] >= r) & (z["s"] >= s))


def calibrate(data, gate):
    accepted = []
    for r100 in range(55, 96, 5):
        for s in (1., 1.25, 1.5, 2., 2.5, 3.):
            r = r100 / 100
            worst = max(float(packet_hits(data[k], gate, r, s).mean()) for k in NEG)
            if worst <= 0.03:
                sens = float(packet_hits(data["packets"], gate, r, s).mean())
                accepted.append((sens, -worst, r, s))
    if not accepted:
        return dict(r=0.95, s=3., feasible=0)
    _, _, r, s = max(accepted)
    return dict(r=r, s=s, feasible=len(accepted))


def wilson(k, n):
    if n == 0:
        return dict(rate=None, ci95=None)
    p = k / n
    z = 1.959963984540054
    centre = (p + z*z/(2*n)) / (1 + z*z/n)
    delta = z*np.sqrt((p*(1-p) + z*z/(4*n)) / n) / (1 + z*z/n)
    return dict(rate=p, ci95=[max(0., float(centre-delta)), min(1., float(centre+delta))])


def counts(z, p, gate, params):
    valid = np.isfinite(z["mi"])
    gated = z["mi"] >= gate
    cycles = z["cycles"] >= (8 if p == m.FULL else 4)
    if p == m.FULL:
        hits = packet_hits(z, gate, params["r"], params["s"])
        bins = dict(candidate=int(hits.sum()), other=int((gated & ~hits).sum()))
    else:
        hits = gated & (z["row"] == 0)
        bins = dict(zip(m.grid.ROWS, np.bincount(z["row"][gated], minlength=4).tolist()))
    n = len(gated)
    k = int(hits.sum())
    g = int(gated.sum())
    return dict(n=n, valid=int(valid.sum()), excluded=int((~valid).sum()),
                cycles_ok=int((cycles & valid).sum()), below_gate=int((valid & ~gated).sum()),
                gated=g, cycles_ok_gated=int((gated & cycles).sum()), hits=k, rows=bins,
                unconditional=wilson(k, n), conditional=wilson(k, g))


def assess(data, gates, params):
    results = {}
    for p, dataset in data.items():
        gate = gates[p]["q90"]
        rows = {k: counts(v, p, gate, params) for k, v in dataset.items()}
        worst = max(rows[k]["unconditional"]["rate"] for k in NEG)
        qualifies = {k: (rows[k]["unconditional"]["rate"] >= 0.60 and worst <= 0.05
                         and (p != m.FULL or params["feasible"] > 0))
                     for k in rows if k not in NEG}
        results[p] = dict(q90=gate, counts=rows, worst_fpr=worst, qualified=qualifies)
    return results


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gates", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()
    train = json.loads(args.gates.read_text())
    m.require(train["receipt"]["measurement"] == m.digest(m.__file__),
              "Fix the measurement code version before continuing")
    m.require(train["receipt"]["plan"] == m.PLAN and m.digest(m.grid.__file__) == m.GRID,
              "Protocol or prior detector changed")
    receipt = dict(gates=m.digest(args.gates), controls=m.digest(__file__),
                   slurm=os.getenv("SLURM_JOB_ID"), numpy=np.__version__)
    gates = train["gates"]
    cal = make_set(CAL, args.workers)
    params = calibrate(cal[m.FULL], gates[m.FULL]["q90"])
    calfile = args.out / "calibration.json"
    m.save(calfile, dict(params=params, receipt=receipt, seed=CAL,
                         protocols=assess(cal, gates, params)))
    print("Frozen", m.digest(calfile), flush=True)
    frozen = json.loads(calfile.read_text())["params"]
    evaluation = make_set(EVAL, args.workers)
    m.save(args.out / "evaluation.json",
           dict(seed=EVAL, calibration=m.digest(calfile), receipt=receipt,
                protocols=assess(evaluation, gates, frozen)))


if __name__ == "__main__":
    main()
