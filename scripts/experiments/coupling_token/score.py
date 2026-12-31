"""Report of the coupling-token trainings, by experiments/audits/coupling-token-20261231/plan.md.

    python score.py ROOT OUT.json    every ROOT/token-20261231/runs/*.npz present; ROOT is the rebuild folder on 145
    python score.py selftest         synthetic files with a known answer, checked against sklearn

Training and validation windows only. A (base, group, dataset) enters only with its four folds. Tagged sets
(-p25 share of patients, -w256 width, -s345 seeds) stay apart; every difference is taken inside one file.
"""
import json
import sys
import tempfile
from multiprocessing import get_context
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import rankdata

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import cross_dataset
from cross_dataset import SHARED, kappa, shared

DRAWS, LEAST, FOLDS = 4000, .05, 4
REVERSED = ("ppcpfc", "local1", "local025", "ratio", "adjacent", "leadmean")
OTHER = dict(tuev="iiic", iiic="tuev")
CELLS = ("tuev", "iiic", "tuev->iiic", "iiic->tuev")
CLASSES = dict(tuev="SPSW GPED PLED EYEM ARTF BCKG".split(), iiic="Other Seizure LPD GPD LRDA GRDA".split())
HELD = dict(tuev="tuev", iiic="iiic-patient")
DATA = dict(tuev="data/processed/tuev", iiic="alignment-20261231/data/processed/iiic")
PATIENT = dict(tuev="cross-20261230/tuev", iiic="iiic-patients-20261231")


def names(cell):
    return ["其他", "偏侧", "全面"] if ">" in cell else CLASSES[cell]


def tables(root, name):
    """Labels, patients and the shared bootstrap draws: all training rows, then the shared-class windows."""
    fold = np.load(root / "heldout-20261231" / HELD[name] / "folds.npz")
    rows, y3 = shared(root / DATA[name], name)
    g3 = np.concatenate([np.load(root / PATIENT[name] / f"{s}_patient.npy")[rows[s]] for s in rows])
    t = dict(y=fold["y"], g=np.unique(fold["unit"], return_inverse=True)[1], y3=y3, g3=np.unique(g3, return_inverse=True)[1])
    for k in ("g", "g3"):
        n = t[k].max() + 1
        t["w" + k] = np.random.default_rng(0).multinomial(n, np.ones(n) / n, size=DRAWS).astype(float)
    return t


def kap(c, n):
    if n == 3:
        return kappa(c)
    c = c.reshape(*c.shape[:-1], n, n).astype(float)
    t = c.sum((-1, -2))
    po, pe = np.trace(c, axis1=-2, axis2=-1) / t, (c.sum(-1) * c.sum(-2)).sum(-1) / t ** 2
    return (po - pe) / (1 - pe)


def softmax(z):
    z = z.astype("f4")
    p = np.exp(z - z.max(-1, keepdims=True))
    return p / p.sum(-1, keepdims=True)


def auroc(p, y, n):
    """Macro one-vs-one, as sklearn's multi_class="ovo"; p is [K, N, n]."""
    a = 0
    for i in range(n):
        for j in range(n):
            if i != j:
                m = (y == i) | (y == j)
                pos = y[m] == i
                ni, nj = pos.sum(), (~pos).sum()
                a = a + (rankdata(p[:, m, i], axis=1)[:, pos].sum(1) - ni * (ni + 1) / 2) / (ni * nj)
    return a / (n * (n - 1))


def counts(pred, y, g, n):
    """Confusion counts per model and patient, [K, patients, n * n]."""
    size = (g.max() + 1) * n * n
    return np.stack([np.bincount((g * n + y) * n + q, minlength=size) for q in pred]).reshape(len(pred), -1, n * n).astype(float)


def measure(p, y, g, w):
    n = p.shape[2]
    c = counts(p.argmax(2), y, g, n)
    m = c.sum(1).reshape(-1, n, n)
    hit = np.diagonal(m, axis1=1, axis2=2)
    recall = hit / m.sum(2)
    return dict(kappa=kap(c.sum(1), n), boot=kap(w[:, :c.shape[1]] @ c, n), balanced_acc=recall.mean(1), auroc=auroc(p, y, n),
                recall=recall, f1=2 * hit / (m.sum(2) + m.sum(1)), windows=len(y))


