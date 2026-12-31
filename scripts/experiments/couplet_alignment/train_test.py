"""Checks of the alignment training entry; all must pass before any training.

    python scripts/experiments/couplet_alignment/train_test.py OUT [FOLDS]

Needs PACLOCK_PROC with the processed TUEV arrays. Runs three training steps a few times; writes under OUT only.
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2])]
import al_shift as al                                        # noqa: E402
import train as entry                                        # noqa: E402

STEPS = 3


def units():
    # the generator of al_shift.table through this entry's draw gives that table
    for patches, key, rows in ((20, 1, 1500), (40, 3, 700)):
        want = al.table(rows, patches, key)
        got = entry.draw(np.random.default_rng([al.SEED, key, rows, patches]), rows, patches, al.DRAWS)
        assert all(np.array_equal(a, b) for a, b in zip(want, got))
    # training: the two versions share s and differ by the places alone; fixed by (seed, step)
    for patches in (20, 40):
        for seed in (0, 1):
            for step in (0, 7):
                j, m = (entry.training_offsets(v, seed, step, 64, patches) for v in ("joint", "misaligned"))
                assert (j == j[:, :1]).all() and np.array_equal(j, entry.training_offsets("joint", seed, step, 64, patches))
                rel = (m - j) % patches
                assert (np.sort(rel, 1)[:, 0] == 0).all()
                gap = (m[:, :, None] - m[:, None]) % patches
                gap = np.minimum(gap, patches - gap)[:, ~np.eye(5, dtype=bool)]
                assert gap.min() >= al.LEAST[patches]
        assert not np.array_equal(entry.training_offsets("joint", 0, 0, 64, patches),
                                  entry.training_offsets("joint", 0, 1, 64, patches))
        assert not np.array_equal(entry.training_offsets("joint", 0, 0, 64, patches),
                                  entry.training_offsets("joint", 1, 0, 64, patches))

    # the hook: evaluation reads the first draw of the fixed table row by row, restarts with every pass, and
    # neither moves the training step count nor is moved by it (early stopping and reloading change nothing)
    class Encoder(torch.nn.Module):
        def forward(self, tokens):
            return tokens

    for version in ("joint", "misaligned"):
        rows, patches = 70, 20
        net, shifter = Encoder(), entry.Shifter(version, 1, "tuev", rows, audit=100)
        net.register_forward_pre_hook(shifter)
        x = torch.randn(rows, 2, 5, patches, 3)
        s, places, _ = al.table(rows, patches, entry.KEY["tuev"])
        want = al.offsets(version, s[:, 0], places[:, 0], patches)
        for _ in range(2):
            net.train()
            a = net(x[:32])
            assert torch.equal(a, al.shift(x[:32], entry.training_offsets(version, 1, shifter.step - 1, 32, patches)))
            net.eval()
            shifter.row, shifter.counting = 0, True
            got = torch.cat([net(x[i:i + 32]) for i in range(0, rows, 32)])
            shifter.counting = False
            assert shifter.row == rows and torch.equal(got, al.shift(x, want))
        assert shifter.step == 2 and [r["step"] for r in shifter.record["train"]] == [0, 1]
    print("unit checks passed", flush=True)


def smoke(out, version, *extra):
    cmd = [sys.executable, str(HERE / "train.py"), "tuev", version, "--seed", "0", "--out", str(out),
           "--smoke-steps", str(STEPS), "--audit", str(STEPS), *extra]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    name = f"alignment-tuev-{version}" + (f"-fold{extra[-1]}" if extra else "")
    folder = out / "smoke" / name / "seed0"
    return (json.loads((folder / "smoke.json").read_text()), json.loads((folder / "audit.json").read_text()),
            folder, out / "smoke" / f"{name}-seed0.yaml")


def runs(out, folds):
    from paclock_bench.models.build import build_model

    got = {v: smoke(out, v) for v in ("joint", "misaligned", "zero", "none")}
    loss = {v: [s["loss"] for s in g[0]["train_steps"]] for v, g in got.items()}
    # same initial weights; the first batch after augmentation is the same, bit for bit
    assert len({g[1]["weights"] for g in got.values()}) == 1
    first = {v: got[v][1]["train"][0] for v in ("joint", "misaligned", "zero")}
    assert len({f["tokens"] for f in first.values()}) == 1
    # the two versions differ in the places alone
    for a, b in zip(got["joint"][1]["train"], got["misaligned"][1]["train"]):
        a, b = np.array(a["offsets"]), np.array(b["offsets"])
        assert (a == a[:, :1]).all() and (np.sort((b - a) % 20, 1)[:, 0] == 0).all() and not np.array_equal(a, b)
        assert np.array_equal(a, entry.training_offsets("joint", 0, got["joint"][1]["train"].index(
            next(r for r in got["joint"][1]["train"] if r["offsets"] == a.tolist())), len(a), 20))
    assert loss["joint"] != loss["misaligned"]
    # a zero shift, and no hook, reproduce the original entry's losses bit for bit
    plain = out / "plain"
    subprocess.run([sys.executable, "-m", "paclock_bench.training.train", "--config", str(got["none"][3]),
                    "--seed", "0", "--out", str(plain), "--smoke-steps", str(STEPS)], check=True,
                   stdout=subprocess.DEVNULL, cwd=HERE.parents[2])
    want = [s["loss"] for s in json.loads((plain / "alignment-tuev-none/seed0/smoke.json").read_text())["train_steps"]]
    assert loss["none"] == want and loss["zero"] == want, (loss, want)
    # evaluation offsets are the first draw of al_shift.table for the first validation windows
    rows = len(np.load(Path(entry.configuration("tuev", "joint", 0)["data_root"].replace(
        "$PACLOCK_PROC", __import__("os").environ["PACLOCK_PROC"])) / "val_labels.npy"))
    s, places, _ = al.table(rows, 20, entry.KEY["tuev"])
    for v in ("joint", "misaligned"):
        e = got[v][1]["eval"]
        assert e and all(np.array_equal(r["offsets"], al.offsets(v, s[:32, 0], places[:32, 0], 20)) for r in e)
        # the saved weights load into the unmodified model
        state = torch.load(got[v][2] / "smoke.pt", map_location="cpu", weights_only=False)
        assert state["config"]["alignment"] == dict(version=v)
        build_model(state["config"], (16, 1000)).load_state_dict(state["model"], strict=True)
    print("losses", loss, "original", want, flush=True)
    if folds is not None:
        a, b = (smoke(out, v, "--folds", str(folds), "--fold", "1") for v in ("joint", "misaligned"))
        assert a[1]["weights"] == b[1]["weights"] == got["joint"][1]["weights"]
        assert a[1]["train"][0]["tokens"] == b[1]["train"][0]["tokens"] != first["joint"]["tokens"]
        cfg = a[0]["config"]
        assert cfg["patience"] == 7 and cfg["heldout"]["fold"] == 1
        print("fold checks passed", flush=True)
    print("ok")


if __name__ == "__main__":
    units()
    runs(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
