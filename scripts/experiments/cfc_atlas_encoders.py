"""E14: do published pretrained encoders already carry the couplings?

    python cfc_atlas_encoders.py ROOT OUT COHORT embed CBRAMOD_DIR LABRAM_DIR
    python cfc_atlas_encoders.py ROOT OUT COHORT probe

embed  frozen token averages of CBraMod and LaBraM-Base, official weights, no training
probe  coupling columns on top of an embedding against permuted ones, and how well a
       ridge regression reads each kind of feature back out of the embedding
"""
import json
import os
import sys
import time
import types
from pathlib import Path

import numpy as np
import torch

if __package__:
    from . import cfc_atlas_candidates as cand, cfc_atlas_general as gen, cfc_atlas_probe as probe, cfc_atlas_report as rep
else:
    import cfc_atlas_candidates as cand
    import cfc_atlas_general as gen
    import cfc_atlas_probe as probe
    import cfc_atlas_report as rep

vf, MAIN = probe.vf, probe.MAIN
WEIGHTS = {"cbramod": None, "labram": "7c50583826afac76c4ab18f43d958df40496c8229accc09ed6a227c9bb57c37c"}
# Bipolar leads take the position of their first electrode; sleep leads that of the scalp electrode.
POSITIONS = dict(hmc=("F4", "C4", "O2", "C3"), sleepedf=("FPZ", "PZ"))
GRID = (1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2)
RIDGE = (1e-3, 1e-2, 1e-1, 1.)


def load_cbramod(folder):
    sys.path.insert(0, str(folder))
    from models.cbramod import CBraMod
    path = folder / "pretrained_weights/pretrained_weights.pth"
    model = CBraMod()
    model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    model.proj_out = torch.nn.Identity()
    return lambda x, _: model(x), model, vf.sha(path)


def load_labram(folder):
    """The released model file needs four small helpers of timm; none of them acts at inference."""
    layers, registry = types.ModuleType("timm.models.layers"), types.ModuleType("timm.models.registry")
    layers.drop_path, layers.to_2tuple = (lambda x, *a, **k: x), (lambda v: (v, v))
    layers.trunc_normal_, registry.register_model = torch.nn.init.trunc_normal_, (lambda f: f)
    sys.modules.update({"timm": types.ModuleType("timm"), "timm.models": types.ModuleType("timm.models"),
                        "timm.models.layers": layers, "timm.models.registry": registry})
    sys.path.insert(0, str(folder))
    import modeling_finetune as mf
    path = folder / "labram-base.pth"
    vf.require(vf.sha(path) == WEIGHTS["labram"], "unexpected LaBraM weights")
    state = torch.load(path, map_location="cpu", weights_only=False)["model"]
    state = {k[len("student."):]: v for k, v in state.items() if k.startswith("student.")}
    model = mf.labram_base_patch200_200(num_classes=0, init_values=.1, use_mean_pooling=False, qkv_bias=False)
    missing, extra = model.load_state_dict(state, strict=False)
    print("missing", missing, "unused", extra, flush=True)
    vf.require(not missing, missing)
    text = (folder / "utils.py").read_text()
    space = {}
    begin = text.index("standard_1020 = [")
    exec(text[begin:text.index("]", begin) + 1], space)
    names = space["standard_1020"]
    norm = model.pos_embed[0].norm(dim=1)
    print("position norms", round(float(norm[1:20].mean()), 3), "bipolar rows", round(float(norm[-16:].mean()), 3), flush=True)

    def run(x, positions):
        tokens = model.forward_features(x, input_chans=[0] + [names.index(p) + 1 for p in positions], return_patch_tokens=True)
        return tokens.view(*x.shape[:3], -1)
    return run, model, vf.sha(path)