def group(files, d):
    """One (base, group, dataset): the four folds joined by row, and the fold models' mean probability on the other cohort."""
    t, u = T[d], T[OTHER[d]]
    z = [np.load(f) for f in files]
    arms, seeds = z[0]["arms"].astype(str), z[0]["seeds"]
    assert all((v["arms"].astype(str) == arms).all() and (v["seeds"] == seeds).all() for v in z), files
    rows = np.concatenate([v["rows"] for v in z])
    o = np.argsort(rows)
    rows = rows[o]
    assert (np.diff(rows) > 0).all(), files
    y, g = t["y"][rows], t["g"][rows]
    own = measure(softmax(np.concatenate([v["oof"] for v in z], 1)[:, o]), y, g, t["wg"])
    s = np.concatenate([v["swapped"] for v in z], 1)[:, o]
    there = np.isfinite(s).all((1, 2))
    own["swapped"] = np.where(there, kap(counts(np.nan_to_num(s).argmax(2), y, 0 * g, 6)[:, 0], 6) - own["kappa"], np.nan)
    cross = measure(np.mean([softmax(v["cross"]) for v in z], 0), u["y3"], u["g3"], u["wg3"])
    return [dict(r, arms=arms, seeds=seeds) for r in (own, dict(cross, swapped=np.full(len(arms), np.nan)))]


def pick(r, arm):
    """This arm's models in seed order, or None unless every seed of the file is there."""
    i = [np.flatnonzero((r["arms"] == arm) & (r["seeds"] == s)) for s in np.unique(r["seeds"])]
    return (r, np.array([v[0] for v in i])) if all(len(v) for v in i) else None


def pair(a, b):
    if a is None or b is None:
        return None
    (ra, ia), (rb, ib) = a, b
    d = ra["kappa"][ia] - rb["kappa"][ib]
    ci = np.quantile((ra["boot"][ia] - rb["boot"][ib]).mean(0), [.025, .975])
    return dict(mean=float(d.mean()), by_seed=d.tolist(), ci=ci.tolist())


def version(r, v):
    """One version against the none and perm arms of its own file."""
    real, perm, none = (pick(r, a) for a in (f"{v}:real", f"{v}:perm", "none"))
    if real is None:
        return None
    i = real[1]
    out = {k: r[k][i].mean(0).tolist() for k in ("kappa", "balanced_acc", "auroc", "recall", "f1")}
    out.update(seeds=np.unique(r["seeds"]).tolist(), kappa_by_seed=r["kappa"][i].tolist(),
               swapped=dict(mean=float(r["swapped"][i].mean()), by_seed=r["swapped"][i].tolist()))
    for key, other in (("none", none), ("perm", perm)):
        out[f"real-{key}"] = pair(real, other)
        if other is not None:
            j = other[1]
            out[f"kappa_{key}"] = float(r["kappa"][j].mean())
            out[f"gain_{key}"] = {k: (r[k][i].mean(0) - r[k][j].mean(0)).tolist() for k in ("recall", "f1")}
    return out


def judge(v):
    """plan.md: both differences at least 0.05 and positive in every seed, real-perm interval above zero."""
    if v is None or v["real-none"] is None or v["real-perm"] is None:
        return None
    a, b = v["real-none"], v["real-perm"]
    return bool(min(a["mean"], b["mean"]) >= LEAST and min(a["by_seed"] + b["by_seed"]) > 0 and b["ci"][0] > 0)


