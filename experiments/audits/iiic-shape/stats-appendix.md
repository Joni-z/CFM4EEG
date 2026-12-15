# IIIC waveform contrasts · statistics and provenance

[Interpretation](analysis-report.md) · [Frozen exploratory plan](../iiic-shape-plan-20261215.md) · [Fixed-fit estimates and intervals](report.json) · [Probe refits](refit.json) · [Figures](figure-catalog.md)

## Scope and replay

Use the 16-lead, 200 Hz, 10 s bipolar cache. The SHA-256 of its manifest is `3c9d3e148c6cb3f07d4e7861d321bf5a47bbba9327897850b265b6f2d71ab715`. Both workers matched the original waveform and label digests in the two allowed splits. The [label audit](../v6-iiic.md) documents the vote columns. Labels 0 through 5 denote Other, SZ, LPD, GPD, LRDA and GRDA. All training and validation arrays stay in the original order.

| Input | Train | Validation |
|---|---:|---:|
| All six classes | 73,637 | 15,778 |
| LPD vs LRDA | 21,696 | 4,647 |
| GPD vs GRDA | 23,979 | 5,138 |
| LPD vs GPD | 21,672 | 4,642 |
| LRDA vs GRDA | 24,003 | 5,143 |
| Any flat lead | 2,547 | 590 |

The four comparisons overlap by construction. Each uses every window with one of its two true labels, first label positive. Other and SZ remain in the full decisions.

| [Ledger record](../../runs.csv) | Seed | Original hardware | Selected epoch | Replay validation κ | 95% block interval |
|---|---:|---|---:|---:|---:|
| Rotated `5debb59344678e8d4308` | 0 | MI210 | 16 | 0.538761 | [0.4888, 0.5864] |
| Identity `5c70a5e64af509aed8be` | 0 | H100 | 6 | 0.562905 | [0.5090, 0.6142] |

Both [checkpoint digests and configuration hashes](checks/models.json) matched. Each strict state load covered 139 tensors. On the same L40S with batches of 32, both κ values reproduced the ledger to 12 decimal places. An [independent replay check](checks/model-replay.json) verified ten output arrays. The earlier measured-model export with a different batch size had identical label order and 0/15,778 argmax disagreements, with a maximum absolute logit difference of 1.43 × 10⁻⁶.

The two ledger configurations differ in `pac_token_mode`, group, name and checkpoint-saving flag. Both were configured for 20 epochs with batch size 32, AdamW, a starting learning rate of 10⁻⁴, cosine scheduling and the same augmentation settings. A [CPU constructor check](../../../tests/test_iiic_shape_evidence.py) with each ledger config and the same PyTorch seed reproduced identical keys, shapes, dtypes and values across all 139 initial state entries, including 136 learned parameter tensors (1,224,486 scalars). This verifies the present constructor. The historical runs used different hardware. Their original initial tensors and matching batch sequences could not be verified.

Both records use `protocol_not_bound` in the ledger. The rotated record links to a creation timestamp, the identity record to a manifest hash. The [prior comparison](../identity-controls-20261203.md) checked the creation time and class counts and records completion of 20 epochs for both runs. The identity ledger row leaves the evaluation count blank. We can verify a common hashed input for this replay, while the exact original training arrays for the older record remain unverified.

## Features, probe fits and decisions

- The [signal replay](checks/signal.json) recomputed 19 descriptors per channel and 114 summaries per window. All 89,415 rows matched the v6 summaries exactly. F uses the 96 spectral columns. The whole-window MI block uses the mean, population SD, minimum, maximum, median and interquartile range of 18-bin δ→β Tort MI across leads. The v6 summaries retain their training-set imputation.
- B adds 16 absolute left–right differences of natural log power, eight homologous lead pairs in each of [0.5, 4) and [13, 30) Hz. Each band sums squared raw FFT magnitudes. Either flat or unavailable lead makes its difference missing. A flat lead has zero range over the full 10 s.
- Each token block contributes 2,048 columns. Average the pre-position frontend grid over 16 channels and 40 patches, retaining 16 bands × 128 coordinates. For the rotated model, also take the interleaved complex content before rotation. On the first batch of each split, this pooled content exactly matched the same weights with unit phase. The original classifier only scored unmodified validation inputs. Its first-batch logits were unchanged by feature capture.
- For each pair, fit F, B, B + MI and B with each of the three token blocks separately. Fit remaining median imputation and column standardization on that training pair. Use balanced L2 logistic regression with an intercept, C = 0.1, L-BFGS and tolerance 10⁻⁶. All 24 fits converged in 202–1,163 iterations at the initial 5,000 cap. The [coefficient check](checks/probes.json) reconstructed each design and its validation scores. Maximum score discrepancy was 3.20 × 10⁻¹⁴. The largest absolute component of the weighted mean loss gradient including the penalty was 9.98 × 10⁻⁷ after rounding.
- For the trained networks use the first class logit minus the second, with no filtering on the prediction. Compute AUROC with half credit for ties. For six-way decisions use the argmax over all logits and ordinary unweighted Cohen κ. Separate probes, logits and decisions answer different questions.

