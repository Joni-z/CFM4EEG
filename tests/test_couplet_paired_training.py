"""The comparison rule written before the matched trainings."""
import json

import pytest

from scripts.experiments.couplet_paired_training import ARMS, SEEDS, load, summarize, verdict


@pytest.mark.parametrize("real,passes", [([.5, .5, .5], True), ([.5, .5, .39], True),
                                         ([.9, .3, .3], False), ([.4, .4, .4], False)])
def test_rule_needs_both_means_and_two_seeds(real, passes):
    assert verdict({"off": [.4, .4, .4], "real": real, "perm": [.41, .41, .41]})["pass"] is passes


def write(tmp_path, **change):
    for arm in ARMS:
        for seed in SEEDS:
            cfg = {"name": f"x-{arm}", "seed": seed, "epochs": 2, "lr": .1, "model_kwargs": {}}
            if arm != "off":
                cfg["model_kwargs"]["couplet"] = arm
            curve = [.3, .4 + .1 * (arm == "real")]
            r = {"config": cfg, "seed": seed, "test_evaluated": False, "epochs_run": 2, "best_val": curve[1],
                 "best_val_index": 1, "val_curve": curve, "wall_time_sec": 1., "best_val_metrics": {"balanced_acc": .5}}
            if (arm, seed) == ("real", 1):
                r.update(change.get("result", {}))
                cfg.update(change.get("config", {}))
            folder = tmp_path / f"x-{arm}" / f"seed{seed}"
            folder.mkdir(parents=True)
            (folder / "validation_result.json").write_text(json.dumps(r))
            row = {"confusion": [[3, 1], [0, 4]], "target_counts": [4, 4]}
            (folder / "progress.json").write_text(json.dumps({"history": [row, row]}))


def test_summary_of_complete_runs(tmp_path):
    write(tmp_path)
    s = summarize(load(tmp_path, "x"))
    assert s["rule"]["pass"] and s["mean"]["best"]["real"] == pytest.approx(.5)
    assert s["recall_mean"]["off"] == [.75, 1.] and s["selected_epoch"]["perm"] == [2, 2, 2]


@pytest.mark.parametrize("change", [{"result": {"epochs_run": 1}}, {"result": {"test_evaluated": True}},
                                    {"config": {"lr": .2}}])
def test_incomplete_or_unmatched_runs_are_refused(tmp_path, change):
    write(tmp_path, **change)
    with pytest.raises(ValueError):
        load(tmp_path, "x")
