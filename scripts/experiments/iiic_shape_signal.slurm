#!/bin/bash
# sbatch -A ACCOUNT -p cpu_short -o LOG scripts/experiments/iiic_shape_signal.slurm SOURCE
# SOURCE.sha256 lists the relative paths of all staged files.
#SBATCH --job-name=iiic_shape_signal
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --time=00:50:00
#SBATCH --mem=14G
set -euo pipefail
umask 077
src=$1
root=/scratch/zz5070
base=$root/CFM4EEG-iiic-shape-20261215/signal
attempt=$base/attempt-$SLURM_JOB_ID
mkdir "$attempt"
test ! -e "$base/output" && test ! -L "$base/output" || exit 2
cd "$src"
sha256sum --quiet -c "$src.sha256"
export IIIC_SOURCE_SHA256="$(sha256sum "$src.sha256" | cut -d' ' -f1)"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
"$root/miniconda3/envs/py312/bin/python" -Bu scripts/experiments/iiic_shape_signal.py \
    --plan experiments/audits/iiic-shape-plan-20261215.md \
    --atlas-report experiments/audits/v6-atlas.json \
    --data "$root/CFM4EEG-rebuild-20261021/data/processed/iiic" \
    --atlas-dir "$root/CFM4EEG-v6-atlas-20261215/results/iiic" \
    --out "$attempt/output"
test -s "$attempt/output/receipt.json"
ln -sT "$attempt/output" "$base/output"
