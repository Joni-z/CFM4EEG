#!/bin/bash
#SBATCH --account=torch_pr_637_general
#SBATCH --partition=cpu_short
#SBATCH --cpus-per-task=8
#SBATCH --mem=24G
#SBATCH --time=02:00:00
#SBATCH --array=0-3
#SBATCH --output=logs/columns-%A-%a.log
cd /scratch/zz5070/CFM4EEG-frozen-20261231
N=(tuev iiic hmc sleepedf)
P=/scratch/zz5070/miniconda3/envs/py312/bin/python
$P -B fz_columns.py ${N[$SLURM_ARRAY_TASK_ID]} --workers 8 && $P -B fz_columns.py ${N[$SLURM_ARRAY_TASK_ID]} --check
