"""L1 post-screen diagnostics. Summaries only, with locked parent artifacts."""
import json
from pathlib import Path
import sys

import numpy as np
from sklearn.metrics import cohen_kappa_score, roc_auc_score

if __package__:
    from . import centering_followup as cu
else:
    import centering_followup as cu

cs, cf, digest, require = cu.cs, cu.cf, cu.digest, cu.require
TUEV = "8a5d60ca484904951d7a2f0b4bda71a637972edb4cf18b57addf58f37d8eff2a"


def read(folder, file, key):
    r = json.loads((folder / "report.json").read_text())
    require(r["main"] == cu.MAIN and r["plan"] == cu.PLAN, "Different screen or follow-up")
    digest(folder / file, r[key])
    with np.load(folder / file) as src:
        return r, dict(src)


def interval(v, valid=cs.NBOOT):
    keep = np.isfinite(v[1:])
    require(v.shape == (cs.NBOOT + 1,) and keep.sum() == valid, "Incomplete draws")
    lo, hi = np.quantile(v[1:][keep], [.025, .975])
    return dict(point=float(v[0]), low=float(lo), high=float(hi))


def verify(dataset, data, folder, report):
    train, val = data["train"], data["val"]
    y, wave = val["y"], val["wave"]
    seen = val["seen"]
    first = {}
    ids = [first.setdefault(w.tobytes(), i) for i, w in enumerate(wave)]
    code = np.array(ids) if dataset == "tuev" else np.arange(len(y))
    group, blocks, counts = cs.k1.resampling(code // 368, cs.NBOOT)
    draws = np.vstack([np.ones(counts.shape[1]), counts])
    digest(folder / "private.npz", report["private_sha256"])
    with np.load(folder / "private.npz") as f:
        saved = dict(f)
    require(np.array_equal(wave, saved["wave"]) and np.array_equal(y, saved["val_y"]), "Order")
    shared = np.isin(train["wave"], wave)
    check = dict(train_shared_rows=int(shared.sum()), val_shared_rows=int(seen.sum()),
                 train_shared_all_flat=int(train["flat"][shared].all(1).sum()),
                 val_shared_all_flat=int(val["flat"][seen].all(1).sum()),
                 distinct_per_label=[len(np.unique(wave[y == k])) for k in range(6)],
                 flat_all=int(val["flat"].all(1).sum()), draws_checked=0)
    for name, pos, neg in cs.PAIRS[dataset]:
        ix = np.flatnonzero(np.isin(y, (*pos, neg)))
        target = y[ix] != neg
        w = cs.weights(wave[ix], dataset == "tuev")
        if dataset == "tuev":
            keys, rev = np.unique(wave[ix], return_inverse=True)
            require(np.allclose(np.bincount(rev.ravel(), weights=w), np.ones(len(keys))), "Weights")
        for bank in ("fixed", "sinc"):
            for i in (3, 4, 5):
                score = saved[bank + "_" + name][i]
                r = cs.auc_draws(target, score, group[ix], draws, w)
                ref = report["banks"][bank]["main"]["pairs"][name]["auroc"][cs.ARMS[i]]
                require(all(abs(ref[k] - v) < 1e-10 for k, v in interval(r, ref["valid"]).items()), "Interval")
                for j in (0, 1, 83, cs.NBOOT):
                    count = np.ones(len(w)) if j == 0 else (blocks[j-1, :, None] == group[ix]).sum(0)
                    if len(np.unique(target[count > 0])) < 2:
                        require(np.isnan(r[j]), "Expected missing class")
                        continue
                    direct = roc_auc_score(target, score, sample_weight=w * count)
                    require(abs(direct - r[j]) < 1e-10, "Weighted draw mismatch")
                    check["draws_checked"] += 1
    return check, saved, group, draws


def decisions(root, y):
    model, hashes = cu.k1_files(root)
    path = model / "val_labels.npy"
    digest(path, hashes[path.name])
    require(np.array_equal(np.load(path), y), "K1 order")
    labels = cs.k1.CLASSES
    result = {}
    for key, value in cs.k1.REFERENCE.items():
        path = model / f"val_logits_{key}.npy"
        digest(path, hashes[path.name])
        z = np.load(path).astype(float)
        winner = z.argmax(1)
        k = float(cohen_kappa_score(y, winner))
        require(f"{k:.4f}" == value, "Six-way replay")
        rows = {}
        for a in range(2, 6):
            u = z[y == a]
            rows[labels[a]] = dict(n=len(u), wins=np.bincount(winner[y == a], minlength=6).tolist(),
                                   above=(u > u[:, a:a+1]).sum(0).tolist(),
                                   tied=(u == u[:, a:a+1]).sum(0).tolist())
        spatial = {}
        for name, (a,), b in cs.PAIRS["iiic"][2:]:
            ix = (y == a) | (y == b)
            margin = z[ix, a] - z[ix, b]
            spatial[name] = dict(auroc=float(roc_auc_score(y[ix] == a, margin)),
                                 binary_errors=int(((margin >= 0) != (y[ix] == a)).sum()),
                                 binary_n=len(margin), six_way_swaps=int(
                                     ((winner[y == a] == b).sum() + (winner[y == b] == a).sum())))
        result[key] = dict(kappa=k, labels=labels, rows=rows, spatial=spatial)
    return result


def panels(data, work):
    records = []
    parts = {s: [] for s in cf.SPLITS}
    for i in range(sum(cf.PARTS)):
        r, d = read(work / f"cross-{i}", "cross.npz", "sha256")
        s, a, b = cf.bounds(cf.spec("iiic"), i)
        require((s, a, b) == (r["split"], r["start"], r["end"]) and r["error"] < 1e-9,
                "Swapped shard")
        require(all(d[k].shape == (b-a, 16, 11) for k in ("FS", "SF")), "Cross shapes")
        records.append(r)
        parts[s].append(d)
    z = {}
    for code, name in zip(cu.CELLS, ("fixed", "FS", "SF", "sinc")):
        arrays = [data[s][name] if name in data[s] else np.concatenate([d[name] for d in parts[s]])
                  for s in cf.SPLITS]
        z[code] = cs.pooled(*arrays)
    designs, shared = [], []
    for j, s in enumerate(cf.SPLITS):
        designs.append({c: cs.designs(data[s], z[c][j])[2:7] for c in ("FS", "SF")})
        x = [data[s]["F"]]
        for c in cu.CELLS:
            a = z[c][j]
            cols = list(range(8)) if c[0] == c[1] else [0, 1, 6, 7]
            if len(cols) == 4:
                require(np.allclose(a[:, 2:6], z[c[1]*2][j][:, 2:6]), "Fast controls differ")
            x.append(a[:, cols].reshape(len(a), -1))
        common = np.column_stack(x)
        shared.append([(common,)] + [(common, z[c][j][:, 8]) for c in cu.CELLS])
    return records, designs, shared


def contrasts(v):
    for c in cu.CELLS:
        for target in ("shuffle", "local", "aac"):
            v[c + "_phase_" + target] = v[c + "_phase"] - v[c + "_" + target]
        v[c + "_both_aac"] = v[c + "_both"] - v[c + "_aac"]
        v[c + "_common_delta"] = v[c + "_common"] - v["common"]
    for suffix in ("phase_shuffle", "common_delta"):
        ff, fs, sf, ss = [v[c + "_" + suffix] for c in cu.CELLS]
        v["slow_" + suffix] = (ff - sf + fs - ss) / 2
        v["fast_" + suffix] = (ff - fs + sf - ss) / 2
        v["interaction_" + suffix] = ff - fs - sf + ss
    for a, b in [("phase_FF", "base"), ("phase_FF", "shuffle_FF"), ("aac_SS", "base"),
                 ("joint", "base"), ("joint", "aac_SS"), ("joint", "phase_FF")]:
        v["token_" + a + "_minus_" + b] = v["token_" + a] - v["token_" + b]


def compare(root, work, out):
    digest(Path("experiments/audits/cfc-centering-followup-20261216.md"), cu.PLAN)
    results = dict(checks={}, tokens=[], fits={}, tuev=TUEV, k1=cu.K1)
    for dataset, source in (("tuev", TUEV), ("iiic", cu.MAIN)):
        folder = work.parent / dataset
        file = folder / "stats-0/report.json"
        digest(file, source)
        report = json.loads(file.read_text())
        data, qc = cs.gather(root, dataset, folder)
        require(report["qc"] == qc, "Input or shard changed")
        check, saved, group, draws = verify(dataset, data, folder / "stats-0", report)
        results["checks"][dataset] = check
        print(dataset, check)
    y = data["val"]["y"]
    results["decision"] = decisions(root, y)
    results["cross"], designs, shared = panels(data, work)
    vectors = {}
    for i, (name, pos, neg) in enumerate(cs.PAIRS["iiic"]):
        ix = np.flatnonzero(np.isin(y, (*pos, neg)))
        v, info = {}, {}

        def add(label, score):
            v[label] = cs.auc_draws(y[ix] != neg, score, group[ix], draws, np.ones(len(ix)))

        def fit(label, a, b):
            score, info[label] = cs.train_pair(data["train"], data["val"], pos, neg, a, b)
            add(label, score)

        for c, bank in (("FF", "fixed"), ("SS", "sinc")):
            for arm, score in zip(cs.ARMS[2:7], saved[bank + "_" + name][2:7]):
                add(c + "_" + arm, score)
        for c in ("FS", "SF"):
            for arm, tr, va in zip(cs.ARMS[2:7], designs[0][c], designs[1][c]):
                fit(c + "_" + arm, tr, va)
        for key, tr, va in zip(["common"] + [c + "_common" for c in cu.CELLS], *shared):
            fit(key, tr, va)
        r, values = read(work / f"tokens-{i}", "scores.npz", "scores_sha256")
        require(r["pair"] == name, "Token pair")
        results["tokens"].append(r)
        for key in cu.TOKENS:
            add("token_" + key, values[key])
            require(abs(v["token_" + key][0] - r["fits"][key]["auroc"]) < 1e-10, "Token score")
        contrasts(v)
        vectors[name] = v
        results["fits"][name] = info
        print(name, {c: v[c + "_phase_shuffle"][0] for c in cu.CELLS})
    pairs = list(vectors.values())
    for name, (a, b) in (("waveform", pairs[:2]), ("spatial", pairs[2:])):
        vectors[name] = {key: (a[key] + b[key]) / 2 for key in a}
    results["scores"] = {name: {key: interval(v) for key, v in u.items()} for name, u in vectors.items()}
    cu.write(out, results)


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
