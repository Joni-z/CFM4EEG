from collections import Counter
import io
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile, ZipInfo

import numpy as np

from scripts.experiments import cfc_atlas_cohorts as common
from scripts.experiments import cfc_atlas_cohorts_state as state


class StateCohortTests(unittest.TestCase):
    def test_dod_uses_best_scorer_even_if_tie_vote_is_a_singleton(self):
        votes = np.array([
            [-1, 3, 3, 3, 0, 0, 0, 1, -1],
            [-1, 3, 3, 3, 1, 1, 1, 1, -1],
            [-1, 2, 2, 2, 3, 3, 3, 2, -1],
            [-1, 2, 2, 2, 3, 3, 3, 2, -1],
            [-1, 3, 3, 3, 3, 3, 3, 3, -1],
        ])
        epochs, labels = state.dod_consensus(votes)
        self.assertEqual(epochs.tolist(), [1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(labels.tolist(), [3] * 7)
        self.assertEqual(state.dod_consensus(votes, lights_off=2, lights_on=4)[0].tolist(), [2, 3])

    def test_dod_rebases_cropped_signals_with_the_individual_scorers(self):
        votes = np.tile([-1, -1, 0, 1, 2, 3, -1], (5, 1))
        self.assertEqual(state.dod_record_epochs(votes, 7)[0].tolist(), [2, 3, 4, 5])
        self.assertEqual(state.dod_record_epochs(votes, 4)[0].tolist(), [0, 1, 2, 3])
        starts, labels = state.dod_record_epochs(votes, 4, lights_off=3, lights_on=5)
        self.assertEqual(starts.tolist(), [1, 2])
        self.assertEqual(labels.tolist(), [1, 2])
        self.assertEqual(state.dod_record_epochs(votes, 2, lights_off=3, lights_on=5)[0].tolist(), [0, 1])
        with self.assertRaises(ValueError):
            state.dod_record_epochs(votes, 6)

    def test_dod_embedded_labels_identify_an_extra_release_crop(self):
        votes = np.tile([0, 0, 2, 3, 4, 2, 1], (5, 1))
        epochs, labels = state.dod_record_epochs(votes, 3, embedded=[3, 4, 2])
        self.assertEqual(epochs.tolist(), [0, 1, 2])
        self.assertEqual(labels.tolist(), [3, 4, 2])
        with self.assertRaises(ValueError):
            state.dod_embedded_origin(votes, [0], 1)

    def test_cap_parses_headers_with_or_without_position_and_rolls_at_midnight(self):
        lines = [
            "Sleep Stage\tPosition\tTime [hh:mm:ss]\tEvent\tDuration[s]\tLocation",
            "S2\tLeft\t23:59:59\tMCAP-A1\t2\tEEG",
            "S2\tLeft\t00:00:03\tMCAP-A2\t2\tEEG",
            "S2\tLeft\t00:01:07\tMCAP-A3\t2\tEEG",
            "S2\tLeft\t00:01:07\tMCAP-A3\t2\tEEG",
        ]
        alternative = ["\t".join(row.split("\t")[:1] + row.split("\t")[2:]).replace("Duration[s]", "Duration [s]")
                       for row in lines]
        for rows in (lines, alternative):
            phases = state.cap_events(rows, state.clock_seconds("23.59.50"), 120)
            self.assertEqual(phases, [(9, 11, 0), (13, 15, 1), (77, 79, 2)])
            starts, labels = state.cap_windows(phases, 120)
            self.assertEqual(starts.tolist(), [74])
            self.assertEqual(labels.tolist(), [2])

    def test_cap_preserves_edge_touch_and_spreads_per_class_cap(self):
        starts, labels = state.cap_windows([(10, 12, 0), (15, 17, 1), (35, 37, 0), (60, 62, 0)], 90, limit=2)
        self.assertEqual(starts.tolist(), [7, 12, 57])
        self.assertEqual(labels.tolist(), [0, 1, 0])

    def test_cap_samples_by_elapsed_time_when_phases_cluster(self):
        selected = state.evenly_spaced_starts([0, 1, 2, 3, 50, 100], 3)
        np.testing.assert_array_equal(selected, [0, 50, 100])

    def test_safe_dod_zips_reject_links_and_traversal(self):
        buffer = io.BytesIO()
        with ZipFile(buffer, "w") as z:
            z.writestr("../escape", b"bad")
            link = ZipInfo("a/link")
            link.create_system = 3
            link.external_attr = (stat.S_IFLNK | 0o777) << 16
            z.writestr(link, b"/etc/passwd")
            z.writestr("a/good", b"okay")
        with TemporaryDirectory() as tmp, ZipFile(buffer) as z:
            for value in ("../escape", "a/link"):
                with self.assertRaises(ValueError):
                    state.checked_zip_member(z, z.getinfo(value), Path(tmp), 20)
            with state.checked_zip_member(z, z.getinfo("a/good"), Path(tmp), 20) as member:
                self.assertEqual(member.read(), b"okay")

    def test_dod_archive_ignores_appledouble_sidecars(self):
        buffer = io.BytesIO()
        patient = "01234567-0123-0123-0123-012345670123"
        with ZipFile(buffer, "w") as archive:
            archive.writestr(f"dodh/{patient}.h5", b"hdf5")
            archive.writestr(f"__MACOSX/dodh/._{patient}.h5", b"metadata")
        with ZipFile(buffer) as archive:
            self.assertEqual(list(state.dod_archive_members(archive, "dodh")), [patient])

    def test_heldout_collect_never_runs_native_qa(self):
        data = np.zeros((2, 10 * 250))
        rec = common.Recording(Path("private"), "private", "private", "cohort")
        plan = state.WindowPlan(rec, data, 250, np.array([0., 3.]), np.array([0, 1]), {})
        with patch.object(common, "native_flags", side_effect=AssertionError("held-out waveform QA")):
            rows, labels, flags = state.collect(plan, 8, True, 50, Counter())
        self.assertEqual(rows.shape, (1, 2, 1600))
        self.assertEqual(rows.dtype, np.float32)
        self.assertEqual(labels.tolist(), [0])
        self.assertEqual(flags.tolist(), [[255, 255]])

    def test_seizeit_background_protects_unknown_seizures_and_record_boundaries(self):
        events = [
            {"onset": "2000.001", "duration": "20.011", "eventType": "sz_foc_a"},
            {"onset": "3900", "duration": "100", "eventType": "sz_uo"},
        ]
        focal, background, any_seizure = state.seizure_and_background(events, 5500)
        np.testing.assert_allclose(focal, [2000.005, 2010.005])
        self.assertTrue(any_seizure)
        self.assertEqual((background.min(), background.max()), (600, 4890))
        self.assertTrue(np.all((background + 10 <= 1400.001) | (background >= 2620.012)))
        self.assertTrue(np.all((background + 10 <= 3300) | (background >= 4600)))

    def test_seizeit_fixed_seed_and_at_most_one_nonseizure_recording(self):
        def record(path, duration, events):
            return state.SeizeRecording(path, "p1", "s1", 10, "hash", {"RecordingDuration": duration}, events)

        recs = [
            record("focal", 1200, ({"onset": "600", "duration": "20", "eventType": "sz_foc_a"},)),
            record("short", 1600, ()),
            record("long", 1700, ()),
        ]
        planned = state.plan_seize(recs, np.random.default_rng(42))
        self.assertEqual([r.relpath for r, _, _ in planned], ["focal", "long"])
        self.assertEqual(np.bincount(np.concatenate([y for _, _, y in planned])).tolist(), [6, 2])
        same = state.plan_seize(recs, np.random.default_rng(42))
        np.testing.assert_array_equal(same[1][1], planned[1][1])

    def test_seizeit_point_seizures_guard_background(self):
        point = {"onset": "1500", "duration": "0", "eventType": "sz_foc_ia"}
        focal, background, any_seizure = state.seizure_and_background([point], 3000)
        self.assertFalse(len(focal))
        self.assertTrue(any_seizure)
        self.assertTrue(np.all((background + 10 <= 900) | (background >= 2100)))

    def test_seizeit_excluded_montage_additions_use_the_same_focal_rule(self):
        seizure = {"onset": "600", "duration": "21", "eventType": "sz_foc_a"}
        records = [
            state.SeizeRecording("left", "p1", "s", 100, "hash",
                                 {"EEGMontage": "left", "RecordingDuration": 2400}, (seizure,)),
            state.SeizeRecording("bilateral1", "p1", "s", 100, "hash",
                                 {"EEGMontage": "generalized", "RecordingDuration": 2400}, (seizure,)),
            state.SeizeRecording("bilateral2", "p2", "s", 100, "hash",
                                 {"EEGMontage": "generalized", "RecordingDuration": 2400}, (seizure,)),
        ]
        plan, additions = state.plan_seize_fixed_montage(records)
        self.assertEqual([record.relpath for record, _, _ in plan], ["left"])
        self.assertEqual(additions["additional_patients"], 1)
        self.assertEqual(additions["additional_focal_windows"], 4)


if __name__ == "__main__":
    unittest.main()
