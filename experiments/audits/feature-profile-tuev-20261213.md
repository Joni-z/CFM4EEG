# TUEV feature-profile readout (2026-12-13)

Hypotheses, models, readout and bootstrap were fixed in [the preregistration](feature-profile-preregistration-20261213.md) before any representation was extracted. Rotation is the measured two-axis CfFT; identity is the same model trained without rotation. R² is on the 29,421 TUEV test windows; Δ is rotation − identity with a paired block-bootstrap 95% interval (blocks of 368 windows, 2,000 resamples).

## Verdicts (tokenizer scope, each seed)

| Hypothesis | Seed 0 | Seed 2 |
|---|---|---|
| H1, PAC written in (lower bound > 0) | **holds**: Δ +0.156 [+0.053, +0.242] | **holds**: Δ +0.142 [+0.083, +0.190] |
| H2, other families within −0.02 | **fails** for Complexity (lower bound -0.024); holds for the other four | **holds** for all five families |

H1 holds in both seeds. H2 fails in seed 0: the complexity family's lower bound is below the −0.02 margin, although its point estimate is positive. H2 holds in seed 2. No family fails H2 in both seeds, so the preregistered condition against the claim is not met.

At the encoder-peak scope (exploratory) the direction reverses: identity reads every family at least as well as rotation, and the PAC difference is negative in both seeds (interval excluding zero in seed 2).

## Seed 0, tokenizer

| Group | Rotation R² | Identity R² | ΔR² | 95% CI |
|---|---:|---:|---:|---|
| PAC (X001–X003) | 0.224 | 0.068 | +0.156 | [+0.053, +0.242] |
| AAC (X004–X005) | 0.103 | 0.065 | +0.038 | [-0.036, +0.148] |
| Frequency | 0.209 | 0.138 | +0.072 | [-0.016, +0.249] |
| Time domain | 0.162 | 0.053 | +0.109 | [+0.071, +0.163] |
| Time–frequency | 0.082 | 0.051 | +0.031 | [-0.000, +0.115] |
| Complexity | 0.123 | 0.080 | +0.043 | [-0.024, +0.219] |
| Cross-channel | 0.133 | 0.029 | +0.104 | [+0.056, +0.156] |

## Seed 0, encoder peak, exploratory

| Group | Rotation R² | Identity R² | ΔR² | 95% CI |
|---|---:|---:|---:|---|
| PAC (X001–X003) | 0.396 | 0.426 | -0.029 | [-0.107, +0.056] |
| AAC (X004–X005) | 0.319 | 0.417 | -0.099 | [-0.132, -0.062] |
| Frequency | 0.643 | 0.686 | -0.043 | [-0.076, -0.016] |
| Time domain | 0.276 | 0.363 | -0.087 | [-0.114, -0.049] |
| Time–frequency | 0.227 | 0.315 | -0.088 | [-0.107, -0.056] |
| Complexity | 0.415 | 0.529 | -0.114 | [-0.162, -0.062] |
| Cross-channel | 0.318 | 0.333 | -0.015 | [-0.036, +0.007] |

## Seed 2, tokenizer

| Group | Rotation R² | Identity R² | ΔR² | 95% CI |
|---|---:|---:|---:|---|
| PAC (X001–X003) | 0.239 | 0.097 | +0.142 | [+0.083, +0.190] |
| AAC (X004–X005) | 0.148 | 0.087 | +0.061 | [+0.006, +0.134] |
| Frequency | 0.340 | 0.170 | +0.170 | [+0.076, +0.250] |
| Time domain | 0.212 | 0.041 | +0.171 | [+0.127, +0.211] |
| Time–frequency | 0.093 | 0.059 | +0.034 | [+0.010, +0.090] |
| Complexity | 0.181 | 0.095 | +0.087 | [+0.012, +0.195] |
| Cross-channel | 0.141 | 0.037 | +0.104 | [+0.067, +0.140] |

## Seed 2, encoder peak, exploratory

