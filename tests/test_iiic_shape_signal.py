"""Synthetic checks for the IIIC morphology study's train/validation controls."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

from scripts.experiments import iiic_shape_signal as signal


class SignalTest(unittest.TestCase):
    def test_montage_matches_shared_order(self):
        path = Path(__file__).resolve().parents[1] / "configs/datasets/_shared.yaml"
        lines = path.read_text().split("tuh_bipolar_16:\n", 1)[1].splitlines()
        self.assertEqual([s[4:] for s in lines[:16]], list(signal.LEADS))
        for left, right in signal.PAIRS:
            self.assertEqual(signal.LEADS[left].translate(str.maketrans("1357", "2468")),
                             signal.LEADS[right])

    def test_homologues_band_order_and_flat_mask(self):
        # Distinct lateral log-power differences for every lead and band.
        t = np.arange(2000) / 200
        x = np.sin(4 * np.pi * t) + np.sin(32 * np.pi * t)
        raw = np.broadcast_to(x, (2, 16, 2000)).astype("f4").copy()
        for i, (left, _) in enumerate(signal.PAIRS, 1):
            raw[:, left] = np.sin(4 * np.pi * t) * i + np.sin(32 * np.pi * t) * (i + 10)
        raw[1, 15] = 0
        features, flat = signal.extract(raw)
        lateral = signal.lateral(features, flat)
        target = 2 * np.log(np.r_[1:9, 11:19])
        np.testing.assert_allclose(lateral[0], target, atol=2e-6)
        self.assertEqual(np.flatnonzero(np.isnan(lateral[1])).tolist(), [7, 15])
        self.assertEqual(flat.any(axis=1).tolist(), [False, True])
        features[0, 4, 0] = -np.inf
        self.assertTrue(np.isnan(signal.lateral(features, flat)[0, 0]))

    def test_train_median_before_pooling(self):
        x = np.arange(2 * 16 * 19, dtype="f4").reshape(2, 16, 19)
        x[1, 1] = np.nan
        x[0, 2] = -np.inf
        median = signal.train_median(x)
        np.testing.assert_array_equal(median, np.median(x[np.isfinite(x[..., 0])], axis=0))
        y = x + 500
        pooled, missing = signal.summaries(y, median)
        self.assertEqual(missing, [2] * 19)
        self.assertEqual(pooled.shape, (2, 114))
        # The first PAC is column 16. Its min is the imputed train median.
        np.testing.assert_array_equal(pooled[:, 98], np.repeat(median[16], 2))
        self.assertTrue(np.isnan(y[1, 1]).all())
        with self.assertRaises(ValueError):
            signal.train_median(np.full_like(x, np.nan))

    def test_order_and_pins(self):
        x = np.arange(3 * 114, dtype="f8").reshape(3, 114)
        with self.assertRaises(ValueError):
            signal.check_summary(x, x[::-1])
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "train_labels.npy"
            np.save(p, np.arange(6))
            digest = signal.vf.sha(p)
            self.assertEqual(signal.pinned(p, digest), digest)
            np.save(p, np.arange(6)[::-1])
            with self.assertRaises(ValueError):
                signal.pinned(p, digest)

    def test_held_out_split_rejected_before_io(self):
        with self.assertRaises(ValueError):
            signal.process("test", None, None, None, None, None)

    def test_private_replay_end_to_end(self):
        # No extra partitions or participant files exist in this fixture.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plan, atlas = root / "plan.md", root / "atlas.json"
            plan.write_text("fixture")
            manifest = root / "manifest.json"
            manifest.write_text("{}")
            splits = {}
            rng = np.random.default_rng(33)
            for split in ("train", "val"):
                raw = rng.standard_normal((2, 16, 2000)).astype("f4")
                raw[0, 1] = 0
                files = {}
                for key, data in (("labels", np.arange(2, dtype="i8")), ("signals", raw)):
                    path = root / f"{split}_{key}.npy"
                    np.save(path, data)
                    files[path.name] = signal.vf.sha(path)
                x = signal.vf.extract(raw, "iiic")
                if split == "train":
                    median = np.median(x[np.isfinite(x[..., 0])], axis=0)
                x[0, 1] = median
                summary = root / f"{split}_summaries.npy"
                np.save(summary, np.hstack([signal.vf.summarize(x[..., :16].copy()),
                                            signal.vf.summarize(x[..., 16:].copy())]))
                splits[split] = dict(source_sha256=files, counts={"0": 1, "1": 1}, n=2,
                                     missing_by_feature=[1] * 19, summary_sha256=signal.vf.sha(summary))
            source = dict(code=signal.vf.sha(signal.vf.__file__), manifest=signal.vf.sha(manifest),
                          splits=splits)
            atlas.write_text(json.dumps({"datasets": {"iiic": {"inputs": source}}}))
            out = root / "output"
            with patch.object(signal, "ATLAS_SHA", signal.vf.sha(atlas)), \
                    patch.object(signal, "PLAN_SHA", signal.vf.sha(plan)):
                signal.run(root, root, atlas, plan, out)
                with self.assertRaises(FileExistsError):
                    signal.run(root, root, atlas, plan, out)
            receipt = json.loads((out / "receipt.json").read_text())
            self.assertEqual(len(receipt["output_sha256"]), 10)
            for name, digest in receipt["output_sha256"].items():
                self.assertEqual(signal.vf.sha(out / name), digest)
            self.assertFalse((out / "val_subject.npy").exists())
            self.assertEqual(np.isnan(np.load(out / "val_lateral.npy")).sum(), 2)
            np.testing.assert_array_equal(np.load(out / "val_mi.npy"), np.load(summary)[:, 96:102])


if __name__ == "__main__":
    unittest.main()
