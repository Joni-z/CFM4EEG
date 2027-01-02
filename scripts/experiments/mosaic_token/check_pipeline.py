"""Temporary development fixtures. The smoke test never calls fit() or an optimizer."""
from pathlib import Path
import tempfile
from unittest import TestCase, mock

import numpy as np
import torch

from data import Tables, Cohort, digest
import protocol as p
import train

torch.set_num_threads(2)


class Fixture:
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.tables = {}
        for name in p.DATA:
            folder, folds, maps = [self.root / m[name] for m in (p.DATA, p.FOLDS, p.PATIENT)]
            for directory in (folder, folds, maps):
                directory.mkdir(parents=True)
            # Even a draw containing copies of a single shared patient has all three labels.
            rest = [c for c in range(6) if c not in p.SHARED[name]]
            y = np.tile([*p.SHARED[name], *rest], 4)
            unit = np.repeat(np.arange(8), 3)
            outer = unit // 2
            for part, labels, patients in (("train", y, unit), ("val", y[:6], unit[:6] + 100)):
                np.save(folder / f"{part}_labels.npy", labels)
                np.save(maps / f"{part}_patient.npy", patients)
            np.savez(folds / "folds.npz", unit=unit, component=unit, outer=outer, y=y)
            np.savez(folds / "removed.npz", **{f"fold{i}": np.array([], int) for i in range(4)})
            shared = np.isin(np.concatenate([y, y[:6]]), p.SHARED[name])
            count = len(np.unique(np.concatenate([unit, unit[:6] + 100])[shared]))
            for mapping, value in ((p.SIZES, (24, 6)), (p.PEOPLE, (8, 2)), (p.TARGET, (15, count)),
                                   (p.HELD, (6,) * 4), (p.REMOVED, (0,) * 4),
                                   (p.DIGEST, digest(folds / "folds.npz"))):
                patch = mock.patch.dict(mapping, {name: value})
                self.addCleanup(patch.stop)
                patch.start()
            self.tables[name] = Tables(self.root, name)


class Synthetic(Fixture, TestCase):
    def test_smoke(self):
        rng = np.random.default_rng(8)
        cache = {}
        for name in p.DATA:
            for part, n in (("train", 24), ("val", 6)):
                x = rng.normal(size=(n, 16, p.LENGTH[name])).astype("f4")
                np.save(self.root / p.DATA[name] / f"{part}_signals.npy", x)
            cache[name] = Cohort(self.tables[name], "cpu")
        a, b = cache["tuev"], cache["iiic"]
        group = next(p.groups(1))
        job = group[4]
        take, held = a.meta.split(job["fold"])
        scale = a.fit(take)
        self.assertNotEqual(len(set(held)), 0)
        self.assertEqual(len(set(take) & set(held)), 0)
        expected = a.single[take].double().mean((0, 1))
        torch.testing.assert_close(scale[0], expected.float())
        # Substitute only the fitting stage: no updates. Check the real forward, score, and atomic output.
        def bypass(net, *unused):
            return net, train.EarlyStop(net.keys)
        with mock.patch.object(train, "fit", side_effect=bypass):
            got = train.run_group(group, a, b, None, None)[4]
            extra = next(p.groups(2))
            adjusted = train.run_group(extra, a, b, scale, b.fit(np.arange(8)))
            self.assertEqual(len(adjusted), 9)
        train.save(job, got, self.root, self.tables)
        with self.assertRaises(FileExistsError):
            train.save(job, got, self.root, self.tables)
        with np.load(self.root / job["filename"]) as z:
            train.check_result(z, job, self.tables)
            self.assertEqual(z["cross"].shape, (15, 3))
        self.assertEqual(train.macro_f1(torch.eye(6), torch.arange(6)), 1.)
        self.assertEqual(train.macro_f1(torch.eye(6), torch.arange(6).roll(1)), 0.)
        self.assertEqual(len({j["filename"] for j in p.jobs()}), 144)

    def test_reject_wrong_patient_map(self):
        np.save(self.root / p.PATIENT["iiic"] / "train_patient.npy", np.arange(24) % 8)
        with self.assertRaisesRegex(ValueError, "Fold patient"):
            Tables(self.root, "iiic")

    def test_duplicate_purge_retains_all_queries(self):
        path = self.root / p.FOLDS["iiic"]
        with np.load(path / "folds.npz") as z:
            tables = dict(z)
        wave = np.arange(24)
        wave[6] = wave[0]
        np.savez(path / "folds.npz", **tables, wave=wave)
        with mock.patch.dict(p.DIGEST, iiic=digest(path / "folds.npz")), \
                mock.patch.dict(p.REMOVED, iiic=(1, 1, 0, 0)):
            with self.assertRaisesRegex(ValueError, "Wrong duplicate"):
                Tables(self.root, "iiic")
            np.savez(path / "removed.npz", fold0=[6], fold1=[0], fold2=np.array([], int), fold3=np.array([], int))
            splits = Tables(self.root, "iiic")
            self.assertNotIn(6, splits.split(0)[0])
            self.assertNotIn(0, splits.split(1)[0])
            np.testing.assert_array_equal(np.concatenate([splits.split(i)[1] for i in range(4)]), np.arange(24))
