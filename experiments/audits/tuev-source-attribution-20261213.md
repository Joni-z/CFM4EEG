# TUEV source attribution (2026-12-13)

Classes, statistics, intervals and the interpretation rule were fixed in [the plan](source-attribution-plan-20261213.md), pushed before any test-set number was computed. All values are on the 29,421 TUEV test windows with 95% block-bootstrap intervals (blocks of 368 windows, 2,000 resamples). Rotation is the measured two-axis CfFT, identity the same model without rotation; seeds 0 and 2.

## Source map

Q1: δ→β Tort MI relative to background, and the one-vs-background AUC that the 18 PAC summaries add to the 96 frequency summaries. Q2: PAC readout R² within the class at the tokenizer, rotation / identity. Q3: recall with real coupling minus recall with coupling shuffled across windows, and rotation minus identity recall.

| Source | Class | n | Q1 PAC ÷ BCKG | Q1 AUC increment | Q2 R² rot / id, s0 | Q2 R² rot / id, s2 | Q3 real − shuffled, s0 | Q3 real − shuffled, s2 | Q3 rot − id, s0 | Q3 rot − id, s2 |
|---|---|---:|---|---|---|---|---|---|---|---|
| pathological | SPSW | 567 | 1.20 [1.10, 1.67] | +0.001 [-0.007, +0.007] | 0.014 / 0.000 | 0.013 / 0.009 | +0.042 [+0.000, +0.178] | +0.206 [+0.102, +0.351] | -0.101 [-0.378, +0.031] | +0.162 [-0.010, +0.321] |
| pathological | GPED | 4,677 | 4.37 [3.25, 5.49] | +0.021 [+0.009, +0.036] | 0.018 / 0.000 | 0.004 / 0.000 | +0.753 [+0.667, +0.828] | +0.756 [+0.701, +0.804] | +0.168 [-0.050, +0.371] | -0.097 [-0.155, -0.050] |
| pathological | PLED | 1,998 | 1.89 [1.71, 2.08] | +0.024 [+0.011, +0.039] | 0.007 / 0.000 | 0.004 / 0.000 | +0.675 [+0.573, +0.772] | +0.637 [+0.485, +0.762] | -0.017 [-0.120, +0.087] | +0.016 [-0.049, +0.101] |
| normal | BCKG | 19,646 | 1 (reference) | — | 0.166 / 0.130 | 0.214 / 0.136 | -0.059 [-0.092, -0.029] | -0.053 [-0.080, -0.029] | +0.028 [+0.006, +0.052] | +0.018 [-0.003, +0.043] |
| non-brain | EYEM | 329 | 1.15 [1.09, 1.22] | +0.007 [+0.002, +0.013] | 0.005 / 0.000 | 0.002 / 0.004 | +0.799 [+0.717, +0.881] | +0.660 [+0.566, +0.752] | +0.240 [+0.121, +0.356] | +0.307 [+0.202, +0.415] |
| non-brain | ARTF | 2,204 | 0.98 [0.89, 1.14] | +0.002 [-0.002, +0.006] | 0.048 / 0.001 | 0.068 / 0.002 | +0.114 [+0.024, +0.191] | +0.152 [+0.093, +0.218] | -0.015 [-0.089, +0.046] | +0.054 [-0.004, +0.124] |

## Verdict by the preregistered rule

A class or source uses PAC if real − shuffled is positive with an interval excluding zero in both seeds, for recall or for AUC.

| | Recall | AUC | Uses PAC |
|---|---|---|---|
| SPSW | no | yes | **yes** |
| GPED | yes | yes | **yes** |
| PLED | yes | yes | **yes** |
| BCKG | no | yes | **yes** |
| EYEM | yes | yes | **yes** |
| ARTF | yes | no | **yes** |
| pathological | yes | yes | **yes** |
| normal | no | yes | **yes** |
| non-brain | yes | yes | **yes** |

By the rule, all six classes and all three sources use PAC in both seeds. The rule therefore does not separate the sources, and the reason is visible in the numbers:

