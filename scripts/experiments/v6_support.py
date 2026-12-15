"""Check TUEV sample support and donor assignments from frozen records.

Run from repository root with --out NEW.json. Uses Python 3.11+ and NumPy.
Only aggregate counts and file digests are written. No refitting or inference.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

CLASSES = ("SPSW", "GPED", "PLED", "EYEM", "ARTF", "BCKG")
ROWS = ("N", "W", "T", "unassigned")
WINDOWS = ROWS + ("mixed", "uncoupled")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def span(group, bins, keep):
    """Count waveforms represented in multiple bins and all their eligible rows."""
    counts = np.zeros((group.max() + 1, bins.max() + 1), dtype=int)
    np.add.at(counts, (group[keep], bins[keep]), 1)
    occupied = (counts > 0).sum(1)
    multi = occupied > 1
    return dict(rows=int(keep.sum()), waveforms=int((occupied > 0).sum()),
                spanning_waveforms=int(multi.sum()), rows_of_spanning_waveforms=int(counts[multi].sum()))


def assignments(ind, thresholds):
    """Reconstruct the frozen rule from cached delta-beta indicators."""
    p, b, z = (ind[k] for k in ("persistence", "broadband", "rayleigh"))
    sustained = p >= thresholds["persistence_sustained"]
    row = np.full(p.shape, 3, dtype=int)
    row[sustained & (z <= thresholds["rayleigh_low"]) & (b <= thresholds["broadband_low"])] = 0
    row[sustained & (z >= thresholds["rayleigh_high"])] = 1
    row[(p <= thresholds["persistence_brief"]) & (b >= thresholds["broadband_high"])] = 2
    return row


def gate_report(ref, ind, first, labels):
    gate = ref["gate"]["gate"][0]
    row = assignments(ind, ref["gate"]["thresholds"])
    hit = ind["mi"] >= gate
    cycles = ind["cycles"]
    require(np.array_equal(np.isnan(ind["harmonicity"]), cycles < 4), "carrier eligibility")
    require(not np.any(hit & (row == 0) & (cycles < 4)), "N with too few cycles")
    require(not np.any(hit & (row == 1) & (cycles < 5)), "W with too few cycles")
    report = dict(mi_gate=gate, annotation_units=int(hit.sum()), distinct_pairs=int(hit[first].sum()),
                  distinct_waveforms=int(hit[first].any(1).sum()), rows={})
    for limit in (4, 5):
        few = hit & (cycles < limit)
        report[f"under_{limit}_cycles"] = dict(annotation_units=int(few.sum()),
                                              distinct_pairs=int(few[first].sum()))
    mass = []
    for i, name in enumerate(ROWS):
        member = hit & (row == i)
        by_label = {}
        for c, label in enumerate(CLASSES):
            n = int(member[labels == c].sum())
            original = ref["occupancy"]["delta-beta"][label]
            require(hit[labels == c].sum() == original["coupled_units"], f"{label} gate")
            require(n == round(original["rows"][name]["value"] * original["coupled_units"]),
                    f"{label} {name} count")
            by_label[label] = n
        report["rows"][name] = dict(annotation_units=int(member.sum()), by_label=by_label,
                                    distinct_pairs=int(member[first].sum()),
                                    distinct_waveforms=int(member[first].any(1).sum()))
        mass.append(np.where(member, ind["mi"], 0.).sum(1))
    # Window rows use at least half of gated MI, independent of event label.
    mass = np.stack(mass, axis=1)
    total = mass.sum(1)
    windows = np.where(total <= 0, 5, np.where(mass.max(1) >= .5 * total, mass.argmax(1), 4))
    return report, windows


def fold_report(group, labels, windows, ref):
    fold = np.arange(len(labels)) * 5 // len(labels)
    report = {"all_annotations": span(group, fold, labels >= 0)}
    for label, eligible in (("pathological", (labels < 3) | (labels == 5)),
                            ("non-brain", labels >= 3)):
        stats = {}
        for i, name in enumerate(WINDOWS + ("all-windows",)):
            sel = eligible & ((windows == i) if i < len(WINDOWS) else True)
            original = ref["label_information"]["delta-beta"]["auc"][label][name]
            require(sel.sum() == original["n_positive"] + original["n_bckg"], f"{label} {name}")
            if original["reported"]:
                require(original["unscored"] == 0, f"missing scores for {label} {name}")
                stats[name] = span(group, fold, sel)
        report[label + "_vs_BCKG"] = stats
    return report


def block_report(group, first, labels, windows, bridge):
    block = np.arange(len(group)) // bridge["bootstrap"]["block_rows"]
    fixed = block[first][group]
    report = dict(legacy=span(group, block, labels >= 0), legacy_blocks=len(np.unique(block)),
                  regrouped_blocks=len(np.unique(fixed)), reassigned_rows=int((fixed != block).sum()))
    meta = bridge["provenance"]["waveforms"]
    require(report["regrouped_blocks"] == meta["blocks"] and
            report["reassigned_rows"] == meta["reassigned_rows"], "bridge block reassignment")
    for name in ("GPED", "PLED"):
        mask = (labels == CLASSES.index(name)) & (windows != 5)
        counts = sorted(np.bincount(fixed[mask]).tolist(), reverse=True)
        sub = span(group, fixed, mask)
        sub.update(occupied_blocks=len(np.unique(fixed[mask])), two_largest_block_counts=counts[:2])
        original = bridge["classes"][name]["annotation"]["coupled"]
        require(sub["rows"] == original["rows"] and sub["waveforms"] == original["waveforms"]
                and sub["occupied_blocks"] == original["blocks"] and sub["spanning_waveforms"] == 0,
                f"{name} support")
        report[name] = sub
    return report


def donors(mode, seed, root, y, group, grid, source, bridge, frontend):
    """Replay indices for the archived roll by one within each permuted batch."""
    tag = f"rot-s{seed}"
    folder = root / "logits" / f"{tag}-{mode}"
    r = json.loads((folder / "result.json").read_text())
    arm = grid["same_class_swap"][f"s{seed}"]
    model = bridge["provenance"]["models"][tag]
    same = mode == "same_class"
    logits = (arm if same else source["compute"]["logits_runs"][f"{tag}-shuffled"])["logits_sha256"]
    code = arm["code_sha256"] if same else model["historical_inference_sha256"]
    require(r["status"] == "completed" and r["coupling"] == mode and r["trained_mode"] == "measured"
            and r["job"]["seed"] == seed and r["n"] == len(y), f"{tag} receipt")
    require(r["labels_sha256"] == bridge["provenance"]["data"]["test_labels.npy"]
            and r["job"]["checkpoint_sha256"] == model["weights_sha256"] == arm["checkpoints"][mode]
            and r["code_sha256"] == code and r["source_hashes"]["paclock/frontend/triaxial.py"] == frontend
            and r["logits_sha256"] == logits == sha(folder / "test_logits.npy"), f"{tag} source binding")
    size = r["batch"]
    rng = np.random.default_rng(r["permutation_seed"])
    orders = ([rng.permutation(np.flatnonzero(y == c)) for c in np.unique(y)] if same
              else [rng.permutation(len(y))])
    batches = [a[i:i+size] for a in orders for i in range(0, len(a), size)]
    recipient = np.concatenate(batches)
    donor = np.concatenate([np.roll(b, 1) for b in batches])
    digest = hashlib.sha256(recipient.astype(np.int64).tobytes()).hexdigest()
    require(digest == r["order_sha256"] and not np.any(donor == recipient), f"{tag} donor order")
    equal_label = y[recipient] == y[donor]
    require(not same or equal_label.all(), "wrong same-class donor")
    return dict(permutation_seed=r["permutation_seed"], batch=size, rows=len(y),
                same_label=int(equal_label.sum()), identical_waveform=int((group[recipient] == group[donor]).sum()),
                order_sha256=digest, receipt_sha256=sha(folder / "result.json"), logits_sha256=logits)


def run(root, audit):
    src, mech = root / "op-source-attribution-20261213", root / "op-mechanism-grid-20261214"
    hashes = {"v6_support.py": sha(Path(__file__))}

    def read(name):
        path = audit / (name + ".json")
        hashes[path.name] = sha(path)
        return json.loads(path.read_text())

    grid, source = read("tuev-mechanism-grid-20261214"), read("tuev-source-attribution-20261213")
    bridge, cluster = read("v6-bridge"), read("v6-cluster")
    require(list(CLASSES) == grid["classes"] and list(ROWS) == grid["rows"], "label convention")
    require(cluster["sha256"]["archive"] == hashes["tuev-mechanism-grid-20261214.json"], "grid digest")
    require(grid["bootstrap"]["block"] == source["bootstrap"]["block"] ==
            bridge["bootstrap"]["block_rows"] == 368, "legacy block size")
    paths = dict(signals=src / "data/tuev/test_signals.npy", labels=src / "data/tuev/test_labels.npy",
                 indicators=mech / "test_indicators.npz")
    for key, path in paths.items():
        hashes[path.name] = sha(path)
        category = "features" if key == "indicators" else "data"
        require(hashes[path.name] == grid["grid"]["inputs"][path.name] == cluster["sha256"][key]
                == bridge["provenance"][category][path.name], f"{key} digest")
    frontend = mech / "code-snapshot/paclock_bench/models/paclock/frontend/triaxial.py"
    hashes["archived_frontend"] = sha(frontend)
    require("pac_vector = pac_vector.roll(1, dims=0)" in frontend.read_text(), "unexpected swap")
    x = np.load(paths["signals"], mmap_mode="r")
    y = np.load(paths["labels"])
    require(x.shape == (29421, 16, 1000) and y.shape == (len(x),), "unexpected test arrays")
    keys = [hashlib.sha256(a.tobytes(order="C")).digest() for a in x]
    _, first, group = np.unique(keys, return_index=True, return_inverse=True)
    require(len(first) == bridge["provenance"]["waveforms"]["distinct"] == cluster["n_unique"],
            "distinct waveforms")
    with np.load(paths["indicators"]) as data:
        ind = {k: data[k][:, :, 0].astype(float) for k in data.files}
    for k, v in ind.items():
        require(np.array_equal(v[first][group], v, equal_nan=True), f"duplicate indicator {k}")
    q90, windows = gate_report(grid["grid"], ind, first, y)
    q75, _ = gate_report(grid["sensitivity_gate_q75"], ind, first, y)
    require(q90["distinct_pairs"] == cluster["unique_units"] and
            q75["distinct_pairs"] == cluster["q75_unique_units"], "distinct pair counts")
    sizes = {k: dict(rows=int((windows == j).sum()), waveforms=int((windows[first] == j).sum()))
             for j, k in enumerate(WINDOWS)}
    for scope in grid["grid"]["token_readout_delta_beta"].values():
        require(all(sizes[k]["rows"] == scope[k]["windows"] for k in WINDOWS), "window assignments")
    imputed = {k: dict(distinct_pairs=p["n"], missing_carrier=p["missing_carrier"])
               for k, p in zip("ABC", cluster["partitions"]["3"]["profiles"], strict=True)}
    require(sum(r["distinct_pairs"] for r in imputed.values()) == q90["distinct_pairs"]
            and sum(r["missing_carrier"] for r in imputed.values()) == cluster["carrier_missing"]
            == q90["under_4_cycles"]["distinct_pairs"], "cluster missingness")
    swaps = {mode: {f"s{s}": donors(mode, s, path, y, group, grid, source, bridge, hashes["archived_frontend"])
                    for s in (0, 2)} for mode, path in (("shuffled", src), ("same_class", mech))}
    return dict(scope="Post hoc support audit of stored TUEV delta-beta results. No model fitting.",
                sha256=hashes, q90=q90, q75=q75, q90_window_rows=sizes,
                contiguous_fifths=fold_report(group, y, windows, grid["grid"]),
                blocks_368=block_report(group, first, y, windows, bridge),
                swaps=swaps, archived_profile_counts=imputed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--maintenance", type=Path, default=Path(".local/workspace/maintenance"))
    parser.add_argument("--audit", type=Path, default=Path("experiments/audits"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    result = run(args.maintenance, args.audit)
    with args.out.open("x") as f:
        f.write(json.dumps(result, allow_nan=False, indent=2) + "\n")
    print(args.out, sha(args.out))
