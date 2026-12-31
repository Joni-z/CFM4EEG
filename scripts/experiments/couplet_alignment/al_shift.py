"""Circular shifts of the token grid (batch, lead, band, patch, width) along the patch axis, one amount per band.

joint       every band moves by s
misaligned  band j moves by s + o[pi(j)]; o are five places on the circle of P patches whose neighbouring
            gaps are random, each at least LEAST[P] patches, the spare patches thrown uniformly at the five gaps
slowfast    the two slow bands move by s, the three fast ones by s + P / 2
"""
import numpy as np
import torch

MODES, BANDS, DRAWS, SEED = ("joint", "misaligned", "slowfast"), 5, 4, 20261231
LEAST = {20: 3, 40: 6}          # 0.75 s on TUEV, 1.5 s on IIIC


def table(rows, patches, key):
    """Per window and draw: the common shift s, the places o and the band order pi.

    Fixed by the seed, the array the rows index (key: 0 TUEV training, 1 TUEV validation, 2 IIIC training
    as stored, 3 IIIC validation, 9 synthetic), its length and the number of patches."""
    rng = np.random.default_rng([SEED, key, rows, patches])
    s = rng.integers(0, patches, (rows, DRAWS))
    spare = patches - BANDS * LEAST[patches]
    gaps = LEAST[patches] + rng.multinomial(spare, [1 / BANDS] * BANDS, (rows, DRAWS))
    places = np.concatenate([np.zeros((rows, DRAWS, 1), int), gaps.cumsum(-1)[..., :-1]], -1)
    pi = rng.random((rows, DRAWS, BANDS)).argsort(-1)
    return s, np.take_along_axis(places, pi, -1), gaps


def offsets(mode, s, places, patches):
    """Shift of each band in patches, (..., bands)."""
    assert patches % 2 == 0 and mode in MODES
    s, places = np.asarray(s), np.asarray(places)
    if mode == "joint":
        extra = np.zeros_like(places)
    elif mode == "misaligned":
        extra = places
    else:
        extra = np.broadcast_to(np.array([0, 0, 1, 1, 1]) * (patches // 2), places.shape)
    return (s[..., None] + extra) % patches


def shift(tokens, off):
    """tokens (B, C, bands, P, D), off (B, bands) integer: output patch p of band j is input patch p - off."""
    b, c, j, p, d = tokens.shape
    off = torch.as_tensor(off, device=tokens.device).long()
    assert off.shape == (b, j)
    index = (torch.arange(p, device=tokens.device)[None, None] - off[:, :, None]) % p
    return tokens.gather(3, index[:, None, :, :, None].expand(b, c, j, p, d))


class Shifted:
    """Wraps a model: shifts the tokens entering the encoder. `off = None` leaves the model untouched."""

    def __init__(self, net):
        self.net, self.off = net, None
        net.encoder.register_forward_pre_hook(self._hook)

    def _hook(self, module, args):
        if self.off is None:
            return None
        return (shift(args[0], self.off), *args[1:])

    def __call__(self, x, off=None, **kw):
        self.off = off
        try:
            return self.net(x, **kw)
        finally:
            self.off = None
