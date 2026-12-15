#!/bin/bash
# sbatch -A ACCOUNT -p PARTITION -o LOG scripts/experiments/iiic_shape_models.slurm SOURCE
# SOURCE has an adjacent SOURCE.sha256 manifest with paths relative to SOURCE.
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=01:00:00
#SBATCH --job-name=iiic_shape_models
set -euo pipefail
umask 077
src=${1:?absolute source directory}
root=/scratch/zz5070
base=$root/CFM4EEG-iiic-shape-20261215/models
attempt=$base/attempt-${SLURM_JOB_ID:?}
mkdir "$attempt"
test ! -e "$base/output" && test ! -L "$base/output" || exit 2
cd "$src"
sha256sum -c --quiet "$src.sha256"
export IIIC_SOURCE_SHA256="$(sha256sum "$src.sha256" | cut -d' ' -f1)"
export PYTHONPATH="$src"
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
"$root/miniconda3/envs/py312/bin/python" -Bu scripts/experiments/iiic_shape_models.py \
    --data "$root/CFM4EEG-rebuild-20261021/data/processed/iiic" \
    --measured "$root/CFM4EEG-morph-20261215/reference/iiic-range_twoaxis_measured_20260917/seed0/best.pt" \
    --identity "$root/CFM4EEG-identity-20261203/runs/iiic-twoaxis_identity_torch_20261203/seed0/best.pt" \
    --out "$attempt/output"
test -s "$attempt/output/receipt.json"
ln -sT "$attempt/output" "$base/output"
