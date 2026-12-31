"""Optional per-second coupling features. Run this file for the CPU synthetic check."""
import torch

# Rows 0,1,2 (slow), columns 2,3,4 (fast), flattened in the order of features.PAIRS.
PAIRS = [0, 1, 2, 4, 5, 8]


def _sides(z, pick):
    amp = z.abs()
    u = z[:, :, :3] / amp[:, :, :3].clamp_min(1e-20)
    m = u.mean(-1, keepdim=True)
    u = (u - m) / (1 - m.abs().square()).clamp_min(.1).sqrt()
    mean = amp.mean(-1, keepdim=True)
    a = amp - mean
    sd = a.square().mean(-1, keepdim=True).sqrt()
    a = a / torch.where(sd > mean * 1e-6, sd, torch.inf)  # constant envelopes have only roundoff
    fast = a[:, :, 2:]
    if pick is not None:
        fast = fast.gather(-1, pick[:, None, None].expand_as(fast))
    return u.real, u.imag, a[:, :, :3], fast


def _moments(x, y, a, fast):
    slow = torch.cat((x, y, a), 2).unflatten(-1, (-1, 200)).transpose(2, 3)
    fast = fast.unflatten(-1, (-1, 200)).movedim(2, -1)
    gram = (slow @ fast).unflatten(-2, (3, 3)).flatten(-2)
    return (gram[..., PAIRS] / 200).float()


def support(z, pick=None):
    """D=12. Agreement with all other seconds, excluding self-products."""
    c = _moments(*_sides(z, pick))
    rest = (c.sum(2, keepdim=True) - c) / (c.size(2) - 1)
    x, y, a = (c * rest).unbind(-2)
    return torch.cat((x + y, a), -1)


def partial(z, pick=None):
    """D=18. Remove the slow envelope's linear effect on phase and vice versa."""
    x, y, a, fast = _sides(z, pick)

    def cov(v, w):
        return (v * w).mean(-1, keepdim=True)

    xx, xy, yy = cov(x, x), cov(x, y), cov(y, y)
    ax, ay = cov(a, x), cov(a, y)
    det = (xx * yy - xy.square()).clamp_min(1e-8)
    bx, by = (yy * ax - xy * ay) / det, (xx * ay - xy * ax) / det
    return _moments(x - ax * a, y - ay * a, a - bx * x - by * y, fast).flatten(-2)


def burst(z, pick=None):
    """D=18. Weight only the excess of the fast envelope above its window mean."""
    x, y, a, fast = _sides(z, pick)
    high = fast.relu()
    return _moments(x, y, a, high - high.mean(-1, keepdim=True)).flatten(-2)


if __name__ == "__main__":
    from features import EDGES, bands, cut

    torch.set_num_threads(2)
    torch.manual_seed(0)
    n = 192
    for sec in (5, 10):
        t = torch.arange(200 * sec) / 200
        noise = torch.randn(n, 1, len(t))
        hz = torch.fft.fftfreq(len(t), 1 / 200)

        def analytic(signal, lo, hi):
            return torch.fft.ifft(2 * torch.fft.fft(signal) * ((hz >= lo) & (hz < hi)))

        z = torch.stack([analytic(noise, *edge) for edge in EDGES], 2)
        slow = z[:, :, 0]
        slow = slow / slow.abs().mean(-1, keepdim=True)
        carrier = torch.cos(2 * torch.pi * 20 * t)
        gain = 1.2 + .45 * slow.angle().cos() + .65 * (slow.abs() - 1)
        z[:, :, 3] = analytic(gain * carrier + .15 * noise, *EDGES[3])
        null = z.clone()
        null[:, :, 3] = z[:, :, 3].roll(1, 0)
        filtered, filtered_null = bands(z.real.sum(2)), bands(null.real.sum(2))
        pick = torch.from_numpy(cut(range(n), len(t), 0))
        scale = torch.tensor([.3, 2., .6, 7.3, 1.5])[:, None]

        def score(v):
            w = v.mean(2).unflatten(-1, (-1, 6))[..., 1]  # delta-beta
            return torch.stack((w[..., :-1].norm(dim=-1), w[..., -1].abs())).mean((1, 2))

        tones = torch.exp(2j * torch.pi * torch.tensor([2., 5., 10., 20., 37.])[:, None] * t)[None, None]
        for op in (support, partial, burst):
            v = op(z)
            assert v.shape == (n, 1, sec, 12 if op is support else 18)
            real, shuffled, independent = score(v), score(op(z, pick)), score(op(null))
            err = (v - op(z * scale)).abs().max()
            raw = score(op(filtered)), score(op(filtered, pick)), score(op(filtered_null))
            print(sec, op.__name__, "real / shuffled / independent (PAC, AAC)",
                  *(tuple(round(x, 3) for x in s.tolist()) for s in (real, shuffled, independent)), f"scale {err:.2g}")
            print("  after waveform filtering", *(tuple(round(x, 3) for x in s.tolist()) for s in raw))
            assert (real > 2 * torch.maximum(shuffled, independent)).all() and err < 1e-5
            assert (raw[0] > torch.maximum(raw[1], raw[2])).all()
            assert not op(torch.cat((0 * tones, tones, tones * scale))).any()
