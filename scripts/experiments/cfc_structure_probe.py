"""Fixed-recipe, paired CFC contrasts. Only the aggregate report leaves Torch."""
import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.preprocessing import StandardScaler

if __package__:
    from . import cfc_structure_data as cd, v6_atlas as va
else:
    import cfc_structure_data as cd
    import v6_atlas as va

vf = cd.vf
NBOOT = 1000
STRUCT = ("P", "B", "H", "R")
FINE = tuple("fine" + str(i) for i in range(1, 5))
ENV = tuple("env" + str(i) for i in range(1, 5))
LAGS = tuple("lag" + str(i) for i in range(2, 9))
COVER = ("cycles", "Hmissing", "active")
# First value is the width retained from [F, delta-beta, theta-gamma, alpha-gamma].
ARMS = {
    "F": (96, ()), "MI": (114, ()), "all": (114, STRUCT),
    "Fstruct": (96, STRUCT), "fine": (114, FINE), "env": (114, ENV),
    **{"no" + x: (114, tuple(t for t in STRUCT if t != x)) for x in STRUCT},
    "cover": (114, COVER), "covered": (114, COVER+STRUCT),
    "adjusted": (114, ("P", "Bnorm", "Hppc", "Rorder")),
    **{x: (114, STRUCT[:-1]+(x,)) for x in ("Rshuffle", "Rorder", "Renv", "Rphase")},
    "lags": (114, STRUCT[:-1]+LAGS), "randomlags": (114, STRUCT[:-1]+LAGS),
    "AAC": (114, ("AACdg", "AACtg")),
    **{x: (114, (x,)) for x in ("AACsync", "AACshift", "AACmirror", "PLV", "PLVnull")},
    **{"env"+x: (114, ENV+("AAC"+x,)) for x in ("sync", "shift", "mirror")},
}
BINARY = {"pair": (102, ()), "subband": (96, ("fine1",)),
          **{a: ARMS[a] for a in ("F", "MI", "all", "fine", "env", "noR", "Rshuffle", "Renv", "AACsync")}}
EXTRA = {a: ARMS[a] for a in ("AACshift", "AACmirror", "envsync", "envshift", "envmirror")}
PAIRS = {
    "tuev": {"target": ([1, 2], 5), "gped_bckg": ([1], 5), "pled_bckg": ([2], 5),
             "gped_artf": ([1], 4), "pled_artf": ([2], 4)},
    "iiic": {"target": ([2, 3], 0), "lpd_lrda": ([2], 4), "gpd_grda": ([3], 5)},
    "isruc": {"target": ([3], 0)},
}
DEFAULT_PAIR = {"target": ([1], 0)}
COMPARE = [
    ("MI", "F"), ("Fstruct", "F"), ("all", "MI"), ("all", "fine"), ("all", "env"),
    ("covered", "cover"), ("adjusted", "MI"), ("adjusted", "all"),
    *(("all", "no"+x) for x in STRUCT), *(("all", x) for x in ("Rshuffle", "Renv", "Rphase")),
    ("Rorder", "noR"), ("lags", "randomlags"), ("lags", "all"),
    ("AAC", "MI"), ("AACsync", "MI"), ("AACsync", "AACshift"), ("AACsync", "AACmirror"),
    ("envsync", "env"), ("envsync", "envshift"), ("envsync", "envmirror"),
    ("PLV", "MI"), ("PLV", "PLVnull"),
]
BCOMPARE = [("pair", "F"), ("pair", "subband"), ("MI", "F"), ("all", "MI"),
            ("all", "fine"), ("all", "env"), ("all", "noR"), ("all", "Rshuffle"),
            ("all", "Renv"), ("AACsync", "MI")]


def jobs():
    for d in cd.ORDER:
        for a in ARMS:
            yield d, "full", a
        for task in PAIRS.get(d, DEFAULT_PAIR):
            for a in BINARY:
                yield d, task, a
    for d in ("tuev", "iiic"):
        for task in PAIRS[d]:
            for a in EXTRA:
                yield d, task, a


def design(base, x, spec, arm, seed):
    n, names = spec
    if not names:
        return base[:, :n].copy()
    cols = np.array([cd.NAMES.index(t) for t in names])
    blocks = x.reshape(len(x), len(cd.NAMES), 6)[:, cols, :]
    if arm == "randomlags":
        # Permute the seven labels within a window, keeping each summary together.
        rng = np.random.default_rng(seed)
        p = np.argsort(rng.random((len(x), 7)), axis=1)
        blocks[:, -7:] = blocks[np.arange(len(x))[:, None], -7+p]
    return np.concatenate([base[:, :n], blocks.reshape(len(x), -1)], axis=1)


