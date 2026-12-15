"""Cross-check the public IIIC audit without access to patient records."""

import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "experiments/audits/iiic-shape"
SOURCES = ROOT / "scripts/experiments"


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def read(name):
    return json.loads((DATA / name).read_text())


def test_reports_bind_plan_extractors_and_private_checks():
    stats = read("report.json")
    models = read("checks/models.json")
    signal = read("checks/signal.json")
    replay = read("checks/model-replay.json")
    validation = read("checks/bootstrap.json")
    probes = read("checks/probes.json")
    plan = digest(DATA.parent / "iiic-shape-plan-20261215.md")
    for source in (stats, models, signal):
        assert source["plan_sha256"] == plan
        assert source["manifest_sha256"] == stats["manifest_sha256"]
    assert stats["model_receipt_sha256"] == replay["receipt_sha256"] == digest(DATA / "checks/models.json")
    assert stats["signal_receipt_sha256"] == digest(DATA / "checks/signal.json")
    assert replay["G1_order_labels_identical"] and replay["G1_measured_argmax_disagreements"] == 0
    assert models["label_sha256"] == signal["label_sha256"] and not models["test_evaluated"]
    assert set(signal["splits"]) == {"train", "val"}
    for split in ("train", "val"):
        info = signal["splits"][split]
        assert info["summary_exact"] and info["summary_columns_checked"] == 114
        assert models["signal_sha256"][split] == signal["input_sha256"][split + "_signals.npy"]
    assert probes["plan"] == validation["plan"] == plan
    assert probes["fits"] == stats["arrays_sha256"]["fits.npz"]
    assert probes["predictions"] == stats["arrays_sha256"]["predictions.npz"]
    assert validation["report"] == digest(DATA / "report.json")
    assert validation["status"] == "passed" and len(validation["checks"]) == 3
    for kind, record in validation["checks"].items():
        assert record["summary_count"] == 130 and record["bootstrap_values"] == 88000
        assert record["max_summary_error"] < 1.0e-12
        assert max(record["max_absolute_draw_errors"].values()) < 1.0e-12
        assert kind in stats["analyses"]
    assert len(probes["checks"]) == 24
    assert max(x["max_score_error"] for x in probes["checks"].values()) < 1.0e-10
    assert max(x["gradient_inf"] for x in probes["checks"].values()) < 1.0e-6
    for script, sig in (
        ("models", models["extractor_sha256"]),
        ("signal", signal["script_sha256"]),
        ("stats", stats["source_sha256"]),
        ("verify", validation["source"]),
        ("refit", probes["code"]),
    ):
        assert sig == digest(SOURCES / ("iiic_shape_" + script + ".py"))


def test_published_stage_table_and_error_decomposition():
    report = read("report.json")["analyses"]["block368"]
    rows = (DATA / "analysis-report.md").read_text().splitlines()
    i = next(i for i, line in enumerate(rows) if line.startswith("| Spectral features"))
    keys = ("2v4", "3v5", "morphology", "2v3", "4v5", "spatial")
    arms = ("F", "B", "MI", "identity", "content", "measured", "logit_identity", "logit_measured")
    for line, arm in zip(rows[i : i + 8], arms, strict=True):
        expected = [format(report["auc"][k]["scores"][arm]["value"], ".4f") for k in keys]
        assert [col.strip() for col in line.split("|")[2:-1]] == expected
    tables = [np.array(report["confusions"][arm]) for arm in ("identity", "measured")]
    diff = tables[1] - tables[0]
    assert diff.trace() == -305
    assert diff[2, 2] + diff[4, 4] == -576 and diff[3, 3] + diff[5, 5] == 228
    assert diff[[2, 4], :2].sum() == 323 and diff[2, 4] + diff[4, 2] == 37
    assert diff[2:, 0].sum() == -51 and diff[2:, 1].sum() == 217
    assert diff[:, 5].sum() == 666 and diff[:5, 5].sum() == 417
    for name in ("confusions", "stage-contrasts"):
        image = DATA / "figures" / (name + ".png")
        assert image.read_bytes().startswith(b"\x89PNG") and image.name in "\n".join(rows)