## Paired uncertainty

No verifiable patient-to-row map was available. Patient membership lists identify splits only. The primary analysis groups the original ordered validation sequence into 43 contiguous blocks of 368 windows, keeping the short final block. The 736-window check uses 22 blocks. Draw the full set of blocks with replacement 2,000 times per scheme, resetting NumPy's default random generator to 20261215 each time. Apply the same row multiplicities to all models and comparisons before filtering labels. Calculate both paired differences and equal-weight means within each draw. The two-sided percentile interval uses the 2.5th and 97.5th percentiles.

All 390 fixed-fit intervals retained 2,000/2,000 draws. They condition on the fitted networks and probes. They approximate local dependence and cannot measure between-patient variation or training randomness. Only the mean waveform difference in logit AUROC was primary. The other estimates are descriptive, without multiplicity correction.

| Difference in AUROC, rotated minus comparator | Identity probe | Same-weight pre-rotation probe | Identity logit margin |
|---|---:|---:|---:|
| LPD vs LRDA | +0.0734 [+0.0320, +0.1243] | +0.0725 [+0.0341, +0.1180] | −0.0278 [−0.0517, −0.0099] |
| GPD vs GRDA | +0.0471 [+0.0278, +0.0726] | +0.0444 [+0.0260, +0.0681] | −0.0037 [−0.0096, +0.0021] |
| Waveform mean | +0.0603 [+0.0384, +0.0870] | +0.0585 [+0.0381, +0.0831] | −0.0158 [−0.0276, −0.0064] |
| LPD vs GPD | +0.0082 [−0.0030, +0.0200] | +0.0075 [−0.0047, +0.0196] | −0.0059 [−0.0158, +0.0007] |
| LRDA vs GRDA | −0.0054 [−0.0197, +0.0073] | −0.0051 [−0.0157, +0.0059] | +0.0003 [−0.0175, +0.0157] |
| Spatial mean | +0.0014 [−0.0075, +0.0099] | +0.0012 [−0.0065, +0.0092] | −0.0028 [−0.0126, +0.0051] |
| Waveform minus spatial | +0.0589 [+0.0344, +0.0886] | +0.0573 [+0.0350, +0.0832] | −0.0130 [−0.0259, +0.0008] |

All probes in these contrasts include B. With B as the comparator, the waveform gains were +0.0573 [+0.0381, +0.0819] for MI, +0.1079 [+0.0783, +0.1424] for rotated tokens, +0.0477 [+0.0217, +0.0740] for identity tokens and +0.0495 [+0.0256, +0.0745] for pre-rotation content.

| Sensitivity check | Token waveform ΔAUROC vs identity | Logit waveform ΔAUROC vs identity | Six-class Δκ |
|---|---:|---:|---:|
| Primary, 15,778 windows | +0.0603 [+0.0384, +0.0870] | −0.0158 [−0.0276, −0.0064] | −0.0241 [−0.0413, −0.0070] |
| 736-window blocks | +0.0603 [+0.0415, +0.0824] | −0.0158 [−0.0241, −0.0074] | −0.0241 [−0.0394, −0.0077] |
| Exclude any flat lead, 15,188 windows | +0.0607 [+0.0385, +0.0875] | −0.0155 [−0.0274, −0.0062] | −0.0270 [−0.0453, −0.0090] |

The last check keeps the original fits and 368-window draws, excluding 254 Other, 286 SZ, 8 LPD, 1 GPD, 31 LRDA and 10 GRDA windows. The number of blocks changes interval widths. Only exclusion changes the validation population.

<a id="errors"></a>
## Error counts

Each cell gives identity → rotated. Percentages in the [matrices](figures/confusions.png) divide by all windows of the true class. Other and SZ predicted labels are separate below and combined for the planned decision criterion.

