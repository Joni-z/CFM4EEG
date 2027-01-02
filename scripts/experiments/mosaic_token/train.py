"""Staged, single-card batched runner. No training or data access without explicit --execute."""
import argparse
import os
import tempfile
import time
from pathlib import Path

import numpy as np
import torch

import protocol as p
from data import Cohort, Tables, require, code_id
from stacked import Stack, compact, optimizer, seed_generators, step


def macro_f1(logits, labels):
    counts = torch.bincount(6 * labels + logits.argmax(-1), minlength=36).reshape(6, 6).double()
    return (2 * counts.diag() / (counts.sum(1) + counts.sum(0)).clamp_min(1)).mean().item()


@torch.no_grad()
def predict(net, cohort, rows, scale):
    net.eval()
    at = torch.as_tensor(rows, device=cohort.device)
    result = torch.cat([net(*cohort.batch(r[None], scale))[0] for r in at.split(p.BATCH)], dim=1)
    require(torch.isfinite(result).all().item(), "Non-finite predictions")
    return result


class EarlyStop:
    """A lane exits exactly ten non-improving epochs after its own best validation macro F1."""
    def __init__(self, keys):
        self.best = dict.fromkeys(keys, -1.)
        self.epochs = dict.fromkeys(keys, 0)
        self.history = {key: [] for key in keys}
        self.state = {}

    @torch.no_grad()
    def update(self, net, epoch, scores, losses, train_seconds, elapsed):
        centres, widths = (v.tolist() for v in net.physical())
        keep = []
        for i, key in enumerate(net.keys):
            score = scores[i]
            require(np.isfinite(score) and np.isfinite(losses[i]), "Invalid loss or validation score")
            self.history[key].append([epoch, losses[i], score, train_seconds, elapsed, *centres[i], *widths[i]])
            if score > self.best[key]:
                self.best[key] = score
                self.epochs[key] = epoch
                self.state[key] = [w[i].clone() for w in net.weights]
            if epoch - self.epochs[key] < 10:
                keep.append(i)
        return keep

    @torch.no_grad()
    def restore(self, net):
        for i, key in enumerate(net.keys):
            for target, best in zip(net.weights, self.state[key]):
                target[i].copy_(best)


def fit(net, source, take, scale):
    device = source.device
    opt, stop = optimizer(net), EarlyStop(net.keys)
    all_keys = net.keys
    streams = seed_generators(device)
    order = [torch.Generator().manual_seed(1000 + s) for s in p.SEEDS]
    take = torch.as_tensor(take, device=device)
    val = torch.as_tensor(source.meta.val, device=device)
    for epoch in range(1, 101):
        before = time.monotonic()
        net.train()
        loss_sum = torch.zeros(len(net.keys), device=device)
        orders = torch.stack([torch.randperm(len(take), generator=g) for g in order]).to(device)
        for r in take[orders].split(p.BATCH, dim=1):
            _, loss = step(net, opt, (*source.batch(r, scale), source.y[r]), streams)
            loss_sum += loss * r.shape[1]
        losses = (loss_sum / len(take)).tolist()
        train_seconds = time.monotonic() - before
        pred = predict(net, source, val, scale)
        scores = [macro_f1(q, source.y[val]) for q in pred]
        elapsed = time.monotonic() - before
        keep = stop.update(net, epoch, scores, losses, train_seconds, elapsed)
        print(f"epoch={epoch} active={len(scores)} remaining={len(keep)} f1={scores} "
              f"train_s={train_seconds:.2f} total_s={elapsed:.2f}", flush=True)
        if not keep or epoch == 100:
            break
        if len(keep) != len(net.keys):
            net, opt = compact(net, opt, keep)
    best = Stack(all_keys).to(device)
    stop.restore(best)
    return best, stop


