"""Fit every arm on the heldout base scores, then apply the fitted maps across cohorts.

    own   NAME HELDOUT MINE --seed S --arm A   fit one arm: own validation and strict out-of-fold
    cross NAME HELDOUT MINE TARGET_COLUMNS...  apply the own-validation maps to the other cohort

HELDOUT is the read-only heldout output folder of the source cohort. MINE holds
columns-{train,val}.npz from sb_columns.py and receives every new file.
Coupling arms are checked against the heldout files before anything else is written.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from sb_columns import INVARIANT
from sb_fit import ARMS, PARITY, RIDGE, Head, columns, cross_fit, fit_head, require

SEEDS = (0, 1, 2)
SHARED = dict(tuev=(5, 2, 1), iiic=(0, 2, 3))
SAME_MACHINE = dict(gap=0., flips=0)
OTHER_MACHINE = dict(gap=1.e-5, flips=0)


def save_json(path, values):
    with path.open("x") as file:
        json.dump(values, file, allow_nan=False, indent=1)
        file.write("\n")


def save_npz(path, **arrays):
    with path.open("xb") as file:
        np.savez(file, **arrays)


def load(path):
    with np.load(path, allow_pickle=False) as file:
        return dict(file)


def store(heldout, mine, split):
    """Coupling columns from heldout, single-band columns from this folder, same rows."""
    theirs, ours = load(heldout / f"columns-{split}.npz"), load(mine / f"columns-{split}.npz")
    n = len(theirs["y"])
    require(np.array_equal(ours["rows"], np.arange(n)) and ours["band"].shape == (n, 120), "row order")
    # Both files were measured from the same stored windows with the same Couplet code.
    for k in ("real", "perm"):
        require(np.allclose(ours[k], theirs[k], rtol=0, atol=2.e-4, equal_nan=True), f"{k} columns differ")
    require(np.array_equal(ours["mark"][:, 3], theirs["zero"]), "zero windows differ")
    return dict(real=theirs["real"], perm=theirs["perm"], band=ours["band"], inv=ours["band"][:, INVARIANT],
                y=theirs["y"], unit=theirs["unit"], zero=theirs["zero"])


def compare(ours, theirs, limit, what):
    gap = float(np.abs(ours.astype("f8") - theirs.astype("f8")).max())
    flips = int((ours.argmax(1) != theirs.argmax(1)).sum())
    require(gap <= limit["gap"] and flips <= limit["flips"], f"{what}: gap {gap}, {flips} changed rows")
    return dict(gap=gap, flips=flips, rows=len(ours), identical=bool(np.array_equal(ours, theirs)))


def own(name, heldout, mine, seed, arm, limit):
    f = load(heldout / "folds.npz")
    raw = load(heldout / f"oof-seed{seed}.npz")
    train, val = store(heldout, mine, "train"), store(heldout, mine, "val")
    y = f["y"]
    require(np.array_equal(raw["y"], y) and np.array_equal(train["y"], y) and int(raw["seed"]) == seed
            and np.array_equal(val["y"], raw["val_y"])
            and all(np.array_equal(raw[k], f[k]) for k in ("inner", "outer")), "score/column mismatch")
    wave = f["wave"] if "wave" in f else f["component"]
    x = columns(train, arm)
    head, log = fit_head(x, raw["logits"], y, wave, np.arange(len(y)), f["outer"])
    pred = dict(val=head.apply(columns(val, arm), raw["val"]))
    pred["strict"], strict_log = cross_fit(x, raw["logits"], f)
    audit = dict(name=name, seed=seed, arm=arm, width=x.shape[1], grid=RIDGE, val=log, strict=strict_log)
    if arm in PARITY:
        theirs = load(heldout / f"pred-seed{seed}.npz")
        audit["parity"] = dict(val=compare(pred["val"], theirs[f"oof_{arm}"], limit, "own validation"),
                               strict=compare(pred["strict"], theirs[f"strict_{arm}"], limit, "strict"))
    else:
        for other in PARITY:
            require((mine / f"fit-{other}-seed{seed}.json").exists(), "check the coupling arms first")
    save_npz(mine / f"pred-{arm}-seed{seed}.npz", **pred)
    save_npz(mine / f"head-{arm}-seed{seed}.npz", **head.state())
    save_json(mine / f"fit-{arm}-seed{seed}.json", audit)
    print(name, seed, arm, "ridge", log["ridge"], "scale", log["scale"], audit.get("parity"), flush=True)


def patients(target, parts, table, cache):
    """Target patient of every scored row, as in heldout/cross.py."""
    groups = []
    for split, p in zip(("train", "val"), parts):
        patient = np.load(table / f"{split}_patient.npy", allow_pickle=False).reshape(-1)
        rows = p["rows"]
        if target == "iiic":
            require(len(np.unique(patient)) == dict(train=862, val=545)[split], "wrong IIIC patient table")
            rows = np.load(cache / f"{split}_rows.npy")[rows]
            require(rows.min() >= 0 and rows.max() < len(patient), "wrong IIIC source rows")
        groups.append(patient[rows])
    require(not np.intersect1d(*groups).size, "target patient overlap")
    group = np.unique(np.concatenate(groups), return_inverse=True)[1].reshape(-1)
    require(int(group.max()) + 1 == dict(tuev=254, iiic=859)[target], "target patient count")
    return group


def cross(name, heldout, mine, files, table, cache):
    """Target class scores are the full base's three shared columns plus each fitted map."""
    target = "tuev" if name == "iiic" else "iiic"
    parts = [load(p) for p in files]
    require(len(np.concatenate([p["y3"] for p in parts])) == dict(tuev=71164, iiic=42751)[target], "target size")
    group = patients(target, parts, table, cache)
    require(all(str(p["cohort"]) == name for p in parts), "target columns need the source band limit")
    t = {k: np.concatenate([p[k] for p in parts]) for k in ("band", "real", "perm", "y3", "mark")}
    t["inv"] = t["band"][:, INVARIANT]
    theirs = load(heldout / "cross-oof.npz")
    require(all(v.shape == (len(t["y3"]), 3) for v in theirs.values()), "target rows")
    out, audit = {}, {}
    pick = list(SHARED[name])
    for seed in SEEDS:
        base = theirs[f"off{seed}"]
        out[f"off{seed}"] = base
        for arm in (*PARITY, *[a for a in ARMS if a not in PARITY]):
            head = Head.restore(load(mine / f"head-{arm}-seed{seed}.npz"))
            extra = head.apply(columns(t, arm), np.zeros((len(base), head.weight.shape[0]), "f4"))
            z = base + extra[:, pick]
            if arm in PARITY:
                # The heldout model measured these columns on a GPU inside the network.
                ref = theirs[f"{arm}{seed}"]
                gap = float(np.abs(z - ref).max())
                k = [kappa3(t["y3"], v.argmax(1)) for v in (z, ref)]
                require(gap < .02 and abs(k[0] - k[1]) < .001, f"{arm}{seed}: gap {gap}, kappa {k}")
                audit[f"{arm}{seed}"] = dict(gap=gap, kappa=k, flips=int((z.argmax(1) != ref.argmax(1)).sum()))
            out[f"{arm}{seed}"] = z.astype("f4")
    save_npz(mine / f"cross-{name}-{target}.npz", y=t["y3"], mark=t["mark"], group=group, **out)
    save_json(mine / f"cross-{name}-{target}.json", audit)
    print(name, "->", target, audit, flush=True)


