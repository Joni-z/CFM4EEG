#!/usr/bin/env bash
# sbatch -A ACCOUNT -p PARTITION -o LOG scripts/experiments/iiic_shape_stats.slurm SOURCE
# SOURCE.sha256 lists script and plan paths relative to SOURCE.
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=12G
#SBATCH --time=00:55:00
#SBATCH --job-name=iiic_shape_stats
set -euo pipefail
umask 077
src=${1:?absolute source directory}
root=/scratch/zz5070
base=$root/CFM4EEG-iiic-shape-20261215
attempt=$base/stats/attempt-${SLURM_JOB_ID:?}
mkdir "$attempt"
test ! -e "$base/stats/output" && test ! -L "$base/stats/output" || exit 2
cd "$src"
sha256sum -c --quiet "$src.sha256"
export IIIC_SOURCE_SHA256="$(sha256sum "$src.sha256" | cut -d' ' -f1)"
export OPENBLAS_NUM_THREADS=${SLURM_CPUS_PER_TASK:-1}
export OMP_NUM_THREADS=$OPENBLAS_NUM_THREADS
export MKL_NUM_THREADS=$OPENBLAS_NUM_THREADS
"$root/miniconda3/envs/py312/bin/python" -Bu scripts/experiments/iiic_shape_stats.py \
  --models "$base/models/output" --signal "$base/signal/output" \
  --out "$attempt/output" --plan experiments/audits/iiic-shape-plan-20261215.md
test -s "$attempt/output/report.json"
ln -sT "$attempt/output" "$base/stats/output"
