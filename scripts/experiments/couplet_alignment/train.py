"""Train the new base with every band shifted together or with the bands misaligned (plan.md, second step).

    python scripts/experiments/couplet_alignment/train.py DATASET VERSION --seed S --out DIR
                                                          [--folds DIR --fold F] [--smoke-steps N] [--audit N]

DATASET is tuev or iiic, VERSION joint or misaligned. The recipe is the dataset's base configuration and the
unchanged trainer; the only addition is a shift of the tokens entering the encoder (al_shift). In training every
window draws a new (s, o, pi) at every step from a generator fixed by (seed, step) and separate from the
trainer's generators, so both versions share initial weights, batch order, augmentation and s, and differ in o
alone. In evaluation the validation windows use the first draw of the first step's fixed table (al_shift.table).
--folds/--fold trains on three of the four patient folds of couplet-heldout (TUEV), with its early stopping.
VERSION zero shifts by nothing and none leaves the model untouched; both exist for the tests only.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import torch
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT)]
import al_shift as al                                        # noqa: E402

CONFIG = dict(tuev="configs/couplet/split/tuev-unsplit.yaml", iiic="configs/couplet/base/iiic.yaml")
KEY = dict(tuev=1, iiic=3)                       # the validation arrays in al_shift.table
VERSIONS, FOLDS, TAG = ("joint", "misaligned", "zero", "none"), range(4), 2


def draw(rng, rows, patches, draws):
    """One (s, places, gaps) per window and draw; with al_shift.table's generator it returns that table."""
    s = rng.integers(0, patches, (rows, draws))
    spare = patches - al.BANDS * al.LEAST[patches]
    gaps = al.LEAST[patches] + rng.multinomial(spare, [1 / al.BANDS] * al.BANDS, (rows, draws))
    places = np.concatenate([np.zeros((rows, draws, 1), int), gaps.cumsum(-1)[..., :-1]], -1)
    pi = rng.random((rows, draws, al.BANDS)).argsort(-1)
    return s, np.take_along_axis(places, pi, -1), gaps


def training_offsets(version, seed, step, rows, patches):
    """Shifts of one training step. Both versions read the same s and places."""
    s, places, _ = draw(np.random.default_rng([al.SEED, TAG, seed, step]), rows, patches, 1)
    return al.offsets(version, s[:, 0], places[:, 0], patches)


def digest(*tensors):
    h = hashlib.sha256()
    for t in tensors:
        h.update(np.ascontiguousarray(t.detach().cpu().numpy()).tobytes())
    return h.hexdigest()


class Shifter:
    """Forward pre-hook of the encoder. Holds the step count and the place in the validation array."""

    def __init__(self, version, seed, dataset, val_rows, audit=0):
        assert version in VERSIONS
        self.version, self.seed, self.key, self.val_rows = version, seed, KEY[dataset], val_rows
        self.step = self.row = 0
        self.counting = False                     # inside trainer.evaluate: rows advance with the loader
        self.table = None
        self.audit, self.record = audit, dict(train=[], eval=[])

    def attach(self, model):
        model.encoder.register_forward_pre_hook(self)
        self.record.setdefault("weights", digest(*model.state_dict().values()))
        return model

    def offsets(self, training, rows, patches):
        if self.version == "zero":
            return np.zeros((rows, al.BANDS), int)
        if training:
            return training_offsets(self.version, self.seed, self.step, rows, patches)
        if self.table is None:
            s, places, _ = al.table(self.val_rows, patches, self.key)
            self.table = s[:, 0], places[:, 0]
        if self.row + rows > self.val_rows:
            raise ValueError("more validation windows than the fixed table holds")
        take = slice(self.row, self.row + rows)
        return al.offsets(self.version, self.table[0][take], self.table[1][take], patches)

    def __call__(self, module, args):
        if self.version == "none":
            return None
        tokens = args[0]
        b, _, bands, patches, _ = tokens.shape
        assert bands == al.BANDS
        off = self.offsets(module.training, b, patches)
        kind = "train" if module.training else "eval"
        if len(self.record[kind]) < self.audit:
            self.record[kind].append(dict(step=self.step, row=self.row, tokens=digest(tokens), offsets=off.tolist()))
        if module.training:
            self.step += 1
        elif self.counting:
            self.row += b
        return (al.shift(tokens, off), *args[1:])


def configuration(dataset, version, seed, fold=None, fingerprint=None):
    cfg = yaml.safe_load((ROOT / CONFIG[dataset]).read_text())
    if cfg["dataset"] != dataset or cfg["evaluate_test"] or cfg.get("val_subsample") or cfg.get("accum_steps", 1) != 1:
        raise ValueError("unexpected base recipe")
    cfg.update(name=f"alignment-{dataset}-{version}", seed=seed, alignment=dict(version=version))
    if fold is not None:
        cfg.update(name=f"{cfg['name']}-fold{fold}", patience=7, heldout=dict(fold=fold, sha256=fingerprint))
    return cfg


