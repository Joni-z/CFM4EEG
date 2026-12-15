"""Synthetic tests for the S1 feature extractor, controls and paired bootstrap."""
import unittest

import numpy as np

from scripts.experiments import v6_atlas as atlas
from scripts.experiments import v6_atlas_features as features


class AtlasTest(unittest.TestCase):
    def test_summary(self):
        x = np.array([[[1., 4.], [3., 8.], [2., 6.]]], np.float32)
        values = features.summarize(x)
        expected = [[2, np.sqrt(2/3), 1, 3, 2, 1, 6, np.sqrt(8/3), 4, 8, 6, 2]]
        np.testing.assert_allclose(values, expected)

    def test_tort(self):
        phase = np.linspace(-np.pi, np.pi, 180, endpoint=False) + .01
        amp = 2 + np.sin(phase)
        means = amp.reshape(18, 10).mean(axis=1)
        p = means / means.sum()
        expected = 1 + (p * np.log(p)).sum() / np.log(18)
        np.testing.assert_allclose(features.tort(phase[None], amp[None]), [expected])
        np.testing.assert_allclose(features.tort(phase[None], np.ones((1, 180))), 0, atol=1e-14)

    def test_slices(self):
        for d, (sizes, _) in features.COHORTS.items():
            if d not in features.FRESH:
                continue
            for split, n in zip(features.SPLITS, sizes):
                slices = [(i, j) for name, s, i, j in features.chunks() if (d, split) == (name, s)]
                self.assertEqual(slices[0][0], 0)
                self.assertEqual(slices[-1][1], n)
                self.assertEqual(sum(j - i for i, j in slices), n)

    def test_block_score_matches_expanded_ties_and_last_block(self):
        rng = np.random.default_rng(48)
        for metric in ("pr_auc", "auroc", "cohen_kappa"):
            k = 3 if metric == "cohen_kappa" else 2
            y = rng.integers(k, size=47)
            pred = rng.integers(3, size=len(y))
            groups = np.arange(len(y)) // 6
            draws = atlas.draw_counts(groups)[:40]
            actual = atlas.boot_scores(y, {"one": pred}, metric, groups, draws)["one"]
            for weights, value in zip(draws, actual):
                ids = np.repeat(np.arange(len(y)), weights[groups])
                np.testing.assert_allclose(atlas.score(y[ids], pred[ids], metric), value, atol=1e-14)

    def test_empty_and_missing(self):
        y = np.array([0, 0, 1, 1])
        p = np.array([.9, .8, .25, .25])
        g = np.array([0, 0, 1, 1])
        draws = np.array([[0, 2], [2, 0], [1, 1]])
        for metric in ("auroc", "pr_auc"):
            scores = atlas.binary_bootstrap(y, p, metric, g, draws)
            self.assertTrue(np.isnan(scores[:2]).all())
            self.assertEqual(atlas.interval(scores[-1], scores)["discarded"], 2)
            self.assertIsNone(atlas.interval(scores[-1], scores)["ci"])
        point, boot = atlas.medians(p, np.array([0, 1]), g, draws)
        self.assertEqual(point, .8)
        self.assertTrue(np.isnan(boot[0]))
        self.assertEqual(boot[1], .8)

    def test_permutation_preserves_pac_rows_and_train_only_scaling(self):
        rng = np.random.default_rng(2345)
        data = [rng.normal(loc=4 * i, size=(n, 114)) for i, n in enumerate((50, 40, 30))]
        before = [x.copy() for x in data]
        full = atlas.design(data, "F+P")
        placebo = atlas.design(data, "shuffle_4311")
        for i, (x, y) in enumerate(zip(full, placebo)):
            np.testing.assert_array_equal(before[i], data[i])
            np.testing.assert_allclose(x[:, :96], y[:, :96])
            self.assertFalse(np.array_equal(x[:, 96:], y[:, 96:]))
            np.testing.assert_allclose(x[x[:, 96].argsort(), 96:], y[y[:, 96].argsort(), 96:])
        np.testing.assert_allclose(placebo[0].mean(0), 0, atol=2e-15)
        self.assertGreater(placebo[1].mean(), 3)


if __name__ == "__main__":
    unittest.main()
