# MOSAIC-style coupling tokens on our cohorts

[Rule](../../../experiments/audits/mosaic-token-20270102/plan.md) · [design](../../../experiments/audits/mosaic-token-20270102/design.md)

Written from the equations of the anonymous submission; the authors released no code. `mosaic.py` is the plain single-model version, `stacked.py` trains nine models at once and is checked against it. `fused.py` is a CUDA kernel for the soft phase histogram. The `check_*.py` files use synthetic signals only.