def report(root, out):
    files = defaultdict(dict)
    for f in sorted((root / "token-20261231" / "runs").glob("*.npz")):
        head, dataset, fold = f.stem.rsplit("-", 2)
        files[(*head.split("-", 1), dataset)][int(fold[1:])] = f    # the group keeps its tags (-p25, -w256, -s345)
    partial = {"-".join(k): sorted(fs) for k, fs in files.items() if sorted(fs) != list(range(FOLDS))}
    full = [k for k in files if "-".join(k) not in partial]
    global T
    T = {d: tables(root, d) for d in OTHER}   # inherited by the forked workers
    with get_context("fork").Pool(8) as pool:
        done = pool.starmap(group, [([files[k][i] for i in range(FOLDS)], k[2]) for k in full])
    R = defaultdict(dict)
    for (base, name, d), (own, cross) in zip(full, done):
        R[base, d][name], R[base, f"{d}->{OTHER[d]}"][name] = own, cross
    result = dict(partial=partial, complete=sorted("-".join(k) for k in full), versions={}, guide={}, verdict={}, missing=[])
    for (base, cell), groups in sorted(R.items()):
        rows = {}
        for name, r in sorted(groups.items()):
            for v in sorted({a.split(":")[0] for a in r["arms"] if a.endswith(":real")}):
                rows[f"{name}/{v}"] = version(r, v)
            if name.split("-")[0] == "against":   # phase and the reversed versions come from this one file
                result["guide"][f"{base} {cell} {name}"] = {v: pair(pick(r, "phase:real"), pick(r, f"{v}:real")) for v in REVERSED}
        result["missing"] += [f"{base} {cell} {k}" for k, v in rows.items() if v is None]
        rows = {k: v for k, v in rows.items() if v is not None}
        # ranked among the untagged sets only
        order = sorted((k for k, v in rows.items() if v["real-none"] and "-" not in k), key=lambda k: -rows[k]["real-none"]["mean"])
        for k, v in rows.items():
            v["rank"] = f"{order.index(k) + 1}/{len(order)}" if k in order else None
        result["versions"][f"{base} {cell}"] = rows
    for cell in CELLS:
        v = result["versions"].get(f"bands {cell}", {}).get("add/phase")
        result["verdict"][cell] = dict(passed=judge(v), **{k: v[k] for k in ("real-none", "real-perm")} if v else {})
    Path(out).write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    show(result)
    return result


def show(result):
    def d(p, ci=True, seeds=True):
        if p is None:
            return "缺"
        return (f"{p['mean']:+.3f}" + (f" [{p['ci'][0]:+.3f},{p['ci'][1]:+.3f}]" if ci else "")
                + (" (" + " ".join(f"{v:+.3f}" for v in p["by_seed"]) + ")" if seeds else ""))

    V = result["versions"]
    print(f"四折齐全 {len(result['complete'])} 组；不齐、未计入：", result["partial"] or "无")
    for m in result["missing"]:
        print("   种子不全：", m)
    print("\n== 总表    同库 κ 不加/真/打乱，真−不加 [95%]，真−打乱 [95%]；换库 κ 真，真−不加，真−打乱")
    for base, k in sorted({(key.split()[0], k) for key, rows in V.items() for k in rows}):
        line = f"{base:8s} {k:22s}"
        for cell in CELLS:
            v = V.get(f"{base} {cell}", {}).get(k)
            if v is None:
                line += f" | {cell} 缺"
                continue
            kap_ = (f"{v.get('kappa_none', np.nan):.3f}/{v['kappa']:.3f}/{v.get('kappa_perm', np.nan):.3f}" if ">" not in cell else f"{v['kappa']:.3f}")
            line += f" | {cell} {kap_} {d(v['real-none'], seeds=False)} {d(v['real-perm'], seeds=False)}"
        print(line)
    for key, rows in V.items():
        print(f"\n== {key}    κ 真/打乱/不加 | 平衡准确率 AUROC | 真−不加 | 真−打乱 [95%] (各种子) | 测试时换打乱 | 名次")
        for k, v in rows.items():
            print(f"{k:22s} {v['kappa']:.3f}/{v.get('kappa_perm', np.nan):.3f}/{v.get('kappa_none', np.nan):.3f} | {v['balanced_acc']:.3f} {v['auroc']:.3f}"
                  f" | {d(v['real-none'])} | {d(v['real-perm'])} | {v['swapped']['mean']:+.3f} | {v['rank']}".replace("+nan", "—"))
    print("\n== 主判定（bands，add 组的 phase；未舍入）")
    for cell, v in result["verdict"].items():
        word = {True: "成", False: "不成", None: "未完成"}[v["passed"]]
        print(f"{cell:11s} {word}  真−不加 {d(v.get('real-none'), False)}  真−打乱 {d(v.get('real-perm'))}")
    print("\n== 照着写 vs 反着写（同一文件里 phase 真 减 反着写的真，大于零记一致；后面是反着写的真−打乱）")
    for key, rows in result["guide"].items():
        base, cell, name = key.split()
        done = [p for p in rows.values() if p]
        print(f"{key}: 一致 {sum(p['mean'] > 0 for p in done)}/{len(done)}，缺 {' '.join(v for v, p in rows.items() if not p) or '无'}")
        for v, p in rows.items():
            if p:
                print(f"  {v:9s} {d(p)}  {'一致' if p['mean'] > 0 else '不一致'}   真−打乱 {d(V[f'{base} {cell}'][f'{name}/{v}']['real-perm'], seeds=False)}")
    print("\n== 每类增益（add 组 phase 真−不加；召回 / F1；预期最大的是偏侧放电）")
    for key, rows in V.items():
        v = rows.get("add/phase")
        if v is None or "gain_none" not in v:
            continue
        cell = key.split()[1]
        g, want = v["gain_none"], 1 if ">" in cell else 2
        top = int(np.argmax(g["f1"]))
        print(f"{key}: " + "  ".join(f"{c} {a:+.3f}/{b:+.3f}" for c, a, b in zip(names(cell), g["recall"], g["f1"]))
              + f"  → F1 最大 {names(cell)[top]}，{'符合' if top == want else '不符'}预期")