def kappa3(y, pred):
    c = np.zeros((3, 3))
    np.add.at(c, (y, pred), 1.)
    total = c.sum()
    po, pe = np.trace(c) / total, (c.sum(0) * c.sum(1)).sum() / total ** 2
    return float((po - pe) / (1 - pe))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("own", "cross"))
    ap.add_argument("name", choices=SHARED)
    ap.add_argument("heldout", type=Path)
    ap.add_argument("mine", type=Path)
    ap.add_argument("targets", type=Path, nargs="*", help="target columns, training then validation")
    ap.add_argument("--patients", type=Path, help="target {split}_patient.npy")
    ap.add_argument("--iiic-cache", type=Path, help="L14 IIIC folder with {split}_rows.npy")
    ap.add_argument("--seed", type=int, choices=SEEDS)
    ap.add_argument("--arm", choices=tuple(ARMS))
    ap.add_argument("--other-machine", action="store_true",
                    help="heldout fitted elsewhere: allow 1e-5 with identical decisions")
    args = ap.parse_args()
    if args.stage == "own":
        own(args.name, args.heldout, args.mine, args.seed, args.arm,
            OTHER_MACHINE if args.other_machine else SAME_MACHINE)
    else:
        require(len(args.targets) == 2, "need training and validation target columns")
        cross(args.name, args.heldout, args.mine, args.targets, args.patients, args.iiic_cache)
