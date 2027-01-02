"""Plain Transformer on one-second tokens, many versions trained side by side. Rules: plan.md.

    python train.py ROOT DATASET FOLD --base bands --group add [--seeds 0 1 2] [--fraction .25] [--width 64]
    python train.py ROOT DATASET 0 --base bands --tune          learning rate and dropout on the version without coupling

All versions of one seed share initial weights, sample order and dropout masks; only the coupling numbers differ. Weights carry
a leading [version, seed] axis, so one process trains them together and each keeps its own best epoch.
"""
import argparse
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import extra as ex                                                      # noqa: E402
import features as ft                                                   # noqa: E402

LEADS, CLASSES, HEADS, LAYERS = 16, 6, 8, 4
FOLDER = dict(tuev="data/processed/tuev", iiic="alignment-20261231/data/processed/iiic")
TABLE = dict(tuev="heldout-20261231/tuev", iiic="heldout-20261231/iiic-patient")
SHARED = dict(tuev=(5, 2, 1), iiic=(0, 2, 3))                           # other, lateralized, generalized
KEY = dict(tuev=1, iiic=2)
EPOCHS, LOOKS = dict(tuev=4, iiic=6), dict(tuev=2, iiic=1)             # TUEV repeats each waveform about 8 times per pass
REVERSED = ("ppcpfc", "local1", "local025", "ratio", "adjacent", "leadmean")
EXTRA = ("support", "partial", "burst")                                # extra.py
BOTH = ("real", "perm")
GROUPS = dict(                                                          # where the numbers enter, and the versions
    add=("token", [("none", "")] + [(v, a) for v in ("share", "phase", "excess", "both") for a in BOTH]),
    against=("token", [("none", ""), ("phase", "real"), ("phase", "perm")] + [(v, "real") for v in REVERSED]
             + [(v, "perm") for v in REVERSED]),
    extra=("token", [("none", "")] + [(v, a) for v in EXTRA for a in BOTH]),
    against2=("token", [("none", ""), ("share", "real"), ("share", "perm")] + [("s_" + v, a) for a in BOTH for v in REVERSED]),
    lean=("token", [("none", "")] + [(v, a) for v in ("lean", "size") for a in BOTH]),
    marg=("token", [("none", ""), ("single", "real")] + [(v, a) for v in ("m_share", "m_excess", "m_lean") for a in BOTH]),
    lead=("lead", [("none", ""), ("window", "real"), ("window", "perm")]),
    pair=("pair", [("none", ""), ("window", "real"), ("window", "perm")]))
WINDOW = 36                                                             # |Z| 6, Re 6, Im 6, AAC 6, excess 12


# ------------------------------------------------------------------ data

def _cut(job):
    rows, time_, key = job
    return ft.cut(rows, time_, key).astype("i2")


