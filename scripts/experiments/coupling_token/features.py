"""Coupling numbers and base content of one-second tokens, on the GPU. Definitions: plan.md and docs/2 A10.

One window is [lead, time] at 200 Hz. Bands come from an FFT mask on the window extended by odd reflection. The slow side is a
phase u, the fast side a strength a, both standardized over the whole window. A second's number is its share of the
whole-window coupling, so the seconds average to the window. The shuffled control moves the fast side only, with one index
for all leads and bands of a window.
"""
import numpy as np
import torch

FS = 200
EDGES = ((.5, 4.), (4., 8.), (8., 13.), (13., 30.), (30., 40.))         # IIIC is low-passed at 40 Hz, both cohorts use it
PAIRS = ((0, 2), (0, 3), (0, 4), (1, 3), (1, 4), (2, 4))
TOUCHING = ((0, 1), (1, 2), (2, 3), (3, 4))
LOCKS = ((0, 2, 3), (0, 2, 4), (1, 3, 3), (1, 3, 4), (2, 4, 3), (2, 4, 4))
HOLD = ((0, 8), (1, 8), (2, 4), (3, 2), (4, 2))                         # band, keep every n-th sample


def bands(x, moment=False):
    """[N, lead, time] -> complex analytic signal [N, lead, 5, time], with moment also its frequency-weighted copy."""
    n = x.shape[-1]
    h = n // 2
    y = torch.cat([2 * x[..., :1] - x[..., 1:h + 1].flip(-1), x, 2 * x[..., -1:] - x[..., n - h - 1:n - 1].flip(-1)], -1)
    hz = torch.fft.fftfreq(y.shape[-1], 1 / FS, device=x.device)
    keep = torch.stack([(hz >= a) & (hz < b) for a, b in EDGES])
    half = 2 * torch.fft.fft(y)[..., None, :] * keep
    z = torch.fft.ifft(half)[..., h:h + n]
    return (z, torch.fft.ifft(half * hz)[..., h:h + n]) if moment else z


