"""Reproduce the manuscript's single-run selection from the unmodified ledger.

Run with --write to refresh the presentation index. By default check the index
and the printed comparison tables. No signal or model artifacts are needed.
"""

import argparse
import csv
import io
import json
import math
import re
from collections import defaultdict
from pathlib import Path

import build_main_table as campaign

HERE = Path(__file__).resolve().parent
INDEX = HERE / "single-runs.csv"
TASKS = ("tuev", "tuab", "isruc", "tusz", "iiic", "chbmit")
SHARED = (
    "eegnet",
    "eegconformer",
    "sparcnet",
    "contrawr",
    "cnn_transformer",
    "ffcl",
    "st_transformer",
    "biot",
    "labram",
    "cbramod",
    "eegpt",
    "csbrain",
    "reve",
    "tfm",
)
PRETRAINED = ("biot", "eegpt", "tfm", "labram", "cbramod", "csbrain", "reve")


def metric(row):
    return json.loads(row["config_json"]).get("select_metric", row["primary_metric"])


def best(rows):
    assert len({metric(r) for r in rows}) == 1
    assert all(math.isfinite(float(r["best_val"])) for r in rows)
    return max(rows, key=lambda r: (float(r["best_val"]), -int(r["seed"])))


def collect():
    campaign.ROOT = HERE.parents[2]
    rows = campaign.ledger()
    ledger = {r["record_id"]: r for r in rows}
    selected = {}

    def add(panel, ds, arm, pool, rule="validation", anchor=None):
        choice = best(pool) if anchor is None else anchor
        assert choice in pool and (panel, ds, arm) not in selected
        assert all(
            r["dataset"] == ds and r["status"] == "completed_record" for r in pool
        )
        assert len({r["primary_metric"] for r in pool}) == 1
        assert len({r["record_id"] for r in pool}) == len(pool)
        selected[panel, ds, arm] = {
            "panel": panel,
            "dataset": ds,
            "arm": arm,
            "rule": rule,
            "seed": choice["seed"],
            "selection_metric": metric(choice) if choice["best_val"] else "",
            "validation": choice["best_val"],
            "test_metric": choice["primary_metric"],
            "test": choice["primary_value"],
            "record_id": choice["record_id"],
            "recipe": choice["recipe_id"],
            "candidates": len(pool),
            "candidate_ids": "|".join(sorted(r["record_id"] for r in pool)),
        }
        return choice

    def family(ds, arm):
        name = f"{ds}-range_twoaxis_{arm}_20260917"
        return [
            r
            for r in rows
            if r["run_name"] == name and r["status"] == "completed_record"
        ]

    # Use the complete named benchmark family, including all three TUEV runs.
    campaign.our_groups(rows)
    for ds in TASKS:
        pool = family(ds, "measured")
        assert len(pool) == {"tuev": 3, "chbmit": 2}.get(ds, 1)
        ref = add("couplet", ds, "measured", pool)
        if ds == "tuab":
            continue
        controls = family(ds, "identity") or [
            r for r in rows if r["run_name"] == f"{ds}-twoaxis_identity_torch_20261203"
        ]
        (match,) = [r for r in controls if r["seed"] == ref["seed"]]
        add("couplet", ds, "identity", controls, "match measured", match)

    # Extend the inherited campaign filters to the extra AUROC column.
    campaign.DATASETS["tuab"] = "TUAB"
    try:
        groups = campaign.baseline_groups(rows)
    finally:
        del campaign.DATASETS["tuab"]
    # This table requires matching train, validation and test counts. In
    # particular the separate 23-channel LaBraM TUSZ cohort does not qualify.
    with (HERE / "main-table.csv").open() as f:
        eligible = {
            (r["dataset"], r["model"], r["initialization"]): set(
                r["record_ids"].split("|")
            )
            for r in csv.DictReader(f)
            if r["cohort_evidence"].startswith("all_split_counts_")
        }
    for ds in TASKS[3:]:
        for model in SHARED:
            pool = []
            for (d, m, init), group in groups.items():
                if (d, m) != (ds, model):
                    continue
                key = (campaign.DATASETS[d], campaign.MODELS[m], init)
                if key not in eligible:
                    continue
                assert {r["record_id"] for r in group} == eligible[key]
                pool.extend(group)
            if pool:
                winner = best(pool)
                init = next(
                    i
                    for (d, m, i), g in groups.items()
                    if (d, m) == (ds, model) and winner in g
                )
                add("shared", ds, model, pool, "validation " + init)
    for ds in TASKS[:3]:
        for model in PRETRAINED:
            pool = groups.get((ds, model, "pretrained"), [])
            if (ds, model) == ("tuab", "eegpt"):
                # All three original campaign members. Evaluation cadence differs.
                pool = [
                    r
                    for r in rows
                    if r["source_ref"]
                    == f"{campaign.CAMPAIGN}tuab-eegpt_pretrained/seed{r['seed']}/result.json"
                ]
                assert len(pool) == 3 and len({r["recipe_id"] for r in pool}) == 2
            if pool:
                add("pretrained", ds, model, pool)
    # Use the single native LaBraM result where the campaign lacks an eligible triplet.
    native = ledger["f48f767a23f2b3e80c23"]
    assert ("pretrained", "tuev", "labram") not in selected
    add("native", "tuev", "labram", [native], "only native run", native)
    assert ("shared", "tusz", "labram") not in selected

    hosts = defaultdict(dict)
    with (HERE / "host-transfer-table-20261204.csv").open() as f:
        for row in csv.DictReader(f):
            if row["use_in_proposed_table"] not in ("yes", "paired native seed 0"):
                continue
            candidates = {}
            for seed, rid, score in zip(
                row["seeds"].split("|"),
                row["record_ids_seed_order"].split("|"),
                row["seed_test_values"].split("|"),
                strict=True,
            ):
                r = ledger[rid]
                assert r["seed"] == seed and math.isclose(
                    float(r["primary_value"]), float(score)
                )
                if seed in row["proposed_seed_subset"].split("|"):
                    candidates[seed] = r
            hosts[row["host"], row["dataset"]][row["frontend"]] = candidates
    for (host, ds), arms in hosts.items():
        common = set.intersection(*(set(a) for a in arms.values()))
        seed = best([arms["measured"][s] for s in common])["seed"]
        for arm, candidates in arms.items():
            rule = (
                "validation on common seeds" if arm == "measured" else "match measured"
            )
            add(host, ds, arm, [candidates[s] for s in common], rule, candidates[seed])
    assert selected["couplet", "tuev", "measured"]["seed"] == "2"
    assert selected["couplet", "chbmit", "measured"]["seed"] == "0"
    return selected


