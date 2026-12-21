"""Assemble the public atlas from per-cohort aggregates.

    python cfc_atlas_summary.py COLLECTED_DIR experiments/audits/cfc-atlas-20261221/atlas.json [--partial]

COLLECTED_DIR holds <cohort>-<stage>.json aggregates copied from the private run, and
the candidate, E12-E13 and E14 aggregates in candidates/, general/ and encoders/. Adds
multiplicity corrections and evidence levels, nothing else.
"""
import json
import sys
from pathlib import Path

ORDER = ("tuev", "iiic", "tusz", "isruc", "tuab", "chbmit")
MAIN = ("PAC", "AAC", "PPC", "PFC")


def holm(pvalues):
    keys = sorted(pvalues, key=pvalues.get)
    out, top = {}, 0.
    for i, k in enumerate(keys):
        top = max(top, min(1., pvalues[k] * (len(keys) - i)))
        out[k] = top
    return out


def fdr(pvalues):
    keys = sorted(pvalues, key=pvalues.get, reverse=True)
    out, low = {}, 1.
    for i, k in enumerate(keys):
        low = min(low, pvalues[k] * len(keys) / (len(keys) - i))
        out[k] = low
    return out


def above(entry):
    return entry["ci"] is not None and entry["ci"][0] > 0


def read(folder, kind, cohorts):
    return {d: json.loads(p.read_text()) for d in cohorts if (p := folder / f"{d}-{kind}.json").exists()}


def main(folder, dest, partial=False):
    data = read(folder, "report", ORDER)
    if not partial and len(data) < len(ORDER):
        raise ValueError(f"missing cohorts: {set(ORDER) - set(data)}")
    if len({json.dumps(r["source"], sort_keys=True) for r in data.values()}) != 1:
        raise ValueError("cohorts were scored by different releases")
    primary = {(d, t): data[d]["relations"][t]["M"]["specific"]["val"]["p"] for d in data for t in MAIN}
    adjusted = holm({k: p for k, p in primary.items() if p is not None})
    levels = {}
    for d in data:
        for t in MAIN:
            row = data[d]["relations"][t]
            gates = [above(row["M"]["total"]["val"]),
                     adjusted.get((d, t), 1) < .05 and row["M"]["specific"]["val"]["value"] > 0,
                     above(row["W"]["specific"]["val"]),
                     above(row["M"]["specific"]["test"])]
            level = next((i for i, g in enumerate(gates) if not g), 4)
            levels[f"{d}|{t}"] = dict(level=level, gates=gates, holm=adjusted.get((d, t)),
                                      external=above(row["M"]["specific"]["siena"]) if d == "tusz" else None)
    corrected = {}
    for part in ("pairs", "leads", "time"):
        p = {f"{d}|{t}|{k}": v["specific"]["val"]["p"] for d in data for t in MAIN
             for k, v in data[d][part][t].items() if v["specific"]["val"]["p"] is not None}
        corrected[part] = fdr(p)
    extra = {kind: read(folder, kind, data) for kind in ("trees", "geometry", "tokens", "alt", "edge", "transfer", "classes")}
    extra["candidates"] = {p.parent.name: json.loads(p.read_text()) for p in sorted(folder.glob("candidates/*/score.json"))}
    extra["general"] = {p.stem: json.loads(p.read_text()) for p in sorted(folder.glob("general/*.json"))}
    extra["encoders"] = {p.stem.split("-", 1)[1]: json.loads(p.read_text()) for p in sorted(folder.glob("encoders/probe-*.json"))}
    out = dict(cohorts=data, levels=levels, fdr=corrected, **extra)
    dest.write_text(json.dumps(out, indent=1, allow_nan=False) + "\n")
    for k, v in levels.items():
        print(k, v)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), "--partial" in sys.argv)
