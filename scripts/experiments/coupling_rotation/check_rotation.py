"""CPU only. Compare with an unedited L23 source checkout. No optimizer or EEG files."""
import importlib.util
import os
import unittest
from pathlib import Path

import numpy as np
import torch
from scipy.stats import ks_2samp

import features as ft
import readout
import rotation as rot
import run_rotation as run
import score_rotation as score
import train

torch.set_num_threads(2)
ROOT = Path(os.environ.get("CFM_OPERATOR", "/Users/mr.z/Projects/CFM4EEG/cfm-operator"))
SOURCE = ROOT / "scripts/experiments/coupling_token"
spec = importlib.util.spec_from_file_location("l23", SOURCE / "train.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)


def same(a, b):
    return a.dtype == b.dtype and a.shape == b.shape and torch.equal(
        a.detach().contiguous().view(torch.uint8), b.detach().contiguous().view(torch.uint8))


def fixture(sec):
    torch.manual_seed(32)
    x = torch.randn(7, 16, sec * 200)
    x[0, :2] = 0
    z = ft.bands(x)
    data = train.Cohort.__new__(train.Cohort)
    data.store, data.home, data.rows, data.P, data.y = {}, "cpu", np.arange(len(x)), sec, torch.arange(len(x))
    base, data.mask = ft.content(x, z, "bands")
    data.put("base", 0, base)
    rot.cache(data, z, data.rows, 1, 0)
    data.fit(torch.arange(5))
    return data, z


class TestRotation(unittest.TestCase):
    def test_scramble(self):
        for sec in (5, 10):
            data, z = fixture(sec)
            initial = z.clone()
            before = torch.random.get_rng_state()
            m, p = rot.moments(z)
            mag = m.abs()
            unit = m / torch.where(mag > 0, mag, 1.)
            key = rot.priority(data.rows, 1, m.shape, z.device)
            shuffled = rot.scramble(unit, mag > rot.EPS, key)
            torch.testing.assert_close((mag * shuffled).abs(), mag, rtol=3e-6, atol=0.)
            self.assertTrue(torch.equal(unit.real.sort().values, shuffled.real.sort().values))
            self.assertTrue(torch.equal(unit.imag.sort().values, shuffled.imag.sort().values))
            self.assertTrue(torch.equal(initial, z))
            self.assertTrue(same(ft.single(initial).half(), data.store["single:real"]))
            at = torch.tensor([[5, 2], [6, 4], [2, 3]])
            c, angles = rot.inputs(data, at)
            single = data.get("single:real", at.flatten()).unflatten(0, at.shape)
            for v in c:
                self.assertTrue(same(v[..., :25], single.expand(-1, -1, -1, sec, -1)))
                self.assertFalse(v[..., 25:].any())
            self.assertTrue(same(data.turn[[6, 1]], rot.directions(z[[6, 1]], [6, 1], 1).half()))
            self.assertTrue(torch.equal(before, torch.random.get_rng_state()))
            self.assertTrue(torch.isfinite(angles).all())
            self.assertTrue((data.turn[0, :2, ..., 0] == 1).all())
            self.assertFalse(data.turn[0, :2, ..., 1].any())
            self.assertTrue(torch.isfinite(data.pac).all())

    def test_local_moment_and_donor(self):
        z = ft.bands(torch.randn(3, 2, 1000))
        local, _ = rot.moments(z)
        a = z.abs().reshape(3, 2, 5, 5, 200)
        p = z.reshape_as(a) / a.clamp_min(1e-6)
        ref = torch.einsum("bcipl,bcjpl->bcpij", p, (a - a.mean(-1, keepdim=True)).to(p.dtype)) / 200 / 100
        torch.testing.assert_close(local, ref[..., rot.SOURCE, rot.TARGET], atol=2e-8, rtol=1e-5)
        mask = torch.arange(6)[None] < torch.arange(7)[:, None]
        u = torch.arange(6).expand_as(mask)
        got = rot.scramble(u, mask, torch.rand(mask.shape))
        self.assertTrue(torch.equal(got.sort().values, u))
        self.assertTrue(torch.equal(got != u, mask & (mask.sum(-1, keepdim=True) >= 2)))

    def test_feature_partition(self):
        # Hold x fixed so the shared scale stays constant. Vary one analytic band at a time.
        rng = torch.Generator().manual_seed(31)
        all_columns = []
        for sec in (5, 10):
            n = sec * 200
            x = torch.ones(2, 2, n)
            z = torch.complex(1 + torch.rand(2, 2, 5, n, generator=rng),
                              torch.rand(2, 2, 5, n, generator=rng))
            base, mask = ft.content(x, z, "bands")
            self.assertEqual(base.shape, (2, 2, sec, 355))
            self.assertEqual(torch.where(mask)[0].tolist(), list(range(350, 355)))
            all_columns.clear()
            for b, stride in enumerate((8, 8, 4, 2, 2)):
                cols = [j for sl in rot.BAND_SLICES[b] for j in range(355)[sl]]
                all_columns.extend(cols)
                changed = z.clone()
                changed[:, :, b] *= 2
                perturbed, _ = ft.content(x, changed, "bands")
                impact = torch.where((base != perturbed).any(dim=(0, 1, 2)))[0].tolist()
                self.assertEqual(impact, cols)
                # Recompute the three blocks without relying on ft.HOLD or its flatten order.
                band = z[:, :, b].reshape(2, 2, sec, 200)
                waveform = band.real[..., ::stride]
                env = band.abs().reshape(2, 2, sec, 10, 20).mean(-1)
                level = (band.abs().square().mean(-1, keepdim=True).sqrt() + .001).log()
                torch.testing.assert_close(base[..., cols], torch.cat((waveform, env, level), -1))
            self.assertEqual(sorted(all_columns), list(range(355)))

    def test_zero_angle_projection(self):
        for name, sec in (("tuev", 5), ("iiic", 10)):
            data, _ = fixture(sec)
            net, _ = run.stack(name, "cpu")
            x = data.get("base", torch.arange(6)).reshape(3, 2, 16, sec, 355)
            inputs, turns = rot.inputs(data, torch.arange(6).reshape(3, 2))
            zero = torch.zeros_like(turns)
            zero[..., 0] = 1
            with torch.no_grad():
                w = net.w["inp"][1:].double()
                parts = rot.project_bands(x.double(), w, zero)
                whole = torch.einsum("sblpf,asfd->asblpd", x.double(), w)
                torch.testing.assert_close(parts, whole, atol=1e-12, rtol=1e-12)
                h = net(x, (inputs, zero), tokens=True).float()
                rel_error = (h[1:] - h[:1]).norm() / h[:1].expand_as(h[1:]).norm()
                self.assertLess(float(rel_error), torch.finfo(torch.bfloat16).eps)
                print(name, "zero angle max abs fp64", float((parts-whole).abs().max()),
                      "relative L2 bf16", float(rel_error))

    def test_band_routing(self):
        # Every feature is activated separately. Independent complex multiplication
        # checks all 32 coordinates of all target bands and both unchanged slow bands.
        owner = ([0]*25 + [1]*25 + [2]*50 + [3]*100 + [4]*100
                 + [b for b in range(5) for _ in range(10)] + list(range(5)))
        x = torch.eye(355, dtype=torch.float64).reshape(1, 355, 1, 1, 355)
        w = torch.randn(2, 1, 355, 64, dtype=torch.float64)
        angles = torch.randn(2, 1, 355, 1, 1, 3, 32, dtype=torch.float64)
        unit = torch.polar(torch.ones_like(angles), angles)
        got = rot.project_bands(x, w, torch.view_as_real(unit))[:, 0, :, 0, 0]
        expected = torch.view_as_complex(w[:, 0].reshape(2, 355, 32, 2)).clone()
        for i, b in enumerate(owner):
            if b >= 2:
                expected[:, i] *= unit[:, 0, i, 0, 0, b - 2]
        torch.testing.assert_close(got, torch.view_as_real(expected).flatten(-2), atol=1e-12, rtol=1e-12)

    def test_full_alignment(self):
        _, z = fixture(5)
        local, _ = rot.moments(z)
        taps = [(2*k+1)*200//64 for k in range(32)]
        p = (z / z.abs().clamp_min(1e-6)).reshape(7, 16, 5, 5, 200).transpose(2, 3)[..., taps]
        turns = torch.view_as_complex(rot.directions(z, np.arange(7), 1).contiguous())
        self.assertEqual(turns.shape, (7, 16, 5, 2, 3, 32))
        for index, edges in enumerate((((0, 0),), ((0, 1), (1, 3)), ((0, 2), (1, 4), (2, 5)))):
            total = sum(local[..., e].abs() for _, e in edges)[..., None]
            u = sum(local[..., e, None].conj() * p[..., src, :] for src, e in edges) / total.clamp_min(1e-8)
            expected = torch.where((total > 1e-8) & (u.abs() >= 1e-6), u / u.abs().clamp_min(1e-6), 1.)
            torch.testing.assert_close(turns[..., 0, index, :], expected, atol=2e-5, rtol=2e-5)

    def test_energy_and_gauge(self):
        data, z = fixture(5)
        turn = data.turn.movedim(-4, 0)
        q = torch.randn(*turn.shape[:-2], 64)
        out = rot.rotate_band(q, turn)
        torch.testing.assert_close(out.unflatten(-1, (-1, 2)).norm(dim=-1),
                                   q.unflatten(-1, (-1, 2)).norm(dim=-1), rtol=1e-6, atol=1e-6)
        # Change only the source coordinate system, keeping the measured envelope fixed.
        m, p = rot.moments(z)
        offset = torch.exp(1j * torch.tensor([.3, -1.2, 2.]))
        mag, u = m.abs(), m / m.abs().clamp_min(rot.EPS)
        a = rot.align(p, mag, u)
        b = rot.align(p * offset[:, None], mag, u * offset[list(rot.SOURCE)])
        torch.testing.assert_close(a, b, atol=2e-5, rtol=2e-5)

    def test_default_bitwise(self):
        for f in ("features.py", "extra.py", "recipe.json", "score.py"):
            self.assertEqual((SOURCE / f).read_bytes(), (run.HERE / f).read_bytes())
        self.assertEqual((SOURCE.parent / "cross_dataset.py").read_bytes(), (run.HERE / "cross_dataset.py").read_bytes())
        self.assertEqual(train.GROUPS, old.GROUPS)
        data, _ = fixture(5)
        x = data.get("base", torch.arange(2))[None]
        for group, dc in (("add", 42), ("marg", 49)):
            kind, arms = old.GROUPS[group]
            c = torch.randn(len(arms), 1, 2, 16, 5, dc)
            ref, now = [module.Stack(arms, [0], 355, dc, kind).eval() for module in (old, train)]
            self.assertTrue(same(ref(x, c), now(x, c)))

    def test_identity_and_gradients(self):
        for name, sec in (("tuev", 5), ("iiic", 10)):
            data, _ = fixture(sec)
            at = torch.tensor([[2, 4], [0, 3], [5, 6]])
            x = data.get("base", at.flatten()).unflatten(0, at.shape)
            inputs = rot.inputs(data, at)
            net, recipe = run.stack(name, "cpu")
            arms = old.GROUPS["marg"][1]
            ref = old.Stack(arms, [0, 1, 2], 355, 49, "token", dropout=recipe["dropout"])
            self.assertEqual(sum(v[0, 0].numel() for v in net.parameters()), 227398)
            self.assertEqual(list(net.w), list(ref.w))
            for k in net.w:
                for p in net.w[k]:
                    self.assertTrue(same(p, ref.w[k][1]), k)
            c = torch.zeros(len(arms), 3, 2, 16, sec, 49, dtype=torch.half)
            c[1, ..., :25] = data.get("single:real", at.flatten()).unflatten(0, at.shape)
            self.assertTrue(same(inputs[0][0], c[1]))
            for training in (False, True):
                torch.manual_seed(17)
                a = ref.train(training)(x, c)
                torch.manual_seed(17)
                b = net.train(training)(x, inputs)
                self.assertTrue(same(a[1], b[0]), f"{name}, dropout={training}")
                self.assertFalse(same(b[1], b[2]))
            a[1].square().sum().backward()
            b.square().sum().backward()
            for k in net.w:
                g = net.w[k].grad
                self.assertTrue(same(g[0], ref.w[k].grad[1]), k)
                self.assertTrue(torch.isfinite(g).all(), k)
                if k in ("inp", "cpl", "q0", "v3", "head"):
                    self.assertTrue((g.flatten(2).abs().sum(-1) > 0).all(), k)
            self.assertFalse(net.w["cpl"].grad[:, :, 25:].any())
            for blocks in rot.BAND_SLICES:
                for sl in blocks:
                    self.assertTrue((net.w["inp"].grad[:, :, sl].flatten(2).abs().sum(-1) > 0).all())

    def test_coupled_and_null(self):
        # Independent envelopes make the six Fourier phases exchangeable under this null.
        # Each draw is a separate one-second analytic signal with a fresh carrier phase.
        gen = torch.Generator().manual_seed(240)
        n = 4096
        t = torch.arange(200) / 200
        carrier = 2 * torch.pi * (torch.tensor([2., 6., 10., 20., 35.])[:, None] * t +
                                  torch.rand(n, 5, 1, generator=gen))
        oscillation = torch.exp(1j * carrier)
        amp = 1.5 + .14 * torch.randn(carrier.shape, generator=gen)
        for coupled in (False, True):
            envelope = amp.clone()
            if coupled:
                envelope[:, 3] += .85 * torch.cos(carrier[:, 0] - .5)  # delta -> beta
            z = (envelope * oscillation)[:, None]
            turns = rot.directions(z, range(n), 1).movedim(-4, 0)[:, None, ..., 1, :, :]
            # Compare an actual rotated coordinate in the slow phase frame.
            ref = oscillation[:, 0, (2 * 1 + 1) * 200 // 64].conj()
            h = torch.view_as_real(ref.resolve_conj())[:, None].expand(n, 32, 2).reshape(1, 1, n, 1, 1, 64)
            out = rot.rotate_band(h.expand(2, -1, -1, -1, -1, -1), turns)[:, 0, :, 0, 0, 2:4]
            observed = torch.view_as_complex(out.contiguous())
            stats = [float(ks_2samp(*v.numpy()).statistic) for v in (observed.real, observed.imag, observed.angle())]
            coherence = observed.mean(1).abs().tolist()
            print("coupled" if coupled else "independent", "KS(real,imag,angle)", stats, "resultants", coherence)
            if coupled:
                self.assertGreater(min(stats), .35)
                self.assertGreater(coherence[0] - coherence[1], .65)
            else:
                self.assertLess(max(stats), .045)
                self.assertLess(max(coherence), .04)

    def test_waveform(self):
        # Repeat after the L23 FFT pipeline with additive noise and independent carrier phases.
        torch.manual_seed(921)
        for sec in (5, 10):
            for coupled in (False, True):
                values = []
                for i in range(0, 2048, 64):
                    t = torch.arange(sec * 200) / 200
                    osc = 2 * torch.pi * (torch.tensor([2., 20.])[:, None] * t + torch.rand(64, 2, 1))
                    gain = 1 + .8 * coupled * (osc[:, :1] - .5).cos()
                    x = .3 * torch.randn(64, 1, len(t)) + 1.6 * osc[:, :1].cos() + gain * osc[:, 1:].cos()
                    u = rot.directions(ft.bands(x), range(i, i + 64), 1)[:, 0, sec // 2, :, 1, 1, :]
                    ref = osc[:, 0, (sec // 2) * 200 + 9]
                    values.append(torch.view_as_complex(u.contiguous()) * torch.exp(-1j * ref[:, None]))
                v = torch.cat(values).T
                stats = [float(ks_2samp(*q.numpy()).statistic) for q in (v.real, v.imag, v.angle())]
                print(sec, "seconds, modulation", coupled, "KS", stats, "resultants", v.mean(-1).abs().tolist())
                if coupled:
                    self.assertGreater(min(stats), .35)
                else:
                    self.assertLess(max(stats), .06)

    def test_four_outcomes(self):
        # A planted contrast that is identical for all patients and seeds.
        y = np.tile(np.arange(6), 10)
        g = np.repeat(np.arange(10), 6)
        draws = np.random.default_rng(0).multinomial(10, np.full(10, .1), size=4000)
        for positive, readable, expected in ((True, True, "both"), (True, False, "score_only"),
                                              (False, True, "readout_only"), (False, False, "neither")):
            p = np.tile(np.eye(6)[(y + 1) % 6], (9, 1, 1))
            if positive:
                p[3:6] = np.eye(6)[y]
            errors = np.ones((10, len(y), 6))
            if readable:
                errors[4:7] = .75
            r = score.summarize(p, errors, y, g, draws)
            self.assertEqual(r["outcome"], expected)
            self.assertAlmostEqual(r["readout"]["differences"]["single"]["mean"], .25 * readable)

    def test_conditional_readout(self):
        # An exact normal-equation check only, no model training.
        rng = np.random.default_rng(9)
        s = np.c_[np.ones(300), rng.normal(size=(300, 25))]
        h = rng.normal(size=(300, 64)) + s[:, :1]
        y = s[:, 1:7] + h[:, :6]
        a = np.c_[s, h, y]
        base, w = readout.solve((a.T @ a / len(a))[None])
        def residual(v):
            return v - s @ np.linalg.lstsq(s, v, rcond=None)[0]
        r = residual(h)
        r /= r.std(0)
        coef = np.linalg.solve(r.T @ r + len(r) * readout.RIDGE * np.eye(64), r.T @ residual(y))
        np.testing.assert_allclose(a[:, :-6] @ w[0], s @ base + r @ coef, atol=1e-9)
        np.testing.assert_allclose(s @ base, y - residual(y), atol=1e-9)

    def test_gates(self):
        d = dict(by_seed=[.01, .06, .08], mean=.05, ci=[.001, .12])
        self.assertTrue(score.passes(d, .05))
        for changes in (dict(ci=[0, .1]), dict(by_seed=[0, .07, .09]), dict(mean=.0499999), dict(by_seed=[.08, .09])):
            self.assertFalse(score.passes(d | changes, .05))


if __name__ == "__main__":
    unittest.main(verbosity=2)