- Shuffling the coupling collapses the model. κ falls from 0.685 [0.623, 0.738] to 0.173 [0.108, 0.251] in seed 0 and from 0.713 [0.664, 0.759] to 0.182 [0.108, 0.265] in seed 2. Recall of SPSW, GPED, PLED and EYEM drops to 0.000–0.034, while BCKG recall rises (0.913 → 0.972 and 0.940 → 0.993): most windows are predicted as background.
- BCKG passes through AUC only; its recall difference is negative with an interval excluding zero in both seeds. ARTF passes through recall only; its AUC difference is indistinguishable from zero in both seeds, and it keeps most of its recall under shuffling.
- A coupling tensor from another window does not only remove that window's PAC: the rotation angle no longer matches the phase features it multiplies, so every rotated token changes. This test shows that the model depends on the coupling tensor matching the window; it cannot show how much of that dependence is the class's own PAC.
- Rotation against identity is the weaker and noisier contrast: κ difference +0.068 [+0.002, +0.138] in seed 0 and +0.014 [-0.018, +0.050] in seed 2. EYEM is the only class whose recall is higher with rotation in both seeds with intervals excluding zero; GPED is higher in seed 0 and lower in seed 2.

## Q1 signal

Ratio of class median to background median of the channel-mean Tort MI.

| Class | δ→β | θ→γ | α→γ |
|---|---|---|---|
| SPSW | 1.20 [1.10, 1.67] | 1.49 [1.10, 1.73] | 1.24 [1.10, 1.52] |
| GPED | 4.37 [3.25, 5.49] | 5.02 [1.99, 5.84] | 2.25 [1.72, 2.59] |
| PLED | 1.89 [1.71, 2.08] | 1.27 [1.18, 1.38] | 1.13 [1.08, 1.19] |
| EYEM | 1.15 [1.09, 1.22] | 1.08 [1.02, 1.17] | 1.12 [1.05, 1.24] |
| ARTF | 0.98 [0.89, 1.14] | 1.06 [0.95, 1.15] | 1.04 [0.96, 1.19] |

One-vs-background test AUC of a class-weighted logistic regression.

| Positive class | n | PAC (18) | Frequency (96) | Both − frequency |
|---|---:|---|---|---|
| SPSW | 567 | 0.767 [0.648, 0.848] | 0.965 [0.891, 0.994] | +0.001 [-0.007, +0.007] |
| GPED | 4,677 | 0.934 [0.896, 0.960] | 0.964 [0.942, 0.981] | +0.021 [+0.009, +0.036] |
| PLED | 1,998 | 0.889 [0.846, 0.923] | 0.932 [0.894, 0.962] | +0.024 [+0.011, +0.039] |
| EYEM | 329 | 0.581 [0.515, 0.655] | 0.964 [0.945, 0.980] | +0.007 [+0.002, +0.013] |
| ARTF | 2,204 | 0.519 [0.417, 0.605] | 0.905 [0.861, 0.940] | +0.002 [-0.002, +0.006] |
| pathological | 7,242 | 0.909 [0.874, 0.936] | 0.951 [0.929, 0.970] | +0.018 [+0.008, +0.030] |
| non-brain | 2,533 | 0.538 [0.453, 0.616] | 0.897 [0.859, 0.930] | +0.002 [-0.001, +0.007] |

PAC is strongest in GPED and PLED and separates the pathological classes from background (pooled AUC 0.909); for the non-brain classes PAC alone is near chance (pooled 0.538). Frequency summaries alone reach 0.90–0.97 for every class. Adding PAC raises AUC for GPED, PLED and EYEM with intervals excluding zero; for SPSW and ARTF the increment is indistinguishable from zero.

## Q2 token

Mean readout R² of X001–X003 within each class's test windows (class's own variance; each summary clipped at zero).

### Tokenizer