| True label (n) | Correct | Wrong waveform only | Wrong space only | Both wrong | Other | SZ |
|---|---:|---:|---:|---:|---:|---:|
| LPD (2,240) | 1745 → 1522 | 87 → 91 | 152 → 165 | 11 → 56 | 113 → 175 | 132 → 231 |
| LRDA (2,407) | 1218 → 865 | 138 → 171 | 312 → 468 | 2 → 4 | 387 → 432 | 350 → 467 |
| GPD (2,402) | 1895 → 1874 | 73 → 85 | 6 → 14 | 5 → 0 | 89 → 76 | 334 → 353 |
| GRDA (2,736) | 1635 → 1884 | 177 → 207 | 189 → 84 | 53 → 42 | 484 → 339 | 198 → 180 |

For the four focal classes, the change in correct decisions was −348. The true Other and SZ rows contributed +21 and +22 correct decisions. Over all six labels this gives 10,053 → 9,748 (−305). The planned error ranking uses absolute row probabilities in the rotated model, with each focal row weighted equally. After excluding windows with any flat lead, the three largest errors still had the same order, Other/SZ 22.93%, spatial 7.64% and waveform 5.56%.

<a id="paired"></a>
### Paired decision counts · post hoc

After seeing the two marginal confusion matrices in `7d8627d`, we specified a descriptive check of the net counts. A loss and a recovery on different windows can cancel. For each true class on the same 15,778 validation windows, tabulate the identity prediction against the rotated prediction. Reconcile both margins, report agreement, both correct, correct only under identity, correct only under rotation, and both wrong. Split the two directions of discordant correctness for the focal classes by the erroneous prediction (Other, SZ, waveform, space, both attributes). Report only aggregate counts. This check adds no inferential endpoints and leaves the [frozen plan](../iiic-shape-plan-20261215.md) and its decision intact.

We fixed this scope in `747183c` before tabulating the paired decisions. Torch CPU job `26712920` ran the [paired comparison](../../../scripts/experiments/iiic_shape_switches.py) in two seconds. The labels and both models' validation logits matched the archived prediction arrays element by element. Summing each [paired table](switches.json) over the other prediction axis reproduced both original confusion matrices exactly.

| True class | Both correct | Only identity correct | Only rotated correct | Both wrong | Same prediction | Different predictions, both wrong |
|---|---:|---:|---:|---:|---:|---:|
| Other | 1,074 | 395 | 416 | 1,016 | 1,897 | 193 |
| SZ | 1,844 | 247 | 269 | 732 | 2,361 | 215 |
| LPD | 1,430 | 315 | 92 | 403 | 1,743 | 90 |
| LRDA | 748 | 470 | 117 | 1,072 | 1,558 | 262 |
| GPD | 1,811 | 84 | 63 | 444 | 2,219 | 36 |
| GRDA | 1,495 | 140 | 389 | 712 | 2,007 | 200 |
| All | 8,402 | 1,651 | 1,346 | 4,379 | 11,785 | 996 |

The first four count columns partition the windows. The last two describe agreement and overlap with the preceding columns. The two models disagreed on 3,993 windows. On 996 of these, both were wrong.

Among windows where only one model was correct, the following counts classify the other model’s prediction. Each cell shows **only identity correct / only rotated correct**.

| True class | Other | SZ | Waveform | Space | Both attributes |
|---|---:|---:|---:|---:|---:|
| LPD | 96 / 21 | 96 / 27 | 37 / 18 | 41 / 25 | 45 / 1 |
| LRDA | 134 / 25 | 95 / 19 | 88 / 33 | 153 / 40 | 0 / 0 |
| GPD | 17 / 15 | 38 / 22 | 23 / 21 | 6 / 0 | 0 / 5 |
| GRDA | 55 / 187 | 17 / 42 | 45 / 40 | 20 / 103 | 3 / 17 |

For LPD and LRDA together the two directions give 421 versus 92 Other/SZ errors, a difference of 329. The full matrices give a difference of 323. The remaining −6 comes from windows on which both models were incorrect and predicted different labels. The frozen decision uses the original full rows.

## Execution and independent verification

The main analysis used [signal controls](../../../scripts/experiments/iiic_shape_signal.py), [model extraction](../../../scripts/experiments/iiic_shape_models.py) and [paired statistics](../../../scripts/experiments/iiic_shape_stats.py) from commit `1951b62`. The model check ran separately. The [independent verifier](../../../scripts/experiments/iiic_shape_verify.py) used sorted tied scores and cumulative class weights in place of the original block win matrix, and explicit label destinations for the six-way checks. The [verification receipt](checks/bootstrap.json) covers 264,000 private bootstrap entries. AUROC and destination probabilities matched exactly, and the maximum κ discrepancy was 2.22 × 10⁻¹⁶.

