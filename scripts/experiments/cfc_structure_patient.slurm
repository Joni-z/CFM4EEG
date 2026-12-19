#!/usr/bin/env bash
#SBATCH -A torch_pr_637_general
#SBATCH -p cpu_short
#SBATCH -J strY
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=3G
#SBATCH -t 00:30:00
#SBATCH -o logs/%x-%A_%a.out
set -euo pipefail
umask 077
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
root=/scratch/zz5070
(cd "$1" && sha256sum --quiet -c SHA256SUMS)
"$root/miniconda3/envs/py312/bin/python" "$1/cfc_structure_patient.py" "$root" data "$2"
