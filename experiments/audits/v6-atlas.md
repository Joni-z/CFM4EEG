# S1 · Whole-window PAC beyond spectral features on six EEG tasks

[Fixed plan](v6-atlas-plan.md) at `ecee0b6` · [Verified aggregate records](v6-atlas.json) · [Probe and resampling code](../../scripts/experiments/v6_atlas.py)

**Finding.** TUEV and IIIC both showed higher median δ→β modulation index (MI) in periodic discharges than in their respective reference labels. Adding PAC summaries to spectral features increased the held-out κ by 0.0680 and 0.0514, respectively. TUEV showed a small decrease on validation. These comparisons describe information available to linear probes. They do not establish that a rotation-based neural tokenizer benefits from that information.

## Protocol

All probes use class-balanced L2 logistic regression on the original training rows with training-only standardization. **F** contains 96 spectral summaries. **P** contains 18 PAC summaries, from Tort MI on δ→β, θ→γ and α→γ. Each feature contributes six channel summaries (mean, population SD, min, max, median and IQR). **F+P** concatenates them. Each dataset uses one regularization parameter C picked on the validation score for F and reused across arms. The five control probes append jointly permuted P rows to F, with independent permutations by split (seeds 4311–4315). This control preserves the number and joint distribution of PAC columns while disrupting their alignment with the labels and F.

Classes, split sizes, spectral bandwidths and observation lengths follow the [plan](v6-atlas-plan.md). The six cohorts contain 1,151,478 training rows, 293,611 validation rows and 154,323 test rows. ISRUC sequences were flattened to 30 s epochs. TUEV uses event-centred 5 s windows. The remaining tasks use 10 s windows. Trapezoidal PR-AUC groups tied scores. Scores are on windows or epochs, including when the original label is recording-level.

### Validation and training counts

| Dataset | Score | Train | Val | Test | C | F val | P val | F+P val | Δ val |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| TUEV | κ | 68,445 | 15,487 | 29,421 | 0.01 | 0.3042 | 0.1917 | 0.2955 | -0.0088 |
| IIIC | κ | 73,637 | 15,778 | 15,780 | 0.1 | 0.3361 | 0.1547 | 0.3903 | +0.0542 |
| ISRUC | κ | 69,420 | 9,360 | 8,700 | 0.1 | 0.6552 | 0.1338 | 0.6545 | -0.0007 |
| TUSZ | PR-AUC | 326,668 | 156,395 | 46,091 | 0.01 | 0.1087 | 0.0535 | 0.1203 | +0.0115 |
| CHB-MIT enriched | PR-AUC | 316,205 | 21,184 | 17,386 | 0.1 | 0.0430 | 0.0270 | 0.0755 | +0.0325 |
| TUAB legacy | AUROC | 297,103 | 75,407 | 36,945 | 0.1 | 0.8505 | 0.6129 | 0.8521 | +0.0016 |

The four previously archived spectral validation baselines replayed at their recorded values and C. The earlier [validation forecasts](feature-priors-step1-20261209.md) include AAC descriptors in the cross-frequency family and use Gaussian controls. Here P contains only the three PAC descriptors.

### Test scores

Intervals for both contrasts use 2,000 paired nonoverlapping contiguous-block resamples of 368 rows (seed 20261215). The rightmost column compares F+P with the mean of the five permutation scores. The [full output](v6-atlas.json) includes uncertainty on individual scores, the five control scores and all validation selection grids.

| Dataset | F | P | F+P | Δ over F [95%] | Δ over permuted [95%] |
|---|---:|---:|---:|---:|---:|
| TUEV | 0.4614 | 0.3535 | 0.5294 | +0.0680 [+0.0384, +0.0986] | +0.0679 [+0.0380, +0.0987] |
| IIIC | 0.3091 | 0.1666 | 0.3605 | +0.0514 [+0.0323, +0.0700] | +0.0525 [+0.0332, +0.0711] |
| ISRUC | 0.6284 | 0.1363 | 0.6236 | -0.0048 [-0.0131, +0.0027] | -0.0039 [-0.0125, +0.0037] |
| TUSZ | 0.2793 | 0.0804 | 0.2963 | +0.0170 [+0.0049, +0.0347] | +0.0173 [+0.0052, +0.0352] |
| CHB-MIT enriched | 0.1980 | 0.1967 | 0.3300 | +0.1320 [+0.0501, +0.2192] | +0.1343 [+0.0524, +0.2212] |
| TUAB legacy | 0.8151 | 0.5931 | 0.8161 | +0.0009 [-0.0011, +0.0027] | +0.0010 [-0.0010, +0.0027] |

The TUEV increment of +0.0680 in this protocol and +0.102 in the [historical 30-column power study](pac-power-increment-20261123.md) answer related questions. The studies differ in spectral features, channel summaries, regularization and resampling. Their difference cannot be attributed exclusively to spectral dimensionality. On TUEV the validation split is 89.2% background versus 66.8% in test. The split-dependent increments do not support a stable positive gain across all splits.