| Class | n | Rotation s0 | Identity s0 | Δ s0 | Rotation s2 | Identity s2 | Δ s2 |
|---|---:|---|---|---|---|---|---|
| SPSW | 567 | 0.014 [0.000, 0.030] | 0.000 [0.000, 0.126] | +0.014 [-0.107, +0.016] | 0.013 [0.000, 0.035] | 0.009 [0.000, 0.110] | +0.004 [-0.098, +0.022] |
| GPED | 4,677 | 0.018 [0.000, 0.060] | 0.000 [0.000, 0.000] | +0.018 [+0.000, +0.060] | 0.004 [0.000, 0.043] | 0.000 [0.000, 0.000] | +0.004 [+0.000, +0.043] |
| PLED | 1,998 | 0.007 [0.000, 0.032] | 0.000 [0.000, 0.014] | +0.007 [-0.009, +0.031] | 0.004 [0.000, 0.028] | 0.000 [0.000, 0.025] | +0.004 [-0.024, +0.027] |
| BCKG | 19,646 | 0.166 [0.103, 0.257] | 0.130 [0.031, 0.197] | +0.036 [-0.053, +0.179] | 0.214 [0.141, 0.268] | 0.136 [0.051, 0.195] | +0.078 [+0.024, +0.142] |
| EYEM | 329 | 0.005 [0.000, 0.013] | 0.000 [0.000, 0.012] | +0.005 [-0.007, +0.011] | 0.002 [0.000, 0.010] | 0.004 [0.000, 0.012] | -0.003 [-0.008, +0.005] |
| ARTF | 2,204 | 0.048 [0.006, 0.199] | 0.001 [0.000, 0.044] | +0.047 [+0.006, +0.175] | 0.068 [0.002, 0.232] | 0.002 [0.000, 0.120] | +0.066 [+0.001, +0.142] |
| pathological | | 0.013 [0.002, 0.030] | 0.000 [0.000, 0.043] | +0.013 [-0.026, +0.025] | 0.007 [0.000, 0.024] | 0.003 [0.000, 0.038] | +0.004 [-0.029, +0.019] |
| normal | | 0.166 [0.103, 0.257] | 0.130 [0.031, 0.197] | +0.036 [-0.053, +0.179] | 0.214 [0.141, 0.268] | 0.136 [0.051, 0.195] | +0.078 [+0.024, +0.142] |
| non-brain | | 0.026 [0.005, 0.102] | 0.000 [0.000, 0.023] | +0.026 [+0.003, +0.089] | 0.035 [0.002, 0.117] | 0.003 [0.000, 0.063] | +0.032 [-0.001, +0.071] |

### Encoder peak

| Class | n | Rotation s0 | Identity s0 | Δ s0 | Rotation s2 | Identity s2 | Δ s2 |
|---|---:|---|---|---|---|---|---|
| SPSW | 567 | 0.003 [0.000, 0.049] | 0.029 [0.003, 0.164] | -0.026 [-0.158, +0.025] | 0.000 [0.000, 0.038] | 0.012 [0.000, 0.065] | -0.012 [-0.055, +0.027] |
| GPED | 4,677 | 0.062 [0.011, 0.206] | 0.155 [0.112, 0.238] | -0.094 [-0.149, +0.032] | 0.056 [0.013, 0.149] | 0.166 [0.106, 0.289] | -0.110 [-0.165, -0.061] |
| PLED | 1,998 | 0.022 [0.000, 0.044] | 0.002 [0.000, 0.049] | +0.020 [-0.041, +0.041] | 0.031 [0.000, 0.046] | 0.002 [0.000, 0.031] | +0.029 [-0.009, +0.042] |
| BCKG | 19,646 | 0.297 [0.226, 0.353] | 0.435 [0.320, 0.488] | -0.138 [-0.179, -0.063] | 0.327 [0.233, 0.384] | 0.429 [0.308, 0.485] | -0.103 [-0.130, -0.057] |
| EYEM | 329 | 0.000 [0.000, 0.000] | 0.003 [0.000, 0.013] | -0.003 [-0.013, +0.000] | 0.000 [0.000, 0.010] | 0.000 [0.000, 0.013] | +0.000 [-0.010, +0.009] |
| ARTF | 2,204 | 0.093 [0.001, 0.243] | 0.135 [0.002, 0.250] | -0.042 [-0.094, +0.062] | 0.156 [0.009, 0.272] | 0.122 [0.002, 0.250] | +0.035 [-0.058, +0.080] |
| pathological | | 0.029 [0.010, 0.078] | 0.062 [0.046, 0.115] | -0.033 [-0.082, +0.008] | 0.029 [0.012, 0.062] | 0.060 [0.039, 0.104] | -0.031 [-0.057, -0.011] |
| normal | | 0.297 [0.226, 0.353] | 0.435 [0.320, 0.488] | -0.138 [-0.179, -0.063] | 0.327 [0.233, 0.384] | 0.429 [0.308, 0.485] | -0.103 [-0.130, -0.057] |
| non-brain | | 0.046 [0.001, 0.122] | 0.069 [0.003, 0.126] | -0.022 [-0.048, +0.029] | 0.078 [0.005, 0.139] | 0.061 [0.002, 0.125] | +0.017 [-0.029, +0.040] |

