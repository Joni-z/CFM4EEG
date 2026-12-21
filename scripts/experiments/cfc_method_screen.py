"""Which way of giving coupling to a network keeps it? Two screens without training a network.

    python cfc_method_screen.py ROOT OUT COHORT forms            write per-window coupling columns
    python cfc_method_screen.py ROOT OUT COHORT embed ARM        penultimate embedding of a trained model
    python cfc_method_screen.py ROOT OUT COHORT probe            both screens

gap   what coupling still adds to the embedding of a model that was trained with no
      coupling, with rotation, with rotation by envelope coupling, or with added coefficients
form  what is lost when coupling is written the way the present tokenizer writes it

ROOT and OUT are those of the atlas. Probes are fitted and scored on validation and
test patients together, in the ten patient-disjoint folds of cfc_atlas_tokens.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import torch

if __package__:
    from . import cfc_atlas_probe as probe, cfc_atlas_report as rep, cfc_atlas_tokens as tok
else:
    import cfc_atlas_probe as probe
    import cfc_atlas_report as rep
    import cfc_atlas_tokens as tok

vf, af = probe.vf, probe.af
SEED = 20261221  # that of the atlas, so perm uses the same cuts
MODELS = {
    "tuev": {"none": tok.MODELS["tuev"],
             "rotate": "CFM4EEG-aac-control-20261123/runs/tuev-twoaxis_pac_torch_20261123/seed2",
             "rotate-aac": "CFM4EEG-aac-control-20261123/runs/tuev-twoaxis_aac_torch_20261123/seed2",
             "add": "CFM4EEG-inject-20261205-add2/runs/tuev-twoaxis_inject_add_torch_20261205/seed2"},
    "iiic": {"none": tok.MODELS["iiic"],
             "rotate": "CFM4EEG-morph-20261215/reference/iiic-range_twoaxis_measured_20260917/seed0",
             "rotate-aac": "CFM4EEG-aac-extended-20261124/runs/iiic-twoaxis_aac_torch_20261124/seed0"},
}
CODE = "CFM4EEG-inject-20261205-add2/source"
PAIRS = tuple(p for p in af.PAIRS if af.distant(p))
# whole: one coefficient per window. short: mean over 0.25 s moments, as in the tokenizer.
# -share: every coefficient divided by the summed modulus of its fast band's row.
FORMS = ("whole", "whole-share", "short", "short-share", "whole-aac", "whole-aac-share")
KINDS = {"whole": 3, "whole-share": 3, "short": 3, "short-share": 3, "whole-aac": 2, "whole-aac-share": 2}


def share(value):
    """Divide by the row sum of moduli over the slow bands of the same fast band. value: [pair, ...]"""
    out = torch.empty_like(value)
    for fast in {p[1] for p in PAIRS}:
        row = [i for i, p in enumerate(PAIRS) if p[1] == fast]
        out[row] = value[row] / value[row].abs().sum(0, keepdim=True).clamp_min(1e-12)
    return out


def moments(low, high):
    """Phase-envelope moment of every 0.25 s patch, envelope centered in the patch, over its window SD."""
    u, a = (v.reshape(*v.shape[:-1], -1, af.PATCH) for v in (low.u, high.a))
    return (u * (a - a.mean(-1, keepdim=True))).mean(-1)


def forms(x, dataset, start, device):
    """{form|arrangement: [window, columns]} for windows in microvolts / 100."""
    x = torch.as_tensor(np.asarray(x, dtype=np.float64)).float().to(device)
    bad = (x.amax(-1) == x.amin(-1)) | ~torch.isfinite(x).all(-1)
    x = torch.where(bad[..., None], torch.nan, x)
    bands = [af.Attributes(*s) for s in af.analytic(x, dataset)]
    index = torch.as_tensor(af.arrangements(len(x), bands[0].a.shape[-1], start, SEED), device=device)
    out = {}
    for name in ("real", "perm"):
        j = af.ARRANGEMENTS.index(name)
        fast = [None, *(b.moved(index[j]) if j else b for b in bands[1:])]
        whole = torch.stack([af.couple("PAC", bands[a], fast[b], dot=af._dot) for a, b in PAIRS])
        patch = torch.stack([moments(bands[a], fast[b]) for a, b in PAIRS])
        aac = torch.stack([af.couple("AAC", bands[a], fast[b], dot=af._dot) for a, b in PAIRS])
        value = {"whole": af._views(whole), "whole-share": af._views(share(whole)),
                 "short": [v.mean(-1) for v in af._views(patch)],
                 "short-share": [v.mean(-1) for v in af._views(share(patch))],
                 "whole-aac": af._views(aac), "whole-aac-share": af._views(share(aac))}
        for k, v in value.items():
            stats = af.summarize(torch.stack(v))              # [view, pair, window, stat]
            out[f"{k}|{name}"] = stats.permute(2, 0, 1, 3).flatten(1).cpu().numpy().astype("f4")
    return out


def write_forms(root, out, dataset):
    data, _ = vf.paths(root, dataset)
    folder = out / dataset / "screen"
    folder.mkdir(exist_ok=True)
    for s in ("val", "test"):
        x = np.load(data / f"{s}_signals.npy", mmap_mode="r")
        x = x.reshape(-1, *x.shape[-2:])
        parts = [forms(x[a:a + 64], dataset, a, "cuda") for a in range(0, len(x), 64)]
        np.savez(folder / f"forms-{s}.npz", **{k: np.concatenate([p[k] for p in parts]) for k in parts[0]})
        print(dataset, s, len(x), flush=True)


@torch.no_grad()
def embed(root, out, dataset, arm):
    sys.path.insert(0, str(root / CODE))
    from paclock_bench.models.build import build_model
    from paclock_bench.models.paclock.head import ClassificationHead

    path = root / MODELS[dataset][arm] / "best.pt"
    saved = torch.load(path, map_location="cpu", weights_only=False)
    cfg = saved["config"]
    vf.require(cfg["dataset"] == dataset, "wrong checkpoint")
    data, _ = vf.paths(root, dataset)
    folder = out / dataset / "screen"
    folder.mkdir(exist_ok=True)
    record, model = dict(checkpoint=str(path), sha256=vf.sha(path), best_val=saved.get("best_val"),
                         operator={k: cfg["model_kwargs"].get(k) for k in ("pac_token_mode", "coupling_measure", "relation_injection")}), None
    for s in ("val", "test"):
        x = np.load(data / f"{s}_signals.npy", mmap_mode="r")
        x = x.reshape(-1, *x.shape[-2:])
        y = np.load(data / f"{s}_labels.npy").reshape(-1).astype(int)
        if model is None:
            model = build_model(cfg, tuple(x.shape[1:]))
            model.load_state_dict(saved["model"], strict=True)
            model.eval().cuda()
            head, caught = next(m for m in model.modules() if isinstance(m, ClassificationHead)), {}
            head.proj.register_forward_pre_hook(lambda _, v: caught.__setitem__("x", v[0]))
        z, e = [], []
        for a in range(0, len(x), 64):
            z.append(model(torch.as_tensor(np.array(x[a:a + 64]), device="cuda").float()).float().cpu())
            e.append(caught["x"].float().flatten(1).cpu())
        z, e = torch.cat(z).numpy(), torch.cat(e).numpy()
        record[s] = dict(metric=rep.metric(dataset, y, z)[0], n=len(e), width=e.shape[1])
        np.save(folder / f"embed-{arm}-{s}.npy", e)
        print(dataset, arm, s, record[s], record["best_val"], flush=True)
    vf.write_json(folder / f"embed-{arm}.json", record)


def study(root, out, dataset):
    cohort = probe.Cohort(root, out, dataset)
    splits = rep.load(root, out, dataset)
    split, folder, device = rep.pool(splits), out / dataset / "screen", cohort.device
    rows = {s: torch.as_tensor(np.flatnonzero(splits[s].keep), device=device) for s in ("val", "test")}
    y, fold = torch.as_tensor(split.y, device=device), torch.as_tensor(tok.groups(split), device=device)

    def pooled(read):
        x = torch.cat([torch.as_tensor(read(s), device=device).double()[rows[s]] for s in rows])
        bad = ~torch.isfinite(x)
        fill = torch.nan_to_num(torch.where(bad, torch.nan, x).nanmedian(0).values)
        return torch.where(bad, fill, x)

    base = {a: pooled(lambda s, a=a: np.load(folder / f"embed-{a}-{s}.npy")) for a in MODELS[dataset]}
    base["M"] = torch.cat([cohort.matrix(probe.M, s, rows[s]).double() for s in rows])
    written = {s: np.load(folder / f"forms-{s}.npz") for s in rows}
    form = {k: pooled(lambda s, k=k: written[s][k]) for k in written["val"].files}
    atlas = {f"{k}|{a}": torch.cat([cohort.matrix([probe.strength(t, a) for t in kinds], s, rows[s]) for s in rows]).double()
             for k, kinds in (("PAC", ("PAC",)), ("AAC", ("AAC",)), ("both", ("PAC", "AAC")), ("four", probe.MAIN)) for a in ("real", "perm")}
    for a in ("real", "perm"):
        form[f"whole-both|{a}"] = torch.cat([form[f"whole|{a}"], form[f"whole-aac|{a}"]], 1)
        form[f"short-share-both|{a}"] = torch.cat([form[f"short-share|{a}"], form[f"whole-aac-share|{a}"]], 1)

    def score(x, c):
        z = torch.empty(len(y), cohort.k, dtype=torch.float64, device=device)
        for f in fold.unique():
            train, other = x[fold != f], x[fold == f]
            mean, sd = train.mean(0), train.std(0, unbiased=False)
            sd = torch.where(sd > 1e-9, sd, 1.)
            theta, _ = probe.fit((train - mean) / sd, y[fold != f], cohort.k, c)
            z[fold == f] = probe.logits(theta, (other - mean) / sd)
        return z.cpu().numpy()

    scores, loss, picked = {}, {}, {}
    for b, x in base.items():
        inner = {}
        for c in tok.GRID:
            z = score(x, c)
            inner[c] = probe.balanced_loss(torch.as_tensor(z), y.cpu(), cohort.k)
        picked[b] = min(inner, key=inner.get)
        todo = {b: x, **{f"{b}|{k}": torch.cat([x, v], 1) for k, v in {**atlas, **(form if b in ("none", "M") else {})}.items()}}
        for k, v in todo.items():
            z = score(v, picked[b])
            loss[k] = rep.softmax_loss(z, split.y)
            scores[k] = dict(metric=rep.metric(dataset, split.y, z)[0], bits=float((split.table(loss[k]).sum(0) / split.point).mean()))
            print(k, scores[k], flush=True)
    gains = {k[:-5]: dict(total=split.gain(loss[k.split("|")[0]] - loss[k]), specific=split.gain(loss[k[:-5] + "|perm"] - loss[k]))
             for k in loss if k.endswith("|real")}

    def own(b, k):
        return loss[f"{b}|{k}|perm"] - loss[f"{b}|{k}|real"]

    contrast = {f"gap {k}: none - {b}": split.gain(own("none", k) - own(b, k))
                for b in MODELS[dataset] if b != "none" for k in ("PAC", "AAC", "both", "four")}
    for b in ("none", "M"):
        for left, right in (("whole", "whole-share"), ("whole", "short"), ("short", "short-share"), ("whole", "short-share"),
                            ("whole-aac", "whole-aac-share"), ("whole-both", "whole"), ("whole-both", "short-share")):
            contrast[f"form on {b}: {left} - {right}"] = split.gain(loss[f"{b}|{right}|real"] - loss[f"{b}|{left}|real"])
    vf.write_json(out / dataset / "screen.json", dict(
        dataset=dataset, patients=split.n, unit=split.unit, C=picked, scores=scores, gains=gains, contrast=contrast,
        models={a: json.loads((folder / f"embed-{a}.json").read_text()) for a in MODELS[dataset]},
        job=os.getenv("SLURM_JOB_ID"), source={**probe.source(), Path(__file__).name: vf.sha(__file__), Path(tok.__file__).name: vf.sha(tok.__file__)}))
    for k, v in {**{f"{a} specific": g["specific"] for a, g in gains.items()}, **contrast}.items():
        print(k, round(1000 * v["value"]), [round(1000 * q) for q in v["ci"] or []])


if __name__ == "__main__":
    root, out, name, stage = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    if stage == "forms":
        write_forms(root, out, name)
    elif stage == "embed":
        embed(root, out, name, sys.argv[5])
    else:
        study(root, out, name)