## Enrichment within each task

For each label, take the median across test windows of channel-mean MI and divide by the corresponding median for the named reference. The primary pair, δ→β, includes 95% paired block intervals. The other pairs are descriptive. In TUEV, pathological pools SPSW, GPED and PLED, and non-brain pools EYEM and ARTF. The periodic groups pool GPED and PLED in TUEV and LPD and GPD in IIIC. Group rows overlap individual labels. No origin label is inferred on the other datasets.

| Dataset | Reference | Label group | Rows | δ→β [95%] | θ→γ | α→γ |
|---|---|---|---:|---:|---:|---:|
| TUEV | BCKG | SPSW | 567 | 1.199 [1.097, 1.695] | 1.492 | 1.243 |
| TUEV | BCKG | GPED | 4,677 | 4.371 [3.164, 5.509] | 5.021 | 2.249 |
| TUEV | BCKG | PLED | 1,998 | 1.892 [1.703, 2.069] | 1.273 | 1.131 |
| TUEV | BCKG | EYEM | 329 | 1.153 [1.093, 1.213] | 1.075 | 1.123 |
| TUEV | BCKG | ARTF | 2,204 | 0.985 [0.886, 1.159] | 1.064 | 1.040 |
| TUEV | BCKG | pathological | 7,242 | 2.831 [1.965, 3.791] | 1.834 | 1.582 |
| TUEV | BCKG | non-brain | 2,533 | 1.000 [0.917, 1.159] | 1.064 | 1.065 |
| TUEV | BCKG | periodic | 6,675 | 3.117 [2.163, 4.234] | 2.070 | 1.738 |
| IIIC | Other | SZ | 3,091 | 1.264 [1.165, 1.370] | 1.145 | 1.018 |
| IIIC | Other | LPD | 2,244 | 1.676 [1.408, 1.956] | 1.075 | 1.048 |
| IIIC | Other | GPD | 2,402 | 1.690 [1.184, 2.370] | 1.193 | 1.125 |
| IIIC | Other | LRDA | 2,407 | 0.849 [0.769, 0.931] | 0.946 | 0.953 |
| IIIC | Other | GRDA | 2,736 | 0.887 [0.828, 0.946] | 0.964 | 0.961 |
| IIIC | Other | periodic | 4,646 | 1.682 [1.400, 1.950] | 1.127 | 1.079 |
| ISRUC | W | N1 | 1,031 | 0.853 [0.680, 0.959] | 0.818 | 0.922 |
| ISRUC | W | N2 | 3,120 | 0.942 [0.739, 1.063] | 0.859 | 0.885 |
| ISRUC | W | N3 | 1,808 | 1.292 [1.015, 1.487] | 0.928 | 0.953 |
| ISRUC | W | REM | 1,393 | 0.935 [0.718, 1.104] | 0.856 | 0.923 |
| TUSZ | Non-seizure | Seizure | 2,727 | 0.935 [0.830, 1.064] | 1.069 | 1.052 |
| CHB-MIT enriched | Non-seizure | Seizure | 276 | 1.843 [1.558, 4.027] | 1.844 | 1.511 |
| TUAB legacy | Normal | Abnormal | 17,038 | 1.026 [0.980, 1.072] | 1.091 | 1.077 |

Across the periodic groups, the δ→β median ratios were 3.117 in TUEV and 1.682 in IIIC. Comparisons use different reference classes, epoch lengths and source material. In TUSZ the seizure/non-seizure δ→β median ratio was 0.935 [0.830, 1.064], while the three-pair PAC block increased test PR-AUC by 0.0170. A univariate class-median ratio and a multivariate prediction increment need not change together. Neither measures oscillatory nesting.

## Sensitivity and data quality

Doubling the block size retains the same underlying model fits. Fill counts refer to individual frequency and PAC feature elements replaced by training window-channel medians across the 19 input features.

| Dataset | 736-row Δ interval | Discarded at 368 / 736 | Number of training / validation / test channel-feature fills |
|---|---:|---:|---:|
| TUEV | +0.0680 [+0.0366, +0.1025] | 0 / 0 | 0 / 0 / 0 |
| IIIC | +0.0514 [+0.0352, +0.0666] | 0 / 0 | 479,864 / 116,432 / 106,096 |
| ISRUC | -0.0048 [-0.0150, +0.0036] | 0 / 0 | 0 / 0 / 0 |
| TUSZ | +0.0170 [+0.0038, +0.0360] | 0 / 0 | 27,930 / 0 / 0 |
| CHB-MIT enriched | +0.1320 [+0.0366, +0.2141] | 0 / 0 | 0 / 0 / 0 |
| TUAB legacy | +0.0009 [-0.0015, +0.0032] | 0 / 0 | 0 / 0 / 0 |

