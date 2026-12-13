#!/bin/bash
# One coupling-selection arm on Torch: train, then the planned evaluation, in one job.
# Plan: experiments/audits/coupling-selection-plan-20261214.md.
# Account, partition, time and memory are given on the sbatch command line
# (chosen by `sbatch --test-only` probes and recorded in the audit).
#   sbatch -A <account> -p <partition> -t <limit> --mem=<mem> -J <arm> coupling_selection.slurm <arm>
#   arm: tuev-select-{reference,mechanism,pairgate,sourcegate} | tusz-select-{reference,artifactmix,sourcegate}
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --output=/scratch/zz5070/CFM4EEG-select-20261214/logs/%x-%j.out
#SBATCH --error=/scratch/zz5070/CFM4EEG-select-20261214/logs/%x-%j.out
set -euo pipefail
ARM=${1:?arm}
D=/scratch/zz5070/CFM4EEG-select-20261214
source /scratch/zz5070/miniconda3/etc/profile.d/conda.sh
conda activate py312
export PACLOCK_PROC=/scratch/zz5070/CFM4EEG-rebuild-20261021/data
export COUPLING_SELECT_RUNS="$D/runs"
export PYTHONPATH="$D/source"
export OMP_NUM_THREADS=2
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
cd "$D"
sha256sum --quiet -c source.sha256
cd source
echo "host=$(hostname) gpu=$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1) arm=$ARM seed=2 job=${SLURM_JOB_ID:-none}"
if [[ "$ARM" = smoke-* ]]; then
    # Twenty optimizer steps on the GPU: step time and peak memory, no test split.
    exec python -u -m paclock_bench.training.train --config "configs/model/${ARM#smoke-}.yaml" --seed 2 --out "$D/smoke" --smoke-steps 20
fi
NAME=$(python -c "import sys, yaml; print(yaml.safe_load(open(sys.argv[1]))['name'])" "configs/model/$ARM.yaml")
RUN="$D/runs/$NAME/seed2"
if [[ ! -f "$RUN/result.json" ]]; then
    python -u -m paclock_bench.training.train --config "configs/model/$ARM.yaml" --seed 2 --out "$D/runs"
fi
python -u scripts/experiments/coupling_selection_eval.py "$RUN" --device cuda
nvidia-smi --query-gpu=memory.used --format=csv,noheader || true
