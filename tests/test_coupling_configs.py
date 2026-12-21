"""The selection arms differ from the recorded recipes by the coupling input alone."""
import csv
import json
from pathlib import Path

import pytest
import torch
import yaml

from paclock_bench.models.build import build_model

ROOT = Path(__file__).resolve().parents[1]
FILES = sorted((ROOT / "configs/coupling").glob("*.yaml"))
SHAPE = {"tuev": (16, 1000), "iiic": (16, 2000), "hmc": (4, 6000)}
RECORDED = {"tuev": "tuev-twoaxis_inject_identity_torch_20261205", "iiic": "iiic-twoaxis_identity_torch_20261203"}
RECIPE = ("batch_size", "epochs", "eval_every_steps", "grad_clip", "label_smoothing", "loss", "lr", "optimizer",
          "patience", "sample_rate", "scheduler", "weight_decay", "num_classes", "seed", "data_root")


def recipe(cfg):
    kwargs = {k: v for k, v in cfg["model_kwargs"].items() if k not in ("window_coupling", "pac_token_mode")}
    return {k: cfg[k] for k in RECIPE}, kwargs


def test_twenty_arms_share_one_recipe_per_cohort():
    csv.field_size_limit(10 ** 8)
    with open(ROOT / "experiments/runs.csv", encoding="utf-8-sig") as f:
        found = {r["run_name"]: json.loads(r["config_json"]) for r in csv.DictReader(f) if r["run_name"] in RECORDED.values()}
    want = {c: recipe(found[name]) for c, name in RECORDED.items()}
    want["hmc"] = recipe(yaml.safe_load((ROOT / "configs/model/hmc-scratch.yaml").read_text()))
    assert len(FILES) == 20
    for path in FILES:
        cfg = yaml.safe_load(path.read_text())
        assert cfg["name"] == path.stem.replace("-", "-coupling-", 1)
        assert recipe(cfg) == want[cfg["dataset"]], path.name
        assert cfg["evaluate_test"] is False and cfg["save_checkpoint"] is True


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.stem)
def test_arm_builds_and_runs(path):
    cfg = yaml.safe_load(path.read_text())
    shape = SHAPE[cfg["dataset"]]
    torch.manual_seed(0)
    model = build_model(cfg, shape).eval()
    assert (model.frontend.window_coupling is not None) == ("window_coupling" in cfg["model_kwargs"])
    with torch.inference_mode():
        assert model(torch.randn(1, *shape)).isfinite().all()