No class has fewer than 300 test windows, so none is flagged. Within a class the PAC readout is small everywhere except background: at the tokenizer, rotation reads 0.166 and 0.214 within BCKG and at most 0.068 within any other class. The pooled tokenizer R² of the feature-profile readout (0.224 and 0.239) therefore comes mostly from background windows and from differences between classes, not from window-to-window PAC variation inside the event classes. Rotation minus identity at the tokenizer has an interval excluding zero in both seeds only for ARTF. At the encoder peak, identity reads PAC better than rotation within BCKG in both seeds.

## Q3 use

Per-class recall and one-vs-rest AUC of the rotation model with real and shuffled coupling and of the identity model.

### Seed 0

κ: real 0.685 [0.623, 0.738], shuffled 0.173 [0.108, 0.251], identity 0.616 [0.554, 0.678]. Recorded test κ: rotation 0.6846, identity 0.6164; both are reproduced. Real coupling in the shuffled window order differs from the natural-order logits by at most 1.2e-06.

| Class | Recall real | Recall shuffled | Recall identity | Recall real − shuffled | Recall rot − id | AUC real | AUC real − shuffled | AUC rot − id |
|---|---:|---:|---:|---|---|---:|---|---|
| SPSW | 0.042 | 0.000 | 0.143 | +0.042 [+0.000, +0.178] | -0.101 [-0.378, +0.031] | 0.807 | +0.302 [+0.048, +0.430] | -0.075 [-0.146, +0.068] |
| GPED | 0.770 | 0.017 | 0.602 | +0.753 [+0.667, +0.828] | +0.168 [-0.050, +0.371] | 0.970 | +0.401 [+0.319, +0.488] | +0.012 [-0.003, +0.025] |
| PLED | 0.681 | 0.006 | 0.697 | +0.675 [+0.573, +0.772] | -0.017 [-0.120, +0.087] | 0.946 | +0.208 [+0.131, +0.301] | +0.010 [-0.020, +0.040] |
| BCKG | 0.913 | 0.972 | 0.885 | -0.059 [-0.092, -0.029] | +0.028 [+0.006, +0.052] | 0.943 | +0.334 [+0.278, +0.381] | +0.009 [-0.008, +0.027] |
| EYEM | 0.805 | 0.006 | 0.565 | +0.799 [+0.717, +0.881] | +0.240 [+0.121, +0.356] | 0.995 | +0.127 [+0.090, +0.170] | +0.008 [+0.002, +0.016] |
| ARTF | 0.608 | 0.494 | 0.623 | +0.114 [+0.024, +0.191] | -0.015 [-0.089, +0.046] | 0.851 | +0.001 [-0.030, +0.032] | +0.039 [-0.017, +0.099] |
| pathological | 0.498 | 0.008 | 0.481 | +0.490 [+0.442, +0.549] | +0.017 [-0.092, +0.095] | 0.908 | +0.304 [+0.215, +0.357] | -0.018 [-0.048, +0.036] |
| normal | 0.913 | 0.972 | 0.885 | -0.059 [-0.092, -0.029] | +0.028 [+0.006, +0.052] | 0.943 | +0.334 [+0.278, +0.381] | +0.009 [-0.008, +0.027] |
| non-brain | 0.707 | 0.250 | 0.594 | +0.457 [+0.395, +0.513] | +0.112 [+0.044, +0.176] | 0.923 | +0.064 [+0.041, +0.088] | +0.024 [-0.005, +0.054] |

### Seed 2