class Cohort:
    """Training then validation windows of one cohort as token content. The cohort only scored at the end stays in main memory."""

    def __init__(self, root, name, base, wanted, only=None, home="cuda", *, rotate=False, device="cuda", scale_rows=8192):
        x = [np.load(root / FOLDER[name] / f"{s}_signals.npy", mmap_mode="r") for s in ("train", "val")]
        y = np.concatenate([np.load(root / FOLDER[name] / f"{s}_labels.npy").reshape(-1) for s in ("train", "val")]).astype(int)
        self.train, T = len(x[0]), x[0].shape[-1]
        rows = np.arange(len(y))
        if only is not None:                                            # shared classes, plus 8192 training windows of any class for the scale
            rows = np.union1d(np.flatnonzero(np.isin(y, only)), np.random.default_rng(0).choice(self.train, scale_rows, replace=False))
            self.any = torch.from_numpy(np.flatnonzero(np.isin(rows, np.random.default_rng(0).choice(self.train, scale_rows, replace=False)))).to(device)
            self.shared = torch.from_numpy(np.flatnonzero(np.isin(y[rows], only))).to(device)
        self.rows, self.y, self.P = rows, torch.from_numpy(y[rows]).to(device), T // ft.FS
        self.home = home
        cache = root / "token-20261231" / f"cut-{name}.npy"
        if not rotate and not cache.exists():
            with Pool(8) as pool:
                got = np.concatenate(pool.map(_cut, [(r, T, KEY[name]) for r in np.array_split(np.arange(len(y)), 64)]))
            np.save(cache.with_suffix(f".{base}.tmp.npy"), got)
            cache.with_suffix(f".{base}.tmp.npy").rename(cache)
        index = None if rotate else np.load(cache, mmap_mode="r")
        self.store, self.base, need = {}, None, sorted({v for v, _ in wanted if v != "none"})
        for i in range(0, len(rows), 128):
            r = rows[i:i + 128]
            a, b = r[r < self.train], r[r >= self.train] - self.train
            w = np.concatenate([np.asarray(x[0][a]), np.asarray(x[1][b])]).reshape(-1, LEADS, T)
            w = torch.from_numpy(w.astype("f4")).to(device)
            lock = any("ppcpfc" in n for n in need)
            z, zf = ft.bands(w, True) if lock else (ft.bands(w), None)
            v, mask = ft.content(w, z, base)
            self.put("base", i, v)
            if rotate:
                import rotation
                assert wanted == set(rotation.ARMS) and base == "bands"
                rotation.cache(self, z, r, KEY[name], i)
                continue
            if need:
                pick = torch.from_numpy(np.asarray(index[r]).astype("i8")).to(device)
                for arm, p in (("real", None), ("perm", pick)):
                    keep = [n for n in need if (n, arm) in wanted]
                    if keep:
                        plain = [n for n in keep if n not in EXTRA and n != "single" and n[:2] != "m_"]
                        got = ft.coupling(z, p, [*plain, *(n[2:] for n in keep if n[:2] == "m_")], zf)
                        if any(n == "single" or n[:2] == "m_" for n in keep):       # single-band statistics, never shuffled
                            alone = ft.single(z)
                            got = {n: got[n] for n in plain} | {n: torch.cat([got[n[2:]], alone.expand(-1, -1, got[n[2:]].shape[2], -1)], -1)
                                                                for n in keep if n[:2] == "m_"} | {"single": alone for n in keep if n == "single"}
                        got.update({n: getattr(ex, n)(z, p) for n in keep if n in EXTRA})
                        for n, c in got.items():
                            self.put(f"{n}:{arm}", i, c[:, :, :1] if n in ("window", "excess", "size", "m_excess") else c)
        self.mask = mask.to(device)

    def fit(self, rows):
        """Column means and SDs from these windows. The base only standardizes its log-strength columns."""
        self.scale = {}
        for k, v in self.store.items():
            n, parts = rows.numel() * v.shape[1] * v.shape[2], rows.to(self.home).split(1024)
            m = sum(v[r].to(self.y.device).double().sum((0, 1, 2)) for r in parts) / n
            d = (sum((v[r].to(self.y.device).double() - m).square().sum((0, 1, 2)) for r in parts) / n).sqrt().clamp_min(1e-6)
            if k == "base":
                m, d = torch.where(self.mask, m, 0), torch.where(self.mask, d, 1)
            self.scale[k] = m.float(), d.float()

    def get(self, k, at):
        m, d = self.scale[k]
        return ((self.store[k][at.to(self.home)].to(self.y.device).float() - m) / d).clamp(-12, 12).half()

    def put(self, k, i, v):
        if k not in self.store:
            self.store[k] = torch.empty(len(self.rows), *v.shape[1:], dtype=torch.half, device=self.home)
        self.store[k][i:i + len(v)] = v.half()


# ------------------------------------------------------------------ model: K = versions x seeds plain Transformers

