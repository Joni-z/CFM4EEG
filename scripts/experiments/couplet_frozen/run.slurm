#!/bin/bash
#SBATCH --account=torch_pr_637_general
#SBATCH --partition=cpu_short
#SBATCH --cpus-per-task=8
#SBATCH --mem=40G
#SBATCH --time=08:00:00
#SBATCH --output=logs/run-%A-%a.log
# task = cohort*6 + encoder*3 + seed for 0-23 (oof); 24-29 the official IIIC split
cd /scratch/zz5070/CFM4EEG-frozen-20261231
N=(tuev iiic hmc sleepedf); E=(cbramod labram)
i=$SLURM_ARRAY_TASK_ID
if [ $i -lt 24 ]; then A="${N[$((i/6))]} ${E[$((i%6/3))]} $((i%3)) oof"; else j=$((i-24)); A="iiic ${E[$((j/3))]} $((j%3)) official"; fi
export OMP_NUM_THREADS=8 MKL_NUM_THREADS=8
/scratch/zz5070/miniconda3/envs/py312/bin/python -B fz_run.py $A $EXTRA