κ: real 0.713 [0.664, 0.759], shuffled 0.182 [0.108, 0.265], identity 0.699 [0.633, 0.754]. Recorded test κ: rotation 0.7134, identity 0.6991; both are reproduced. Real coupling in the shuffled window order differs from the natural-order logits by at most 9.5e-07.

| Class | Recall real | Recall shuffled | Recall identity | Recall real − shuffled | Recall rot − id | AUC real | AUC real − shuffled | AUC rot − id |
|---|---:|---:|---:|---|---|---:|---|---|
| SPSW | 0.210 | 0.004 | 0.048 | +0.206 [+0.102, +0.351] | +0.162 [-0.010, +0.321] | 0.978 | +0.071 [+0.027, +0.154] | +0.055 [+0.011, +0.101] |
| GPED | 0.790 | 0.034 | 0.887 | +0.756 [+0.701, +0.804] | -0.097 [-0.155, -0.050] | 0.977 | +0.278 [+0.173, +0.377] | +0.010 [-0.000, +0.021] |
| PLED | 0.640 | 0.003 | 0.625 | +0.637 [+0.485, +0.762] | +0.016 [-0.049, +0.101] | 0.945 | +0.355 [+0.288, +0.421] | +0.021 [+0.001, +0.049] |
| BCKG | 0.940 | 0.993 | 0.922 | -0.053 [-0.080, -0.029] | +0.018 [-0.003, +0.043] | 0.948 | +0.222 [+0.163, +0.278] | -0.002 [-0.013, +0.010] |
| EYEM | 0.663 | 0.003 | 0.356 | +0.660 [+0.566, +0.752] | +0.307 [+0.202, +0.415] | 0.997 | +0.140 [+0.103, +0.183] | +0.033 [+0.016, +0.055] |
| ARTF | 0.599 | 0.447 | 0.545 | +0.152 [+0.093, +0.218] | +0.054 [-0.004, +0.124] | 0.846 | -0.005 [-0.032, +0.022] | -0.039 [-0.083, +0.001] |
| pathological | 0.547 | 0.014 | 0.520 | +0.533 [+0.474, +0.596] | +0.027 [-0.037, +0.083] | 0.967 | +0.234 [+0.200, +0.274] | +0.029 [+0.010, +0.048] |
| normal | 0.940 | 0.993 | 0.922 | -0.053 [-0.080, -0.029] | +0.018 [-0.003, +0.043] | 0.948 | +0.222 [+0.163, +0.278] | -0.002 [-0.013, +0.010] |
| non-brain | 0.631 | 0.225 | 0.450 | +0.406 [+0.345, +0.467] | +0.180 [+0.120, +0.245] | 0.922 | +0.068 [+0.051, +0.087] | -0.003 [-0.028, +0.019] |

## Execution

- Checkpoints (SHA-256): rot-s0 `e6529e504aeb76b541d9e9090914baf98ad625415591f8e913a0cfdbcca1a0bb`; id-s0 `bcf7c8a9e9613766d1ee495530af1641af71344b9fba484b96bf85495f7b4df1`; rot-s2 `1fb2b132f935d890373f38f47ee2b5e99c796b3d5d9b76773c74b94b3e8b1a3c`; id-s2 `79a451680753c0df88eb770ca8802690de3d2e955fb37cdabaa48d774a7772ba`.
- Q1 uses the Tang descriptor arrays of 2026-12-08; Q2 reuses the ridge predictions of the [feature-profile readout](feature-profile-tuev-20261213.md) without refitting; Q3 runs `scripts/experiments/source_attribution_logits.py` with a fixed permutation (seed 20261213, batches of 32). Statistics: `scripts/experiments/source_attribution.py`.
- Compute: CPU only, **0 GPU hours**. Six logits runs on the Mac mini, 28.1 CPU core-hours (2026-12-13 23:16 to 2026-12-14 03:02, +08:00); Q1–Q3 statistics take minutes. The representations behind Q2 are the 145 CPU run of the feature-profile readout.
- Local: `.local/workspace/maintenance/op-source-attribution-20261213/` (logits, receipts, per-question JSON, a copy of the test signals and labels). All numbers, selections and hashes: [`tuev-source-attribution-20261213.json`](tuev-source-attribution-20261213.json). Figure: `presentations/20261211-group-meeting/figures/14_source_map.png`.
