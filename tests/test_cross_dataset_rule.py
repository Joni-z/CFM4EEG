"""The verdict of scripts/experiments/cross_dataset.py follows couplet-window-20261231/plan.md."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

path = Path(__file__).parents[1] / "scripts/experiments/cross_dataset.py"
spec = importlib.util.spec_from_file_location("cross_dataset", path)
cross = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cross)


def own(tuev=0., iiic=0.):
    return {d: {"off": .6, "real": .6 + v, "perm": .6} for d, v in (("tuev", tuev), ("iiic", iiic))}


@pytest.mark.parametrize("gain,equal,kappas,passed", [
    (True, True, own(), True),
    (True, True, own(-.0099, .02), True),
    (True, True, own(-.011), False),
    (True, True, own(.05, -.011), False),
    (True, False, own(), False),
    (False, True, own(), False),
])
def test_window_rule_needs_all_three(gain, equal, kappas, passed):
    got = cross.judge_window(dict(passed=gain, equal_clusters_passed=equal), kappas)
    assert got["passed"] is passed


def cohort(tmp_path, monkeypatch, right):
    """Six patients with ten windows per class. right[arm] = correct windows out of ten in each class."""
    y = np.tile(np.repeat(np.arange(3), 10), 6)
    g = np.repeat(np.arange(6), 30)
    (tmp_path / "tuev").mkdir()
    np.save(tmp_path / "tuev" / "train_patient.npy", g)
    np.save(tmp_path / "tuev" / "val_patient.npy", g[:0])
    rows = dict(train=np.arange(len(y)), val=np.arange(0))
    monkeypatch.setattr(cross, "shared", lambda folder, name: (rows, y))
    z = {}
    for arm, n in right.items():
        for s in (0, 1, 2):
            p = np.where(np.arange(len(y)) % 10 < n, y, (y + 1) % 3)
            z[f"{arm}{s}"] = np.eye(3)[p]
    np.savez(tmp_path / "logits-iiic-tuev.npz", **z)
    return cross.direction(dict(tuev=tmp_path), tmp_path, "iiic", "tuev", (0, 1, 2))


def test_direction_passes_on_a_clear_gain(tmp_path, monkeypatch):
    got = cohort(tmp_path, monkeypatch, dict(off=6, perm=6, real=8))
    assert got["passed"] and got["equal_clusters_passed"]
    pair = got["pairs"]["real-perm"]
    assert pair["mean"] == pytest.approx(.3) and pair["equal_clusters"] == pytest.approx(.3)
    assert pair["equal_patients_overall"] == pytest.approx(.3)
    assert pair["equal_clusters_without_best"] == pytest.approx([.3] * 5)  # every patient gains the same


def test_direction_fails_without_a_gain_over_the_control(tmp_path, monkeypatch):
    got = cohort(tmp_path, monkeypatch, dict(off=6, perm=8, real=8))
    assert not got["passed"] and not got["equal_clusters_passed"]


def test_checkpoint_origin():
    def state(dataset, signature):
        return dict(config=dict(dataset=dataset), model={} if signature is None else {"couplet._extra_state": signature})
    cross.check_origin(state("iiic", ("iiic", 2000, "real")), "iiic", "real")
    cross.check_origin(state("tuev", None), "tuev", "off")
    for bad, arm in ((state("iiic", ("iiic", 2000, "perm")), "real"), (state("iiic", ("tuev", 1000, "real")), "real"),
                     (state("tuev", None), "off"), (state("iiic", None), "real"), (state("iiic", ("iiic", 2000, "real")), "off")):
        with pytest.raises(ValueError):
            cross.check_origin(bad, "iiic", arm)
