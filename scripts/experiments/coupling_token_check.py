"""Two checks behind D-099. No EEG and no training: python scripts/experiments/coupling_token_check.py

fold      The BIOT and CBraMod adapters of 2026-09 averaged four consecutive 0.25 s vectors.
          How much of a slow wave survives that average, with and without the rotation?
operator  The drafted coupling token (docs/2, A10) on synthetic signals. Each second holds its own
          share of the whole-window coupling, so the average over tokens is the whole-window strength.
"""
import math
import sys
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
FS, SECONDS = 200, 10
EDGES = ((.5, 4), (4, 8), (8, 13), (13, 30), (30, 45))
PAIRS = ((0, 2), (0, 3), (0, 4), (1, 3), (1, 4), (2, 4))


def fold():
    from paclock_bench.models.paclock.frontend.triaxial import TriAxialFrontend
    torch.manual_seed(0)
    net = TriAxialFrontend(n_bands=16, hidden_dim=128, sample_rate=FS, filter_range=[.5, 75.], kernel_size=201,
                           patch_len=50, pac_patch_len=50, tokenizer_mode="pac_interaction", pac_token_mode="measured",
                           interaction_mode="rotation", waveform_modulation="quadrature").eval()
    torch.nn.init.normal_(net.waveform_quadrature.weight, std=.14)      # zero before training
    t = torch.arange(1000) / FS
    print("fold: share of token energy left after averaging four 0.25 s vectors")
    for hz in (1., 2., 3., 4.):
        x, row, kept = (30 * torch.sin(2 * math.pi * hz * t + .7))[None, None], None, []
        for mode in ("identity", "measured"):
            net.pac_token_mode = mode
            with torch.no_grad():
                token = net(x)[0][0, 0]                                 # band, patch, width
            row = token.square().sum((1, 2)).argmax() if row is None else row
            v = token[row]
            kept.append((v.unfold(0, 4, 4).mean(-1).square().sum() / (v.square().sum() / 4)).item())
        print(f"  {hz:.0f} Hz  not rotated {kept[0]:.3f}  rotated {kept[1]:.3f}")


def bands(x):
    n, side = len(x), len(x) // 2
    y = np.r_[2 * x[0] - x[1:side + 1][::-1], x, 2 * x[-1] - x[-side - 1:-1][::-1]]
    spectrum, hz = np.fft.fft(y), np.fft.fftfreq(2 * n, 1 / FS)
    return np.stack([np.fft.ifft(2 * spectrum * ((hz >= a) & (hz < b)))[side:side + n] for a, b in EDGES])


def coupling_tokens(x, cut=None):
    """[second, 12]: six PAC and six AAC pairs, and the whole-window strengths."""
    z = bands(x)
    amp = abs(z)
    a = (amp - amp.mean(1, keepdims=True)) / amp.std(1, keepdims=True)
    u = z / amp
    u = u - u.mean(1, keepdims=True)
    u = u / np.sqrt((abs(u) ** 2).mean(1, keepdims=True))
    fast = a if cut is None else a[:, cut]
    series = []
    for i, j in PAIRS:
        c = u[i] * fast[j]
        series.append((c * np.conj(c.mean()) / abs(c.mean())).real)     # turned to the preferred phase
    series += [a[i] * fast[j] for i, j in PAIRS]
    series = np.stack(series)
    return series.reshape(len(series), -1, FS).mean(-1).T, series.mean(1)


def operator(repeats=200):
    rng, n = np.random.default_rng(0), FS * SECONDS
    t, k = np.arange(n) / FS, PAIRS.index((0, 3))

    def signal(on):
        shape = np.fft.rfft(rng.standard_normal(n))
        shape[1:] /= np.sqrt(np.fft.rfftfreq(n, 1 / FS)[1:])
        noise = np.fft.irfft(shape, n)
        phase = 2 * np.pi * (1.7 * t + .15 * np.cumsum(rng.standard_normal(n)) / np.sqrt(FS))
        gain = np.where(on, 1 + np.cos(phase - .6), 1.)
        return 2 * np.sin(phase) + .6 * gain * np.sin(2 * np.pi * 20 * t + rng.uniform(0, 6)) + .6 * noise / noise.std()

    def cut():
        at = np.sort(rng.choice(np.arange(1, 4 * SECONDS), 9, replace=False)) * FS // 4
        pieces = np.split(np.arange(n), at)
        return np.concatenate([pieces[i] for i in rng.permutation(len(pieces))])

    rows = []
    for _ in range(repeats):
        coupled, half = signal(t >= 0), signal(t < SECONDS / 2)
        token, whole = coupling_tokens(coupled)
        assert np.allclose(token.mean(0), whole)                        # tokens average to the window
        assert np.allclose(coupling_tokens(7.3 * coupled)[0], token)    # power does not enter
        part = coupling_tokens(half)[0][:, k]
        rows.append((whole[k], coupling_tokens(signal(t < 0))[1][k], coupling_tokens(coupled, cut())[1][k],
                     part[:SECONDS // 2].mean(), part[SECONDS // 2:].mean()))
    names = "coupled", "uncoupled", "coupled, shuffled", "half-coupled, first 5 s", "half-coupled, last 5 s"
    print(f"operator: delta-beta PAC over {repeats} synthetic windows, mean and SD")
    for name, v in zip(names, np.array(rows).T):
        print(f"  {name:26s}{v.mean():.3f}  {v.std():.3f}")


if __name__ == "__main__":
    fold()
    operator()
