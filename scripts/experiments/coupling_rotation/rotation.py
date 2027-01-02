"""One-second A2 alignment inside a plain bands token. No trainable tensors."""
import numpy as np
import torch

import features as ft

ARMS = [("single", "real"), ("rotation", "real"), ("rotation", "perm")]
DC, WIDTH, SEEDS = 49, 64, [0, 1, 2]  # marg's 25 active columns and 24 zeros
SOURCE, TARGET = zip(*ft.PAIRS)
EPS, NORM_CONST = 1e-8, 100.

# features.content("bands"): contiguous waveform blocks, then ten envelope bins
# per band in band-major order, and a final vector of five log RMS values.
WAVE = (0, 25, 50, 100, 200, 300)
BAND_SLICES = tuple((slice(WAVE[b], WAVE[b+1]), slice(300 + 10*b, 310 + 10*b), slice(350+b, 351+b))
                    for b in range(5))


def moments(z):
    """A2.3 for the six L23 edges. Phase samples are a fixed real linear projection."""
    a = z.abs()
    p = z / a.clamp_min(1e-6)
    psec = p[:, :, :3].unflatten(-1, (-1, ft.FS)).transpose(2, 3)
    fast = a[:, :, TARGET].unflatten(-1, (-1, ft.FS)).transpose(2, 3)
    local = (psec[..., SOURCE, :] * (fast - fast.mean(-1, keepdim=True))).mean(-1) / NORM_CONST
    # One fixed tap in the middle of each of 32 equally spaced subintervals.
    taps = ((2 * torch.arange(WIDTH // 2, device=z.device) + 1) * ft.FS) // WIDTH
    return local, psec[..., taps]


def priority(rows, key, shape, device):
    """One private PCG64 stream per original row. Independent of the batch, fold and model RNG."""
    assert len(rows) == shape[0]
    return torch.from_numpy(np.stack([
        np.random.Generator(np.random.PCG64([20270101, key, int(r)])).random(shape[1:])
        for r in rows])).to(device)


def scramble(unit, active, keys):
    """A random cycle on just the non-degenerate edges of each lead-second. No fixed points if >=2."""
    order = keys.masked_fill(~active, 2.).argsort(dim=-1, stable=True)
    rank = order.argsort(-1)
    donor = order.gather(-1, (rank + 1) % active.sum(-1, keepdim=True).clamp_min(1))
    return torch.where(active, unit.gather(-1, donor), unit)


def align(phase, mag, unit):
    """A2.5: use all 32 phase taps at each of the three target bands."""
    out = []
    for j in (2, 3, 4):
        edges = [k for k, t in enumerate(TARGET) if t == j]
        src = [SOURCE[k] for k in edges]
        weights = mag[..., edges]
        total = weights.sum(-1, keepdim=True)
        eta = unit[..., edges].conj() * (weights / weights.clamp_min(EPS))
        coeff = weights / total.clamp_min(EPS) * eta
        slow = phase[..., src, :]
        u = (slow * coeff.unsqueeze(-1)).sum(-2)
        ok = (total > EPS) & (u.abs() >= 1e-6)
        out.append(torch.where(ok, u / u.abs().clamp_min(1e-6), torch.ones_like(u)))
    return torch.stack(out, -2)


def directions(z, rows, key):
    """[N,L,P,2,3,32,2]: real/perm, alpha/beta/gamma, phase taps, real/imaginary."""
    local, phase = moments(z)
    mag = local.abs()
    unit = local / torch.where(mag > 0, mag, 1.)
    perm = scramble(unit, mag > EPS, priority(rows, key, mag.shape, z.device))
    return torch.view_as_real(torch.stack([align(phase, mag, u) for u in (unit, perm)], -3))


def rotate_band(q, unit):
    """Rotate all coordinate pairs of one target. Renormalize cached directions before use."""
    re, im = q.unflatten(-1, (-1, 2)).unbind(-1)
    a, b = unit.to(q.dtype).unbind(-1)
    scale = (a.square() + b.square()).rsqrt()
    cos, sin = a * scale, b * scale
    return torch.stack((re * cos - im * sin, re * sin + im * cos), -1).flatten(-2)


def project_bands(x, weight, turns):
    """Project each band, rotate only the three targets, then sum. No bias in L23's input matrix."""
    seeds, batch, leads, seconds, dim = x.shape
    assert dim == 355 and weight.shape == (2, seeds, dim, WIDTH)
    assert turns.shape == (2, seeds, batch, leads, seconds, 3, WIDTH // 2, 2)
    # A single GEMM per band covers the real and permuted arms with their own weights.
    flat = x.flatten(1, 3)
    w = weight.permute(1, 2, 0, 3).flatten(2).to(x.dtype)
    acc_dtype = torch.float64 if x.dtype == torch.float64 else torch.float32
    total = None
    for band, cols in enumerate(BAND_SLICES):
        xb = torch.cat([flat[..., sl] for sl in cols], -1)
        wb = torch.cat([w[:, sl] for sl in cols], 1)
        q = torch.matmul(xb, wb).reshape(seeds, batch, leads, seconds, 2, WIDTH).movedim(-2, 0)
        q = q.to(acc_dtype)
        if band >= 2:
            q = rotate_band(q, turns[..., band - 2, :, :])
        total = q if total is None else total + q
    return total.to(x.dtype)


def window_target(z):
    """Independent of model and arm. Six whole-window PAC magnitudes per lead, never fed to the net."""
    amp = z.abs()
    a, u = ft.standard(amp, ft.polar(z))
    a = torch.where(amp.std(-1, unbiased=False, keepdim=True) > amp.mean(-1, keepdim=True) * 1e-6, a, 0.)
    return (u[:, :, SOURCE] * a[:, :, TARGET]).mean(-1).abs()


def cache(data, z, rows, key, i):
    data.put("single:real", i, ft.single(z))
    turn = directions(z, rows, key)
    if i == 0:
        data.turn = torch.empty(len(data.rows), *turn.shape[1:], device=data.home, dtype=torch.half)
        data.pac = torch.empty(len(data.rows), z.size(1), len(ft.PAIRS), device=data.home, dtype=torch.float32)
    data.turn[i:i + len(rows)] = turn.half()
    data.pac[i:i + len(rows)] = window_target(z)


def inputs(data, at):
    """All arms see exactly the same single-band numbers, including the same column placement."""
    index = at.flatten()
    single = data.get("single:real", index).unflatten(0, at.shape)
    c = torch.nn.functional.pad(single, (0, DC - single.size(-1)))
    turns = data.turn[index.to(data.home)].to(at.device).unflatten(0, at.shape)
    return c.expand(len(ARMS), -1, -1, -1, data.P, -1).contiguous(), turns.movedim(-4, 0)
