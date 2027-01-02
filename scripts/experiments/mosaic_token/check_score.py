"""Exercise all jobs with synthetic labels, synthetic predictions and no waveform files."""
import json
from unittest import TestCase

import numpy as np

import protocol as p
import score
from data import code_id
from check_pipeline import Fixture


class ScoreSuite(Fixture, TestCase):
    def test_stage_gate_never_pools_across_cells(self):
        # In-cohort real only beats perm. Transfer real only beats amp.
        for group in p.groups(1):
            for job in group:
                a, b = self.tables["tuev"], self.tables["iiic"]
                rows = a.split(job["fold"])[1]
                own = np.eye(6)[(a.y[rows] + int(job["arm"] == "perm")) % 6]
                cross = np.eye(3)[(b.target_y + int(job["arm"] == "amp")) % 3]
                np.savez(self.root / job["filename"], **job, rows=rows, target_rows=b.shared, code=code_id(),
                         data=a.fingerprint + b.fingerprint, oof=own, cross=cross)
        (self.root / "stage1.json").write_text('{"proceed":true}')
        gate = score.screening(self.root, self.tables)
        self.assertFalse(gate["proceed"])
        with self.assertRaisesRegex(ValueError, "did not trigger"):
            score.require_trigger(self.root, self.tables)
        # A pass in just the transfer cell is sufficient.
        for group in p.groups(1):
            for job in group:
                if job["arm"] == "perm":
                    path = self.root / job["filename"]
                    with np.load(path) as z:
                        result = dict(z)
                    result["cross"] = np.roll(result["cross"], 1, axis=1)
                    np.savez(path, **result)
        gate = score.require_trigger(self.root, self.tables)
        self.assertTrue(gate["cells"]["tuev->iiic"]["trigger"])
        self.assertFalse(gate["cells"]["tuev"]["trigger"])

    def test_complete_and_missing(self):
        with self.assertRaises(FileNotFoundError):
            score.report(self.root, self.tables, 24)
        for job in p.jobs():
            name, fold, arm = job["source"], job["fold"], job["arm"]
            a, b = self.tables[name], self.tables[p.OTHER[name]]
            rows = a.split(fold)[1]
            wrong = int(not arm.startswith("real"))
            own = np.eye(6)[(a.y[rows] + wrong) % 6]
            # One large wrong logit on one fold must lose to three moderate correct probabilities.
            cross = np.eye(3)[(b.target_y + wrong + int(fold == 0)) % 3] * (100 if fold == 0 else 3)
            np.savez(self.root / job["filename"], **job, rows=rows, target_rows=b.shared, code=code_id(),
                     data=a.fingerprint + b.fingerprint, oof=own, cross=cross)
            if job == list(p.groups(1))[-1][-1]:
                first = score.screening(self.root, self.tables, 100)
                self.assertTrue(first["proceed"])
                self.assertEqual(set(first["cells"]), {"tuev", "tuev->iiic"})
                self.assertEqual(list(first["cells"]["tuev"]["arms"]), ["real", "perm", "amp"])
        results = score.report(self.root, self.tables, 100)
        self.assertEqual(len(results), 4)
        json.dumps(results, allow_nan=False)
        for row in results.values():
            self.assertEqual(row["adjusted"], "passed")
            self.assertEqual(row["arms"]["real25"]["mean"], 1)
            self.assertFalse(row["supports_majority"])
        bad = dict(np.load(self.root / job["filename"]))
        bad["rows"] = bad["rows"][::-1]
        with self.assertRaisesRegex(ValueError, "Wrong scoring order"):
            score.check_result(bad, job, self.tables)


class Decision(TestCase):
    def test_fluctuation_and_null(self):
        g = np.repeat(np.arange(40), 30)
        y = np.arange(len(g)) % 3
        const = [y, (y + 1) % 3, (y + 1) % 3, y, y, y]
        pred = np.repeat(np.array(const)[:, None, :], 3, axis=1)
        r = score.summarize(pred, y, g, 3, 100)
        self.assertTrue(r["supports_majority"])
        self.assertEqual(r["adjusted"], "not_confirmed")
        r = score.summarize(pred * 0, y, g, 3, 100)
        self.assertFalse(r["supports_majority"])

    def test_no_trigger_on_null(self):
        pred = np.tile(np.arange(60) % 3, (3, 3, 1))
        result = score.summarize(pred, np.arange(60) % 3, np.repeat(np.arange(10), 6), 3, 100)
        self.assertFalse(result["trigger"])
        from unittest.mock import patch
        with patch.object(score, "screening", return_value={"proceed": False}):
            with self.assertRaisesRegex(ValueError, "did not trigger"):
                score.require_trigger(None, None)

    def test_threshold(self):
        q = dict(mean=.05, by_seed=[.04, .05, .06], ci=[.01, .08])
        self.assertTrue(score.trigger([q, {**q, "by_seed": [0., .08, .07]}]))
        self.assertFalse(score.trigger([q, {**q, "mean": .049999}]))
        self.assertFalse(score.trigger([q, {**q, "ci": [0., .09]}]))
        for change, expected in (({}, "passed"), ({"mean": .049999}, "positive_below_threshold"),
                                 ({"ci": [0., .09]}, "not_confirmed"),
                                 ({"by_seed": [0., .08, .07]}, "not_confirmed")):
            self.assertEqual(score.classify((q, {**q, **change})), expected)
