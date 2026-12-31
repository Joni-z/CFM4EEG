"""Apply L14's exact scoring routine to the two train-only fits, with no target fitting."""
import argparse
import json
from pathlib import Path
import tempfile

import numpy as np

from .. import cross_dataset as l14
from .folds import SEEDS, digest, require
from .metrics import evaluate
from .score import save_json, save_npz


def destination(name):
    return "tuev" if name == "iiic" else "iiic"


def score(name, out, folders, bases, mode):
    """Supply L14's reader with ephemeral paths and fixed-head validation replay targets."""
    target = destination(name)
    data = json.loads((out / "source.json").read_text())
    result_file = out / f"cross-{mode}.npz"
    require(not result_file.exists(), "already scored")
    with tempfile.TemporaryDirectory(dir=out) as temporary:
        staging = Path(temporary)
        for seed in SEEDS:
            for arm in l14.ARMS:
                folder = staging / "models" / l14.FAMILY["window"]["name"](name, arm) / f"seed{seed}"
                folder.mkdir(parents=True)
                if arm == "off":
                    checkpoint = bases[seed] / "best.pt"
                    fingerprint = data["score"][seed]["full"]["sha256"]
                else:
                    checkpoint = out / "models" / f"seed{seed}" / f"{mode}_{arm}.pt"
                    fingerprint = data["fit"][seed]["fits"][f"{mode}_{arm}"]["sha256"]
                require(fingerprint == digest(checkpoint), "wrong source checkpoint")
                (folder / "best.pt").symlink_to(checkpoint.resolve())
                # The reader calls this field best_val. It is a replay value only.
                expected = data[mode]["runs"][arm][seed]["kappa"]
                save_json(folder / "validation_result.json",
                          dict(best_val=expected, purpose="replay fixed source validation only"))
        require(__debug__, "L14 guards require assertions")
        l14.score(folders, staging, name, family="window")
        path = staging / f"logits-{name}-{target}.npz"
        with np.load(path) as f:
            save_npz(result_file, **dict(f))


def compare(name, out, folders, mapping, joint):
    target = destination(name)
    rows, y = l14.shared(folders[target], target)
    groups, zeros = [], []
    for split, idx in rows.items():
        if target == "tuev":
            g = np.load(mapping / f"{split}_patient.npy")[idx]
            zeros.append(np.zeros(len(idx), bool))
        else:
            source = np.load(folders[target] / f"{split}_rows.npy")[idx]
            patient = np.load(mapping / f"{split}_patient.npy", allow_pickle=False).reshape(-1)
            require(len(np.unique(patient)) == {"train": 862, "val": 545}[split], "wrong IIIC patient table")
            require(source.min() >= 0 and source.max() < len(patient), "wrong IIIC source rows")
            g = patient[source]
            raw = np.load(folders[target] / f"{split}_signals.npy", mmap_mode="r").reshape(-1, 16, 2000)
            zeros.append(np.concatenate([~np.any(raw[idx[i:i+256]], axis=(1, 2))
                                         for i in range(0, len(idx), 256)]))
        groups.append(g)
    require(not np.intersect1d(*groups).size, "target patient overlap")
    group, zero = np.concatenate(groups), np.concatenate(zeros)
    result = {}
    expected = {f"{a}{s}" for a in l14.ARMS for s in SEEDS}
    with np.load(joint) as f:
        require(set(f.files) == expected, "wrong joint archive")
        control = {a: [f[f"{a}{s}"] for s in SEEDS] for a in l14.ARMS}
    joint_record = evaluate(y, group, control, target, primary=False, zero=zero)
    for mode in ("oof", "seen"):
        with np.load(out / f"cross-{mode}.npz") as f:
            require(set(f.files) == expected, "wrong arms")
            z = {a: [f[f"{a}{seed}"] for seed in SEEDS] for a in l14.ARMS}
        for s in SEEDS:
            require(np.array_equal(control["off"][s].argmax(1), z["off"][s].argmax(1)), "joint base replay")
        if mode == "oof":
            z["joint"] = control["real"]
        metrics = evaluate(y, group, z, target, primary=mode == "oof", zero=zero)
        if mode == "oof":
            pair = metrics["pairs"].pop("real-joint")
            metrics["runs"].pop("joint")
            metrics["mean"].pop("joint")
            result["joint_reference"] = dict(source_sha256=digest(joint), metrics=joint_record,
                    contrast=pair, mean=joint_record["mean"]["real"]["kappa"],
                    mean_difference=pair["mean"], real_minus_joint=pair["by_seed"])
        result[mode] = metrics
    require(result["oof"]["runs"]["off"] == result["seen"]["runs"]["off"], "base not shared")
    save_json(out / "cross.json", result)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("oof", "seen", "compare"))
    ap.add_argument("name", choices=l14.LENGTH)
    ap.add_argument("out", type=Path)
    ap.add_argument("tuev", type=Path)
    ap.add_argument("cross", type=Path, help="L14 cache with iiic arrays and tuev patient tables")
    ap.add_argument("--bases", type=Path, nargs=3)
    ap.add_argument("--joint", type=Path)
    ap.add_argument("--iiic-mapping", type=Path)
    args = ap.parse_args()
    folders = dict(tuev=args.tuev, iiic=args.cross / "iiic")
    if args.stage == "compare":
        table = args.cross / "tuev" if args.name == "iiic" else args.iiic_mapping
        require(table is not None, "need target patient map")
        compare(args.name, args.out, folders, table, args.joint)
    else:
        score(args.name, args.out, folders, args.bases, args.stage)
