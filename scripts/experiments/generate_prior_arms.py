"""Generate the 13 fixed arms, plus four late arms once a dataset's rankings are frozen."""
import argparse
import copy
from pathlib import Path

import yaml

from paclock_bench.data.priors import FAMILIES


ROOT = Path(__file__).resolve().parents[2]
DATASETS = ("tuev", "isruc", "iiic", "tusz")
DEFAULT_FEATURE_ROOT = "/scratch/zz5070/CFM4EEG-priors-20261209/features"


def arm_configs(dataset, feature_root, best=None, worst=None):
    if (best is None) != (worst is None) or (best is not None and best == worst):
        raise ValueError("Specify both distinct best and worst families, or omit both")
    template = yaml.safe_load((ROOT / f"configs/model/{dataset}-prior-tiny.yaml").read_text())
    yield template
    for placement, families in (("early", FAMILIES), ("late", (best, worst) if best else ())):
        for family in families:
            for shuffle in (False, True):
                cfg = copy.deepcopy(template)
                pairing = "shuffled" if shuffle else "real"
                cfg["name"] = f"{dataset}-prior-{placement}-{family}-{pairing}"
                cfg["model_kwargs"]["prior_injection"] = placement
                cfg["prior_features"] = dict(root=str(feature_root), family=family, shuffle=shuffle)
                yield cfg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True, choices=DATASETS)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--feature-root", default=DEFAULT_FEATURE_ROOT)
    parser.add_argument("--best", choices=FAMILIES)
    parser.add_argument("--worst", choices=FAMILIES)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for config in arm_configs(args.dataset, args.feature_root, args.best, args.worst):
        path = args.out / (config["name"] + ".yaml")
        content = yaml.safe_dump(config, sort_keys=False)
        if path.exists():
            if path.read_text() != content:
                raise FileExistsError(f"Different arm already exists: {path}")
        else:
            path.write_text(content)
        print(path)


if __name__ == "__main__":
    main()
