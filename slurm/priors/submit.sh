#!/bin/bash
# Pass one or more generated arm YAMLs. Each job receives a content-bound copy.
set -euo pipefail
train_dir=/scratch/zz5070/CFM4EEG-priors-20261209/train
(( $# > 0 )) || { echo "usage: $0 ARM.yaml [ARM.yaml ...]" >&2; exit 2; }
for config in "$@"; do
    [[ -f "$config" ]] || { echo "missing config $config" >&2; exit 2; }
done
for config in "$@"; do
    digest=$(sha256sum "$config" | cut -d' ' -f1)
    name=$(basename "$config" .yaml)
    destination="$train_dir/submitted/$digest"
    mkdir -p "$destination"
    cp -n "$config" "$destination/$name.yaml"
    [[ $(sha256sum "$destination/$name.yaml" | cut -d' ' -f1) == "$digest" ]]
    sbatch --parsable --job-name="$name" "$train_dir/run.slurm" "$destination/$name.yaml"
done
