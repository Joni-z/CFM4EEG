"""From coupling_token/features.py at 51fa24c9. Keep only fixed bands, cut and envelope statistics."""
import numpy as np
import torch

FS = 200
EDGES = ((.5, 4.), (4., 8.), (8., 13.), (13., 30.), (30., 40.))         # IIIC is low-passed at 40 Hz, both cohorts use it


def bands(x):
    """[N, lead, time] -> complex analytic signal [N, lead, 5, time]."""
    n = x.shape[-1]
    h = n // 2
    y = torch.cat([2 * x[..., :1] - x[..., 1:h + 1].flip(-1), x, 2 * x[..., -1:] - x[..., n - h - 1:n - 1].flip(-1)], -1)
    hz = torch.fft.fftfreq(y.shape[-1], 1 / FS, device=x.device)
    keep = torch.stack([(hz >= a) & (hz < b) for a, b in EDGES])
    half = 2 * torch.fft.fft(y)[..., None, :] * keep
    z = torch.fft.ifft(half)[..., h:h + n]
    return z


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


def single(z):
    """The original 25 columns. Drop the unused phase calculation in standard()."""
    amp = z.abs()
    a = amp - amp.mean(-1, keepdim=True)
    a = a / a.square().mean(-1, keepdim=True).sqrt().clamp_min(1e-12)
    cv = amp.std(-1, unbiased=False) / amp.mean(-1).clamp_min(1e-12)
    lags = [(a[..., n:] * a[..., :-n]).mean(-1) for n in (FS // 4, FS // 2, FS)]
    return torch.cat([cv, a.pow(3).mean(-1), *lags], 2)
