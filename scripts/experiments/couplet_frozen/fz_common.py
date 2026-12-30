"""Paths, cohorts and patient folds of couplet-frozen-20261231/plan.md. Train/validation/development rows only."""
from pathlib import Path

import numpy as np

ROOT = Path("/scratch/zz5070")
HERE = ROOT / "CFM4EEG-frozen-20261231"
ATLAS = ROOT / "CFM4EEG-cfc-atlas-20261221"
PROCESSED = ROOT / "CFM4EEG-rebuild-20261021/data/processed"
COHORTS = ROOT / "CFM4EEG-cohorts-20261221"
SHARED = HERE / "shared"                      # sb_columns.py, sb_fit.py, couplet.py: verified copies
# leads, samples, Couplet band-limit entry, classes, stored strength of the E readout per encoder
SPEC = dict(tuev=(16, 1000, "tuev", 6, dict(cbramod=1e-4, labram=1e-4)),
            iiic=(16, 2000, "iiic", 6, dict(cbramod=1e-3, labram=1e-3)),
            hmc=(4, 6000, "hmc", 5, dict(cbramod=1e-2, labram=1e-2)),
            sleepedf=(2, 6000, "tuev", 5, dict(cbramod=1e-2, labram=1e-3)))   # couplet.py has no Sleep-EDF entry; 45 Hz as TUEV
ENCODERS = ("cbramod", "labram")
SEEDS = (0, 1, 2)
ARMS = ("E", "M", "Minv", "real", "perm", "Minv+real", "Minv+perm")
SPLITS = ("train", "val")                     # the only parts of TUEV and IIIC that are ever opened


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def folds(groups, seed, keep=None):
    """outer 0-4 and inner 0-3 per row. A patient has one position in a seeded order."""
    people = np.unique(groups if keep is None else groups[keep])
    place = np.full(int(groups.max()) + 1, -1)
    place[people] = np.random.default_rng(seed).permutation(len(people))
    position = place[groups]
    return position % 5, np.where(position < 0, -1, position // 5 % 4)