def read(path):
    return json.loads(path.read_text())


def source():
    return {p.name: vf.sha(p) for p in (Path(__file__), Path(va.__file__))}


def checked(root, out, d):
    data, _ = vf.paths(root, d)
    folder = out / d
    input_info, summary = (read(folder / f"{k}.json") for k in ("input", "summary"))
    vf.require(input_info["code"] == summary["code"] == cd.digest(), "extractor")
    vf.require(tuple(summary["names"]) == cd.NAMES, "features")
    for s in vf.SPLITS:
        for path in (data / f"{s}_labels.npy", cd.baseline(root, d, s)):
            vf.require(vf.sha(path) == input_info["files"][path.name], str(path))
        vf.require(vf.sha(folder / f"{s}_X.npy") == summary[s], s)
    receipt = {"inputs": vf.sha(folder / "input.json"), "summary": vf.sha(folder / "summary.json"),
               "source": source()}
    for s in vf.SPLITS:
        paths = [folder / f"{s}_groups.npz"]
        if s != "train":
            paths.append(folder / f"{s}_held.npy")
        for path in paths:
            receipt[path.name] = vf.sha(path)
    for s in ("val", "test"):
        path = folder / f"{s}_patient.npy"
        if path.exists():
            patient = np.load(path)
            vf.require(patient.ndim == 1 and len(patient) == input_info["counts"][s]["n"]
                       and patient.dtype.kind in "iu" and patient.min() >= 0, "patient mapping")
            receipt[path.name] = vf.sha(path)
    vf.write_json(folder / "checked.json", receipt)
    print("verified", d, receipt)


def lower_median(x, weights):
    idx = np.argsort(x, kind="stable")
    cum = weights[idx].cumsum()
    return float(x[idx[np.searchsorted(cum, cum[-1]/2)]])


