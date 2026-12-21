import numpy as np
import torch

from scripts.experiments import cfc_atlas_geometry as geo, cfc_atlas_report as rep


def test_shares_separate_class_from_patient():
    rng = np.random.default_rng(0)
    patient = np.repeat(np.arange(20), 200)
    y = np.tile(np.arange(2), 2000)
    x = np.stack([y + .5 * rng.normal(size=4000), rng.normal(size=20)[patient] * 2 + rng.normal(size=4000),
                  rng.normal(size=4000)], 1)
    s = geo.shares(x, patient, y)
    assert s["cls_unique"][0] > .5 and s["patient_unique"][0] < .02
    assert s["patient_unique"][1] > .5 and s["cls_unique"][1] < .01
    assert max(s["cls_unique"][2], s["patient_unique"][2]) < .02
    # one class per patient: the class cannot be separated from the patient
    assert geo.shares(x, patient, patient % 2)["cls_unique"].max() < 1e-8


def test_halves_find_stable_patients():
    rng = np.random.default_rng(1)
    patient, y = np.repeat(np.arange(30), 100), np.tile(np.arange(2), 1500)
    x = np.stack([rng.normal(size=30)[patient] + rng.normal(size=3000), rng.normal(size=3000)], 1)
    r, cells = geo.halves(x, patient, y)
    assert cells == 60 and r[0] > .8 and abs(r[1]) < .4


def test_residual_neighbors_and_clusters():
    gen = torch.Generator().manual_seed(0)
    y = torch.arange(3000) % 3
    base = torch.randn(3000, 5, generator=gen, dtype=torch.float64)
    target = base @ torch.randn(5, 4, generator=gen, dtype=torch.float64)
    target[:, 0] += 3 * y
    split = {"train": slice(0, 2000), "val": slice(2000, 3000)}
    x, share = geo.residual({s: base[v] for s, v in split.items()}, {s: target[v] for s, v in split.items()})
    assert share[1:].min() > .99
    z = geo.neighbors(x["train"][:, :1], y[:2000], x["val"][:, :1], 3)
    assert (z.argmax(1) == y[2000:].numpy()).mean() > .99
    own = geo.kmeans(x["train"][:, :1], x["val"][:, :1], 0, k=3)
    assert geo.adjusted_mutual_info_score(y[2000:], own) > .5


def test_direction_removes_the_hub_at_the_origin():
    gen = torch.Generator().manual_seed(1)
    y = torch.arange(4000) % 2
    x = torch.randn(4000, 144, generator=gen)
    x[:, 0] += 2 * (2 * y - 1)
    x[:100] = 1e-3 * torch.ones(144)
    hub = geo.neighbors(x[:3000], y[:3000], x[3000:], 2)
    fixed = geo.neighbors(geo.unit(x[:3000]), y[:3000], geo.unit(x[3000:]), 2)
    truth = y[3000:].numpy()
    assert (fixed.argmax(1) == truth).mean() > .9 and (hub.argmax(1) == truth).mean() < .6


def test_small_sample_interval_matches_the_matrix_form_and_covers():
    rng = np.random.default_rng(0)
    count = np.stack([rng.integers(5, 60, 20), np.r_[40, 15, np.zeros(18, int)]], 1)
    g = np.concatenate([np.full(c, i) for i, row in enumerate(count) for c in row])
    y = np.concatenate([np.full(c, j) for row in count for j, c in enumerate(row)])
    split = rep.Split(y, g, "patient")
    factor, dof = split.small_sample()
    for j in range(2):
        p = count[count[:, j] > 0, j] / count[:, j].sum()
        c = np.eye(len(p)) - np.outer(np.ones(len(p)), p)
        a = c.T @ np.diag(p ** 2) @ c
        assert np.allclose([factor[j], dof[j]], [(p ** 2).sum() / np.trace(a), np.trace(a) ** 2 / np.trace(a @ a)])
    false = [split.gain(rng.normal(size=20)[g] + rng.normal(size=len(y)))["p"] < .05 for _ in range(400)]
    assert np.mean(false) < .09
    assert split.gain(1 + rng.normal(size=len(y)) * .1)["p"] < .01