def signals(root, name):
    """Readers of windows in microvolts / 100, in the row order of gen.Rows."""
    if name in cand.UPPER:
        folder = root / cand.FOLDER / name
        x, rows = np.load(folder / "signals.npy", mmap_mode="r"), cand.rows(folder)
        yield "all", len(rows), lambda a, b: np.asarray(x[rows[a:b]]) / 100
        return
    data, _ = vf.paths(root, name)
    for s in vf.SPLITS:
        x = np.load(data / f"{s}_signals.npy", mmap_mode="r")
        x = x.reshape(-1, *x.shape[-2:])
        yield s, len(x), lambda a, b, x=x: np.asarray(x[a:b])


@torch.no_grad()
def embed(root, out, name, cbramod, labram):
    positions = POSITIONS.get(name) or [v.split("-")[0].upper() for v in probe.af.TUH]
    for key, (run, model, digest) in dict(cbramod=load_cbramod(cbramod), labram=load_labram(labram)).items():
        model.eval().cuda()
        for part, n, read in signals(root, name):
            path, result = out / "encoders" / f"{key}-{name}-{part}.npy", []
            for a in range(0, n, 64):
                x = torch.as_tensor(read(a, a + 64), dtype=torch.float32, device="cuda")
                x = x.view(*x.shape[:2], -1, 200)
                # LaBraM was built for at most 16 one-second patches, so longer windows go in 10 s pieces.
                z = torch.cat([run(v, positions) for v in x.split(10 if key == "labram" else x.shape[2], 2)], 2)
                result.append(torch.cat([z.mean(2).flatten(1), z.std(2).mean(1)], 1).float().cpu().numpy())
            np.save(path, np.concatenate(result))
            vf.require(np.isfinite(result[0]).all(), "embedding not finite")
            vf.write_json(path.with_suffix(".json"), dict(weights=digest, rows=n, file=vf.sha(path), positions=list(positions)))
            print(key, name, part, n, result[0].shape[1], flush=True)


def ridge(x, y, v, w, penalties):
    """R2 of every column on held-out rows, for each penalty."""
    gram, cross = x.T @ x / len(x), x.T @ y / len(x)
    eye = torch.eye(len(gram), dtype=x.dtype, device=x.device)
    total = (w - w.mean(0)).square().sum(0).clamp_min(1e-12)
    return {p: 1 - (w - v @ torch.linalg.solve(gram + p * eye, cross)).square().sum(0) / total for p in penalties}


def readable(train, test, e_train, e_test):
    """How much of each feature family a linear map reads out of the embedding."""
    m, s = gen.scale(e_train)
    x, v = (e_train - m) / s, (e_test - m) / s
    inner = torch.arange(len(x), device=x.device) * 50 // len(x) % 5 == 4
    blocks = {"spectrum": probe.F, "marginal": [probe.whole("marginal")],
              **{f"{t}|{a}": [probe.strength(t, a)] for t in MAIN for a in ("real", "perm")}}
    out = {}
    for k, block in blocks.items():
        y, w = train.matrix(block), test.matrix(block)
        m, s = gen.scale(y)
        # Extreme values would dominate R2; five training standard deviations is the limit.
        y, w = (((u - m) / s).clamp(-5, 5) for u in (y, w))
        score = ridge(x[~inner], y[~inner], x[inner], y[inner], RIDGE)
        best = max(score, key=lambda p: float(score[p].median()))
        r2 = ridge(x, y, v, w, (best,))[best]
        out[k] = dict(mean=float(r2.mean()), median=float(r2.median()), low=float(r2.min()), high=float(r2.max()), penalty=best)
    return out


