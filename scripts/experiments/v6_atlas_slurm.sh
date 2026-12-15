#!/usr/bin/env bash
# Standalone Torch batch worker. Submit from scratch with scripts and plan in src/.
set -euo pipefail
root=${ATLAS_DATA_ROOT:-/scratch/zz5070}
py=${ATLAS_PYTHON:-$root/miniconda3/envs/py312/bin/python}
export OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}
export MKL_NUM_THREADS=$OPENBLAS_NUM_THREADS
export OMP_NUM_THREADS=$OPENBLAS_NUM_THREADS
export PYTHONDONTWRITEBYTECODE=1
export PYTHONUNBUFFERED=1
echo 'ca5485b96794a852ce8435733900414c14c34d37e121d8ec9c0ec4eb4bec54d4  src/v6-atlas-plan.md' | sha256sum -c -
args=(--root "$root" --out results)
case "$1" in
  extract) exec "$py" src/v6_atlas_features.py "${args[@]}" --extract "$SLURM_ARRAY_TASK_ID" ;;
  prepare) exec "$py" src/v6_atlas_features.py "${args[@]}" --prepare "$2" ;;
  analyze) exec "$py" src/v6_atlas.py "${args[@]}" --dataset "$2" ;;
  verify) exec "$py" src/v6_atlas_verify.py "${args[@]}" --dataset "$2" ;;
  *) echo "Unknown stage $1" >&2; exit 2 ;;
esac
