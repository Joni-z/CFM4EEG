"""Rebuild the clinical table from the local CFM operator ledger (standard library)."""
import csv
import json
import math
import statistics
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path("/Users/mr.z/Projects/CFM4EEG/cfm-operator")
OUT = Path(__file__).resolve().parent
CAMPAIGN = "145:/data2/zz5070/CFM4EEG-a128-r1-20260916/runs/"
FROZEN = "1f1cc1d:papers/demodulation/evidence/baseline-results.json"
PROTOCOL = {"tuev": "shared16_29421", "chbmit": "legacy_enriched_17386"}


def ledger():
    csv.field_size_limit(sys.maxsize)
    with (ROOT / "experiments/runs.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check(condition, detail):
    if not condition:
        raise ValueError(detail)


def reproduce_frozen(rows):
    frozen = json.loads(subprocess.check_output(["git", "-C", str(ROOT), "show", FROZEN]))
    checked = []
    for model in frozen["rows"]:
        for ds, cell in model["datasets"].items():
            if cell is None:
                continue
            native = ds == "tuev" and model["model"] in ("EEGPT", "LaBraM")
            run_names = {r["run"] for r in cell["runs"]}
            # Recover all completed records of the named run family before checking IDs or scores.
            group = [r for r in rows if r["dataset"] == ds and r["run_name"] in run_names
                     and r["status"] == "completed_record" and (native or
                     (r["source_ref"].startswith(CAMPAIGN) and r["protocol"] == PROTOCOL[ds]))]
            by_id = {r["record_id"]: r for r in group}
            context = (ds, model["model"], model["initialization"])
            check(len(group) == len(by_id) == cell["n"] and set(by_id) ==
                  {r["record_id"] for r in cell["runs"]}, context)
            for expected in cell["runs"]:
                r = by_id[expected["record_id"]]
                check(int(r["seed"]) == expected["seed"] and r["recipe_id"] == cell["recipe_id"]
                      and r["artifact_sha256"] == expected["artifact_sha256"], context)
                cfg = json.loads(r["config_json"])
                params = float(r["n_params_M"]) if r["n_params_M"] else None
                check(params == expected["params_M"] == cell["params_M"] and
                      all(cfg.get(k) == v for k, v in expected["recipe"].items()), context)
                for key, value in expected["test"].items():
                    check(float(r[key]) == value, (context, key))
            for key, expected in cell["summary"].items():
                values = [float(r[key]) for r in group]
                check(abs(statistics.mean(values) - expected["mean"]) < 1e-12, (context, key))
                if len(values) > 1:
                    check(abs(statistics.stdev(values) - expected["sd"]) < 1e-12, (context, key))
                else:
                    check(expected["sd"] is None, (context, key))
            checked.append((context, len(group)))
    print("Frozen reference matched:", len(checked), "cells,", sum(n for _, n in checked), "records")
    return checked


DATASETS = {"tuev": "TUEV", "tusz": "TUSZ", "iiic": "IIIC", "isruc": "ISRUC", "chbmit": "CHB-MIT"}
MODELS = {
    "biot": "BIOT", "labram": "LaBraM", "cbramod": "CBraMod", "eegpt": "EEGPT",
    "reve": "REVE", "tfm": "TFM-Tokenizer", "ffcl": "FFCL", "cnn_transformer": "CNN-Transformer",
    "st_transformer": "ST-Transformer", "contrawr": "ContraWR", "sparcnet": "SPaRCNet",
    "eegnet": "EEGNet", "eegconformer": "EEGConformer", "csbrain": "CSBrain",
    "feat_best": "Handcrafted features (LR/LDA)",
}
FOUNDATION = {"biot", "labram", "cbramod", "eegpt", "reve", "tfm", "csbrain"}
OURS = {
    "tuev": {2: "55ab79f81fa6a6377b3e"}, "tusz": {0: "3a0d527cd2686f53f7ea"},
    "iiic": {0: "5debb59344678e8d4308"}, "isruc": {0: "bb3b9758768984586dd5"},
    "chbmit": {0: "48fea7d9a2325051cf61", 2: "b9cffac1c80c09aa3090"},
}
METRICS = ("balanced_acc", "weighted_f1", "auroc", "accuracy", "average_precision")
SPLITS = ("train", "val", "test")
REVIEW = Path(".local/legacy/reviews/preprocessing-cbramod-20261002")
MANIFEST = {ds: REVIEW / (ds + "-manifest.json") for ds in DATASETS}
MANIFEST["isruc"] = Path(".local/workspace/maintenance/cell-audit-tracker-20261022/artifacts/datasets/isruc/manifest.json")


def read_json(path):
    return json.loads((ROOT / path).read_text())


def one(values):
    values = set(values)
    check(len(values) == 1, f"Inconsistent cell: {values}")
    return values.pop()


def baseline_groups(rows):
    with (ROOT / "experiments/ownership/ownership-runs.csv").open() as f:
        shared = {r["record_id"] for r in csv.DictReader(f) if r["owner"] == "shared"}
    groups = defaultdict(list)
    for r in rows:
        ds, m, name = r["dataset"], r["model_display"], r["run_name"]
        if ds not in DATASETS or r["record_id"] not in shared:
            continue
        check(m in MODELS, ("Unclassified baseline model", m))
        suffix = name.removeprefix(ds + "-")
        # An exact run-directory match excludes archived, tuned and locally pretrained variants,
        # including CSBrain's *_ls0 directory whose internal name equals the canonical name.
        if r["source_ref"] != f"{CAMPAIGN}{name}/seed{r['seed']}/result.json":
            continue
        if m == "biot" and suffix == "biot_prest16":
            init = "pretrained"
        elif m in FOUNDATION and suffix in (m + "_scratch", m + "_pretrained"):
            init = suffix.rsplit("_", 1)[1]
        elif m not in FOUNDATION and suffix == m:
            init = "no pretraining" if m == "feat_best" else "scratch"
        else:
            continue
        if r["status"] != "completed_record" or r["evidence_type"] != "clinical_run":
            continue
        if ds in PROTOCOL and r["protocol"] != PROTOCOL[ds]:
            continue
        groups[(ds, m, init, r["recipe_id"])].append(r)
    result = {}
    for (ds, m, init, recipe), group in groups.items():
        seeds = {r["seed"] for r in group}
        check(len(seeds) == len(group), (ds, m, init, recipe, "duplicate seeds"))
        if len(seeds) < 3:
            continue
        key = ds, m, init
        check(key not in result, ("Ambiguous canonical recipe", key))
        result[key] = sorted(group, key=lambda r: int(r["seed"]))
    return result


def our_groups(rows):
    result, extra = {}, []
    for ds, ids in OURS.items():
        name = ds + "-range_twoaxis_measured_20260917"
        family = [r for r in rows if r["dataset"] == ds and r["run_name"] == name]
        group = []
        for r in family:
            seed = int(r["seed"])
            cfg = json.loads(r["config_json"])
            check(r["status"] == "completed_record" and cfg["seed"] == seed and cfg["model"] == "paclock"
                  and cfg["model_kwargs"]["space_over_bands"] is True
                  and cfg["model_kwargs"]["pac_token_mode"] == "measured"
                  and not cfg.get("pretrained") and not cfg.get("checkpoint")
                  and (ds not in PROTOCOL or r["protocol"] == PROTOCOL[ds]), (ds, seed))
            if seed in ids:
                check(r["record_id"] == ids[seed], (ds, seed, "wrong owner ID"))
                group.append(r)
            else:
                extra.append(r)
        check({r["record_id"] for r in group} == set(ids.values()), (ds, "missing owner ID"))
        result[ds, "cfft", "scratch"] = sorted(group, key=lambda r: int(r["seed"]))
    return result, extra


def split_counts(doc):
    result = {}
    for split, counts in doc.get("class_counts", {}).items():
        if counts and isinstance(counts[0], list):
            counts = [n for _, n in sorted(counts)]
        result[split] = counts
    return result


def stats(values):
    return (statistics.mean(values) if values else "",
            statistics.stdev(values) if len(values) > 1 else "", len(values))


def build():
    rows = ledger()
    reproduce_frozen(rows)
    frozen = json.loads(subprocess.check_output(["git", "-C", str(ROOT), "show", FROZEN]))
    frozen_ids = {r["record_id"] for m in frozen["rows"] for cell in m["datasets"].values()
                  if cell for r in cell["runs"]}
    with (ROOT / "experiments/source-records.jsonl").open() as f:
        source = {r["artifact_sha256"]: r for r in map(json.loads, f)}
    selected = baseline_groups(rows)
    ours, extra = our_groups(rows)
    selected.update(ours)
    clock = read_json("experiments/audits/tuev-main-checkpoint-20261123.json")["decision"]
    output = []
    for (ds, model, init), group in selected.items():
        ref = read_json(MANIFEST[ds])
        expected = {s: [v for _, v in sorted(ref["splits"][s]["class_counts"].items())] for s in SPLITS}
        configs, counts, dates, roots, selection, fields = [], [], [], [], [], defaultdict(list)
        for r in group:
            src = source[r["artifact_sha256"]]
            doc = src["document"]
            cfg = json.loads(r["config_json"])
            check(doc["config"] == cfg and doc["test"] == json.loads(r["metrics_json"])
                  and int(doc["seed"]) == int(r["seed"]) and doc["name"] == r["run_name"],
                  (r["record_id"], "source record differs"))
            configs.append(cfg)
            counts.append(split_counts(doc))
            dates.append(doc.get("data_manifest_created") or "")
            roots.append("/".join(cfg.get("data_root", "").split("/")[-2:]))
            key = cfg.get("select_metric", doc["primary_metric"])
            if doc.get("selected_validation"):
                check(doc["selected_validation"]["selection_metric"] == key, r["record_id"])
            selection.append(key)
            check(r["primary_metric"] == doc["primary_metric"], r["record_id"])
            for m in ("primary",) + METRICS:
                k = doc["primary_metric"] if m == "primary" else m
                value = doc["test"].get(k)
                if value is not None:
                    check(float(r[k]) == value and math.isfinite(value), (r["record_id"], k))
                    if m == "primary":
                        check(float(r["primary_value"]) == value, r["record_id"])
                elif m == "accuracy" and r["record_id"] == clock["ledger_record_id"]:
                    check(all(clock["test"][k] == v for k, v in doc["test"].items()), "TUEV replay differs")
                    value = clock["test"]["accuracy"]
                if value is not None:
                    fields[m].append(value)

        cnt = json.loads(one(json.dumps(v, sort_keys=True) for v in counts))
        date = one(dates)
        test_n = sum(cnt["test"]) if "test" in cnt else ""
        check(all(str(test_n) == r["test_windows"] for r in group), (ds, model, "test count"))
        if not test_n:
            evidence = "test_count_unrecorded"
        elif cnt["test"] != expected["test"]:
            evidence = "different_test_cohort"
        elif cnt != expected:
            evidence = "test_counts_match_train_or_val_differs"
        elif date == ref["created_utc"]:
            evidence = "all_split_counts_and_manifest_timestamp_match"
        elif not date:
            evidence = "all_split_counts_match_manifest_unbound"
        else:
            evidence = "all_split_counts_match_manifest_timestamp_differs"
        cfg = configs[0]
        for k in ("sample_rate", "loader", "loader_divisor", "val_subsample", "flatten_sequences"):
            one(c.get(k) for c in configs)
        ids = [r["record_id"] for r in group]
        if ds == "tuev" and model == "eegpt":
            reference = "campaign adapter; frozen cell used native seed 0"
        elif set(ids) <= frozen_ids:
            reference = "matches frozen cell"
        else:
            reference = ""
        item = dict(dataset=DATASETS[ds], model="CfFT (two-axis)" if model == "cfft" else MODELS[model],
                    initialization=init, primary_metric=group[0]["primary_metric"])
        item["primary_mean"], item["primary_sd"], item["n"] = stats(fields["primary"])
        check(item["n"] == len(group), ids)
        for m in METRICS:
            item[m+"_mean"], item[m+"_sd"], item[m+"_n"] = stats(fields[m])
        item.update(run_name=one(r["run_name"] for r in group), recipe_id=one(r["recipe_id"] for r in group),
                    seeds="|".join(r["seed"] for r in group), record_ids="|".join(ids),
                    ledger_protocol=one(r["protocol"] for r in group),
                    comparison_use="separate only" if evidence in {"test_count_unrecorded","different_test_cohort"}
                    else "descriptive comparison", cohort_evidence=evidence,
                    test_windows=test_n, train_class_counts=json.dumps(cnt.get("train", [])),
                    val_class_counts=json.dumps(cnt.get("val", [])), test_class_counts=json.dumps(cnt.get("test", [])),
                    manifest_created_recorded=date, data_root_suffix=one(roots), loader=cfg.get("loader") or
                    ("feature script" if model == "feat_best" else "default"),
                    checkpoint_selection_metric=one(selection), validation_subsample_cap=cfg.get("val_subsample") or "",
                    eval_every_steps=cfg.get("eval_every_steps"), batch_size=cfg.get("batch_size"),
                    validation_evaluations="|".join(r["n_evals"] for r in group), frozen_reference=reference)
        # These describe the stored input, before model-specific transformations. The
        # linkage to each result is graded separately by cohort_evidence.
        shape = ref["splits"]["test"]["shape"]
        root = item["data_root_suffix"].split("/")[0]
        norm = ref["protocol"]["normalization"]
        if root == "processed_labram":
            channels, norm = 23, "physical uV; LaBraM loader /100"
        elif root == "processed_biot":
            channels, norm = 16, "resampled uV; BIOT loader Q95 per channel/window"
        elif root == "processed":
            channels = shape[-2]
            norm = {"div100": "stored uV/100", "q95": "stored Q95 per channel/window"}[norm]
            if cfg.get("loader") in {"biot", "tfm"}:
                norm += "; loader applies channel/window Q95"
            if cfg.get("loader") == "labram":
                norm += f"; loader divides by {cfg.get('loader_divisor', 100):g}"
        else:
            channels, norm = "", "run input unbound; train-fitted feature StandardScaler in script"
        siblings = [r for r in extra if model == "cfft" and r["dataset"] == ds]
        item.update(input_channels_contract=channels,
                    stored_rate_hz_contract=ref["protocol"]["sample_rate"] if root else "",
                    window_seconds_contract=ref["protocol"]["window_sec"] if root else "",
                    input_normalization_contract=norm,
                    other_family_seeds="|".join(r["seed"] for r in siblings),
                    other_family_record_ids="|".join(r["record_id"] for r in siblings))
        output.append(item)
    rank = {v: i for i,v in enumerate(DATASETS.values())}
    output.sort(key=lambda r: (rank[r["dataset"]], r["model"] != "CfFT (two-axis)", r["model"],
                               r["initialization"] != "scratch", r["initialization"]))
    return output, extra


if __name__ == "__main__":
    table, other = build()
    with (OUT / "main-table.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    print(len(table), "cells,", sum(r["n"] for r in table), "selected records")
    for ds in DATASETS.values():
        cells = [r for r in table if r["dataset"] == ds]
        best = max((r for r in cells if r["model"] != "CfFT (two-axis)" and
                    r["comparison_use"] == "descriptive comparison"), key=lambda r: r["primary_mean"])
        print(ds, len(cells), cells[0]["primary_mean"], cells[0]["primary_sd"], best["model"],
              best["initialization"], best["primary_mean"], best["primary_sd"])
    for r in other:
        print("Other CfFT seed:", r["dataset"], r["seed"], r["record_id"], r["primary_value"])
