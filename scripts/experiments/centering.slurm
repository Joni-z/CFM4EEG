#!/bin/bash
# From private work dir: sbatch [resources] SRC/scripts/experiments/centering.slurm SRC STAGE DATASET
#SBATCH -A torch_pr_637_general
#SBATCH -p cpu_short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:35:00
#SBATCH -o logs/%x-%A_%a.out
set -euo pipefail
umask 077
base=$PWD
src=$base/$1
stage=$2
dataset=$3
root=/scratch/zz5070
work=$base/$dataset
id=${SLURM_ARRAY_TASK_ID:-0}
out=$work/$stage-$id-$SLURM_JOB_ID
mkdir "$out"
cd "$src"
sha256sum --quiet -c "$src.sha256"
export PYTHONPATH="$src" OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
echo "stage=$stage dataset=$dataset index=$id source=$1 job=$SLURM_JOB_ID host=$(hostname) start=$(date -Is)"
py=$root/miniconda3/envs/py312/bin/python
case "$stage" in
    inputs) "$py" -Bu scripts/experiments/centering_inputs.py "$root" "$dataset" "$out" ;;
    features) "$py" -Bu scripts/experiments/centering_features.py "$root" "$dataset" "$work" "$out" "$id" ;;
    stats) "$py" -Bu scripts/experiments/centering_stats.py "$root" "$dataset" "$work" "$out" ;;
    cross|tokens) test "$dataset" = iiic; "$py" -Bu scripts/experiments/centering_followup.py "$stage" "$root" "$work" "$out" "$id" ;;
    compare) test "$dataset" = iiic; "$py" -Bu scripts/experiments/centering_compare.py "$root" "$work" "$out" ;;
    aac|aac_fit|aac_collect) test "$dataset" = iiic; "$py" -Bu scripts/experiments/centering_aac.py "$stage" "$root" "$work" "$out" "$id" ;;
    *) exit 2 ;;
esac
ln -sT "$out" "$work/$stage-$id"
echo "end=$(date -Is)"
