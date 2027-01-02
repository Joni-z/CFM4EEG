# Rotation on a plain Transformer

[Rule](../../../experiments/audits/coupling-rotation-20270102/plan.md) · [design](../../../experiments/audits/coupling-rotation-20270102/design.md)

`train.py` is `../coupling_token/train.py` with an optional rotation input. The run directory also needs `features.py`, `extra.py`, `score.py` and `recipe.json` from `../coupling_token` and `../cross_dataset.py`, all unchanged. `manifest.json` in the output directory lists the SHA-256 of every file used. `check_rotation.py` and `check_pipeline.py` run on synthetic signals only.