def test_decision_uses_absolute_four_row_rates():
    stats = read("report.json")
    for name in ("block368", "block736", "primary_no_flat"):
        data = stats["analyses"][name]
        assert data["n"] == (15188 if name == "primary_no_flat" else 15778)
        for key in ("2v4", "3v5"):
            comp = data["auc"][key]["contrasts"]
            assert comp["measured-identity"]["value"] > 0 and comp["measured-content"]["value"] > 0
        mean = data["auc"]["morphology"]["contrasts"]
        assert mean["measured-identity"]["ci"][0] > 0
        assert mean["logit_measured-logit_identity"]["value"] <= 0
        cm = np.array(data["confusions"]["measured"])
        row = cm[2:] / cm[2:].sum(1, keepdims=True)
        rates = data["destinations"]["measured"]
        assert row[np.arange(4), [4, 5, 2, 3]].mean() == pytest.approx(rates["morphology"]["value"])
        assert row[:, :2].sum(1).mean() == pytest.approx(rates["other_sz"]["value"])
        assert rates["other_sz"]["value"] > rates["spatial"]["value"] > rates["morphology"]["value"]
        assert rates["morphology"]["value"] > rates["both"]["value"]


def test_post_hoc_decisions_match_full_matrices():
    audit = read("switches.json")
    original = read("report.json")
    provenance = audit["provenance"]
    assert provenance["script_sha256"] == digest(SOURCES / "iiic_shape_switches.py")
    assert provenance["report_sha256"] == digest(DATA / "report.json")
    assert provenance["predictions_sha256"] == original["arrays_sha256"]["predictions.npz"]
    assert audit["axes"] == ["identity", "measured"]
    rows = audit["by_true_class"]
    cube = np.array([rows[key]["identity_by_measured"] for key in original["classes"]])
    for model, axis in (("identity", 2), ("measured", 1)):
        np.testing.assert_array_equal(cube.sum(axis), original["analyses"]["block368"]["confusions"][model])
    assert cube.sum() == 15778
    true, identity, measured = np.indices(cube.shape)
    assert cube[identity != measured].sum() == 3993
    assert cube[(identity != measured) & (true != identity) & (true != measured)].sum() == 996
    lateral = (true == 2) | (true == 4)
    comparison = lateral & (true == identity) & (true != measured)
    assert cube[comparison].sum() == 785
    assert cube[lateral & (true != identity) & (true == measured)].sum() == 209
    assert cube[comparison & (measured < 2)].sum() == 421
    assert cube[comparison & ((measured == 2) | (measured == 4))].sum() == 125
    assert cube[lateral & (true != identity) & (true == measured) & (identity < 2)].sum() == 92
    assert cube[5, 0, 5] == 187


def test_first_draw_checks_compressed_weights_against_literal_repetition():
    receipt = read("checks/literal.json")
    assert receipt["source_sha256"] == digest(SOURCES / "iiic_shape_literal.py")
    assert receipt["input_sha256"]["cache"] == digest(DATA / "checks/probes.json")
    assert receipt["input_sha256"]["refit"] == digest(SOURCES / "iiic_shape_refit.py")
    assert (
        receipt["input_sha256"]["resampling"]
        == read("report.json")["arrays_sha256"]["resampling_block368.npz"]
    )
    assert receipt["draw"] == 0 and receipt["block"] == 368
    pairs = receipt["pairs"]
    assert set(pairs) == {"2v4", "3v5"}
    assert all(v["max_abs_weight_delta"] == 0 for v in pairs.values())
    results = [fit for obj in pairs.values() for fit in obj["fits"].values()]
    assert len(results) == receipt["n_converged"] == 10
    assert all(t["compressed"]["converged"] and t["literal"]["converged"] for t in results)
    assert all(len(t["literal"]["attempts"]) == 1 and not t["compressed"]["retry"] for t in results)
    assert max(abs(t["validation_expansion_delta"]) for t in results) == 0
    delta = max(abs(t["compressed"]["auc"] - t["literal"]["auc"]) for t in results)
    assert delta == pytest.approx(receipt["max_abs_auc_delta"])
    assert delta == pytest.approx(5.587802429096733e-6)


