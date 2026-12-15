"""Apply S2 frozen gates to held-out ISRUC and report paired subject statistics."""
import argparse
import itertools
import json
from pathlib import Path

import numpy as np

if __package__:
    from . import v6_sleep_controls as controls
    from . import v6_sleep_measure as m
else:
    import v6_sleep_controls as controls
    import v6_sleep_measure as m

STAGES = ("W", "N1", "N2", "N3", "REM")
BOOT_SEED, REPS = 20261217, 10000


def describe(values):
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    n = len(values)
    result = dict(n=n, mean=None, sd=None, ci95=None)
    if n:
        result["mean"] = float(values.mean())
    if n >= 2:
        # Reuse the same draw across metrics defined on the same subjects.
        draws = np.random.default_rng(BOOT_SEED).integers(n, size=(REPS, n))
        result["sd"] = float(values.std(ddof=1))
        result["ci95"] = np.quantile(values[draws].mean(1), [0.025, 0.975]).tolist()
    return result


def sign_test(difference):
    x = np.asarray(difference, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return None
    signs = np.array(list(itertools.product((-1, 1), repeat=len(x))))
    null = np.abs((signs * x).sum(1))
    return float(np.mean(null >= abs(x.sum()) - 1e-14))


def holm(p):
    p = np.asarray(p)
    order = np.argsort(p)
    q = np.maximum.accumulate(p[order] * np.arange(len(p), 0, -1))
    return np.minimum(1., q[np.argsort(order)])


def ratios(a, b):
    return np.divide(a, b, out=np.full(len(a), np.nan), where=b > 0)


def summarize_stage(z, labels, stage, groups, p, gate, params):
    """Each group holds a whole subject. Pooled N2+N3 uses all eligible units."""
    if stage == "all":
        mask = np.ones(len(labels), bool)
    elif stage == "N2+N3":
        mask = (labels == 2) | (labels == 3)
    else:
        mask = labels == STAGES.index(stage)
    valid = mask & np.isfinite(z["mi"])
    gated = valid & (z["mi"] >= gate)
    eligible = valid & (z["cycles"] >= (8 if p == m.FULL else 4))
    if p == m.FULL:
        hits = gated & controls.packet_hits(z, gate, params["r"], params["s"])
        rows = {"candidate": hits, "other": gated & ~hits}
    else:
        rows = {name: gated & (z["row"] == i) for i, name in enumerate(m.grid.ROWS)}
        hits = rows["N"]

    def per_subject(which):
        return np.bincount(groups[which], minlength=len(m.SUBJECT_LENGTHS))

    n, g, h = map(per_subject, (valid, gated, hits))
    n_total, g_total = int(n.sum()), int(g.sum())
    counts = dict(units=int(mask.sum()), valid=n_total, excluded=int(mask.sum()-n_total),
                  cycles_ok=int(eligible.sum()), gated=g_total,
                  cycles_ok_gated=int((gated & eligible).sum()), hits=int(h.sum()),
                  rows={k: int(v.sum()) for k, v in rows.items()})
    if p == m.FULL:
        counts["six_peaks"] = int((valid & np.isfinite(z["r"])).sum())
    m.require(sum(counts["rows"].values()) == g_total, "Rows do not sum to gated")
    levels = np.bincount(groups[valid], weights=z["mi"][valid], minlength=len(n))
    values = dict(mean_mi=ratios(levels, n), cycles_ok=ratios(per_subject(eligible), n),
                  gated=ratios(g, n), cycles_ok_gated=ratios(per_subject(eligible & gated), g),
                  hit_rate=ratios(h, n), occupancy=ratios(h, g))
    for k, which in rows.items():
        if k not in ("N", "candidate"):
            values[f"occupancy_{k}"] = ratios(per_subject(which), g)
    weighted = {}
    for k, arr in values.items():
        denom = g if k.startswith("occupancy") or k == "cycles_ok_gated" else n
        weighted[k] = float(np.nansum(arr * denom) / denom.sum()) if denom.sum() else None
    record = dict(counts=counts, pooled=weighted, subjects={k: describe(v) for k, v in values.items()})
    return record, values


def summarize(z, p, q, gate, labels, params):
    reps = 6 if p == m.FULL else 36
    groups = np.repeat(np.arange(len(m.SUBJECT_LENGTHS)), m.SUBJECT_LENGTHS * reps)
    labels = np.repeat(labels, reps)
    m.require(len(labels) == len(groups) == len(z["mi"]), "Unit count mismatch")
    records, subj = {}, {}
    for stage in ("all",) + STAGES + ("N2+N3",):
        records[stage], subj[stage] = summarize_stage(z, labels, stage, groups, p, gate, params)
    for name in ("units", "valid", "gated", "cycles_ok", "cycles_ok_gated", "hits"):
        m.require(sum(records[k]["counts"][name] for k in STAGES) == records["all"]["counts"][name],
                  f"Sum mismatch {name}")
    diffs = {k: subj["N2+N3"][k] - subj["W"][k] for k in subj["W"]}
    contrasts = {k: describe(x) for k, x in diffs.items()}
    if p == m.FULL and q == "q90":
        metrics = ("hit_rate", "mean_mi")
        raw = [sign_test(diffs[k]) for k in metrics]
        adjusted = holm([1. if v is None else v for v in raw])
        for k, u, v in zip(metrics, raw, adjusted):
            contrasts[k].update(p_sign=u, p_holm=float(v) if u is not None else None)
    return dict(gate=gate, stages=records, n23_minus_w=contrasts)


def read_protocol(work):
    paths = [work / f"{n}.json" for n in ("train-gates", "calibration", "evaluation")]
    train, cal, ev = [json.loads(p.read_text()) for p in paths]
    for blob in (cal, ev):
        m.require(blob["receipt"]["gates"] == m.digest(paths[0]), "Gates changed")
        m.require(blob["receipt"]["controls"] == m.digest(controls.__file__), "Controls changed")
    m.require(ev["calibration"] == m.digest(paths[1]), "Calibration changed")
    m.require(ev["seed"] == controls.EVAL and cal["seed"] == controls.CAL, "Wrong seed")
    m.require(train["receipt"]["measurement"] == m.digest(m.__file__), "Detector changed")
    m.require(train["receipt"]["plan"] == m.PLAN, "Wrong train plan")
    return dict(train=train, calibration=cal, evaluation=ev,
                hashes={f.name: m.digest(f) for f in paths})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--plan", type=Path, required=True)
    ap.add_argument("--work", type=Path, required=True,
                    help="Private directory containing train-gates.json, calibration.json and evaluation.json")
    ap.add_argument("--workers", type=int, default=1)
    args = ap.parse_args()
    result = read_protocol(args.work)
    labels, receipt = m.verify(args.plan, args.data, "test")
    receipt.update(summary=m.digest(__file__), boot_seed=BOOT_SEED, replicates=REPS,
                   sequence_counts=(m.SUBJECT_LENGTHS // 20).tolist(),
                   stage_counts=dict(zip(STAGES, m.COUNTS["test"])))
    result["test"] = dict(receipt=receipt, protocols={})
    units = m.collect(args.data, "test", args.workers)
    params = result["calibration"]["params"]
    for p, z in units.items():
        with (args.work / f"private-{p}.npz").open("xb") as fp:
            np.savez(fp, **z)
        result["test"]["protocols"][p] = {
            q: summarize(z, p, q, result["train"]["gates"][p][q], labels, params)
            for q in ("q90", "q75")}
    m.save(args.work / "v6-sleep.json", result)


if __name__ == "__main__":
    main()