def study(root, out, name):
    begin, result = time.time(), {}
    known = name in cand.UPPER
    train = gen.Rows(root, out, name, "source")
    test = train if known else gen.Rows(root, out, name, "target")
    split = rep.Split(test.y, test.unit, test.groups)
    k, label = split.k, torch.as_tensor(train.y, device=train.device)
    for key in WEIGHTS:
        parts = {p: torch.as_tensor(np.load(out / "encoders" / f"{key}-{name}-{p}.npy"), device=train.device).double()
                 for p in (("all",) if known else vf.SPLITS)}
        e_train = parts["all"] if known else parts["train"]
        e_test = e_train if known else torch.cat([parts["val"], parts["test"]])
        fold = torch.as_tensor(cand.folds(split) if known else np.arange(len(train.y)) * 50 // len(train.y) % 5, device=train.device)

        def table(data, e, blocks, rows=None):
            e = e if rows is None else e[rows]
            return torch.cat([e, data.matrix(blocks, rows)], 1) if blocks else e

        def fit(x, y, c):
            m, s = gen.scale(x)
            theta, _ = probe.fit((x - m) / s, y, k, c, tol=1e-4)
            return lambda v: probe.logits(theta, (v - m) / s)

        def readout(blocks, c):
            if not known:
                return fit(table(train, e_train, blocks), label, c)(table(test, e_test, blocks)).cpu().numpy()
            z = torch.empty(len(label), k, dtype=torch.float64, device=train.device)
            for f in fold.unique():
                a, b = (torch.nonzero(v)[:, 0] for v in (fold != f, fold == f))
                z[b] = fit(table(train, e_train, blocks, a), label[a], c)(table(train, e_train, blocks, b))
            return z.cpu().numpy()

        a, b = (torch.nonzero(v)[:, 0] for v in (fold != 0, fold == 0))
        inner = {c: probe.balanced_loss(fit(e_train[a], label[a], c)(e_train[b]), label[b], k) / np.log(2) for c in GRID}
        c = min(inner, key=inner.get)
        plan = {"E": []}
        for base, blocks in (("E", []), ("EM", probe.M)):
            plan[base] = blocks
            for kinds in (MAIN, ("PAC",), ("AAC",)):
                for q in ("real", "perm"):
                    plan[f"{base}|{'four' if len(kinds) == 4 else kinds[0]}|{q}"] = blocks + [probe.strength(t, q) for t in kinds]
        loss, scores = {}, {}
        for arm, blocks in plan.items():
            z = readout(blocks, c)
            loss[arm] = gen.held_loss(z, split)
            pred = z[:, 1] - z[:, 0] if k == 2 else z.argmax(1)
            scores[arm] = dict(bits=gen.bits(split, loss[arm]), metric=rep.va.score(split.y, pred, "auroc" if k == 2 else "cohen_kappa"))
            print(key, name, arm, round(time.time() - begin), scores[arm], flush=True)
        part = (fold >= 3, fold < 3) if known else (None, None)
        read = readable(*((Part(train, part[0]), Part(train, part[1]), e_train[part[0]], e_train[part[1]]) if known
                          else (train, test, e_train, e_test)))
        result[key] = dict(C=c, inner={str(q): v for q, v in inner.items()}, width=e_train.shape[1], scores=scores,
                           gains=gen.compare(split, loss), marginal_on_top=split.gain(loss["E"] - loss["EM"]), readable=read)
    vf.write_json(out / "encoders" / f"probe-{name}.json", dict(
        cohort=name, patients=split.n, unit=split.unit, chance=float(np.log2(k)), encoders=result,
        source={**gen.source(), Path(__file__).name: vf.sha(__file__)}, job=os.getenv("SLURM_JOB_ID")))
    print(json.dumps({q: dict(gains=r["gains"], readable=r["readable"]) for q, r in result.items()}, indent=1))


class Part:
    def __init__(self, data, keep):
        self.data, self.rows = data, torch.nonzero(keep)[:, 0]

    def matrix(self, blocks):
        return self.data.matrix(blocks, self.rows)


if __name__ == "__main__":
    root, out, name, stage = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    (out / "encoders").mkdir(exist_ok=True)
    if stage == "embed":
        embed(root, out, name, *map(Path, sys.argv[5:7]))
    else:
        study(root, out, name)