def test_all_training_refits_and_interval_columns():
    from scripts.experiments import iiic_shape_check_refit as checker

    refit = read("refit.json")
    audit = read("checks/refit.json")
    assert audit["status"] == "passed"
    assert audit["merged_sha256"] == digest(DATA / "refit.json")
    assert audit["sacct_sha256"] == digest(DATA / "checks/accounting.txt")
    assert audit["ready_sha256"] == digest(DATA / "checks/probes.json")
    assert audit["checker_sha256"] == digest(SOURCES / "iiic_shape_check_refit.py")
    assert audit["plan"] == refit["plan"] == read("report.json")["plan_sha256"]
    assert audit["code"] == refit["code"] == digest(SOURCES / "iiic_shape_refit.py")
    assert refit["requested"] == refit["completed"] == refit["accepted_prefix"] == 2000
    assert not refit["failures"] and refit["probe_retries"] == refit["excluded_after_gap"] == 0
    assert audit["matched_draws"] == 2000
    assert audit["fit_slots"] == audit["converged_first_attempt"] == 20000
    assert audit["converged_after_retry"] == audit["skipped_slots"] == audit["failed_after_retry"] == 0
    assert audit["summary_validation"]["numeric_checks"] == 72
    assert audit["summary_validation"]["max_absolute_error"] < 1.0e-14
    jobs, resources = checker.accounting((DATA / "checks/accounting.txt").read_bytes())
    assert resources == audit["scheduler"]
    assert len(refit["jobs"]) == audit["matched_jobs"] == resources["allocations"] == 28
    assert resources["elapsed_first_start_to_last_end_seconds"] == 27483
    by_id = {task["job"]: task for task in refit["jobs"]}
    seq = []
    for _, _, label, _, indices in checker.layout():
        job = by_id[jobs[label]["JobIDRaw"]]
        assert job["finished"] and job["cache"] == audit["ready_sha256"]
        assert range(job["start"], job["stop"], job["step"]) == indices
        seq.extend(indices)
    assert sorted(seq) == list(range(2000))
    assert checker.compare(audit["contrasts"], refit["contrasts"])["numeric_checks"] == 72
    appendix = (DATA / "stats-appendix.md").read_text()
    for contrast in refit["contrasts"].values():
        cols = []
        for pair in ("2v4", "3v5", "morphology"):
            cell = contrast[pair]
            assert cell["valid"] == 2000
            lo, hi = cell["ci"]
            cols.append(f"{cell['median']:+.4f} [{lo:+.4f}, {hi:+.4f}]".replace("-", "−"))
        assert " | ".join(cols) in appendix


def test_ledger_recipe_and_local_initialization():
    """Check the current CPU constructor, not the unarchived historical initial states."""
    import csv
    import torch

    from paclock_bench.models.build import build_model

    with (ROOT / "experiments/runs.csv").open(encoding="utf-8-sig", newline="") as f:
        models = read("checks/models.json")
        records = {model["record_id"] for model in models["models"].values()}
        rows = {r["record_id"]: r for r in csv.DictReader(f) if r["record_id"] in records}
    assert set(rows) == records and len(rows) == 2
    configs, states = [], []
    with torch.random.fork_rng(devices=[]):
        for arm in ("measured", "identity"):
            receipt = models["models"][arm]
            row = rows[receipt["record_id"]]
            assert row["dataset"] == "iiic" and row["protocol"] == "protocol_not_bound"
            if arm == "measured":
                assert row["data_binding_kind"] == "timestamp_or_unbound"
            else:
                assert row["data_binding"] == models["manifest_sha256"]
            assert receipt["best_val"] == float(row["best_val"])
            config = row["config_json"]
            assert hashlib.sha256(config.encode()).hexdigest() == receipt["config_sha256"]
            cfg = json.loads(config)
            assert cfg["seed"] == 0 and cfg["model_kwargs"]["pac_token_mode"] == arm
            assert cfg["epochs"] == 20
            if row["n_evals"]:
                assert int(row["n_evals"]) == cfg["epochs"]
            torch.default_generator.manual_seed(cfg["seed"])
            model = build_model(cfg, (16, 2000))
            assert len(dict(model.named_parameters())) == 136
            assert sum(p.numel() for p in model.parameters()) == 1224486
            states.append(model.state_dict())
            clean = json.loads(config)
            for key in ("group", "name", "save_checkpoint"):
                clean.pop(key, None)
            clean["model_kwargs"].pop("pac_token_mode")
            configs.append(clean)
    assert configs[0] == configs[1]
    assert list(states[0]) == list(states[1]) and len(states[0]) == 139
    for key, v in states[0].items():
        w = states[1][key]
        assert v.shape == w.shape and v.dtype == w.dtype and torch.equal(v, w)
