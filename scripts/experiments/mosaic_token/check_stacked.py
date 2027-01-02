"""Independent native Mosaic modules versus batched weights on synthetic windows only."""
from contextlib import contextmanager
from unittest import TestCase, mock
import math

import torch
from torch.nn import functional as F

import protocol as p
from stacked import Stack, build, compact, optimizer, seed_generators, step

torch.set_num_threads(2)


@contextmanager
def replay_dropout(g):
    # The independent torch.nn modules draw exactly the corresponding seed's masks.
    def drop(x, p=.1, training=True, inplace=False):
        assert p == .1 and training and not inplace
        return (x * (torch.rand(x.shape, generator=g, device=x.device) >= p)) / (1 - p)

    def attention(q, k, v, attn_mask, dropout_p, is_causal):
        assert attn_mask is None and not is_causal
        w = (q @ k.transpose(-2, -1) / math.sqrt(q.size(-1))).softmax(-1)
        return drop(w, dropout_p) @ v

    with mock.patch.object(F, "dropout", drop), mock.patch.object(F, "scaled_dot_product_attention", attention):
        yield


class BatchEquivalence(TestCase):
    def test_step_by_step(self):
        for suffix, t in [("", 1000), ("25", 2000)]:
            keys = [(a + suffix, s) for a in p.ARMS[:3] for s in p.SEEDS]
            stack = Stack(keys).double()
            opt, streams = optimizer(stack), seed_generators("cpu")
            refs = {}
            for key in keys:
                model = build(key[1], key[0]).double()
                adam = torch.optim.AdamW(model.parameters(), lr=.0003, weight_decay=.0001, fused=False)
                refs[key] = (model, adam, torch.Generator().manual_seed(2000 + key[1]))
            data = torch.Generator().manual_seed(42)
            for it in range(3):
                x = torch.randn(3, 2, 2, t, generator=data, dtype=torch.double)
                own = torch.randn(3, 2, 2, 25, generator=data, dtype=torch.double)
                idx = torch.arange(t).roll(257).expand(3, 2, t)
                y = torch.randint(6, (3, 2), generator=data)
                spectrum = torch.fft.fft(x)[..., :t//5+1]
                logits, obj = step(stack, opt, (spectrum, own if suffix else None, idx, y), streams)
                gaps = [0.] * 4
                for i, key in enumerate(stack.keys):
                    model, adam, g = refs[key]
                    s = key[1]
                    adam.zero_grad(set_to_none=True)
                    with replay_dropout(g):
                        z, r = model(x[s], own[s], idx[s])
                    loss = F.cross_entropy(z, y[s]) + r
                    loss.backward()
                    adam.step()
                    gaps[0] = max(gaps[0], (z.detach() - logits[i]).abs().max().item())
                    gaps[1] = max(gaps[1], abs(loss.item() - obj[i].item()))
                    for name, u in model.named_parameters():
                        v = stack.params()[name]
                        gaps[2] = max(gaps[2], (u.grad - v.grad[i]).abs().max().item())
                        gaps[3] = max(gaps[3], (u.detach() - v[i].detach()).abs().max().item())
                        for moment in ("exp_avg", "exp_avg_sq"):
                            torch.testing.assert_close(opt.state[v][moment][i], adam.state[u][moment],
                                                       atol=1e-10, rtol=1e-9)
                print(f"T={t} step={it+1} active={len(stack.keys)} max_abs(logit,loss,grad,weight)={gaps}")
                self.assertLess(max(gaps), 2e-9)
                if it == 1:
                    stack, opt = compact(stack, opt, [0, 2, 3, 4, 8])

    def test_native_single_eval(self):
        keys = [(a, s) for a in p.ARMS[:3] for s in p.SEEDS]
        stack = Stack(keys).eval()
        x = torch.randn(1, 2, 2, 1000)
        own = torch.randn(1, 2, 2, 25)
        idx = torch.arange(1000).roll(157).expand(1, 2, 1000)
        with torch.no_grad():
            y, reg = stack(x, own, idx)
            for i, (arm, seed) in enumerate(keys):
                ref = build(seed, arm).eval()
                z, r = ref(x[0], own[0], idx[0])
                torch.testing.assert_close(y[i], z, atol=2e-6, rtol=1e-5)
                torch.testing.assert_close(reg[i], r, atol=2e-6, rtol=1e-5)

    def test_lane_stop_and_restore(self):
        from train import EarlyStop
        keys = [(a, s) for a in p.ARMS[:3] for s in p.SEEDS]
        net = Stack(keys)
        opt = optimizer(net)
        stop = EarlyStop(net.keys)
        # Three ties at epoch 2, three later peaks at epoch 2, three later peaks at epoch 3.
        for epoch in range(1, 14):
            scores = [min(epoch, seed + 1) / 10 for _, seed in net.keys]
            net.weights[0].detach().fill_(epoch)
            keep = stop.update(net, epoch, scores, [1.] * len(net.keys), .1, .2)
            self.assertEqual(len(keep), 9 if epoch < 11 else (13-epoch)*3)
            if keep and len(keep) != len(net.keys):
                net, opt = compact(net, opt, keep)
        final = Stack(keys)
        stop.restore(final)
        for i, key in enumerate(keys):
            self.assertEqual(len(stop.history[key]), 11 + key[1])
            self.assertEqual(stop.epochs[key], key[1] + 1)
            self.assertTrue(torch.all(final.weights[0][i] == key[1] + 1))