| Torch job | Task | Elapsed | Outcome |
|---|---|---:|---|
| 26686556 | Signal replay | 4 min 09 s | Passed |
| 26686528 | Frozen neural replay | 4 min 39 s | Passed |
| 26686678 | Model result verification | 16 s | Passed |
| 26687214 | Probes and validation draws | 2 min 33 s | Passed |
| 26687226 | Independent statistics | 30 s | Passed |
| 26687227, 26687228 | Additional refit setup and dependent pilot | 9 s, 0 s | Argument binding failed before fitting. Withdrew the blocked pilot. Fixed and regression-tested in `4213705` |
| 26687671 | Rebuild probe inputs and verify coefficients | 47 s | Passed |
| 26687672 | First paired training draw | 2 min 48 s | Passed |

<a id="refits"></a>
## Sensitivity to the probe training sample

The main intervals above hold the neural networks and their probes fixed. The [additional analysis](refit.json) independently resamples the original training sequence in 201 blocks of up to 368 windows (NumPy seed 20261216). It pairs draw *i* with draw *i* of the primary 43-block validation resampling. Imputation, scaling, pooling and neural weights stay fixed. We recompute the balanced class weights and refit ten probes in every draw, using B, B + MI and three B + token designs for each of the two waveform pairs.

**Every cell is the median paired AUROC difference across 2,000 draws, with a central 95% percentile interval.** The final column first averages the two paired differences within each draw, then summarizes those averages. Both sides of each token comparison include B. These estimates describe probe sample sensitivity. The reported validation point estimates and the design decision remain those from the fixed fits.

| Probe comparison | LPD vs LRDA | GPD vs GRDA | Waveform mean |
|---|---:|---:|---:|
| B + MI vs B | +0.0772 [+0.0394, +0.1248] | +0.0350 [+0.0163, +0.0611] | +0.0564 [+0.0344, +0.0846] |
| B + rotated vs B | +0.1443 [+0.0858, +0.2125] | +0.0723 [+0.0403, +0.1174] | +0.1089 [+0.0739, +0.1475] |
| B + identity vs B | +0.0720 [+0.0206, +0.1219] | +0.0230 [−0.0033, +0.0520] | +0.0483 [+0.0166, +0.0791] |
| B + pre-rotation vs B | +0.0728 [+0.0246, +0.1216] | +0.0255 [−0.0009, +0.0546] | +0.0497 [+0.0196, +0.0796] |
| Rotated vs identity | +0.0703 [+0.0274, +0.1257] | +0.0495 [+0.0267, +0.0803] | +0.0610 [+0.0363, +0.0907] |
| Rotated vs pre-rotation | +0.0701 [+0.0277, +0.1232] | +0.0472 [+0.0252, +0.0768] | +0.0594 [+0.0361, +0.0884] |

The two token differences remained positive at both interval endpoints for each waveform pair. For the rotated-versus-identity waveform mean, the full-data estimate was +0.0603. Across refits the median was +0.0610 and the arithmetic mean +0.0615. All 20,000 fits converged on their first attempt in 145 to 1,337 iterations. No retries, gaps, duplicate draws, missing-class draws or exclusions occurred. Neural retraining and patient resampling are outside these intervals.

| Torch allocation | Inclusive draw indices | One-CPU tasks | Start in China | Last finish in China |
|---|---:|---:|---:|---:|
| 26687672 | 0 | 1 | 00:05:59 | 00:08:47 |
| 26687849 | 1–1,000 | 12 | 00:08:56 | 05:08:10 |
| 26695933 | 1,001–1,480 | 6 | 02:02:26 | 06:28:18 |
| 26702828 | 1,481–1,852 | 6 | 03:40:27 | 07:20:07 |
| 26705920 | 1,853–1,999 | 3 | 04:45:07 | 07:44:02 |

All times in this table fall on 16 December 2026 (UTC+8). Across 28 workers, elapsed time within the resampling loops summed to 102.94 hours. Slurm allocated 103.08 CPU-hours including setup. Parallel wall time from the first start to the final finish was 7 h 38 min 03 s. The [Slurm record](checks/accounting.txt) uses UTC and lists job ID, raw ID, state, exit code, elapsed time, elapsed seconds, CPUs, peak resident memory, start and end.

Job `26721706` merged the shards in 24 seconds. Job `26721905` performed the [independent check](../../../scripts/experiments/iiic_shape_check_refit.py) in nine seconds. It verified the input digests, each job ID, every draw and the convergence records. It rederived each paired difference and interpolated the percentiles from sorted values. The [receipt](checks/refit.json) records the maximum absolute discrepancy across 72 summary values as 9.71 × 10⁻¹⁷.

### Numerical check on draw zero