def cut(rows, time, key):
    """[N, time] index of the shuffled control: pieces of about 1 s (at least 0.4 s) in a new order, fixed by the row."""
    out = np.empty((len(rows), time), np.int64)
    k = max(4, time // FS)
    least = int(.4 * FS)
    for n, row in enumerate(rows):
        rng = np.random.default_rng([20261231, key, int(row)])
        edge = np.r_[0, np.rint(np.cumsum(least + rng.dirichlet(np.ones(k)) * (time - k * least))).astype(int)]
        edge[-1] = time
        size, best = np.diff(edge), None
        for _ in range(40):
            order = rng.permutation(k)
            begin = np.r_[0, np.cumsum(size[order])[:-1]]
            still = size[order][abs(begin - edge[order]) < FS // 4].sum()
            if best is None or still < best[0]:
                best = still, order, begin
            if still == 0:
                break
        _, order, begin = best
        out[n] = np.arange(time) + np.repeat(edge[order] - begin, size[order])
    return out


def standard(amp, u):
    """Strength to mean 0 and SD 1, phase to mean 0 and unit size, over the last axis."""
    a = amp - amp.mean(-1, keepdim=True)
    a = a / a.square().mean(-1, keepdim=True).sqrt().clamp_min(1e-12)
    m = u.mean(-1, keepdim=True)
    return a, (u - m) / (1 - m.abs().square()).clamp_min(.1).sqrt()


def seconds(v, size=FS):
    return v.unfold(-1, size, size).mean(-1)


def polar(z):
    return z / z.abs().clamp_min(1e-20)


def product(a, u, fast, pairs):
    i, j = [p[0] for p in pairs], [p[1] for p in pairs]
    return u[:, :, i] * fast[:, :, j], a[:, :, i] * fast[:, :, j]


def flat(*parts):
    """Real numbers [N, lead, D, second] -> [N, lead, second, D]."""
    return torch.cat([q for p in parts for q in ((p.real, p.imag) if p.is_complex() else (p,))], 2).transpose(-1, -2)


def turned(c):
    """Real part of a complex product after turning it to its mean direction over the window."""
    mean = c.mean(-1, keepdim=True)
    return (c * polar(mean).conj()).real


def coupling(z, pick=None, names=("share", "phase", "excess", "both"), zf=None):
    """Dictionary of [N, lead, second, D]. pick moves the fast side in time; zf = bands(x, True)[1] for ppcpfc."""
    move = (lambda v: v) if pick is None else (lambda v: v.gather(-1, pick[:, None, None].expand(v.shape)))
    amp, u0 = z.abs(), polar(z)
    a, u = standard(amp, u0)
    fast = move(a)
    P, out = z.shape[-1] // FS, {}
    pac, aac = product(a, u, fast, PAIRS)
    Z, R = pac.mean(-1, keepdim=True), aac.mean(-1, keepdim=True)
    if "s_leadmean" in names:
        out["s_leadmean"] = flat(seconds(turned(pac)), seconds(aac)).mean(1, keepdim=True).expand(-1, z.shape[1], -1, -1)
    if "s_adjacent" in names:
        p, r = product(a, u, fast, TOUCHING)
        out["s_adjacent"] = flat(seconds(turned(p)), seconds(r))
    pac, aac = seconds(pac), seconds(aac)
    if "share" in names:
        out["share"] = flat((pac * polar(Z).conj()).real, aac)
    phase = flat(pac, aac)
    out["phase"] = phase
    if {"excess", "both", "window", "lean", "size"} & set(names):
        i, j = [p[0] for p in PAIRS], [p[1] for p in PAIRS]
        F = torch.fft.fft(fast)[:, :, j]
        lag = slice(FS, z.shape[-1] - FS + 1)

        def beyond(slow, size):                      # R(tau) for every circular delay; the null keeps 1 s or more
            r = torch.fft.ifft(torch.fft.fft(slow.conj()).conj()[:, :, i] * F) / z.shape[-1]
            r = size(r)
            null = r[..., lag]
            return (r[..., :1] - null.mean(-1, keepdim=True)) / null.std(-1, unbiased=False, keepdim=True).clamp_min(1e-6)
        excess = flat(beyond(u, torch.abs), beyond(a.to(u.dtype), torch.real)).expand(-1, -1, P, -1)
        window = torch.cat([flat(Z.abs(), Z, R).expand(-1, -1, P, -1), excess], -1)
        out["excess"], out["window"] = excess, window
        out["both"] = torch.cat([phase, window[..., :6], window[..., 18:]], -1)
        out["lean"] = torch.cat([flat((pac * polar(Z).conj()).real, aac), excess], -1)       # share and excess
        out["size"] = torch.cat([window[..., :6], window[..., 18:24]], -1)                   # |Z| and AAC of the window
    if "ratio" in names:
        parts = []
        for v in (pac, aac):
            total = torch.stack([sum(v[:, :, q].abs() for q, p in enumerate(PAIRS) if p[0] == s) for s, _ in PAIRS], 2)
            parts.append(v / total.clamp_min(1e-3))
        out["ratio"] = flat(*parts)
    if "s_ratio" in names:
        parts = []
        for v in ((pac * polar(Z).conj()).real, aac):
            total = torch.stack([sum(v[:, :, q].abs() for q, p in enumerate(PAIRS) if p[0] == s) for s, _ in PAIRS], 2)
            parts.append(v / total.clamp_min(1e-3))
        out["s_ratio"] = flat(*parts)
    if "adjacent" in names:
        out["adjacent"] = flat(*map(seconds, product(a, u, fast, TOUCHING)))
    if "leadmean" in names:
        out["leadmean"] = phase.mean(1, keepdim=True).expand_as(phase)
    for name, size in (("local1", FS), ("local025", FS // 4)):
        if {name, "s_" + name} & set(names):
            # The control moves the strength first; both sides are then standardized inside each piece.
            la, lu = standard(amp.unfold(-1, size, size), u0.unfold(-1, size, size))
            lf, _ = standard(move(amp).unfold(-1, size, size), lu)
            i, j = [p[0] for p in PAIRS], [p[1] for p in PAIRS]
            p, r = (lu[:, :, i] * lf[:, :, j]).mean(-1), (la[:, :, i] * lf[:, :, j]).mean(-1)
            for key, v in ((name, flat(p, r)), ("s_" + name, flat(p.abs(), r))):      # a piece turned to its own direction is its size
                if key in names:
                    out[key] = v.unflatten(2, (P, FS // size)).flatten(-2)
    if {"ppcpfc", "s_ppcpfc"} & set(names):
        w = amp.square()
        w = w / w.mean(-1, keepdim=True).clamp_min(1e-20)
        f = (z.conj() * zf).real / amp.square().clamp_min(1e-20)
        lo, hi = (torch.tensor([e[q] for e in EDGES], device=z.device)[:, None] for q in (0, 1))
        f = f.clamp(lo, hi)
        f = f - (w * f).mean(-1, keepdim=True)
        spread = (w * f.square()).mean(-1, keepdim=True)
        mw, mf, mu = move(w), move(w * f), move(u0)
        i, j, k = ([p[q] for p in LOCKS] for q in range(3))
        x = torch.stack([u0[:, :, s] ** r for s, r in zip(i, k)], 2)
        y = mu[:, :, j]
        mx, my = x.mean(-1, keepdim=True), y.mean(-1, keepdim=True)
        size = ((1 - mx.abs().square()) * (1 - my.abs().square())).clamp_min(1e-12).sqrt()
        ppc = (x - mx) * (y - my).conj() / size
        i, j = [p[0] for p in PAIRS], [p[1] for p in PAIRS]
        center = (u0[:, :, i] * mw[:, :, j]).mean(-1, keepdim=True)
        pfc = u0[:, :, i] * mf[:, :, j] / ((1 - center.abs().square()) * spread[:, :, j]).clamp_min(1e-20).sqrt()
        if "ppcpfc" in names:
            out["ppcpfc"] = flat(seconds(ppc), seconds(pfc))
        if "s_ppcpfc" in names:
            out["s_ppcpfc"] = flat(seconds(turned(ppc)), seconds(turned(pfc)))
    return {k: out[k] for k in names}


def single(z):
    """[N, lead, 1, 25]: each band's strength on its own over the window: CV, skewness and autocorrelation at 0.25, 0.5 and 1 s."""
    amp = z.abs()
    a, _ = standard(amp, polar(z))
    cv = amp.std(-1, unbiased=False) / amp.mean(-1).clamp_min(1e-12)
    lags = [(a[..., n:] * a[..., :-n]).mean(-1) for n in (FS // 4, FS // 2, FS)]
    return torch.cat([cv, a.pow(3).mean(-1), *lags], 2)[:, :, None]


def content(x, z, base):
    """[N, lead, second, D] of one base, and a mask of the columns that are standardized over the cohort."""
    scale = torch.quantile(x[..., ::2].abs().float(), .95, dim=-1, keepdim=True).clamp_min(1e-4)
    if base == "raw":
        v = (x / scale).unfold(-1, FS, FS)
        return v, torch.zeros(v.shape[-1], dtype=torch.bool)
    if base == "spectrum":
        v = x.unfold(-1, FS, FS) * torch.hann_window(FS, device=x.device)
        v = torch.log(torch.fft.rfft(v)[..., :41].abs() + 1e-2)
        return v, torch.ones(v.shape[-1], dtype=torch.bool)
    parts = [(z[:, :, b, ::n].real / scale).unfold(-1, FS // n, FS // n) for b, n in HOLD]
    env = z.abs() / scale[:, :, None]
    parts.append(seconds(env, FS // 10).unfold(-1, 10, 10).transpose(2, 3).flatten(-2))
    level = torch.log(seconds(z.abs().square()).sqrt() + 1e-3).transpose(-1, -2)
    v = torch.cat([*parts, level], -1)
    mask = torch.zeros(v.shape[-1], dtype=torch.bool)
    mask[-5:] = True
    return v, mask


if __name__ == "__main__":                            # python features.py: synthetic windows, no EEG
    torch.manual_seed(0)
    for T in (5, 10):
        t = torch.arange(T * FS) / FS
        n = 400
        slow = 2 * np.pi * 1.6 * t + .8 * torch.cumsum(torch.randn(n, 1, len(t)), -1) / FS ** .5
        noise = torch.randn(n, 1, len(t))
        for name, gain in (("coupled", 1 + torch.cos(slow - .6)), ("uncoupled", torch.ones(()))):
            x = 2 * torch.sin(slow) + .6 * gain * torch.sin(2 * np.pi * 20 * t + 6 * torch.rand(n, 1, 1)) + .3 * noise
            z, zf = bands(x, True)
            pick = torch.from_numpy(cut(range(n), len(t), 0))
            for label, p in (("real", None), ("shuffled", pick)):
                c = coupling(z, p, ("share", "phase", "excess", "both", "ratio", "local1", "local025", "ppcpfc", "adjacent", "leadmean"), zf)
                assert torch.allclose(coupling(bands(7 * x), p, ("both",))["both"], c["both"], atol=2e-3)
                print(f"{T:2d} s {name:9s} {label:8s} share {c['share'][:, 0, :, 1].mean():.3f}  excess {c['excess'][:, 0, 0, 1].mean():6.2f}"
                      f"  1 s size {torch.complex(c['local1'][..., 1], c['local1'][..., 7]).abs().mean():.3f}")
            assert all(torch.isfinite(v).all() for v in c.values())
        for base in ("raw", "spectrum", "bands"):
            print(base, tuple(content(x, z, base)[0].shape))
