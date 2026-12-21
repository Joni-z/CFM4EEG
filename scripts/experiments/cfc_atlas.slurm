#!/usr/bin/env bash
#SBATCH -A torch_pr_637_general
#SBATCH -p l40s_public
#SBATCH --gres=gpu:1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G
#SBATCH -t 02:00:00
#SBATCH -o logs/%x-%j.out
set -euo pipefail
umask 077
export OMP_NUM_THREADS=$SLURM_CPUS_PER_TASK PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
src=$1
script=$2
shift 2
(cd "$src" && sha256sum --quiet -c SHA256SUMS)
echo "script=$script args=$* source=$src job=$SLURM_JOB_ID host=$(hostname) start=$(date -Is)"
/scratch/zz5070/miniconda3/envs/py312/bin/python "$src/$script" /scratch/zz5070 "$@"
echo "done $(date -Is)"
