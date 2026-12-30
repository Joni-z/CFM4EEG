"""Test scores of the 13 trained split-tokenizer models on TUEV. Nothing is trained or tuned.

    python split_test.py patients DATA OUT        window -> patient, replayed from OUT/rec
    python split_test.py score DATA OUT PART N    test logits of every N-th model
    python split_test.py report DATA OUT          the rule in test-plan.md

OUT/runs*/<config>/seed*/ holds best.pt and validation_result.json. Each model must first
reproduce its recorded validation kappa, then it reads the test set once.
"""
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.metrics import accuracy_score, balanced_accuracy_score, cohen_kappa_score, f1_score

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
NAMES = "SPSW GPED PLED EYEM ARTF BCKG".split()
REVE, ROTATION = (.7188, .6927, .6423), (.6932, .6846, .6985, .7134, .6736)
WINDOWS, PATIENTS, DRAWS = 29421, 80, 10000


def patients(data, out):
    """Every label must match the annotation it came from."""
    m = json.loads((data / "manifest.json").read_text())
    spec, y = m["splits"]["test"], labels(data, "test")
    recs = {f.stem: f for f in (out / "rec").rglob("*.rec")}
    names, ids, start, used = sorted(spec["subjects"]), np.full(len(y), -1), 0, 0
    for name in m["raw_sha256"]:
        path = recs.get(Path(name).stem)
        if path is None:
            continue
        rows = (r.strip().split(",") for r in path.read_text().splitlines())
        got = np.array([v for v in (int(float(r[3])) - 1 for r in rows if len(r) >= 4) if 0 <= v <= 5])
        assert np.array_equal(got, y[start:start + len(got)]), ("label mismatch", start)
        ids[start:start + len(got)] = names.index(path.parent.name)
        start, used = start + len(got), used + 1
    assert start == len(y) == WINDOWS and used == spec["n_recordings"] and len(np.unique(ids)) == PATIENTS
    np.save(out / "test_patient.npy", ids)
    print("windows", start, "recordings", used, "patients", PATIENTS, "all labels match")


def labels(data, split):
    return np.load(data / f"{split}_labels.npy").reshape(-1).astype(int)


def score(data, out, part, n):
    import torch
    from paclock_bench.models.build import build_model

    def signals(split):
        return torch.from_numpy(np.load(data / f"{split}_signals.npy").reshape(-1, 16, 1000)).float()

    def run(net, x):
        with torch.no_grad():
            return torch.cat([net(x[i:i + 256].cuda()).float().cpu() for i in range(0, len(x), 256)]).numpy()

    val, test, y = signals("val"), signals("test"), labels(data, "val")
    logits = {}
    for f in sorted(out.glob("runs*/*/seed*/best.pt"))[part::n]:
        s = torch.load(f, map_location="cpu", weights_only=False)
        rec = json.loads((f.parent / "validation_result.json").read_text())
        net = build_model(s["config"], (16, 1000))
        net.load_state_dict(s["model"])
        net.cuda().eval()
        k = cohen_kappa_score(y, run(net, val).argmax(1))
        assert abs(k - rec["best_val"]) < 3e-3, (f, k, rec["best_val"])
        name = f"{s['config']['model_kwargs']['split']['arm']}{rec['seed']}"
        logits[name] = run(net, test).astype("f4")
        print(name, "validation kappa reproduced", round(k, 4), flush=True)
    np.savez(out / f"test-logits-{part}.npz", **logits)


def kappa(c):
    c = c.reshape(*c.shape[:-1], 6, 6).astype(float)
    t = c.sum((-1, -2))
    po, pe = np.trace(c, axis1=-2, axis2=-1) / t, (c.sum(-1) * c.sum(-2)).sum(-1) / t ** 2
    return (po - pe) / (1 - pe)


def report(data, out):
    z = {k: v for f in sorted(out.glob("test-logits-*.npz")) for k, v in np.load(f).items()}
    y, g = labels(data, "test"), np.load(out / "test_patient.npy")
    seeds = dict(real=range(5), wrong=range(5), unsplit=range(3))
    assert set(z) == {f"{a}{s}" for a, r in seeds.items() for s in r} and all(v.shape == (WINDOWS, 6) for v in z.values())
    assert all(np.isfinite(v).all() for v in z.values())
    pred = {k: v.argmax(1) for k, v in z.items()}
    c = {k: np.stack([np.bincount((y * 6 + p)[g == i], minlength=36) for i in range(PATIENTS)]) for k, p in pred.items()}
    w = np.random.default_rng(0).multinomial(PATIENTS, np.ones(PATIENTS) / PATIENTS, size=DRAWS)
    boot = {k: kappa(w @ v) for k, v in c.items()}

    def ci(b):
        return [round(float(q), 4) for q in np.quantile(b, [.025, .975])]

    def compare(a, b, r):
        d = [float(kappa(c[f"{a}{s}"].sum(0)) - kappa(c[f"{b}{s}"].sum(0))) for s in r]
        return dict(mean=round(float(np.mean(d)), 4), by_seed=[round(v, 4) for v in d],
                    ci=ci(np.mean([boot[f"{a}{s}"] - boot[f"{b}{s}"] for s in r], 0)))

    runs = {k: dict(kappa=round(float(cohen_kappa_score(y, p)), 4), balanced_acc=round(float(balanced_accuracy_score(y, p)), 4),
                    weighted_f1=round(float(f1_score(y, p, average="weighted")), 4), accuracy=round(float(accuracy_score(y, p)), 4),
                    kappa_ci=ci(boot[k])) for k, p in sorted(pred.items())}
    mean = {a: {m: round(float(np.mean([runs[f"{a}{s}"][m] for s in r])), 4) for m in ("kappa", "balanced_acc", "weighted_f1", "accuracy")}
            for a, r in seeds.items()}
    mean["unsplit_seeds"], mean["real_seeds_0_2"] = 3, round(float(np.mean([runs[f"real{s}"]["kappa"] for s in range(3)])), 4)
    pairs = dict(real_wrong=compare("real", "wrong", range(5)), real_unsplit=compare("real", "unsplit", range(3)),
                 wrong_unsplit=compare("wrong", "unsplit", range(3)))
    recall = {a: {n: round(float(np.mean([(pred[f"{a}{s}"][y == i] == i).mean() for s in r])), 3) for i, n in enumerate(NAMES)}
              for a, r in seeds.items()}
    rw, ru = pairs["real_wrong"], pairs["real_unsplit"]
    rule = dict(single_run_over_reve=bool(runs["real2"]["kappa"] > REVE[0]), mean_over_reve=bool(mean["real"]["kappa"] > np.mean(REVE)),
                real_over_wrong=bool(rw["mean"] > 0 and sum(v > 0 for v in rw["by_seed"]) >= 4),
                real_over_unsplit=bool(ru["mean"] > 0 and ru["ci"][0] > 0))
    result = dict(dataset="tuev", split="test", windows=WINDOWS, patients=PATIENTS, resamples=DRAWS, runs=runs, mean=mean, pairs=pairs,
                  recall=recall, patients_per_class={n: int(len(np.unique(g[y == i]))) for i, n in enumerate(NAMES)},
                  reference=dict(reve=REVE, rotation=ROTATION), rule=rule)
    (out / "test-tuev.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    stage, data, out, *rest = sys.argv[1:]
    dict(patients=patients, score=score, report=report)[stage](Path(data), Path(out), *map(int, rest))