def serialize(data):
    stream = io.StringIO()
    writer = csv.DictWriter(
        stream, fieldnames=next(iter(data.values())).keys(), lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(data[k] for k in sorted(data))
    return stream.getvalue()


def value(data, panel, ds, arm="measured"):
    return float(data[panel, ds, arm]["test"])


def diff(data, panel, ds):
    return value(data, panel, ds) - value(data, panel, ds, "identity")


def verify(data):
    text = (HERE.parent / "main.tex").read_text()

    def table(key):
        return text.split(r"\label{" + key + "}", 1)[1].split(r"\end{table", 1)[0]

    def numbers(row):
        return re.findall(r"[+-]?0\.\d+", row)

    assert len(data) == 87
    assert "$+0.068$ and $+0.014$" not in text
    assert "0.0143" in text and "0.7134" in text and "0.6991" in text
    shared = table("tab:same-pipeline")
    printed = [r for r in shared.splitlines() if r.count("&") == 3][1:]
    for model, row in zip((*SHARED, "couplet"), printed, strict=True):
        for ds, cell in zip(TASKS[3:], row.split("&")[1:], strict=True):
            key = (
                ("couplet", ds, "measured")
                if model == "couplet"
                else ("shared", ds, model)
            )
            if key not in data:
                assert "--" in cell
            else:
                assert numbers(cell) == [f"{value(data, *key):.3f}"], (key, cell)
                assert (r"\dagger" in cell) == data[key]["rule"].endswith("pretrained")

    repro = table("tab:app-repro-vs-reported")
    lines = [r for r in repro.splitlines() if r.count("&") == 3][1:]
    for model, row in zip((*PRETRAINED, "couplet"), lines, strict=True):
        for ds, cell in zip(TASKS[:3], row.split("&")[1:], strict=True):
            keys = [
                (p, ds, model)
                for p in ("pretrained", "native")
                if (p, ds, model) in data
            ]
            if model == "couplet":
                keys = [("couplet", ds, "measured")]
            actual = cell if model == "couplet" else cell.rsplit("/", 1)[0]
            assert numbers(actual) == [f"{value(data, *key):.3f}" for key in keys], (
                ds,
                model,
                cell,
            )

    rotation = table("tab:rotation-effect")
    transplant = table("tab:transplants")
    figure = text.split(r"\label{new:fig:rotation}")[0].rsplit(r"\begin{figure}", 1)[1]
    for host in ("couplet", "biot", "cbramod"):
        for ds in TASKS:
            if (host, ds, "measured") not in data:
                continue
            if (host, ds, "identity") in data:
                scores = [
                    f"{value(data, host, ds, a):.4f}" for a in ("measured", "identity")
                ]
                scores.append(f"{diff(data, host, ds):+.4f}")
                assert any(numbers(row) == scores for row in rotation.splitlines()), (
                    host,
                    ds,
                    scores,
                )
                assert scores[-1] in figure, scores[-1]
            if host != "couplet":
                scores = [
                    f"{value(data, host, ds, a):.4f}"
                    for a in ("native", "tfm", "identity", "measured")
                    if (host, ds, a) in data
                ]
                assert any(numbers(row) == scores for row in transplant.splitlines()), (
                    host,
                    ds,
                )
    assert all(
        x not in text
        for x in (
            "0.6988",
            "0.6164",
            "0.6238",
            "0.1555",
            "0.156$",
            "Seed 0 &",
            "tab:app-hosts",
            "tab:app-tuev-seeds",
        )
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without Python optimization.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    data = collect()
    if args.write:
        INDEX.write_text(serialize(data))
    else:
        assert INDEX.read_text() == serialize(data), "Selection index changed"
        verify(data)
    print(
        len(data),
        "single-run records",
        "indexed" if args.write else "verified against tables",
    )
