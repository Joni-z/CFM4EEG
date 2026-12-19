"""Independent area formulas, external EDF channel headers and aggregate checks.

The folder ann/channels contains {basename}.dat with EDF bytes 256-1151.
Run in private scratch. Only export cohort.json, never the source arrays.
"""
import sys
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

import v6_atlas_features as vf
from cfc_cohort_data import montage, read_json


def channels(root):
    m, _, _ = montage(root, root / "data/processed/siena")
    alias = {"T3": "T7", "T4": "T8", "T5": "P7", "T6": "P8"}
    counts = []
    for f in Path("ann/edf").glob("*.dat"):
        n = int(f.read_bytes()[84:88])
        raw = (Path("ann/channels") / f.name).read_bytes()
        vf.require(len(raw) == 896 and n * 16 <= len(raw), "EDF channel header")
        names = [raw[a:a+16].decode().strip().upper().replace("EEG ", "") for a in range(0, n*16, 16)]
        for k in m["protocol"]["channels"]:
            key = k if k in names else alias.get(k)
            vf.require(names.count(key) == 1, "missing/ambiguous EDF lead")
        counts.append(n)
    vf.require(len(counts) == 41, "coverage")
    return dict(files=len(counts), required_unique_leads=19, derived_pairs=16)


def areas(y, score):
    n = int(y.sum())
    ranks = rankdata(score, method="average")
    roc = (np.sum(ranks[y > 0]) - n * (n + 1) / 2) / (n * (len(y) - n))
    i = np.argsort(-score)
    end = np.flatnonzero(np.r_[np.diff(score[i]) != 0, True])
    tp = np.cumsum(y[i])[end]
    p = np.r_[1., tp / (1 + end)]
    pr = .5 * (p[1:] + p[:-1]) @ np.diff(np.r_[0, tp]) / n
    return dict(pr_auc=float(pr), auroc=float(roc))


def verify_scores(results):
    y = np.load("siena_y.npy")
    old = read_json(Path("baseline-score.json"))
    labels = np.load("audited.npz")
    preds = dict(np.load("baseline.npz"))
    preds.update({k: np.load(k + ".npy") for k in ("PBHR", "fine", "env")})
    errors = []
    for name, mask, target in [("cached", np.ones_like(y, bool), y),
                               ("audited", labels["keep"], labels["y"])]:
        for arm, pred in preds.items():
            for metric, value in areas(target[mask], pred[mask]).items():
                scores = results[name][metric]
                errors.append(abs(value - scores["scores"][arm]["value"]))
                if arm in ("F", "F_MI"):
                    vf.require(old[name][metric]["scores"][arm] == scores["scores"][arm],
                               "baseline consistency")
                    vf.require(old[name][metric]["F_MI_vs_F"] == scores["F_MI_vs_F"],
                               "contrasts")
    vf.require(max(errors) < 1e-12 and len(errors) == 20, "independent score check")
    return dict(checked=len(errors), max_error=float(max(errors)))


def assignments():
    checks = {}
    for d in ("chbmit", "tusz", "tuev", "tuab", "isruc"):
        checks[d] = {}
        for s in ("val", "test"):
            if d == "chbmit":
                expected = read_json(Path("chbmit-groups.json"))[s]
                path = Path(f"chbmit_{s}_subjects.npy")
            else:
                path = Path(f"{d}_{s}_patient.npy")
                expected = read_json(path.with_suffix(".json"))
            x = np.load(path)
            vf.require(vf.sha(path) == expected["sha"], "group digest")
            vf.require(len(x) == vf.COHORTS[d][0][vf.SPLITS.index(s)] and
                       len(np.unique(x)) == expected["patients"], "group shape")
            checks[d][s] = expected
    return checks


def main(root):
    base = Path(__file__).parent
    files = [*base.glob("cfc_cohort_*.py"), base / "cfc_structure_features.py",
             base / "v6_atlas.py", base / "v6_atlas_features.py"]
    out = {"source_sha256": {p.name: vf.sha(p) for p in sorted(files)}}
    for name in ("inventory", "annotations", "siena", "chbmit-baseline", "tusz-baseline",
                 "transfer", "transfer-check", "structure-score", "tuab-groups", "val_noleak",
                 "PBHR", "fine", "env"):
        out[name] = read_json(Path(name + ".json"))
    out["schema"] = dict(F="spectral 96", F_MI="F + 18 MI summaries",
                         PBHR="F_MI + P,B,H,R", fine="F_MI + four beta subband log powers",
                         env="F_MI + four envelope statistics")
    out["bootstrap"] = dict(unit="whole Siena subject, pooled window metric", draws=2000,
                            seed=1219, interval="percentile 95%, paired", refit=False)
    out["verify"] = dict(groups=assignments(), channels=channels(root),
                         points=verify_scores(out["structure-score"]))
    vf.write_json(Path("cohort.json"), out)
    print(out["verify"]["points"])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