class Stack(torch.nn.Module):
    def __init__(self, arms, seeds, din, dc, extra, width=64, dropout=.1):
        super().__init__()
        self.A, self.S, self.D, self.extra, self.p = len(arms), len(seeds), width, extra, dropout
        D, H = width, 4 * width

        def make(seed):
            g, own = (torch.Generator().manual_seed(int(seed) + q) for q in (0, 10 ** 6))

            def linear(i, o, g=g):
                return (torch.rand(i, o, generator=g) * 2 - 1) * (6 / (i + o)) ** .5
            p = dict(inp=linear(din, D), lead=torch.randn(LEADS, D, generator=g) * .02, cls=torch.randn(1, D, generator=g) * .02,
                     head=linear(D, CLASSES), head_b=torch.zeros(CLASSES), out_n=torch.ones(D), out_b=torch.zeros(D))
            p.update(cpl=linear(6 if extra == "pair" else dc, D, own))   # own generator: the trunk starts the same in every group
            if extra != "token":
                p.update(kind=torch.randn(6, D, generator=own) * .02)
            for i in range(LAYERS):
                p.update({f"q{i}": linear(D, 3 * D), f"qb{i}": torch.zeros(3 * D), f"o{i}": linear(D, D), f"ob{i}": torch.zeros(D),
                          f"u{i}": linear(D, H), f"ub{i}": torch.zeros(H), f"v{i}": linear(H, D), f"vb{i}": torch.zeros(D),
                          f"n{i}": torch.ones(D), f"nb{i}": torch.zeros(D), f"m{i}": torch.ones(D), f"mb{i}": torch.zeros(D)})
            return p
        each = [make(s) for s in seeds]
        self.w = torch.nn.ParameterDict({k: torch.nn.Parameter(torch.stack([e[k] for e in each]).expand(self.A, *([-1] * (each[0][k].ndim + 1))).clone())
                                         for k in each[0]})

    def drop(self, h):
        if not self.training or not self.p:
            return h
        keep = torch.rand((1, *h.shape[1:]), device=h.device) >= self.p  # one mask per seed, the same for every version
        return h * keep / (1 - self.p)

    def lin(self, h, k, b=None):
        w = self.w[k]
        out = torch.matmul(h.flatten(0, 1), w.flatten(0, 1).to(h.dtype)).unflatten(0, (self.A, self.S))
        return out if b is None else out + self.w[b][:, :, None].to(h.dtype)

    def norm(self, h, k, b):
        h = F.layer_norm(h.float(), (h.shape[-1],))
        return (h * self.w[k][:, :, None] + self.w[b][:, :, None]).to(torch.bfloat16)

    def forward(self, x, c, *, tokens=False):
        """x [S, B, lead, second, din]; c [A, S, B, lead, second or 1, dc]. Returns [A, S, B, class]."""
        A, S, D = self.A, self.S, self.D
        _, B, L, P, _ = x.shape
        w, half = self.w, torch.bfloat16
        inp = w["inp"][:1] if isinstance(c, tuple) else w["inp"]
        h = torch.matmul(x.to(half).flatten(1, 3), inp.permute(1, 2, 0, 3).flatten(2).to(half))
        h = h.view(S, B, L, P, inp.shape[0], D).permute(4, 0, 1, 2, 3, 5)
        if isinstance(c, tuple):
            import rotation
            c, turns = c
            h = torch.cat((h, rotation.project_bands(x.to(half), w["inp"][1:], turns)), 0)
        if tokens:  # Actual pre-position content. The readout controls for the separate single-band input.
            return h
        t = torch.arange(P, device=x.device)[:, None] / 100. ** (torch.arange(0, D, 2, device=x.device) / D)
        h = h + (w["lead"][:, :, None, :, None] + torch.cat([t.sin(), t.cos()], -1) * .1).to(half)
        c = c.to(half)
        if self.extra == "token":
            h = h + self.lin(c.flatten(2, 4), "cpl").view(A, S, B, L, -1, D)
        parts = [w["cls"][:, :, None].expand(A, S, B, 1, D).to(half), h.flatten(3, 4)]
        if self.extra == "lead":
            parts.append((self.lin(c.flatten(2, 4), "cpl").view(A, S, B, L, D) + (w["lead"] + w["kind"][:, :, :1])[:, :, None].to(half)))
        if self.extra == "pair":                                       # six numbers of one band pair per token
            e = c[..., 0, :].unflatten(-1, (6, 6)).transpose(-1, -2).flatten(2, 4)
            e = self.lin(e, "cpl").view(A, S, B, L, 6, D) + (w["lead"][:, :, None, :, None] + w["kind"][:, :, None, None]).to(half)
            parts.append(e.flatten(3, 4))
        h = self.drop(torch.cat(parts, 3))
        n = h.shape[3]
        h = h.reshape(A, S, B * n, D)
        for i in range(LAYERS):
            q = self.lin(self.norm(h, f"n{i}", f"nb{i}"), f"q{i}", f"qb{i}").view(A * S * B, n, 3, HEADS, D // HEADS)
            q, k, v = q.permute(2, 0, 3, 1, 4)
            a = F.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(A, S, B * n, D)
            h = h + self.drop(self.lin(a, f"o{i}", f"ob{i}"))
            m = F.gelu(self.lin(self.norm(h, f"m{i}", f"mb{i}"), f"u{i}", f"ub{i}"))
            h = h + self.drop(self.lin(self.drop(m), f"v{i}", f"vb{i}"))
        h = self.norm(h.view(A, S, B, n, D)[:, :, :, 0], "out_n", "out_b")
        return self.lin(h, "head", "head_b").float()


class Adam:
    """AdamW with one learning rate per [version, seed] and the gradient clipped per model."""

    def __init__(self, model, lr, decay=.05):
        self.p = dict(model.w.items())
        self.lr, self.decay, self.t = lr, decay, 0
        self.m, self.v = ({k: torch.zeros_like(p) for k, p in self.p.items()} for _ in range(2))

    @torch.no_grad()
    def step(self, scale):
        self.t += 1
        norm = sum(p.grad.square().flatten(2).sum(-1) for p in self.p.values()).sqrt()
        clip = (1 / norm.clamp_min(1e-6)).clamp_max(1)
        for k, p in self.p.items():
            view = (*clip.shape, *([1] * (p.ndim - 2)))
            g, lr = p.grad * clip.view(view), (self.lr * scale).view(view)
            self.m[k].lerp_(g, .1)
            self.v[k].lerp_(g.square(), .001)
            step = self.m[k] / (1 - .9 ** self.t) / ((self.v[k] / (1 - .999 ** self.t)).sqrt() + 1e-8)
            p.sub_(lr * (step + self.decay * p if p.ndim == 4 else step))
            p.grad = None


# ------------------------------------------------------------------ training and scoring

def numbers(data, arms, extra, at, dc, swap=False):
    """Coupling input [A, S, B, lead, second or 1, dc] of rows at [S, B]; zeros without coupling."""
    if hasattr(data, "turn"):
        import rotation
        assert not swap and arms == rotation.ARMS and dc == rotation.DC and extra == "token"
        return rotation.inputs(data, at)
    S, B = at.shape
    P = data.P if extra == "token" else 1
    out = torch.zeros(len(arms), S, B, LEADS, P, dc, dtype=torch.half, device="cuda")
    for i, (v, a) in enumerate(arms):
        if v == "none":
            continue
        a = dict(real="perm", perm="real")[a] if swap else a
        if f"{v}:{a}" in data.store:
            c = data.get(f"{v}:{a}", at.flatten()).unflatten(0, (S, B))
            out[i, ..., :c.shape[-1]] = c
        else:
            out[i] = float("nan")
    return out


@torch.no_grad()
def predict(model, data, arms, dc, rows, swap=False, size=256):
    model.eval()
    out = []
    for r in rows.split(size):
        at = r[None].expand(model.S, -1)
        x = data.get("base", r)[None].expand(model.S, *([-1] * 4))
        out.append(model(x, numbers(data, arms, model.extra, at, dc, swap)).flatten(0, 1))
    return torch.cat(out, 1)


def kappa(z, y):
    c = torch.zeros(len(z), CLASSES ** 2, device=y.device)
    c.scatter_add_(1, y[None] * CLASSES + z.argmax(-1), torch.ones(len(z), len(y), device=y.device))
    c = c.view(-1, CLASSES, CLASSES).double()
    n = c.sum((1, 2))
    po, pe = c.diagonal(dim1=1, dim2=2).sum(-1) / n, (c.sum(1) * c.sum(2)).sum(-1) / n ** 2
    return (po - pe) / (1 - pe)


def fit(model, data, arms, dc, take, val, lr, epochs, looks, batch=256, log=print):
    """Cosine schedule over all epochs; official validation is scored `looks` times per epoch."""
    opt, best, run = Adam(model, lr), None, torch.compile(model)
    steps = len(take) // batch
    total, warm = steps * epochs, steps
    orders = [torch.Generator().manual_seed(1000 + s) for s in model.seeds]
    curve, epoch = [], torch.zeros(model.A * model.S, dtype=torch.long, device="cuda")
    top = torch.full((model.A * model.S,), -1., dtype=torch.double, device="cuda")
    for e in range(epochs):
        model.train()
        order = torch.stack([torch.randperm(len(take), generator=g) for g in orders]).cuda()
        began = time.time()
        for s in range(steps):
            at = take[order[:, s * batch:(s + 1) * batch]]
            x = data.get("base", at.flatten()).unflatten(0, at.shape)
            z = run(x, numbers(data, arms, model.extra, at, dc))
            y = data.y[at][None].expand(model.A, -1, -1)
            loss = F.cross_entropy(z.flatten(0, 2), y.flatten(), reduction="none").view(model.A, model.S, -1).mean(-1)
            loss.sum().backward()
            n = e * steps + s
            opt.step(min((n + 1) / warm, .5 + .5 * np.cos(np.pi * max(0, n - warm) / max(1, total - warm))))
            if (s + 1) % (steps // looks):
                continue
            seen = loss.mean().item()
            k = kappa(predict(model, data, arms, dc, val), data.y[val])
            model.train()
            assert torch.isfinite(k).all()
            up = k > top
            top, epoch = torch.where(up, k, top), torch.where(up, len(curve), epoch)
            now = {n: p.detach().flatten(0, 1) for n, p in model.w.items()}
            best = {n: p.clone() for n, p in now.items()} if best is None else {
                n: torch.where(up.view(-1, *([1] * (p.ndim - 1))), p, best[n]) for n, p in now.items()}
            curve.append(k.cpu().numpy())
            log(f"look {len(curve)} loss {seen:.3f} val kappa {k.mean():.4f} [{k.min():.3f}, {k.max():.3f}] {time.time() - began:.0f} s", flush=True)
    with torch.no_grad():
        for n, p in model.w.items():
            p.copy_(best[n].view_as(p))
    return epoch.cpu().numpy(), np.stack(curve, 1)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", type=Path)
    ap.add_argument("dataset", choices=FOLDER)
    ap.add_argument("folds", type=int, nargs="+")
    ap.add_argument("--base", choices=("raw", "spectrum", "bands"), required=True)
    ap.add_argument("--group", choices=GROUPS, default="add")
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--fraction", type=float, default=1.)
    ap.add_argument("--width", type=int, default=64)
    ap.add_argument("--epochs", type=int)
    ap.add_argument("--chunk", type=int, default=9, help="versions trained at once")
    ap.add_argument("--home", default="cuda", choices=("cuda", "cpu"), help="where the token content waits")
    ap.add_argument("--limit", type=float, default=99, help="GB this process may take; 2.5 GB of what is free always stays free")
    ap.add_argument("--tune", action="store_true")
    ap.add_argument("--smoke", type=int, default=0, help="keep every n-th row")
    args = ap.parse_args()
    work = args.root / "token-20261231"
    out = work / ("smoke" if args.smoke else "runs")
    out.mkdir(parents=True, exist_ok=True)
    torch.backends.cuda.matmul.allow_tf32 = True
    free, total = torch.cuda.mem_get_info()
    torch.cuda.set_per_process_memory_fraction(min(args.limit * 1e9, free - 2.5e9) / total)
    began, name = time.time(), args.dataset
    epochs, looks = args.epochs or EPOCHS[args.dataset], LOOKS[args.dataset]
    skip = work / "skip.txt"                                           # queued runs that were postponed, one "dataset base group" per line
    if skip.exists() and f"{name} {args.base} {args.group}" in skip.read_text().split("\n"):
        return
    extra, arms = GROUPS[args.group]
    if args.tune:
        if (work / f"tune-{args.base}-{name}-e{epochs}.json").exists():
            return
        extra, arms = "token", [("none", str(lr)) for lr in (3e-4, 1e-3, 3e-3)]
    data = Cohort(args.root, name, args.base, set(arms), home=args.home)
    dc = WINDOW if extra != "token" else max([v.shape[-1] for k, v in data.store.items() if k != "base"], default=1)
    folds = dict(np.load(args.root / TABLE[name] / "folds.npz"))
    gone = dict(np.load(args.root / TABLE[name] / "removed.npz"))
    assert np.array_equal(folds["y"], data.y[:data.train].cpu().numpy())
    val = torch.arange(data.train, len(data.y), device="cuda")
    print(f"{name} {args.base} {args.group}: {len(arms)} versions x {len(args.seeds)} seeds, {time.time() - began:.0f} s to load, "
          f"{torch.cuda.memory_allocated() / 1e9:.1f} GB", flush=True)
    other = None if args.tune else "iiic" if name == "tuev" else "tuev"
    target = Cohort(args.root, other, args.base, set(arms), SHARED[other], "cpu") if other else None
    if target:
        target.fit(target.any)

    def model(dropout, arms):
        torch.manual_seed(0)
        net = Stack(arms, args.seeds, data.store["base"].shape[-1], dc, extra, args.width, dropout).cuda()
        net.seeds = args.seeds
        return net
    tag = "" if args.fraction == 1 else f"-p{round(100 * args.fraction)}"
    tag += "" if args.width == 64 else f"-w{args.width}"
    tag += "" if args.seeds == [0, 1, 2] else "-s" + "".join(map(str, args.seeds))
    for fold in args.folds:
        path = out / f"{args.base}-{args.group}{tag}-{name}-f{fold}.npz"
        if path.exists() and not args.tune:                            # another lane got here first
            continue
        keep = folds["outer"] != fold
        keep[gone[f"fold{fold}"]] = False
        if args.fraction < 1:                                          # the same patients for every version and seed
            unit = np.unique(folds["unit"][keep])
            pick = np.random.default_rng([7, fold]).permutation(unit)[:round(args.fraction * len(unit))]
            keep &= np.isin(folds["unit"], pick)
        take, held = np.flatnonzero(keep), np.flatnonzero(folds["outer"] == fold)
        if args.smoke:
            take, held = take[::args.smoke], held[::args.smoke]
        take, rows = torch.from_numpy(take).cuda(), torch.from_numpy(held).cuda()
        data.fit(take)
        if args.tune:
            result = {}
            for dropout in (.1, .3):
                net = model(dropout, arms)
                lr = torch.tensor([float(a) for _, a in arms], device="cuda")[:, None].expand(net.A, net.S)
                _, curve = fit(net, data, [("none", "")] * net.A, dc, take, val, lr, epochs, looks)
                for i, (_, a) in enumerate(arms):
                    c = curve.reshape(net.A, net.S, -1)[i]
                    result[f"lr {a} dropout {dropout}"] = dict(best=c.max(-1).round(4).tolist(), epoch=c.argmax(-1).tolist(), last=c[:, -1].round(4).tolist())
            (work / f"tune-{args.base}-{name}-e{epochs}.json").write_text(json.dumps(result, indent=1))
            print(json.dumps(result, indent=1))
            return
        recipe = json.loads((Path(__file__).parent / "recipe.json").read_text())[args.base][name]
        got = {}
        for i in range(0, len(arms), args.chunk):                      # memory only: seeds, order and dropout masks repeat exactly
            part = arms[i:i + args.chunk]
            net = model(recipe["dropout"], part)
            lr = torch.full((net.A, net.S), recipe["lr"], device="cuda")
            epoch, curve = fit(net, data, part, dc, take, val, lr, args.epochs or recipe.get("epochs", epochs), looks)
            one = dict(val=predict(net, data, part, dc, val), oof=predict(net, data, part, dc, rows), swapped=predict(net, data, part, dc, rows, swap=True),
                       cross=predict(net, target, part, dc, target.shared)[..., list(SHARED[name])])
            one = {k: v.half().cpu().numpy() for k, v in one.items()} | dict(epoch=epoch, curve=curve)
            for k, v in one.items():
                got.setdefault(k, []).append(v)
        got = {k: np.concatenate(v) for k, v in got.items()}
        got["swapped"][[i * net.S + s for i, a in enumerate(arms) if a[0] == "none" for s in range(net.S)]] = np.nan
        np.savez(path, arms=np.array([":".join(a).strip(":") for a in arms for _ in args.seeds]),
                 seeds=np.array(args.seeds * len(arms)), rows=held, params=sum(p[0, 0].numel() for p in net.w.values()),
                 **got)
        k = kappa(torch.from_numpy(got["oof"]).cuda(), data.y[rows]).view(len(arms), -1).mean(1).cpu().numpy()
        print(f"fold {fold} held-out kappa  " + "  ".join(f"{':'.join(a).strip(':')} {v:.3f}" for a, v in zip(arms, k))
              + f"   {time.time() - began:.0f} s, peak {torch.cuda.max_memory_allocated() / 1e9:.1f} GB", flush=True)
    print("ALL-DONE", flush=True)


if __name__ == "__main__":
    main()
