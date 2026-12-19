#!/usr/bin/env bash
#SBATCH -A torch_pr_637_general
#SBATCH -p cpu_short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=5G
#SBATCH -t 00:30:00
#SBATCH -o logs/%x-%A_%a.out
set -euo pipefail
umask 077
export OPENBLAS_NUM_THREADS=$SLURM_CPUS_PER_TASK MKL_NUM_THREADS=$SLURM_CPUS_PER_TASK OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK
export PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
root=/scratch/zz5070
py=$root/miniconda3/envs/py312/bin/python
src=$1
stage=$2
index=${SLURM_ARRAY_TASK_ID:-0}
(cd "$src" && sha256sum --quiet -c SHA256SUMS)
echo "stage=$stage index=$index source=$src job=$SLURM_JOB_ID host=$(hostname) start=$(date -Is)"
case "$stage" in
    inputs|shard|prepare) "$py" "$src/cfc_structure_data.py" "$root" data "$stage" "$index" ;;
    verify) "$py" "$src/cfc_structure_verify_features.py" "$root" data "$index" ;;
    fit|report|check) "$py" "$src/cfc_structure_probe.py" "$root" data "$stage" "$index" ;;
    *) exit 2 ;;
esac
echo "done $(date -Is)"
