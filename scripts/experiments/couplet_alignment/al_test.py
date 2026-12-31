"""Synthetic checks that the joint and the misaligned shift differ only in which bands meet in a patch.

    python al_test.py CHECKPOINT ...     random initialisation of its configuration, then the checkpoint; synthetic input only
"""
import sys

import numpy as np
import torch
import torch.nn.functional as F

import al_shift as al
from paclock_bench.models.build import build_model

def grid(net, x, off):
    """Encoder output (B, C, bands, P, D) under a shift."""
    kept = {}
    h = net.encoder.register_forward_hook(lambda m, a, o: kept.update(o=o))
    al.Shifted.__call__(net.wrap, x, off)
    h.remove()
    return kept["o"]


def within_band(net, on):
    """Restrict the same-patch attention to tokens of one band (test only)."""
    for blk in net.encoder.blocks:
        a = blk.space
        if not on:
            a.__dict__.pop("forward", None)
            continue

        def forward(x, a=a):
            m, l, d = x.shape
            qkv = a.qkv(x).reshape(m, l, 3, a.h, d // a.h).permute(2, 0, 3, 1, 4)
            band = torch.arange(l, device=x.device) % al.BANDS
            o = F.scaled_dot_product_attention(qkv[0], qkv[1], qkv[2], attn_mask=band[:, None] == band[None])
            return a.out(o.transpose(1, 2).reshape(m, l, d))
        a.forward = forward


def check(net, name, length):
    torch.manual_seed(0)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    net = net.to(dev).eval()
    net.wrap = al.Shifted(net)
    patches, n = length // 50, 6
    x = (torch.randn(n, 16, length).cumsum(-1) * .1).to(dev)
    s, places, gaps = al.table(4000, patches, 9)
    least = al.LEAST[patches]
    assert (gaps.sum(-1) == patches).all() and gaps.min() == least and (np.sort(places, -1)[..., 0] == 0).all()
    every = al.offsets("misaligned", s, places, patches)
    apart = (every[..., :, None] - every[..., None, :]) % patches
    apart = np.minimum(apart, patches - apart)[..., ~np.eye(5, dtype=bool)]
    assert apart.min() == least
    # each band's own shift has the same distribution in both versions: uniform over the patches
    for j in range(5):
        count = np.bincount(every[..., j].ravel(), minlength=patches)
        assert abs(count / count.sum() - 1 / patches).max() < .01, count
    s, places = s[:n, 0], places[:n, 0]
    s[0] = 0
    joint, mis = (al.offsets(m, s, places, patches) for m in ("joint", "misaligned"))
    with torch.no_grad():
        # 1 a zero shift is the untouched model, bit for bit
        plain = net(x)
        zero = net.wrap(x, np.zeros((n, 5), int))
        assert torch.equal(plain, zero)
        # 2 tokens: each (lead, band) sequence keeps its tokens; within a patch the leads of a band stay together
        t = torch.randn(n, 16, 5, patches, 8, dtype=torch.double)
        u = al.shift(t, mis)
        for b in range(n):
            for j in range(5):
                assert torch.equal(u[b, :, j], t[b, :, j].roll(int(mis[b, j]), 1))
        assert (joint == joint[:, :1]).all()
        # 3 with bands kept apart, each band under the misaligned shift equals that band under a joint
        #   shift by the same amount; with bands allowed to meet it does not
        out = {}
        for on in (True, False):
            within_band(net, on)
            a = grid(net, x, mis)
            worst = 0.
            for j in range(5):
                b = grid(net, x, np.repeat(mis[:, j:j + 1], 5, 1))
                worst = max(worst, float((a[:, :, j] - b[:, :, j]).abs().max()))
            out[on] = worst
        scale = float(a.abs().mean())
        assert out[True] < 1e-4 * scale and out[False] > 1e-2 * scale, (out, scale)
        # a joint shift moves the seam only
        moved = float((net.wrap(x, joint) - plain)[1:].abs().max())
        wrong = float((net.wrap(x, mis) - plain).abs().max())
    print(f"{name} length {length}: zero shift identical; bands apart gap {out[True]:.1e}, bands meeting gap "
          f"{out[False]:.2e} (mean size {scale:.2f}); logits moved by joint {moved:.3f}, misaligned {wrong:.3f}")


if __name__ == "__main__":
    for f in sys.argv[1:]:
        state = torch.load(f, map_location="cpu", weights_only=False)
        for length in (1000, 2000):
            torch.manual_seed(1)
            check(build_model(state["config"], (16, length)), "random", length)
        length = dict(tuev=1000, iiic=2000)[state["config"]["dataset"]]
        net = build_model(state["config"], (16, length))
        net.load_state_dict(state["model"])
        check(net, "/".join(f.split("/")[-3:-1]), length)
    print("ok")
