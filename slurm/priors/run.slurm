#!/bin/bash
#SBATCH --account=torch_pr_637_tandon_priority
#SBATCH --partition=a100_tandon
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=24:00:00
#SBATCH --output=/scratch/zz5070/CFM4EEG-priors-20261209/train/logs/%x-%j.out
#SBATCH --error=/scratch/zz5070/CFM4EEG-priors-20261209/train/logs/%x-%j.out
set -euo pipefail
study=/scratch/zz5070/CFM4EEG-priors-20261209
train_dir="$study/train"
source /scratch/zz5070/miniconda3/etc/profile.d/conda.sh
conda activate py312
export PACLOCK_PROC=/scratch/zz5070/CFM4EEG-rebuild-20261021/data
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
cd "$train_dir"
sha256sum -c source.sha256
# Each job uses a private checkout of exactly the verified archive.
job_dir="$train_dir/jobs/$SLURM_JOB_ID"
mkdir -p "$job_dir"
mkdir "$job_dir/source"
tar -xzf source.tar.gz -C "$job_dir/source"
cd "$job_dir/source"
export PYTHONPATH="$PWD"
echo "host=$(hostname) gpu=$(nvidia-smi -L) job=$SLURM_JOB_ID"
if [[ "$1" == --smoke ]]; then
    python slurm/priors/synthetic_features.py "$study/synthetic-features"
    python -m scripts.experiments.generate_prior_arms --dataset tuev --out "$job_dir/arms" \
        --feature-root "$study/synthetic-features"
    for arm in none early-frequency-real; do
        python -u -m paclock_bench.training.train --config "$job_dir/arms/tuev-prior-$arm.yaml" \
            --out "$train_dir/smoke/$SLURM_JOB_ID" --smoke-steps 200
    done
else
    exec python -u -m paclock_bench.training.train --config "$1" --out "$train_dir/runs"
fi