def selftest():
    from sklearn.metrics import balanced_accuracy_score, cohen_kappa_score, f1_score, recall_score, roc_auc_score
    rng = np.random.default_rng(1)
    root = Path(tempfile.mkdtemp())
    runs = root / "token-20261231" / "runs"
    runs.mkdir(parents=True)
    size, T = dict(tuev=(6000, 60), iiic=(8000, 90)), {}
    for d, (n, p) in size.items():
        y, unit = rng.integers(0, 6, n), rng.integers(0, p, n) * 7 + 3
        yv, pv = rng.integers(0, 6, n // 4), rng.integers(0, p // 3, n // 4) + 1000
        for folder in (root / "heldout-20261231" / HELD[d], root / DATA[d], root / PATIENT[d]):
            folder.mkdir(parents=True)
        np.savez(root / "heldout-20261231" / HELD[d] / "folds.npz", y=y, unit=unit, outer=unit % 4)
        for s, a, b in (("train", y, unit), ("val", yv, pv)):
            np.save(root / DATA[d] / f"{s}_labels.npy", a)
            np.save(root / PATIENT[d] / f"{s}_patient.npy", b)
        cross_dataset.WINDOWS[d] = int(np.isin(np.concatenate([y, yv]), SHARED[d]).sum())
        T[d] = dict(y=y, outer=unit % 4, y3=shared(root / DATA[d], d)[1])

    def logits(y, n, strength, side):
        z = rng.normal(size=(len(y), n)) + strength * np.eye(n)[y]
        z[y == side, side] += 2 * (strength > 1.2)
        return z.astype("f2")

    # bands: real and ratio carry a planted gain, largest in the lateralized class; raw: no arm differs; spectrum: three folds
    # add-s345 has no gain: it must not leak into add
    gain, flat = {"phase:real": 1.5, "phase:perm": 1.2, "none": 1.2}, {"phase:real": 1.2, "phase:perm": 1.2, "none": 1.2}
    plan = dict(bands={"add": gain, "add-s345": flat, "against": dict(gain, **{"ratio:real": 1.5, "ratio:perm": 1.2, "adjacent:real": 1.2, "adjacent:perm": 1.2})},
                raw=dict(add=flat), spectrum=dict(add=gain))
    truth = {}
    for base, groups in plan.items():
        for name, arms in groups.items():
            for d in size:
                t, u = T[d], T[OTHER[d]]
                keys = [(a, s) for a in arms for s in ((3, 4, 5) if name.endswith("s345") else (0, 1, 2))]
                full = np.stack([logits(t["y"], 6, arms[a], 2) for a, s in keys])
                swap = np.stack([logits(t["y"], 6, 1.2, 2) if a.endswith("real") else np.full((len(t["y"]), 6), np.nan, "f2") for a, s in keys])
                cross = [np.stack([logits(u["y3"], 3, arms[a], 1) for a, s in keys]) for _ in range(FOLDS)]
                truth[base, name, d] = keys, full, np.mean([softmax(c) for c in cross], 0)
                for k in range(FOLDS - (base == "spectrum")):
                    rows = rng.permutation(np.flatnonzero(t["outer"] == k))
                    np.savez(runs / f"{base}-{name}-{d}-f{k}.npz", arms=np.array([a for a, s in keys]), seeds=np.array([s for a, s in keys]),
                             oof=full[:, rows], swapped=swap[:, rows], rows=rows, cross=cross[k])
    r = report(root, root / "out.json")

    keys, full, cross = truth["bands", "add", "tuev"]
    y, y3, v = T["tuev"]["y"], T["iiic"]["y3"], r["versions"]["bands tuev"]["add/phase"]
    p, q = softmax(full[:3]), full[:3].argmax(2)
    want = dict(kappa=[cohen_kappa_score(y, a) for a in q], balanced_acc=[balanced_accuracy_score(y, a) for a in q],
                auroc=[roc_auc_score(y, a.astype(float) / a.sum(1, keepdims=True, dtype=float), multi_class="ovo") for a in p],
                recall=[recall_score(y, a, average=None) for a in q], f1=[f1_score(y, a, average=None) for a in q])
    for k, w in want.items():
        assert np.allclose(v[k], np.mean(w, 0), atol=1e-6), (k, v[k], np.mean(w, 0))
    w = r["versions"]["bands tuev->iiic"]["add/phase"]
    assert np.allclose(w["kappa_by_seed"], [cohen_kappa_score(y3, a.argmax(1)) for a in cross[:3]])
    assert np.allclose(w["auroc"], np.mean([roc_auc_score(y3, a.astype(float) / a.sum(1, keepdims=True, dtype=float), multi_class="ovo") for a in cross[:3]]), atol=1e-6)
    assert all(r["verdict"][c]["passed"] for c in CELLS), "planted gain must pass in every cell"
    null = []
    for c in CELLS:
        raw, g, tag = r["versions"][f"raw {c}"]["add/phase"], r["guide"][f"bands {c} against"], r["versions"][f"bands {c}"]["add-s345/phase"]
        null += [raw["real-none"], raw["real-perm"], g["ratio"]]
        assert tag["seeds"] == [3, 4, 5] and abs(tag["real-none"]["mean"]) < .03 and tag["rank"] is None, (c, tag)
        assert r["versions"][f"bands {c}"]["against/ratio"]["real-perm"]["ci"][0] > 0
        assert judge(raw) is False and g["adjacent"]["ci"][0] > 0 and g["local1"] is None, (c, raw, g)
        gain = r["versions"][f"bands {c}"]["add/phase"]["gain_none"]
        assert np.argmax(gain["f1"]) == np.argmax(gain["recall"]) == (1 if ">" in c else 2)
    cover = sum(p["ci"][0] < 0 < p["ci"][1] for p in null)
    assert cover >= 10 and max(abs(p["mean"]) for p in null) < .02, cover   # twelve true nulls at 95%
    assert r["versions"]["bands tuev"]["add/phase"]["swapped"]["mean"] < -.05
    assert sorted(r["partial"]) == ["spectrum-add-iiic", "spectrum-add-tuev"] and not any(k.startswith("spectrum") for k in r["versions"])
    print(f"\nselftest passed: sklearn 一致（κ、平衡准确率、OvO AUROC、召回、F1），埋的增益判成，{cover}/12 个无差别的区间跨零，缺折的不计入")


if __name__ == "__main__":
    selftest() if sys.argv[1] == "selftest" else report(Path(sys.argv[1]), sys.argv[2])
