#!/usr/bin/env bash
# sbatch -A ACCOUNT -p PARTITION -o LOG [--array=0-N] [--time=HH:MM:SS] \
#   iiic_shape_qa.slurm ABSOLUTE_SNAPSHOT verify|prepare|run|merge ...
# Use a fresh directory for each execution. No per-window outputs leave Torch.
#SBATCH --job-name=iiic_shape_qa
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --time=00:30:00
#SBATCH --mem=8G
set -euo pipefail
umask 077
src=${1:?absolute source directory}
mode=${2:?mode}
shift 2
root=/scratch/zz5070
base=$root/CFM4EEG-iiic-shape-20261215
cd "$src"
sha256sum --quiet -c "$src.sha256"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1
python=("$root/miniconda3/envs/py312/bin/python" -Bu)
program=scripts/experiments/iiic_shape_refit.py
inputs=(--models "$base/models/output" --signal "$base/signal/output" --stats "$base/stats/output")
echo "source $(sha256sum "$src.sha256") job ${SLURM_JOB_ID:?} mode $mode"
case $mode in
    verify)
        "${python[@]}" scripts/experiments/iiic_shape_verify.py "${inputs[@]}" --out "$1"
        ;;
    prepare)
        "${python[@]}" "$program" prepare "${inputs[@]}" --out "$1"
        ;;
    run)
        # CACHE PARENT FIRST STOP STEP SECONDS. Each array member owns one stride.
        cache=$1
        parent=$2
        index=${SLURM_ARRAY_TASK_ID:-0}
        first=$(($3 + index))
        (( index < $5 ))
        "${python[@]}" "$program" run --cache "$cache" --out "$parent/part-$index" \
            --start "$first" --stop "$4" --step "$5" --seconds "$6"
        ;;
    merge)
        # CACHE NEW_OUT PART_0 ... PART_N
        "${python[@]}" "$program" merge --cache "$1" --out "$2" --runs "${@:3}"
        ;;
    *)
        echo "Unknown mode: $mode" >&2
        exit 2
        ;;
esac