def fold_tables(folder, dataset):
    """The fold table of couplet-heldout, bound to its summary. No row of this cohort is removed from training."""
    audit = json.loads((folder / "summary.json").read_text())
    if audit["dataset"] != dataset or audit["sha256"] != hashlib.sha256((folder / "folds.npz").read_bytes()).hexdigest():
        raise ValueError("fold table does not match its summary")
    with np.load(folder / "removed.npz", allow_pickle=False) as cut:
        if any(len(cut[k]) for k in cut):
            raise ValueError("this entry does not remove rows")
    with np.load(folder / "folds.npz", allow_pickle=False) as f:
        return dict(f), audit


def restricted(cfg, train, val, closed, info, tables):
    """Training loader over the rows outside the held-out fold, as in couplet-heldout."""
    from torch.utils.data import DataLoader, Subset

    f, audit = tables
    spec = cfg["heldout"]
    if closed is not None or audit["manifest"] != info["input_contract"]["manifest_sha256"]:
        raise ValueError("wrong manifest or open test split")
    if not np.array_equal(train.dataset.labels.reshape(-1), f["y"]):
        raise ValueError("labels out of order")
    take = np.flatnonzero(f["outer"] != spec["fold"])
    sub = Subset(train.dataset, take.tolist())
    loader = DataLoader(sub, batch_size=train.batch_size, shuffle=True, drop_last=train.drop_last,
                        pin_memory=train.pin_memory, num_workers=train.num_workers,
                        persistent_workers=train.persistent_workers)
    info["class_counts"]["train"] = np.bincount(f["y"][take], minlength=6).tolist()
    info["n_samples"]["train"] = len(sub)
    return loader, val, None, info


def run(dataset, version, seed, out, folds=None, fold=None, smoke=0, audit=0):
    from torch.utils.data import SequentialSampler

    from paclock_bench.training import train as trainer

    tables = fold_tables(folds, dataset) if fold is not None else None
    cfg = configuration(dataset, version, seed, fold, tables[1]["sha256"] if tables else None)
    root = out / ("smoke" if smoke else "runs")
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{cfg['name']}-seed{seed}.yaml"
    path.write_text(yaml.safe_dump(cfg))
    state = {}
    original = trainer.build_dataloaders, trainer.build_model, trainer.evaluate, sys.argv

    def loaders(c, *, include_test):
        if include_test or c != cfg:
            raise ValueError("unexpected trainer configuration")
        got = original[0](c, include_test=False)
        got = restricted(c, *got, tables) if tables else got
        if not isinstance(got[1].sampler, SequentialSampler):
            raise ValueError("validation windows must come in stored order")
        state["shifter"] = Shifter(version, seed, dataset, len(got[1].dataset), audit)
        return got

    def model(c, shape):
        return state["shifter"].attach(original[1](c, shape))

    def evaluate(net, loader, *a, **k):
        shifter = state["shifter"]
        shifter.row, shifter.counting = 0, True
        try:
            result = original[2](net, loader, *a, **k)
        finally:
            shifter.counting = False
        if version not in ("none",) and shifter.row != len(loader.dataset):
            raise ValueError("validation pass did not cover the table")
        shifter.row = 0
        return result

    try:
        trainer.build_dataloaders, trainer.build_model, trainer.evaluate = loaders, model, evaluate
        sys.argv = [sys.argv[0], "--config", str(path), "--out", str(root), "--seed", str(seed),
                    "--smoke-steps", str(smoke)]
        trainer.main()
    finally:
        trainer.build_dataloaders, trainer.build_model, trainer.evaluate, sys.argv = original
    if audit:
        (root / cfg["name"] / f"seed{seed}" / "audit.json").write_text(json.dumps(state["shifter"].record))
    return state["shifter"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dataset", choices=CONFIG)
    ap.add_argument("version", choices=VERSIONS)
    ap.add_argument("--seed", type=int, required=True, choices=(0, 1, 2))
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--folds", type=Path)
    ap.add_argument("--fold", type=int, choices=FOLDS)
    ap.add_argument("--smoke-steps", type=int, default=0)
    ap.add_argument("--audit", type=int, default=0, help="record the first N training and evaluation forwards")
    args = ap.parse_args()
    if (args.fold is None) != (args.folds is None) or (args.fold is not None and args.dataset != "tuev"):
        ap.error("--folds and --fold go together and exist for TUEV")
    if args.version in ("zero", "none") and not args.smoke_steps:
        ap.error("zero and none are for the tests")
    run(args.dataset, args.version, args.seed, args.out, args.folds, args.fold, args.smoke_steps, args.audit)
