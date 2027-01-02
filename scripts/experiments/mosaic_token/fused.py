"""FP32 CUDA soft histogram. Tile time, sum across tiles and recompute soft weights in backward."""
import math

import torch
import triton
import triton.language as tl


@triton.jit
def _tile(phase, fast, centre, out, grad, dphase, dfast,
          T: tl.constexpr, BLOCK: tl.constexpr, NT: tl.constexpr, BACK: tl.constexpr):
    pid = tl.program_id(0)
    row = pid // NT
    channel = row // 4
    t = (pid % NT) * BLOCK + tl.arange(0, BLOCK)
    k = tl.arange(0, 32)
    valid = t < T
    phi = tl.load(phase + row*T + t, mask=valid, other=0.)
    bin_c = tl.load(centre + k, mask=k < 18, other=0.)
    diff = phi[:, None] - bin_c[None, :]
    # (18 / pi) ** 2. Stable softmax, bin padding is excluded.
    logits = tl.where(k[None, :] < 18, 32.828063500117445 * tl.cos(diff), -float("inf"))
    unnorm = tl.exp(logits - tl.max(logits, axis=1)[:, None])
    w = tl.where(valid[:, None], unnorm / tl.sum(unnorm, axis=1)[:, None], 0.)
    if BACK:
        gw = tl.load(grad + (row * 4 + 3) * 18 + k, mask=k < 18, other=0.)[None, :]
        for a in tl.static_range(3):
            envelope = tl.load(fast + (channel * 3 + a)*T + t, mask=valid, other=0.)
            g = tl.load(grad + (row * 4 + a) * 18 + k, mask=k < 18, other=0.)
            gw = gw + g[None, :] * envelope[:, None]
            tl.store(dfast + (row * 3 + a)*T + t, tl.sum(g[None, :] * w, axis=1), mask=valid)
        dlog = w * (gw - tl.sum(gw * w, axis=1)[:, None])
        dp = -32.828063500117445 * tl.sum(dlog * tl.sin(diff), axis=1)
        tl.store(dphase + row*T + t, dp, mask=valid)
    else:
        for a in tl.static_range(3):
            envelope = tl.load(fast + (channel * 3 + a)*T + t, mask=valid, other=0.)
            tl.store(out + (pid * 4 + a) * 18 + k, tl.sum(envelope[:, None] * w, axis=0), mask=k < 18)
        tl.store(out + (pid * 4 + 3) * 18 + k, tl.sum(w, axis=0), mask=k < 18)


class Sums(torch.autograd.Function):
    @staticmethod
    def forward(ctx, phase, fast, centre):
        b, _, t = phase.shape
        count = triton.cdiv(t, 128)
        out = phase.new_empty(b, 4, count, 4, 18)
        _tile[(b * 4 * count,)](phase, fast, centre, out, None, None, None, t, 128, count, False)
        ctx.save_for_backward(phase, fast, centre)
        return out.sum(2)

    @staticmethod
    def backward(ctx, grad):
        phase, fast, centre = ctx.saved_tensors
        b, _, t = phase.shape
        count = triton.cdiv(t, 128)
        dp = torch.empty_like(phase)
        da = fast.new_empty(b, 4, 3, t)
        _tile[(b * 4 * count,)](phase, fast, centre, None, grad.contiguous(), dp, da, t, 128, count, True)
        return dp, da.sum(1), None


def fast_histogram(phase, fast):
    assert phase.shape[1] == 4 and fast.shape[1] == 3 and phase.dtype == fast.dtype == torch.float32
    centre = (torch.arange(18, device=phase.device, dtype=phase.dtype) + .5) * (2 * math.pi / 18) - math.pi
    sums = Sums.apply(phase.contiguous(), fast.contiguous(), centre)
    hist = sums[:, :, :3] / sums[:, :, 3:].clamp_min(torch.finfo(phase.dtype).tiny)
    unit = torch.stack((phase.cos(), phase.sin()), -1).transpose(1, 2)
    vector = torch.bmm(fast, unit.flatten(2)).unflatten(-1, (4, 2)).transpose(1, 2)
    mvl = torch.linalg.vector_norm(vector, dim=-1, keepdim=True) / phase.size(-1)
    return hist, mvl