def make_draws(first, patient=None):
    _, blocks = np.unique(first // 368 if patient is None else patient, return_inverse=True)
    g = blocks.ravel()
    n = int(g.max()) + 1
    return g, np.random.default_rng(cd.SEED).multinomial(n, np.full(n, 1/n), size=NBOOT)


def assess(y, pred, metric, first, weights, held, patient=None):
    g, draws = make_draws(first, patient)
    boot = va.boot_scores(y, {"arm": pred}, metric, g, draws)["arm"]
    for i in (0, 1, 2):
        if np.isfinite(boot[i]):
            vf.require(abs(va.score(y, pred, metric, draws[i][g])-boot[i]) < 1e-9, "weighted replay")
    info = dict(score=va.score(y, pred, metric), equal=va.score(y, pred, metric, weights),
                unit="block" if patient is None else "patient", groups=draws.shape[1], excluded=int((~held).sum()), n=len(y))
    info["held"] = va.score(y[held], pred[held], metric) if len(np.unique(y[held])) >= 2 else None
    return info, boot


def run(root, out, index):
    d, task, arm = list(jobs())[index]
    folder = out / d
    checked_info = read(folder / "checked.json")
    vf.require(checked_info["source"] == source(), "probe release")
    vf.require(checked_info["summary"] == vf.sha(folder / "summary.json"), "summary release")
    data, _ = vf.paths(root, d)
    spec = (ARMS if task == "full" else BINARY | EXTRA)[arm]
    result = folder / task
    result.mkdir(exist_ok=True)
    dest = result / (arm+".json")
    vf.require(not dest.exists(), dest)
    ref = cd.reference(d)
    c = ref["validation"]["F"]["C"]
    metric = ref["metric"] if task == "full" else "auroc"
    info = dict(**cd.stamp(), receipt=vf.sha(folder / "checked.json"), task=task, arm=arm, dataset=d,
                C=c, metric=metric, names=spec[1], width=spec[0]+6*len(spec[1]), counts={})
    private = {}
    scaler = StandardScaler(copy=False)
    for j, s in enumerate(vf.SPLITS):
        base = np.load(cd.baseline(root, d, s), mmap_mode="r")
        x = np.load(folder / f"{s}_X.npy", mmap_mode="r")
        y = np.load(data / f"{s}_labels.npy").reshape(-1).astype(int)
        with np.load(folder / f"{s}_groups.npz") as meta:
            first, weights = meta["first"], meta["weights"]
        if s != "train":
            held = np.load(folder / f"{s}_held.npy")
            patient_path = folder / f"{s}_patient.npy"
            patient = None
            if patient_path.name in checked_info:
                vf.require(checked_info[patient_path.name] == vf.sha(patient_path), "patient hash")
                patient = np.load(patient_path)
        if task != "full":
            pos, neg = PAIRS.get(d, DEFAULT_PAIR)[task]
            take = np.isin(y, pos+[neg])
            y = (y[take] != neg).astype(int)
            base, x, first = base[take], x[take], first[take]
            # Within the task every included waveform gets unit mass.
            _, idx, counts = np.unique(first, return_inverse=True, return_counts=True)
            weights = 1. / counts[idx.ravel()]
            if s == "train":
                info["labels"] = [pos, neg]
                for k, w in (("median", np.ones_like(weights)), ("weighted_median", weights)):
                    m = [lower_median(base[y == a, 96], w[y == a]) for a in (0, 1)]
                    info[k] = dict(ref=m[0], target=m[1], ratio=m[1]/m[0])
            else:
                held = held[take]
                if patient is not None:
                    patient = patient[take]
        info["counts"][s] = np.bincount(y).tolist()
        mat = design(base, x, spec, arm, cd.SEED+cd.ORDER.index(d)*10+j)
        vf.require(mat.shape == (len(y), info["width"]) and np.isfinite(mat).all(), "design")
        if s == "train":
            model = va.fit(scaler.fit_transform(mat), y, c)
            info["iterations"] = int(model.n_iter_.max())
            del mat
            continue
        pred = va.predict(model, scaler.transform(mat), metric)
        private[s] = pred
        info[s], private[s+"_draws"] = assess(y, pred, metric, first, weights, held, patient)
        if task == "full" and arm in ("F", "MI"):
            old = "F" if arm == "F" else "F+P"
            expected = ref["validation"][old]["score"] if s == "val" else ref["test"]["scores"][old]["value"]
            info[s]["replay_error"] = info[s]["score"] - expected
        del mat
    np.savez(dest.with_suffix(".npz"), **private)
    info["predictions"] = vf.sha(dest.with_suffix(".npz"))
    vf.write_json(dest, info)
    print(index, d, task, arm, info["val"], info["test"])


def report(out, d):
    folder = out / d
    receipt = vf.sha(folder / "checked.json")
    vf.require(read(folder / "checked.json")["source"] == source(), "source")
    results = {}
    for task in ("full", *PAIRS.get(d, DEFAULT_PAIR)):
        arms = ARMS if task == "full" else BINARY
        if task != "full" and d in ("tuev", "iiic"):
            arms = arms | EXTRA
        record = {"arms": {}, "contrasts": {}}
        buffers = {}
        for arm in arms:
            src = folder / task / (arm+".json")
            entry = read(src)
            vf.require((entry["dataset"], entry["task"], entry["arm"], entry["receipt"]) ==
                       (d, task, arm, receipt), str(src))
            vf.require(entry.pop("code") == cd.digest(), str(src))
            pred = src.with_suffix(".npz")
            vf.require(vf.sha(pred) == entry["predictions"], str(pred))
            with np.load(pred) as z:
                buffers[arm] = {s: z[s+"_draws"] for s in ("val", "test")}
            if arm == "F":
                for k in ("counts", "labels", "median", "weighted_median", "metric", "C"):
                    if k in entry:
                        record[k] = entry[k]
            record["arms"][arm] = {k: entry[k] for k in
                                   ("width", "job", "array", "index", "iterations", "predictions", "val", "test")}
        contrasts = COMPARE if task == "full" else BCOMPARE
        if task != "full" and d in ("tuev", "iiic"):
            contrasts = contrasts + [(a, b) for a, b in COMPARE if a in ("AACsync", "envsync") and (a, b) not in contrasts]
        for a, b in contrasts:
            contrast = {}
            for s in ("val", "test"):
                ia, ib = [record["arms"][key][s] for key in (a, b)]
                vf.require((ia["groups"], ia["n"]) == (ib["groups"], ib["n"]), "paired bootstrap")
                interval = va.interval(ia["score"]-ib["score"], buffers[a][s]-buffers[b][s])
                if ia["unit"] == "patient" and ia["groups"] <= 2:
                    interval["ci"] = None
                for k in ("equal", "held"):
                    interval[k] = None if None in (ia[k], ib[k]) else ia[k]-ib[k]
                contrast[s] = interval
            record["contrasts"][a+"-"+b] = contrast
        results[task] = record
    vf.write_json(folder / "results.json", dict(**cd.stamp(), dataset=d, checked=read(folder / "checked.json"),
                                               nboot=NBOOT, seed=cd.SEED, tasks=results))
    print(d, results["full"]["contrasts"]["all-MI"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("stage", choices=("check", "fit", "report"))
    p.add_argument("index", type=int)
    args = p.parse_args()
    if args.stage == "check":
        checked(args.root, args.out, cd.ORDER[args.index])
    elif args.stage == "fit":
        run(args.root, args.out, args.index)
    else:
        report(args.out, cd.ORDER[args.index])
