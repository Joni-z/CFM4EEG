import ast
import importlib.util
import sys
from collections import Counter
from pathlib import Path
import unittest

import numpy as np


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts" / "experiments"
# The copies staged on Torch live in the same private job folder as this test.
if not SCRIPTS.is_dir():
    SCRIPTS = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("cohorts", SCRIPTS / "cfc_atlas_cohorts.py")
cohorts = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cohorts
spec.loader.exec_module(cohorts)


class CohortTests(unittest.TestCase):
    def test_montage_matches_atlas_and_accepts_updated_temporal_names(self):
        tree = ast.parse((SCRIPTS / "cfc_atlas_features.py").read_text())
        atlas_tuh = next(ast.literal_eval(node.value) for node in tree.body
                         if isinstance(node, ast.Assign)
                         and any(isinstance(t, ast.Name) and t.id == "TUH" for t in node.targets))
        self.assertEqual(cohorts.TUH, atlas_tuh)
        channels = list(dict.fromkeys(c for lead in atlas_tuh for c in lead.split("-")))
        updated = [cohorts.ALIASES.get(c, c) for c in channels]
        np.testing.assert_array_equal(cohorts.bipolar_indices(channels),
                                      cohorts.bipolar_indices(updated))
        with self.assertRaises(cohorts.ExcludeRecording):
            cohorts.bipolar_indices(updated + ["EEG T3-REF"])

    def test_hash_split_strictly_below_percentile_with_small_strata(self):
        groups = {f"a{i}": "a" for i in range(11)} | {f"b{i}": "b" for i in range(4)} | {"c": "c"}
        holdout = cohorts.split_patients("eeg", groups)
        self.assertEqual(Counter(groups[p] for p in holdout), {"a": 3, "b": 1})
        self.assertEqual(holdout, cohorts.split_patients("eeg", dict(reversed(list(groups.items())))))

    def test_rest_subsample_is_evenly_spaced_unique_and_includes_endpoints(self):
        chosen = cohorts.select_windows(121, 60)
        self.assertEqual(len(set(chosen)), 60)
        self.assertEqual(chosen[[0, -1]].tolist(), [0, 120])
        self.assertLessEqual(np.diff(chosen).max() - np.diff(chosen).min(), 1)

    def test_resample_keeps_low_frequency_and_attenuates_alias(self):
        t = np.arange(500 * 30) / 500
        source = np.stack([np.sin(2 * np.pi * 20 * t), np.sin(2 * np.pi * 130 * t)])
        resampled = cohorts.preprocess(source, 500, 60)
        self.assertEqual(resampled.shape, (2, 6000))
        self.assertGreater(np.std(resampled[0, 200:-200]), .69)
        # The very low high-pass cutoff can leave a slow recording-edge transient.
        # Measure the specific 70 Hz alias of the 130 Hz input in the interior.
        interior = resampled[1, 1000:-1000]
        aliased_hz = 70
        phase = np.exp(-2j * np.pi * aliased_hz * np.arange(len(interior)) / cohorts.FS)
        self.assertLess(abs(2 * np.mean(interior * phase)), .001)

    def test_propofol_resampling_preserves_epoch_length_and_alignment(self):
        t = np.arange(2500) / 250
        wave = np.sin(2 * np.pi * 40 * t)
        result = cohorts.propofol_resample(wave.reshape(1, 1, -1))
        self.assertEqual(result.shape, (1, 1, 2000))
        target = np.sin(2 * np.pi * 40 * np.arange(2000) / 200)
        np.testing.assert_allclose(result[0, 0, 30:-30], target[30:-30], atol=.001)

    def test_neonatal_consensus_cap_votes_and_missing_seconds(self):
        votes = np.zeros((3, 100), dtype=np.int8)
        votes[:2, 12] = 1
        votes[0, 55] = -1
        dropped = Counter()
        starts, labels, agreement = cohorts.neonatal_starts(votes, 10, np.random.default_rng(2), dropped)
        self.assertEqual(labels.sum(), 1)
        self.assertEqual(len(starts), 4)
        self.assertNotIn(50, starts)
        self.assertEqual(agreement[labels == 1, :, 2].tolist(), [[1, 1, 0]])
        self.assertEqual(dropped["windows_without_three_annotations"], 1)

    def test_flags_keep_flat_and_rail_hits_independently(self):
        source = np.stack([np.ones(6), np.array([0, 1, 2, 3, 2, 1])])
        flat, clip = cohorts.native_flags(source, [0], 6, np.array([[-2, 2], [-3, 3]]))
        self.assertEqual(flat.tolist(), [[True, False]])
        self.assertEqual(clip.tolist(), [[False, True]])

    def test_counts_guard_patient_overlap(self):
        with self.assertRaisesRegex(ValueError, "both splits"):
            cohorts.dataset_counts(np.array([0, 0]), np.array([3, 3]), np.array([0, 1]), ["control"])

    def test_sleep_cassette_filename_keeps_nights_with_their_patient(self):
        self.assertEqual(cohorts.sleepedf_identity("SC4001E0-PSG.edf"), ("00", "1"))
        self.assertEqual(cohorts.sleepedf_identity("SC4002E0-PSG.edf"), ("00", "2"))
        self.assertEqual(cohorts.sleepedf_identity("SC4542F0-PSG.edf"), ("54", "2"))
        with self.assertRaises(ValueError):
            cohorts.sleepedf_identity("ST7011J0-PSG.edf")

    def test_source_paths_reject_traversal(self):
        for name in ("../foo", "/foo", "dir/../foo", r"dir\foo"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                cohorts.safe_path(Path("/tmp/source"), name)


if __name__ == "__main__":
    unittest.main()
