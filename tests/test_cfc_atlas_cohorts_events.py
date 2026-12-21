from pathlib import Path
import sys
import unittest

import numpy as np

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts" / "experiments"
sys.path.insert(0, str(SCRIPTS if SCRIPTS.is_dir() else Path(__file__).resolve().parent))

from cfc_atlas_cohorts_events import (
    CacheRecord, bind_records, complete_windows, flag_window, selected_rows, vepiset_bipolar_uv,
    vepiset_epoch,
)


class EventCohortTests(unittest.TestCase):
    def test_window_count_uses_ceiling_after_native_resampling(self):
        self.assertEqual(complete_windows(2499, 250, 2000, 2000), 1)
        self.assertEqual(complete_windows(2498, 250, 2000, 2000), 0)
        self.assertEqual(complete_windows(5000, 200, 2000, 1000), 4)

    def test_cache_labels_follow_manifest_recording_order(self):
        paths = [(Path("z_s001_t002.edf"), "train"), (Path("a_s001_t001.edf"), "train"),
                 (Path("v_s002_t001.edf"), "val"), (Path("t_s001_t001.edf"), "test")]
        expected = [np.array(row) for row in ([1, 0], [1], [1], [0])]
        labels = {"train": np.array([1, 0, 1]), "val": np.array([1]), "test": np.array([0])}
        splits = {
            "train": {"subjects": ["a", "z"], "n_windows": 3, "class_counts": {"0": 1, "1": 2}},
            "val": {"subjects": ["v"], "n_windows": 1, "class_counts": {"1": 1}},
            "test": {"subjects": ["t"], "n_windows": 1, "class_counts": {"0": 1}},
        }
        results = bind_records(paths, expected, labels, splits, ["negative", "positive"], False)
        self.assertEqual([row.patient for row in results], ["z", "a", "v", "t"])
        self.assertEqual([row.offset for row in results], [0, 2, 0, 0])
        labels["train"] = np.array([0, 1, 1])
        with self.assertRaisesRegex(ValueError, "label sequence mismatch"):
            bind_records(paths, expected, labels, splits, ["negative", "positive"], False)

    def test_tuep_caps_are_deterministic_and_patient_wide(self):
        labels = np.zeros(120, dtype=np.int64)
        records = [CacheRecord(Path(f"one_s{i:03d}_t001.edf"), "train", labels, 0)
                   for i in reversed(range(8))]
        records.append(CacheRecord(Path("two_s001_t001.edf"), "test", labels, 0))
        selections = selected_rows(records, capped=True)
        self.assertEqual(sum(len(selections[i]) for i in range(8)), 300)
        self.assertTrue(all(len(index) <= 60 for index in selections.values()))
        self.assertEqual(selections[7][0], 0)
        self.assertEqual(selections[0][-1], 119)
        self.assertEqual(len(selections[8]), 60)

    def test_vEpiSet_epoch_recovers_patient_and_validates_folder_label(self):
        epoch = Path("Temporal-IED/DA010AB_2000_4000_500__3.npy")
        self.assertEqual(vepiset_epoch(epoch), ("DA010AB", 2000, 4000, 1))
        with self.assertRaisesRegex(ValueError, "folder and epoch label disagree"):
            vepiset_epoch(Path("Non-IED") / epoch.name)

    def test_signal_flags_distinguish_flat_from_clipped(self):
        waveform = np.array([[0, 0, 0, 0, 0], [0, 2, 2, 2, 1], [-2, -1, 0, 1, 2]])
        np.testing.assert_array_equal(flag_window(waveform), [1, 2, 0])

    def test_vepiset_bipolar_scale_is_in_microvolts(self):
        native = np.array([[25e-6, -20e-6], [5e-6, -40e-6]])
        pairs = np.array([[0, 1], [1, 0]])
        np.testing.assert_allclose(vepiset_bipolar_uv(native, pairs), [[20, 20], [-20, -20]])


if __name__ == "__main__":
    unittest.main()
