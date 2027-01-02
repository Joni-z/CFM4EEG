"""Frozen development split metadata. Run without arguments to print the work list, with no data access."""
import json

DATA = {"tuev": "data/processed/tuev", "iiic": "alignment-20261231/data/processed/iiic"}
FOLDS = {"tuev": "heldout-20261231/tuev", "iiic": "heldout-20261231/iiic-patient"}
PATIENT = {"tuev": "cross-20261230/tuev", "iiic": "iiic-patients-20261231"}
OTHER = {"tuev": "iiic", "iiic": "tuev"}
SHARED = {"tuev": (5, 2, 1), "iiic": (0, 2, 3)}
KEY = {"tuev": 1, "iiic": 2}
LENGTH = {"tuev": 1000, "iiic": 2000}
SIZES = {"tuev": (68445, 15487), "iiic": (73637, 15778)}
PEOPLE = {"tuev": (232, 58), "iiic": (862, 545)}
TARGET = {"tuev": (71164, 254), "iiic": (42751, 859)}
HELD = {"tuev": (18370, 16759, 16578, 16738), "iiic": (18396, 18354, 18475, 18412)}
REMOVED = {"tuev": (0, 0, 0, 0), "iiic": (608, 641, 604, 586)}
DIGEST = {"tuev": "e8e08f7ab19dab4ddc268684cfdbdd50df6f58e66f92cb64ebfc8200e6460f31",
          "iiic": "940d121415842436bfb67a1a5cd169c0f1316ab6e9926aa4ed67bc18ff3b9a36"}
ARMS = tuple(mode + suffix for suffix in ("", "25") for mode in ("real", "perm", "amp"))
SEEDS = (0, 1, 2)
BATCH = 64


def groups(stage):
    sets = {1: (("tuev", False),), 2: (("tuev", True), ("iiic", False), ("iiic", True))}
    for source, extra in sets[stage]:
        for fold in range(4):
            yield [dict(source=source, fold=fold, seed=s, arm=a, stage=stage,
                        filename=f"{source}-f{fold}-s{s}-{a}.npz")
                   for a in (ARMS[3:] if extra else ARMS[:3]) for s in SEEDS]


def jobs():
    for stage in (1, 2):
        for group in groups(stage):
            yield from group


if __name__ == "__main__":
    print(json.dumps(list(jobs()), indent=1))
