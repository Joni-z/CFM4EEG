"""Vectorized per-fold MOSAIC. Rows of every weight correspond to independent models."""
import math

import torch
from torch import nn
from torch.nn import functional as F

import protocol as p
from fixed import FS
from mosaic import D, LIMIT, Mosaic, envelope_stats, amplitude_features, histogram


def build(seed, arm):
    torch.manual_seed(seed)
    return Mosaic(arm)


def seed_generators(device):
    return [torch.Generator(device=device).manual_seed(2000 + seed) for seed in p.SEEDS]


def mask(shape, device, g):
    return torch.rand(shape, device=device, generator=g) >= .1


def dropout(x, selected, seeds, streams):
    if streams is None:
        return x
    keep = torch.stack([mask(x.shape[1:], x.device, g) for g in streams])
    if seeds == (0, 1, 2) * 3:
        return (x.unflatten(0, (3, 3)) * (keep.to(x.dtype) * (1 / .9))).flatten(0, 1)
    return x * (keep.to(x.dtype) * (1 / .9)).index_select(0, selected)


class Stack(nn.Module):
    """Sorted by arm, then seed. Never reduce the model axis in statistics or penalties."""
    def __init__(self, keys):
        super().__init__()
        self.keys = tuple(keys)
        self.seeds = tuple(s for a, s in self.keys)
        self.register_buffer("which", torch.tensor(self.seeds))
        self.counts = tuple(sum(a.removesuffix("25") == mode for a, _ in self.keys)
                            for mode in ("real", "perm", "amp"))
        self.extra = self.keys[0][0].endswith("25")
        assert all(a.endswith("25") == self.extra for a, _ in self.keys)
        assert sorted(self.keys, key=lambda k: (p.ARMS.index(k[0]), k[1])) == list(self.keys)
        models = [dict(build(seed, arm).named_parameters()) for arm, seed in self.keys]
        self.names = list(models[0])
        self.weights = nn.ParameterList([nn.Parameter(torch.stack([m[k].detach() for m in models]))
                                         for k in self.names])

    def params(self):
        return dict(zip(self.names, self.weights))

    def physical(self):
        w = self.params()
        q = F.softplus(w["bank.gaps"])
        return LIMIT * q.cumsum(1)[:, :-1] / q.sum(1, keepdim=True), F.softplus(w["bank.widths"])

    def bank(self, x, seed_index):
        t = (x.size(-1) - 1) * 5 if x.is_complex() else x.size(-1)
        assert t in (1000, 2000)
        centre, width = self.physical()
        hz = torch.fft.fftfreq(t, 1 / FS, device=x.device, dtype=centre.dtype)
        left = ((hz - centre[..., None]) / width[..., None]).square()
        right = ((hz + centre[..., None]) / width[..., None]).square()
        g = ((-.5 * left).exp() + (-.5 * right).exp()) * (hz.abs() <= LIMIT)
        gn = F.normalize(g, dim=-1)
        identity = torch.eye(6, device=x.device, dtype=centre.dtype)
        orth = (gn @ gn.transpose(1, 2) - identity).square().sum((1, 2))
        h = g.new_zeros(t)
        h[0] = h[t // 2] = 1
        h[1:t // 2] = 2
        spec = x if x.is_complex() else torch.fft.fft(x)[..., :t//5+1]
        if spec.size(0) > 1:
            spec = spec.index_select(0, seed_index)
        z = torch.fft.ifft(spec.unsqueeze(-2) * (g * h)[:, None, None, :, :spec.size(-1)], n=t)
        return z, orth

    def inputs(self, x, single, index, seed_index):
        z, orth = self.bank(x, seed_index)
        m, b, c, _, t = z.shape
        nr, np_, na = self.counts
        nc = nr + np_
        env = z.abs()
        fast = env[:, :, :, 3:]
        stats = envelope_stats(fast).unsqueeze(3).expand(-1, -1, -1, 4, -1, -1)
        main = []
        smooth = []
        if nc:
            aligned = fast[:nr]
            if np_:
                pick = index.index_select(0, seed_index[nr:nc])[:, :, None, None]
                shuffled = fast[nr:nc].gather(-1, pick.expand(np_, b, c, 3, t))
                aligned = torch.cat([aligned, shuffled], 0)
            slow = z[:nc, :, :, :4].flatten(0, 2).angle()
            aligned = aligned.flatten(0, 2)
            if x.is_cuda:
                from fused import fast_histogram
                pba, mvl = fast_histogram(slow, aligned)
            else:
                pba, mvl = histogram(slow, aligned)
            main.append(torch.cat([pba, mvl], -1).view(nc, b, c, 4, 3, 19))
            smooth.append((pba.roll(-1, -1) - pba).square().sum((1, 2, 3)).view(nc, -1).mean(1))
        if na:
            main.append(amplitude_features(env[nc:].flatten(0, 2)).view(na, b, c, 4, 3, 19))
            smooth.append(orth.new_zeros(na))
        raw = torch.cat([torch.cat(main), stats], -1).view(m, b*c, 12, 22)
        aux = single.index_select(0, seed_index).view(m, b*c, 25) if self.extra else raw.new_zeros((m, b*c, 25))
        return raw, aux, .1 * orth + .05 * torch.cat(smooth)

    def forward(self, x, single, index, streams=None):
        """Inputs [3, batch, lead, time], [3, batch, lead, 25], [3, batch, time]; 1 instead of 3 at eval."""
        m, b, c = len(self.keys), x.size(1), x.size(2)
        selected = self.which if x.size(0) == 3 else torch.zeros_like(self.which)
        raw, aux, reg = self.inputs(x, single, index, selected)
        w = self.params()

        def lin(v, key, bias=True, sep="."):
            a = w[key + sep + "weight"]
            inp, matrix = v.reshape(m, -1, v.size(-1)), a.transpose(1, 2)
            if bias:
                y = torch.baddbmm(w[key + sep + "bias"][:, None], inp, matrix)
            else:
                y = torch.bmm(inp, matrix)
            return y.view(*v.shape[:-1], -1)

        def norm(v, key):
            gamma, beta = w[key + ".weight"], w[key + ".bias"]
            y = F.layer_norm(v, (D,)).reshape(m, -1, D)
            return torch.addcmul(beta[:, None], y, gamma[:, None]).view_as(v)

        def drop(v):
            return dropout(v, selected, self.seeds, streams)

        ids = (w["phase_id"][:, :, None] + w["amp_id"][:, None]).flatten(1, 2)
        h = lin(raw, "project") + ids[:, None] + lin(aux, "single", False).unsqueeze(2)
        h = torch.cat([w["cls"].expand(m, b*c, 1, D), h], 2)
        for i in range(4):
            prefix = f"layers.{i}."
            qkv = lin(h, prefix + "self_attn.in_proj", sep="_")
            q, k, v = qkv.view(m, b*c, 13, 3, 4, 32).permute(3, 0, 1, 4, 2, 5).contiguous()
            attention = drop(((q @ k.transpose(-2, -1)) * (1 / math.sqrt(32))).softmax(-1))
            a = (attention @ v).transpose(-3, -2).reshape(m, b*c, 13, D)
            h = norm(h + drop(lin(a, prefix + "self_attn.out_proj")), prefix + "norm1")
            hidden = drop(lin(h, prefix + "linear1").relu())
            h = norm(h + drop(lin(hidden, prefix + "linear2")), prefix + "norm2")
        logits = lin(norm(h[:, :, 0], "head.0"), "head.1")
        return logits.view(m, b, c, 6).mean(2), reg


def optimizer(net):
    return torch.optim.AdamW(net.parameters(), lr=3e-4, weight_decay=1e-4, fused=net.which.is_cuda)


def compact(net, opt, keep):
    """Remove stopped lanes, including optimizer state. Surviving lanes have the same step counter."""
    small = Stack([net.keys[i] for i in keep]).to(device=net.which.device, dtype=net.weights[0].dtype)
    other = optimizer(small)
    for src, dst in zip(net.parameters(), small.parameters()):
        dst.detach().copy_(src.detach()[keep])
        other.state[dst] = {k: v[keep].clone() if v.ndim else v.clone() for k, v in opt.state[src].items()}
    return small, other


def step(net, opt, batch, streams):
    x, single, index, y = batch
    opt.zero_grad(set_to_none=True)
    logits, reg = net(x, single, index, streams)
    labels = y.index_select(0, net.which)
    loss = F.cross_entropy(logits.flatten(0, 1), labels.flatten(), reduction="none").view_as(labels).mean(1) + reg
    loss.sum().backward()
    opt.step()
    return logits.detach(), loss.detach()
