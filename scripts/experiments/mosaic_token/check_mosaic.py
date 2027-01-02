"""CPU-only tests, analytic signals and synthetic windows only. No optimizer steps."""
from unittest import TestCase, mock

import numpy as np
import torch

import fixed
import mosaic
from mosaic import Mosaic, features, histogram
from protocol import ARMS

torch.set_num_threads(2)


def signal(t, coupled):
    time = np.arange(t) / 200
    slow = 2 * np.pi * 2 * time + .2
    gain = 1 + .75 * np.cos(slow - .6) if coupled else np.ones_like(slow)
    return np.cos(slow) + gain * np.cos(2 * np.pi * 32 * time)


def reference(x, centres, widths):
    # Real, symmetric filtering followed by a separate analytic transform; explicit pair loop.
    t = len(x)
    freq = np.fft.fftfreq(t, 1 / 200)
    resp = np.zeros((6, t))
    analytic = []
    for b, (f, sd) in enumerate(zip(centres, widths)):
        for sign in (-1, 1):
            resp[b] += np.exp(-.5 * ((freq + sign * f) / sd) ** 2)
        resp[b, np.abs(freq) > 40] = 0
        band = np.fft.ifft(np.fft.fft(x) * resp[b]).real
        part = np.fft.fft(band)
        part[1:t // 2] *= 2
        part[t // 2 + 1:] = 0
        analytic.append(np.fft.ifft(part))
    mat = resp / np.linalg.norm(resp, axis=1, keepdims=True)
    orth = np.linalg.norm(mat @ mat.T - np.eye(6)) ** 2
    rows, smooth = [], 0.
    for slow in analytic[:4]:
        phase = np.angle(slow)
        c = -np.pi + (np.arange(18) + .5) * (2 * np.pi / 18)
        w = np.exp((np.cos(phase[:, None] - c) - 1) / (np.pi / 18) ** 2)
        w /= w.sum(1, keepdims=True)
        for fast in analytic[3:]:
            a = np.abs(fast)
            profile = np.array([np.average(a, weights=col) for col in w.T])
            mvl = np.abs(np.mean(a * np.exp(1j * phase)))
            rows.append([*profile, mvl, a.mean(), a.std(), np.ptp(a)])
            smooth += (np.diff(profile, append=profile[0]) ** 2).sum()
    return rows, orth, smooth


class Tokens(TestCase):
    def setUp(self):
        torch.manual_seed(42)

    def test_direct_and_sensitivity(self):
        bank = mosaic.Gaussian().double()
        centres, widths = [p.detach().numpy() for p in bank.physical()]
        np.testing.assert_allclose(centres, mosaic.CENTRES, atol=1e-5)
        np.testing.assert_allclose(widths, mosaic.WIDTHS, atol=1e-5)
        for t in (1000, 2000):
            for coupled in (False, True):
                x = signal(t, coupled)
                z, orth = bank(torch.from_numpy(x)[None, None])
                got, smooth = features(z, "real")
                ref, penalty, circular = reference(x, centres, widths)
                np.testing.assert_allclose(got[0, 0].detach(), ref, atol=1e-9, rtol=1e-8)
                self.assertAlmostEqual(orth.item(), penalty, places=10)
                self.assertAlmostEqual(smooth.item(), circular, places=9)
                profile = got[0, 0, 1, :18]
                span = (profile.max() - profile.min()).item()
                self.assertTrue(span > .8 if coupled else span < 1e-6)
                self.assertEqual(tuple(got.shape), (1, 1, 12, 22))

    def test_gradients_from_classification_alone(self):
        net = Mosaic("real")
        net.eval()
        centres, widths = net.bank.physical()
        with mock.patch.object(net.bank, "physical", return_value=(centres, widths)):
            y, _ = net(torch.randn(3, 2, 1000))
        loss = torch.nn.functional.cross_entropy(y, torch.tensor([1, 3, 4]))
        grads = torch.autograd.grad(loss, [centres, widths, net.bank.gaps, net.bank.widths])
        for g in grads:
            self.assertTrue(torch.isfinite(g).all() and (g.abs() > 1e-11).all(), g)

    def test_permutation_moves_only_paired_columns(self):
        for t in (1000, 2000):
            x = torch.randn(2, 3, t)
            idx = torch.from_numpy(fixed.cut([17, 42], t, 2))
            torch.testing.assert_close(idx.sort().values, torch.arange(t).expand(2, -1))
            z = mosaic.Gaussian()(x)[0]
            own = fixed.single(fixed.bands(x))
            own_before, original = own.clone(), z.clone()
            a, _ = features(z, "real")
            b, _ = features(z, "perm", idx)
            moved = z.abs()[:, :, 3:].gather(-1, idx[:, None, None].expand(2, 3, 3, t))
            expected = histogram(z[:, :, :4].flatten(0, 1).angle(), moved.flatten(0, 1))
            torch.testing.assert_close(b[..., :19], torch.cat(expected, -1).reshape(2, 3, 12, 19))
            self.assertFalse(torch.allclose(a[..., :19], b[..., :19]))
            self.assertTrue(torch.equal(a[..., 19:], b[..., 19:]))
            net = Mosaic("perm25")
            with mock.patch.object(net.single, "forward", wraps=net.single.forward) as projection:
                net.tokens(z, own, idx)
                self.assertTrue(torch.equal(projection.call_args.args[0], own_before))
            self.assertTrue(torch.equal(z, original))
            self.assertTrue(torch.equal(own, own_before))
            self.assertTrue(torch.equal(moved.sort().values, z.abs()[:, :, 3:].sort().values))

    def test_no_phase_or_order_in_amplitude_arm(self):
        z = torch.randn(2, 2, 6, 1000, dtype=torch.complex128)
        single_z = z[:, :, :5]
        x = fixed.single(single_z)
        for arm in ("amp", "amp25"):
            net = Mosaic(arm).double()
            with mock.patch.object(mosaic, "histogram", side_effect=AssertionError("phase read")), \
                    mock.patch.object(torch.Tensor, "angle", side_effect=AssertionError("phase read")):
                h, smooth = net.tokens(z, x)
                q = torch.exp(1j * torch.randn_like(z.real))
                other, _ = net.tokens(z * q, fixed.single((z * q)[:, :, :5]))
                torch.testing.assert_close(h, other, rtol=1e-10, atol=1e-10)
                # Time order is discarded by the amplitude-only columns. Fixed autocorrelations retain it.
                shuffled, _ = net.tokens(z.gather(-1, torch.rand_like(z.real).argsort(-1)), x)
                torch.testing.assert_close(h, shuffled, rtol=1e-10, atol=1e-10)
                self.assertEqual(smooth.item(), 0.)

    def test_same_start_and_zero_channel_smoke(self):
        reference_net = None
        for arm in ARMS:
            torch.manual_seed(19)
            net = Mosaic(arm)
            if reference_net is None:
                reference_net = dict(net.named_parameters())
            self.assertEqual(sum(p.numel() for p in net.parameters()), 801299)
            self.assertEqual(dict(net.named_parameters()).keys(), reference_net.keys())
            for name, param in net.named_parameters():
                self.assertTrue(torch.equal(reference_net[name], param))
            x = torch.zeros(2, 2, 1000)
            x[1] = torch.randn_like(x[1])
            single = fixed.single(fixed.bands(x))
            index = torch.from_numpy(fixed.cut([0, 1], 1000, 1))
            y, reg = net(x, single, index)
            self.assertEqual(tuple(y.shape), (2, 6))
            (torch.nn.functional.cross_entropy(y, torch.arange(2)) + reg).backward()
            self.assertTrue(torch.isfinite(y).all())
            for name, p in net.named_parameters():
                self.assertTrue(torch.isfinite(p.grad).all(), (arm, name))
            self.assertEqual(bool(net.single.weight.grad.abs().sum()), arm.endswith("25"))

    @torch.no_grad()
    def test_alignment_diagnostic(self):
        for t, key in ((1000, 1), (2000, 2)):
            index = torch.from_numpy(fixed.cut(range(48), t, key))
            bank = mosaic.Gaussian()
            for coupled in (False, True):
                x = torch.tensor(signal(t, coupled), dtype=torch.float32).repeat(48, 1, 1)
                z, _ = bank(x)
                orig = features(z, "real")[0][:, 0, 1, 18].mean().item()
                shuffled = features(z, "perm", index)[0][:, 0, 1, 18].mean().item()
                if coupled:
                    print(f"T={t} coupled 2 Hz / 32 Hz: MVL {orig:.5f}, perm {shuffled:.5f}")
                    self.assertTrue(0 < shuffled < .8 * orig)
                else:
                    self.assertLess(max(orig, shuffled), 1e-5)

    def test_independent_random_envelope_reference(self):
        rng = np.random.default_rng(127)
        phase = rng.uniform(-np.pi, np.pi, size=(4, 1000))
        phase[:, 0:2] = [-np.pi, np.pi]
        amp = rng.lognormal(size=(3, 1000))
        pba, mvl = histogram(torch.from_numpy(phase[None]), torch.from_numpy(amp[None]))
        for p in range(4):
            bins = np.arange(18) * np.pi / 9 - 17 * np.pi / 18
            kernel = np.exp((np.cos(phase[p, :, None] - bins) - 1) / (np.pi / 18) ** 2)
            weights = kernel / kernel.sum(axis=1, keepdims=True)
            for a in range(3):
                expected = [np.average(amp[a], weights=col) for col in weights.T]
                np.testing.assert_allclose(pba[0, p, a], expected, atol=1e-12)
                self.assertAlmostEqual(mvl[0, p, a, 0].item(), abs(np.mean(amp[a]*np.exp(1j*phase[p]))), places=12)
