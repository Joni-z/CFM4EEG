import numpy as np
import torch

from scripts.experiments import cfc_atlas_geometry as geo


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
