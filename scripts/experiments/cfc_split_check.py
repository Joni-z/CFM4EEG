"""Does splitting a fast envelope into its slow-locked part and the rest, moment by moment,
carry class information that whole-window coupling does not? No network is trained.

    python cfc_split_check.py patients DATA OUT          window -> patient, replayed from annotations
    python cfc_split_check.py synthetic                  known coupling, no labels
    python cfc_split_check.py ridge DATA OUT             ridge strength from held-out time, no labels
    python cfc_split_check.py columns DATA OUT           columns of the true and the wrong split
    python cfc_split_check.py score DATA OUT ARM [ARM..] out-of-fold logits of some arms
    python cfc_split_check.py report DATA OUT            the two gates

DATA is the processed TUEV folder. OUT/in holds the saved atlas columns and the .rec files.
Training and validation patients only. The rule is in split-check-plan.md, written before any score.
"""
import json
import sys
from pathlib import Path

import numpy as np
import torch

if __package__:
    from . import cfc_atlas_probe as probe, cfc_atlas_report as rep, cfc_atlas_tokens as tok
else:
    import cfc_atlas_probe as probe
    import cfc_atlas_report as rep
    import cfc_atlas_tokens as tok

vf, af = probe.vf, probe.af
SPLITS = ("train", "val")
SEED, DRAWS = 20261230, 5
# fast band <- slow bands that do not touch it
SOURCES = {2: (0,), 3: (0, 1), 4: (0, 1, 2)}
RIDGE = (.01, .03, .1, .3, 1., 3., 10.)
ARMS = ("M", "M+couple", "M+couple-perm",
        *(f"{b}|{a}" for b in ("M", "M+couple") for a in ("real", *(f"wrong{i}" for i in range(DRAWS)))))


# --------------------------------------------------------------- the split

def design(bands, sources, index=None):
    """[window, lead, time, 3 per slow band]: centered cos and sin of phase, standardized amplitude."""
    parts = []
    for s in sources:
        b = bands[s] if index is None else bands[s].moved(index)
        parts += [2 ** .5 * v for v in ((b.u - b.umean[..., None]).real, (b.u - b.umean[..., None]).imag)] + [b.a]
    return torch.stack(parts, -1)


def solve(x, a, ridge):
    t = x.shape[-2]
    gram = x.transpose(-1, -2) @ x / t + ridge * torch.eye(x.shape[-1], dtype=x.dtype, device=x.device)
    return torch.linalg.solve(gram, x.transpose(-1, -2) @ a[..., None] / t)


def split(bands, fast, ridge, index=None):
    """The part of the fast envelope that follows the slow waves of this window, and the rest."""
    a, x = bands[fast].a, design(bands, SOURCES[fast], index)
    bad = ~(torch.isfinite(a).all(-1) & torch.isfinite(x).flatten(-2).all(-1))
    x, y = torch.where(bad[..., None, None], 0, x), torch.where(bad[..., None], 0, a)
    locked = (x @ solve(x, y, ridge))[..., 0]
    locked = torch.where(bad[..., None], torch.nan, locked)
    return locked, a - locked


