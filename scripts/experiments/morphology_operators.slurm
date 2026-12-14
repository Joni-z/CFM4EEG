#!/bin/bash
# One job of the morphology-operator ladder on Torch. Plan: experiments/audits/morphology-operators-plan-20261215.md.
# Account, partition, time, memory and job name are given on the sbatch command line.
#   sbatch -A <account> -p <partition> -t <limit> --mem=<mem> -J <name> morphology_operators.slurm <source> <task>
#   source: directory name under $D holding the git archive of one commit (with <source>.sha256)
#   task:   g1-tuev | g1-iiic      gate G1: frozen reference, descriptors, logistic readouts (validation only)
#           step0                  gate G2: every configs/model/*-morph-*.yaml starts as its reference
#           smoke-<config>         twenty optimizer steps: step time and memory, no test split
#           <config>               train one arm (config: file name in configs/model without .yaml)
#           test-<config>          read the test split once for a finished validation-only run
#           reference-<dataset>    test scores of a reference that has none stored
# Twin jobs: the same task may be submitted under two accounts with the same job
# name. The first to start takes the lock, cancels the other and runs; the other
# exits 0 without touching any output.
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --output=/scratch/zz5070/CFM4EEG-morph-20261215/logs/%x-%j.out
#SBATCH --error=/scratch/zz5070/CFM4EEG-morph-20261215/logs/%x-%j.out
set -euo pipefail
SRC=${1:?source}
TASK=${2:?task}
D=/scratch/zz5070/CFM4EEG-morph-20261215
declare -A REFERENCE=(
    [tuev]=/scratch/zz5070/CFM4EEG-select-20261214/runs/tuev-select_reference_torch_20261214/seed2
    [iiic]=$D/reference/iiic-range_twoaxis_measured_20260917/seed0
)
source /scratch/zz5070/miniconda3/etc/profile.d/conda.sh
conda activate py312
export PACLOCK_PROC=/scratch/zz5070/CFM4EEG-rebuild-20261021/data
export COUPLING_SELECT_RUNS=/scratch/zz5070/CFM4EEG-select-20261214/runs
export MORPHOLOGY_REFERENCE=$D/reference
export PYTHONPATH="$D/$SRC"
export OMP_NUM_THREADS=4
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
cd "$D"
sha256sum --quiet -c "$SRC.sha256"
cd "$SRC"
echo "host=$(hostname) gpu=$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1) source=$SRC task=$TASK job=${SLURM_JOB_ID:-none} account=${SLURM_JOB_ACCOUNT:-none}"

take_lock() {   # $1: directory that exists; exits 0 when a twin already started
    if ! mkdir "$1/.started" 2>/dev/null; then
        echo "twin already started ($(cat "$1/.started/job" 2>/dev/null)); exiting without touching outputs"
        exit 0
    fi
    echo "job=${SLURM_JOB_ID:-none} account=${SLURM_JOB_ACCOUNT:-none} partition=${SLURM_JOB_PARTITION:-none} host=$(hostname) start=$(date -Is)" > "$1/.started/job"
    if [[ -n "${SLURM_JOB_ID:-}" ]]; then
        squeue -h -u "$USER" -n "$SLURM_JOB_NAME" -o %i | grep -vx "$SLURM_JOB_ID" | xargs -r scancel || true
    fi
}

if [[ "$TASK" = g1-* ]]; then
    DATASET=${TASK#g1-}
    OUT="$D/g1/$SRC/$DATASET"
    mkdir -p "$OUT"
    take_lock "$OUT"
    python -u scripts/experiments/morphology_g1_extract.py --checkpoint "${REFERENCE[$DATASET]}/best.pt" --out "$OUT/features.npz"
    python -u scripts/experiments/morphology_g1_readout.py --features "$OUT/features.npz" --dataset "$DATASET" --out "$OUT/readout.json"
    nvidia-smi --query-gpu=memory.used --format=csv,noheader || true
    exit 0
fi
if [[ "$TASK" = step0 ]]; then
    mkdir -p "$D/step0/$SRC"
    take_lock "$D/step0/$SRC"
    exec python -u scripts/experiments/morphology_g2.py check --out "$D/step0/$SRC/step0.json" configs/model/*-morph-*.yaml
fi
if [[ "$TASK" = reference-* ]]; then
    DATASET=${TASK#reference-}
    OUT="$D/reference-scores/$DATASET"
    mkdir -p "$OUT"
    take_lock "$OUT"
    exec python -u scripts/experiments/morphology_g2.py test --out "$OUT" "${REFERENCE[$DATASET]}"
fi
CONFIG=${TASK#smoke-}
CONFIG=${CONFIG#test-}
read -r NAME SEED < <(python -c "import sys, yaml; c = yaml.safe_load(open(sys.argv[1])); print(c['name'], c['seed'])" "configs/model/$CONFIG.yaml")
RUN="$D/runs/$NAME/seed$SEED"
if [[ "$TASK" = smoke-* ]]; then
    exec python -u -m paclock_bench.training.train --config "configs/model/$CONFIG.yaml" --seed "$SEED" --out "$D/smoke/$SRC" --smoke-steps 20
fi
if [[ "$TASK" = test-* ]]; then
    mkdir -p "$RUN/test"
    take_lock "$RUN/test"
    exec python -u scripts/experiments/morphology_g2.py test "$RUN"
fi
mkdir -p "$RUN"
take_lock "$RUN"
python -u -m paclock_bench.training.train --config "configs/model/$CONFIG.yaml" --seed "$SEED" --out "$D/runs"
sha256sum "$RUN/best.pt" | tee "$RUN/best.pt.sha256"
nvidia-smi --query-gpu=memory.used --format=csv,noheader || true