def check_result(z, job, tables):
    source, fold = job["source"], job["fold"]
    a, b = tables[source], tables[p.OTHER[source]]
    require(all(z[key].item() == job[key] for key in ("source", "fold", "seed", "arm", "stage")), "Wrong job")
    require(z["code"].item() == code_id() and z["data"].item() == a.fingerprint + b.fingerprint,
            "Different code or table identity")
    require(np.array_equal(z["rows"], a.split(fold)[1]) and np.array_equal(z["target_rows"], b.shared),
            "Wrong scoring order")
    for key, shape in (("oof", (len(z["rows"]), 6)), ("cross", (len(b.shared), 3))):
        require(z[key].shape == shape and np.isfinite(z[key]).all(), f"Invalid {key}")


def run_group(group, source, target, scale, target_scale):
    start = time.monotonic()
    keys = [(j["arm"], j["seed"]) for j in group]
    take, held = source.meta.split(group[0]["fold"])
    net, stop = fit(Stack(keys).to(source.device), source, take, scale)
    oof = predict(net, source, held, scale).cpu().numpy()
    cross = predict(net, target, target.meta.shared, target_scale)[:, :, list(p.SHARED[source.meta.name])]
    cross = cross.cpu().numpy()
    return [dict(**job, code=code_id(), data=source.meta.fingerprint + target.meta.fingerprint,
                 epoch=stop.epochs[key], history=np.asarray(stop.history[key]), rows=held,
                 target_rows=target.meta.shared, oof=oof[i], cross=cross[i], group_seconds=time.monotonic()-start)
            for i, (job, key) in enumerate(zip(group, keys))]


def save(job, result, out, tables):
    path = out / job["filename"]
    with tempfile.NamedTemporaryFile(dir=out) as tmp:
        np.savez(tmp, **result)
        tmp.flush()
        with np.load(tmp.name) as z:
            check_result(z, job, tables)
        os.link(tmp.name, path)  # atomic creation, never overwrite


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--execute", required=True, action="store_true")
    parser.add_argument("--resume", action="store_true", help="Validate and skip completed files")
    parser.add_argument("--stage", type=int, choices=(1, 2), required=True)
    args = parser.parse_args()
    require(torch.cuda.is_available() and torch.cuda.device_count() == 1, "Expose one authorized GPU")
    tables = {name: Tables(args.root, name) for name in p.DATA}
    if args.stage == 2:
        from score import require_trigger
        require_trigger(args.out, tables)
    args.out.mkdir(exist_ok=args.resume or args.stage == 2, parents=True)
    pending = []
    for group in p.groups(args.stage):
        seen = []
        for job in group:
            path = args.out / job["filename"]
            if path.exists():
                require(args.resume, f"Already exists: {path}")
                with np.load(path) as z:
                    check_result(z, job, tables)
                seen.append(job["filename"])
        if len(seen) < len(group):
            pending.append((group, seen))
    if not pending:
        return
    torch.backends.cuda.matmul.allow_tf32 = False
    cache = {name: Cohort(table, "cuda", extra=args.stage == 2) for name, table in tables.items()}
    scales = {}
    for group, seen in pending:
        name, fold = group[0]["source"], group[0]["fold"]
        source, target = cache[name], cache[p.OTHER[name]]
        extra = group[0]["arm"].endswith("25")
        print(f"stage={args.stage} source={name} fold={fold} extra={extra}", flush=True)
        if extra:
            if (name, fold) not in scales:
                scales[name, fold] = source.fit(source.meta.split(fold)[0])
            if p.OTHER[name] not in scales:
                scales[p.OTHER[name]] = target.transfer_scale()
        torch.cuda.reset_peak_memory_stats()
        results = run_group(group, source, target, scales[name, fold] if extra else None,
                            scales[p.OTHER[name]] if extra else None)
        for job, result in zip(group, results):
            if job["filename"] in seen:
                continue
            result["peak_bytes"] = torch.cuda.max_memory_allocated()
            save(job, result, args.out, tables)
        print(f"peak_GB={results[0]['peak_bytes']/1e9:.2f} seconds={results[0]['group_seconds']:.2f}"
              if not seen else "group completed on resume", flush=True)


if __name__ == "__main__":
    main()