def describe(curve):
    """0.25 s means, then spread, highest, lowest, and middle second minus the rest."""
    k = curve.unfold(-1, af.PATCH, af.PATCH).mean(-1)
    n = k.shape[-1]
    middle = torch.zeros(n, dtype=torch.bool, device=k.device)
    middle[n // 2 - 2:n // 2 + 2] = True
    return torch.stack([k.std(-1, unbiased=False), k.amax(-1), k.amin(-1),
                        k[..., middle].mean(-1) - k[..., ~middle].mean(-1)], -1)


def analyse(x, device):
    x = torch.as_tensor(np.asarray(x, dtype=np.float64)).float().to(device)
    bad = (x.amax(-1) == x.amin(-1)) | ~torch.isfinite(x).all(-1)
    return [af.Attributes(*s) for s in af.analytic(torch.where(bad[..., None], torch.nan, x), "tuev")]


def shuffles(n, m, start, draw):
    return np.stack([af._segments(np.random.default_rng([SEED, draw, start + i]), m) for i in range(n)])


def columns(bands, ridge, index=None):
    """[window, fast band x curve x 4 descriptions x 6 lead summaries]"""
    out = [af.summarize(describe(c).movedim(-1, 0)) for f in SOURCES for c in split(bands, f, ridge, index)]
    return torch.stack(out).permute(2, 0, 1, 3).flatten(1)


# ------------------------------------------------------------------ stages

def signals(data, s):
    x = np.load(data / f"{s}_signals.npy", mmap_mode="r")
    return x.reshape(-1, *x.shape[-2:])


def patients(data, out):
    """Every label must match the annotation it came from."""
    m = vf.check_manifest(data, "tuev")
    ids, names = {}, sorted(set(m["splits"]["train"]["subjects"]) | set(m["splits"]["val"]["subjects"]))
    recs = {}
    for f in (out / "in/rec").rglob("*.rec"):
        vf.require(f.stem not in recs, "duplicate recording")
        recs[f.stem] = f
    for s in SPLITS:
        spec, y = m["splits"][s], np.load(data / f"{s}_labels.npy").reshape(-1)
        subjects, start, used = set(spec["subjects"]), 0, 0
        ids[s] = np.full(len(y), -1)
        for name in m["raw_sha256"]:
            path = recs.get(Path(name).stem)
            sid = path and path.relative_to(out / "in/rec").parts[0]
            if sid not in subjects:
                continue
            rows = (r.strip().split(",") for r in path.read_text().splitlines())
            labels = np.array([v for v in (int(float(r[3])) - 1 for r in rows if len(r) >= 4) if 0 <= v <= 5])
            vf.require(np.array_equal(labels, y[start:start + len(labels)]), (s, "label mismatch", start))
            ids[s][start:start + len(labels)] = names.index(sid)
            start, used = start + len(labels), used + 1
        vf.require(start == len(y) and (ids[s] >= 0).all() and used == spec["n_recordings"], (s, start, used))
        vf.require(len(np.unique(ids[s])) == spec["n_subjects"], "patient count")
        np.save(out / f"{s}_patient.npy", ids[s])
        print(s, "windows", len(y), "recordings", used, "patients", len(np.unique(ids[s])), "all labels match", flush=True)
    vf.require(not np.intersect1d(ids["train"], ids["val"]).size, "patient in both splits")


def held_out(bands, device):
    """Squared error on a held-out fifth of time, relative to predicting the mean, per ridge."""
    m = bands[0].a.shape[-1]
    part = torch.arange(m, device=device) * 5 // m
    total = torch.zeros(len(RIDGE), dtype=torch.float64)
    base = 0.
    for f in SOURCES:
        a, x = bands[f].a, design(bands, SOURCES[f])
        good = torch.isfinite(a).all(-1) & torch.isfinite(x).flatten(-2).all(-1)
        a, x = a[good].double(), x[good].double()
        for p in range(5):
            here = part == p
            base += float(a[:, here].square().sum())
            for i, r in enumerate(RIDGE):
                total[i] += float((a[:, here] - (x[:, here] @ solve(x[:, ~here], a[:, ~here], r))[..., 0]).square().sum())
    return total, base


def ridge(data, out, device="cuda"):
    x = signals(data, "train")
    rows = np.sort(np.random.default_rng(SEED).choice(len(x), 6000, replace=False))
    total, base = 0, 0.
    for a in range(0, len(rows), 250):
        t, b = held_out(analyse(x[rows[a:a + 250]], device), device)
        total, base = total + t, base + b
    value = {str(r): 1 - float(t) / base for r, t in zip(RIDGE, total)}
    best = max(value, key=value.get)
    vf.write_json(out / "ridge.json", dict(ridge=float(best), held_out_r2=value, windows=len(rows), labels_used=False))
    print("ridge", best, value, flush=True)


@torch.no_grad()
def write_columns(data, out, splits=SPLITS, device="cuda"):
    r = json.loads((out / "ridge.json").read_text())["ridge"]
    for s in splits:
        x, parts, gap = signals(data, s), {}, 0.
        for a in range(0, len(x), 256):
            bands = analyse(x[a:a + 256], device)
            n, m = len(bands[0].a), bands[0].a.shape[-1]
            if a % 8192 == 0:
                for f in SOURCES:
                    locked, rest = split(bands, f, r)
                    gap = max(gap, float((locked + rest - bands[f].a).nan_to_num().abs().max()))
            for k in ("real", *(f"wrong{i}" for i in range(DRAWS))):
                index = None if k == "real" else torch.as_tensor(shuffles(n, m, a, int(k[5:])), device=device)
                parts.setdefault(k, []).append(columns(bands, r, index).cpu().numpy())
        for k, v in parts.items():
            np.save(out / f"{s}_{k}.npy", np.concatenate(v).astype("f4"))
        print(s, len(x), "columns", parts["real"][0].shape[1], "largest sum error", gap, flush=True)
        vf.require(gap < 1e-4, "parts do not add up")


def synthetic(steady=False, device="cpu", n=1200):
    """Beta that waxes and wanes equally in every window. In half of them it follows the slow wave,
    in the others an unrelated rhythm made the same way, so only coupling differs. steady: pure sines,
    whose pieces still line up after a shuffle. Otherwise 1-3.5 Hz noise, whose pace drifts as in EEG."""
    rng = np.random.default_rng(SEED)
    t = np.arange(1000) / 200

    def noise():
        f = np.fft.rfftfreq(1000, 1 / 200)
        z = np.fft.rfft(rng.normal(size=(n, 1000)))
        z[:, 1:] *= f[1:] ** -.5
        z[:, 0] = 0
        v = np.fft.irfft(z, n=1000)
        return v / v.std(-1, keepdims=True)

    def rhythm():
        if not steady:
            z = np.zeros((n, 1000), complex)
            z[:, 5:18] = rng.normal(size=(n, 13)) + 1j * rng.normal(size=(n, 13))
            return np.angle(np.fft.ifft(z))
        return 2 * np.pi * rng.uniform(1.2, 2.6, (n, 1)) * t + rng.uniform(-np.pi, np.pi, (n, 1))

    slow, other = rhythm(), rhythm()
    y = np.arange(n) % 2
    drive = np.where(y[:, None] == 1, slow, other) + rng.uniform(-np.pi, np.pi, (n, 1))
    fast = (1 + .9 * np.cos(drive)) * np.cos(2 * np.pi * 21 * t + rng.uniform(-np.pi, np.pi, (n, 1)))
    slow = np.cos(slow)
    x = (noise() + slow + .8 * fast / fast.std(-1, keepdims=True))[:, None]
    bands = analyse(x, device)
    m = bands[0].a.shape[-1]
    result = {}
    for k in ("real", *(f"wrong{i}" for i in range(DRAWS))):
        index = None if k == "real" else torch.as_tensor(shuffles(n, m, 0, int(k[5:])), device=device)
        locked, rest = split(bands, 3, 3., index)
        rank = locked[:, 0].std(-1).cpu().numpy().argsort().argsort() + 1
        result[k] = round(float((rank[y == 1].sum() - (n // 2) * (n // 2 + 1) / 2) / (n // 2) ** 2), 3)
        vf.require(float((locked + rest - bands[3].a).abs().max()) < 1e-5, "parts do not add up")
    print("steady" if steady else "drifting", "AUROC of the locked part, coupled against not:", result)
    return result


def load(data, out, arm, device="cuda"):
    """Columns of one arm, both splits stacked, missing values at the median."""
    base, _, extra = arm.partition("|")
    names = ["in/{}_spectrum", "in/{}_marginal"]
    names += {"M": [], "M+couple": ["in/{}_couple_real"], "M+couple-perm": ["in/{}_couple_perm"]}[base]
    names += [f"{{}}_{extra}"] if extra else []
    x = torch.cat([torch.as_tensor(np.concatenate([np.load(out / f"{f.format(s)}.npy") for s in SPLITS]),
                                   device=device).double() for f in names], 1)
    bad = ~torch.isfinite(x)
    return torch.where(bad, torch.nan_to_num(torch.where(bad, torch.nan, x).nanmedian(0).values), x)


def cohort(data, out):
    y = np.concatenate([np.load(data / f"{s}_labels.npy").reshape(-1).astype(int) for s in SPLITS])
    return rep.Split(y, np.concatenate([np.load(out / f"{s}_patient.npy") for s in SPLITS]), "patient")


def score(data, out, arms, device="cuda"):
    split_, folder = cohort(data, out), out / "scores"
    folder.mkdir(exist_ok=True)
    y, fold = torch.as_tensor(split_.y, device=device), torch.as_tensor(tok.groups(split_), device=device)

    def run(x, c):
        z = torch.empty(len(y), split_.k, dtype=torch.float64, device=device)
        for f in fold.unique():
            a, b = x[fold != f], x[fold == f]
            mean, sd = a.mean(0), a.std(0, unbiased=False)
            sd = torch.where(sd > 1e-9, sd, 1.)
            theta, _ = probe.fit((a - mean) / sd, y[fold != f], split_.k, c)
            z[fold == f] = probe.logits(theta, (b - mean) / sd)
        return z

    for arm in arms:
        base = arm.split("|")[0]
        x = load(data, out, arm, device)
        if arm in ("M", "M+couple"):       # strength of regularization comes from the base alone
            loss = {}
            for c in tok.GRID:
                z = run(x, c)
                loss[c] = probe.balanced_loss(z, y, split_.k)
                print(arm, c, loss[c], flush=True)
                if loss[c] == min(loss.values()):
                    np.save(folder / f"{arm}.npy", z.cpu().numpy())
            vf.write_json(folder / f"{arm}.json", dict(C=min(loss, key=loss.get), loss={str(k): v for k, v in loss.items()}))
            continue
        c = json.loads((folder / f"{'M' if base == 'M+couple-perm' else base}.json").read_text())["C"]
        np.save(folder / f"{arm}.npy", run(x, c).cpu().numpy())
        print(arm, "done", x.shape[1], flush=True)


def report(data, out):
    s, folder = cohort(data, out), out / "scores"
    z = {a: np.load(folder / f"{a}.npy") for a in ARMS}
    loss = {a: rep.softmax_loss(v, s.y) for a, v in z.items()}
    kappa = {a: rep.metric("tuev", s.y, v)[0] for a, v in z.items()}
    wrong = {b: np.mean([loss[f"{b}|wrong{i}"] for i in range(DRAWS)], 0) for b in ("M", "M+couple")}
    gains = {"check: whole-window coupling, real over shuffled": s.gain(loss["M+couple-perm"] - loss["M+couple"]),
             "gate 1: right over wrong split, on M": s.gain(wrong["M"] - loss["M|real"]),
             "gate 2: right over wrong split, on M and whole-window coupling": s.gain(wrong["M+couple"] - loss["M+couple|real"]),
             "gate 2: right split over nothing added": s.gain(loss["M+couple"] - loss["M+couple|real"]),
             "wrong split over nothing added": s.gain(loss["M+couple"] - wrong["M+couple"])}
    one, two, more = (gains[k] for k in list(gains)[1:4])
    first = bool(one["ci"][0] > 0)
    second = bool(two["ci"][0] > 0 and more["value"] > 0)
    result = dict(dataset="tuev", patients=s.n, windows=len(s.y), gains=gains, kappa=kappa,
                  C={b: json.loads((folder / f"{b}.json").read_text())["C"] for b in ("M", "M+couple")},
                  ridge=json.loads((out / "ridge.json").read_text()), gate1=first, gate2=second, train=first and second,
                  per_class={k: (s.table(v).sum(0) / s.point).tolist() for k, v in
                             {"gate 1": wrong["M"] - loss["M|real"], "gate 2": wrong["M+couple"] - loss["M+couple|real"]}.items()},
                  source={Path(f).name: vf.sha(f) for f in (__file__, probe.__file__, rep.__file__, tok.__file__, af.__file__)})
    vf.write_json(out / "report.json", result)
    for k, v in gains.items():
        print(f"{k}: {1000 * v['value']:+.1f} [{1000 * v['ci'][0]:.1f}, {1000 * v['ci'][1]:.1f}] mbit, df {v['df']:.1f}")
    print("kappa", {k: round(v, 4) for k, v in kappa.items()})
    print("gate 1", first, "gate 2", second)


if __name__ == "__main__":
    stage, rest = sys.argv[1], sys.argv[2:]
    if stage == "synthetic":
        synthetic(True)
        found = synthetic()
        vf.require(found["real"] > .85 and all(abs(v - .5) < .1 for k, v in found.items() if k != "real"),
                   "the split does not see known coupling, or the wrong split does")
    else:
        where = [Path(v) for v in rest[:2]]
        {"patients": patients, "ridge": ridge, "columns": lambda d, o: write_columns(d, o, rest[2:] or SPLITS), "report": report,
         "score": lambda d, o: score(d, o, rest[2:])}[stage](*where)
