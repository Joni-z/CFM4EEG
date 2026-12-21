import numpy as np
import torch

from scripts.experiments import cfc_atlas_classes as cls, cfc_atlas_encoders as enc, cfc_atlas_general as gen, cfc_atlas_report as rep


def test_ridge_reads_a_linear_map_and_not_noise():
    r = torch.Generator().manual_seed(0)
    x, v = torch.randn(4000, 8, generator=r, dtype=torch.float64), torch.randn(2000, 8, generator=r, dtype=torch.float64)
    w = torch.randn(8, 1, generator=r, dtype=torch.float64)
    y, t = (torch.cat([u @ w, torch.randn(len(u), 1, generator=r, dtype=torch.float64)], 1) for u in (x, v))
    score = enc.ridge(x, y, v, t, (1e-6,))[1e-6]
    assert score[0] > .999 and abs(score[1]) < .02


def test_every_arm_has_a_permuted_twin_of_equal_width():
    names = {k: [c.split("|") for c in v] for k, v in gen.probe.af.names().items()}
    names["spectrum"] = [["F", str(i)] for i in range(96)]

    def width(blocks):
        return sum(sum(rule(c) for c in names[k]) for k, rule in blocks)
    for gamma in (True, False):
        arms = gen.arms(gamma)
        for a in arms:
            if a.endswith("|real"):
                assert width(arms[a]) == width(arms[a[:-4] + "perm"])
        assert width(arms["M|four|real"]) - width(arms["M"]) == (144 if gamma else 78)  # PPC keeps four of six


def test_shared_classes_name_the_same_patterns():
    for d, code in gen.SHARED.items():
        order = [cls.CLASSES[d][j] for j, _ in sorted(code.items(), key=lambda v: v[1])]
        assert order == dict(tuev=["BCKG", "PLED", "GPED"], iiic=["Other", "LPD", "GPD"])[d]


def test_class_terms_average_to_the_gain():
    r = np.random.default_rng(0)
    split = rep.Split(r.integers(3, size=900), np.repeat(np.arange(30), 30), "patient")
    delta = r.normal(size=900)
    parts = cls.by_class(split, delta)
    assert np.isclose(np.mean([p["value"] for p in parts]), split.gain(delta)["value"])