- **TUEV, prespecified.** Giving each of the 3,243 distinct test waveforms total weight one while keeping every annotation and label changed κ from 0.4358 (F) to 0.5160 (F+P), an increment of +0.0803. An independent BLAKE2b grouping reproduced the SHA-256 weighting. See the [post hoc check keeping all copies in the same resampled block](v6-atlas-coblock.md) for paired intervals and the effect on enrichment.
- **IIIC, exploratory.** The test set had 5,584 channel–window entries imputed for every one of the 19 descriptors. All identified channels were flat. After the primary analysis, [the missing-channel check](../../scripts/experiments/v6_atlas_qc.py) excluded 540 affected test rows only, without refitting. Among 15,240 remaining rows the κ increment was +0.0530 [0.0333, 0.0720] and pooled periodic-discharge enrichment was 1.665 [1.394, 1.952]. This checks missingness at test time. It leaves the training distribution unchanged.
- **ISRUC, exploratory.** Resampling ten whole test subjects gave Δκ −0.0048 [−0.0142, +0.0035]. The archived preprocessing log `prep-isruc-363516.out` (SHA-256 `1a123c6c431b536b5ae753432f9343cd184c6940bee7dfaf7d321871d97e3d3e`) and legacy numeric subject sort give 49, 43, 43, 42, 43, 42, 45, 44, 41 and 43 sequences of 20 epochs. This supplementary interval uses the same predictions and 2,000 resamples.
- **Cohort boundaries.** Legacy TUAB has three subjects shared between training and validation, with test disjoint by recorded ID. Enriched CHB-MIT uses only two test subjects, with 162 additional seizure-centred positive windows among 17,386 rows. Its scores apply to that enriched split. TUSZ uses the pinned Torch cache from feature-priors. Matching row counts alone do not establish identity with every historical neural run.
- **Inference.** Contiguous blocks approximate local dependence. They are not patient-level units. Except for the separate ISRUC check, no patient-level interval is claimed. All intervals are descriptive and unadjusted, conditional on the available splits, selected C, fitted probes and permutations. They do not cover cohort selection or training variation. No confirmatory significance tests or across-task rankings were planned.

## Verification

The [independent verifier](../../scripts/experiments/v6_atlas_verify.py) rebuilt all 48 test scores and 480 sampled bootstrap scores with materialized rows and scikit-learn. The maximum absolute discrepancy across the score and ratio checks was 2.23 × 10⁻¹⁶ or smaller. Every primary interval retained 2,000 draws. No fit reached the 1,200-iteration limit.

All manifest hashes and label histograms matched. The four prior cohorts also matched their acceptance hashes for the six raw cache arrays. The standalone extractor matched the archived spectral and PAC blocks in the deterministic 25-row checks on all 12 previously cached splits. The same re-extraction checks covered all six newly computed splits. A separate replay of the original 63-descriptor implementation checked 339 complete sampled windows across all six datasets. Three sampled IIIC windows had nonfinite channel features and were omitted from that raw-summary comparison only. The maximum summary discrepancy was below 2.4 × 10⁻⁷ after float32 interpolation. The primary analyses retain all rows after training-median imputation.

CPU execution on Torch used the cs partition. The 99 extraction shards were Slurm array 26682431. Jobs 26682432–37 prepared the six cohorts, 26682552–57 fitted the probes, 26682612–17 verified them and 26682678 performed the exploratory IIIC check. The aggregate includes software versions, source and input hashes and per-job receipts. No neural models were trained or scored.

## Reproducing this analysis

The [feature script](../../scripts/experiments/v6_atlas_features.py) pins all six input manifests. On Torch, set `root` to the existing private scratch root, with `CFM4EEG-priors-20261209` (including its original scripts, feature files, summaries and baseline receipts), `CFM4EEG-rebuild-20261021/data/processed` for the four cached cohorts, and `data/processed` for the two legacy cohorts. Set `src` to the repository's absolute `scripts/experiments` directory and `out` to a new private output directory. Use the versions recorded in the aggregate JSON. Run the commands below on allocated CPU nodes. Extraction shards are independent and may run concurrently.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
args=(--root "$root" --out "$out")
n=$(python "$src/v6_atlas_features.py" --shard-count)
for ((i=0; i<n; i++)); do
    python "$src/v6_atlas_features.py" "${args[@]}" --extract "$i"
done
for d in tuev iiic tusz chbmit isruc tuab; do
    python "$src/v6_atlas_features.py" "${args[@]}" --prepare "$d"
    OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 OMP_NUM_THREADS=2 \
        python "$src/v6_atlas.py" "${args[@]}" --dataset "$d"
    python "$src/v6_atlas_verify.py" "${args[@]}" --dataset "$d"
done
python "$src/v6_atlas_qc.py" "${args[@]}"
python "$src/v6_atlas_collect.py" "$out" "$out/aggregate.json"
```

The [Slurm entry point](../../scripts/experiments/v6_atlas_slurm.sh) accepts `extract`, `prepare DATASET`, `analyze DATASET` and `verify DATASET`. Place the scripts and a copy of the frozen plan in a private `src/` folder beside the run's `results/` directory. Only aggregate JSON and reports belong in Git. See the [synthetic checks](../../tests/test_v6_atlas.py).