| Group | Rotation R² | Identity R² | ΔR² | 95% CI |
|---|---:|---:|---:|---|
| PAC (X001–X003) | 0.394 | 0.481 | -0.087 | [-0.108, -0.058] |
| AAC (X004–X005) | 0.312 | 0.420 | -0.108 | [-0.132, -0.074] |
| Frequency | 0.632 | 0.695 | -0.063 | [-0.082, -0.048] |
| Time domain | 0.268 | 0.356 | -0.088 | [-0.111, -0.061] |
| Time–frequency | 0.232 | 0.324 | -0.092 | [-0.108, -0.065] |
| Complexity | 0.400 | 0.490 | -0.091 | [-0.137, -0.049] |
| Cross-channel | 0.336 | 0.358 | -0.022 | [-0.044, +0.004] |

## Permuted-target floor

A ridge fit on permuted train targets gives the chance level; the table lists the largest validation R² over descriptors, alphas and (encoder peak) layers.

| Model | Tokenizer, max | Encoder peak, max | Max without C004 |
|---|---:|---:|---:|
| rot-s0 | 0.1667 | 0.1667 | 0.0086 |
| id-s0 | 0.1667 | 0.1667 | 0.0162 |
| rot-s2 | 0.1667 | 0.1667 | 0.0076 |
| id-s2 | 0.1667 | 0.1667 | 0.0145 |

The maximum of exactly 1/6 comes from one degenerate target. The channel minimum of C004 (clipped lag-difference slope, `complexity_03`) is constant in every split, so its clipped R² is 1 for every model and for the permuted control. C004 therefore reads exactly 0.167 in both arms, which raises the complexity family's R² by 0.024 in both arms and leaves every Δ unchanged. The readout was run as preregistered and was not altered.

## Checkpoints

| Tag | Mode | Seed | SHA-256 |
|---|---|---:|---|
| rot-s0 | measured | 0 | `e6529e504aeb76b541d9e9090914baf98ad625415591f8e913a0cfdbcca1a0bb` |
| id-s0 | identity | 0 | `bcf7c8a9e9613766d1ee495530af1641af71344b9fba484b96bf85495f7b4df1` |
| rot-s2 | measured | 2 | `1fb2b132f935d890373f38f47ee2b5e99c796b3d5d9b76773c74b94b3e8b1a3c` |
| id-s2 | identity | 2 | `79a451680753c0df88eb770ca8802690de3d2e955fb37cdabaa48d774a7772ba` |

## Execution

- The first attempt, on 145 GPUs 0–3, was stopped by the host's GPU guard and produced no results.
- Slurm jobs on Torch never started: 26470098 (`l40s_public`, 1 GPU, 1 h) with its dependent 26470099 pended for 90 minutes and were cancelled; the same request resubmitted to `a100_tandon` as 26476978/26476979 was held by the group GPU limit and was cancelled.
- The results come from a CPU run on 145 (2026-12-13 23:08 to 2026-12-14 03:40, +08:00): four extraction processes with 4 threads each, rot-s0 3.44 h, id-s0 4.54 h, rot-s2 4.35 h, id-s2 3.46 h; 63.1 CPU core-hours and **0 GPU hours**. `feature_profile_extract.py --device cpu` changes only the device; the ridge and comparison scripts are the committed ones (SHA-256 in the JSON).
- Test signals on 145 match the accepted data hashes; targets are the Tang descriptor arrays of 2026-12-08 (hashes in the JSON).
- Remote: `145:/data2/zz5070/CFM4EEG-rebuild-20261021/op-feature-profile-20261213` (representations, predictions, logs). Local: `.local/workspace/maintenance/op-feature-profile-20261213/` (`compare/`, `readout/*/result.json`, `reps/*/result.json`, logs). The Torch directory `/scratch/zz5070/CFM4EEG-feature-profile-20261213` holds inputs only.
- Per-descriptor differences, selections and hashes: [`feature-profile-tuev-20261213.json`](feature-profile-tuev-20261213.json). Figure: `presentations/20261211-group-meeting/figures/13_feature_profile.png`.