A bootstrap draw can represent the same sampled window several times. The refit code stores one copy with weight equal to the multiplicity times the class weight recalculated on the sampled population. In a separate [literal replay](../../../scripts/experiments/iiic_shape_literal.py), we repeated the rows in the first draw and refitted the same ten probes with identical feature scaling and solver settings. Torch job `26712977` took 259 seconds. The [comparison](checks/literal.json) matched every training weight and reproduced each validation AUROC exactly when holding the fitted scores fixed. Both fits converged without retries for all ten comparisons. After fitting separately, nine iteration counts differed and the largest absolute AUROC difference was 5.59 × 10⁻⁶. This checks the numerical implementation on one draw only.

All original waveforms, labels, individual predictions, weights, design matrices and resampling indices remain private. Only aggregate statistics, receipts and code are published.

## Reproducing the aggregate comparison

Access to the original private IIIC cache, v6 training and validation summaries and two selected checkpoints is required to rerun the analysis. Use a fresh private output directory. The first pass ran under Python 3.12.13 with NumPy 2.0.2, SciPy 1.13.1, scikit-learn 1.6.1 and PyTorch 2.8.0+cu128. The [model](checks/models.json) and [signal](checks/signal.json) receipts identify the exact inputs. The first two commands can run in parallel. Only model extraction needs a GPU.

```bash
set -euo pipefail
umask 077
S=scripts/experiments
A=experiments/audits
P=$A/iiic-shape-plan-20261215.md
mkdir "${WORK:?set WORK to a new private directory}"
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 "$S/iiic_shape_signal.py" --data "$IIIC" --atlas-dir "$ATLAS_IIIC" \
    --atlas-report "$A/v6-atlas.json" --plan "$P" --out "$WORK/signal"
python3 "$S/iiic_shape_models.py" --data "$IIIC" --measured "$MEASURED" \
    --identity "$IDENTITY" --out "$WORK/models"
inputs=(--models "$WORK/models" --signal "$WORK/signal")
OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 OMP_NUM_THREADS=4 \
    python3 "$S/iiic_shape_stats.py" "${inputs[@]}" --plan "$P" --out "$WORK/stats"
python3 "$S/iiic_shape_verify.py" "${inputs[@]}" --stats "$WORK/stats" --out "$WORK/verify.json"
python3 "$S/iiic_shape_refit.py" prepare "${inputs[@]}" --stats "$WORK/stats" --out "$WORK/cache"
```

Set `IIIC` to the directory containing the original manifest, training and validation arrays, `ATLAS_IIIC` to the directory containing both cached summary matrices, and `MEASURED` and `IDENTITY` to the two checkpoint files. The published receipts capture the original environment, timing and job metadata. File digests of new receipts can differ even if their estimates agree.

For the extra sensitivity, use one output directory per disjoint stride. The shell function below describes the exact partition of the original draws. The original scheduler ran the strides concurrently with one CPU thread each. Each draw trains ten logistic probes. `--seconds` is a per-process time budget. A shortened run must report its common prefix and exclusions.

```bash
fit_iiic_partition() {
    local group="$1" lo="$2" hi="$3" step="$4" seconds="$5" idx
    for ((idx=0; idx<step; idx++)); do
        python3 "$S/iiic_shape_refit.py" run --cache "$WORK/cache" \
            --out "$WORK/$group/part-$idx" --start "$((lo+idx))" \
            --stop "$hi" --step "$step" --seconds "$seconds"
    done
}
fit_iiic_partition pilot 0 1 1 1800
fit_iiic_partition wave1 1 1001 12 20700
fit_iiic_partition wave2 1001 1481 6 20700
fit_iiic_partition wave3 1481 1853 6 17100
fit_iiic_partition wave4 1853 2000 3 14100
python3 "$S/iiic_shape_refit.py" merge --cache "$WORK/cache" \
    --runs "$WORK"/{pilot,wave1,wave2,wave3,wave4}/part-* --out "$WORK/merged"
```

The post hoc decision and literal-expansion audits are bound to the exact original files. To reproduce the paired counts from the archived model and statistics directories, extract the scope text with `git show 747183c:experiments/audits/iiic-shape/stats-appendix.md` and pass it as `--scope` to [the comparison script](../../../scripts/experiments/iiic_shape_switches.py), alongside `--models`, `--stats` and a new `--out` file. Run [the original merge checker](../../../scripts/experiments/iiic_shape_check_refit.py) against its pinned private directories with the published accounting file in a fresh working directory. Its arguments are the digests of the merged JSON and the accounting file. The [drawing instructions](figure-catalog.md) and [public evidence tests](../../../tests/test_iiic_shape_evidence.py) require only repository files.
