# Frozen add-on test of T2's two components: results (2026-12-15)

Plan, pushed before any arm was trained: [frozen-addon-plan-20261215.md](frozen-addon-plan-20261215.md) (commit `ee280c5`; recipe addendum `aa328cf`, pushed before any final arm started). All numbers, intervals, per-class values, validation curves and job records: [frozen-addon-20261215.json](frozen-addon-20261215.json).

Every arm is the TUEV reference T0 (`10086a63fc0a16499b0e`, kappa 0.6706) with its weights frozen and only the added parameters trained, one run at seed 2. Intervals are 95% paired block-bootstrap intervals over test windows (80 blocks of 368, 2,000 resamples, none discarded).

## Outcome

Neither component of T2, trained as an add-on, reproduces T2's gain, and neither is shown to help because of coupling.

| Prediction | Quantity (paired log-odds of the true class, class-balanced) | Value | 95% interval | Result |
|---|---|---:|---|---|
| 1. A beats its control | A − A-ctrl | +0.010 | −0.043 to +0.077 | held, not resolved |
| 2. B beats its control | B − B-ctrl | +0.003 | +0.002 to +0.006 | held |
| 3. A's gain over its control is larger in GPED and PLED | (GPED, PLED) − (SPSW, EYEM, ARTF, BCKG) of A − A-ctrl | +0.058 | −0.096 to +0.178 | held, not resolved |
| 4. B's gain over its control is larger in SPSW, EYEM, ARTF, BCKG | (SPSW, EYEM, ARTF, BCKG) − (GPED, PLED) of B − B-ctrl | −0.001 | −0.005 to +0.004 | not held, not resolved |
| 5. A+B exceeds T0 | A+B − T0 | −0.042 | −0.097 to +0.006 | not held, not resolved |

- **A (5 s window).** Kappa is 0.018 above T0 (−0.001 to +0.041) and 0.016 above its control (−0.004 to +0.036). On the planned measure, class-balanced log-odds, A is not resolved from its control. The one place where A is resolved from its control is PLED: log-odds +0.169 (+0.019 to +0.311), AUC +0.020 (+0.009 to +0.032). GPED goes the other way (−0.072, −0.282 to +0.102), so prediction 3 is not resolved.
- **B (broadband alignment).** B and its band-power twin are the same model for practical purposes: kappa 0.6758 and 0.6759, mean AUC 0.9364 and 0.9364, and the two learned vectors have nearly the same size per band (0.16–0.45 and 0.15–0.45). Prediction 2 holds by its rule, but the difference is 0.003 log-odds and both arms are below T0 on that measure (−0.024 and −0.027). The path works as a learned per-band offset; coupling adds nothing measurable to it.
- **A+B.** Kappa +0.009 over T0 (−0.015 to +0.034), against T2's +0.032 from joint training. Class-balanced log-odds is below T0.
- By the plan's failure conditions: no arm exceeds T0 with a resolved interval, so T2's +0.032 stays unattributed (joint training of the whole model, or run-to-run variation). Neither component is evidence that the tokenizer separates mechanisms, and neither enters the main model.
- On the validation split no arm reached T0's kappa (0.6108) at any epoch, in the pilot or in the final runs.

## Arms against T0 (29,421 test windows)

| Arm | Kappa | Balanced accuracy | Mean AUC | Kappa − T0 | Mean AUC − T0 | Log-odds − T0, class-balanced | Log-odds − T0, all windows |
|---|---:|---:|---:|---|---|---|---|
| T0 | 0.6706 | 0.6245 | 0.9375 | | | | |
| A | 0.6888 | 0.6344 | 0.9418 | +0.018 (−0.001 to +0.041) | +0.004 (−0.000 to +0.010) | −0.060 (−0.114 to +0.000) | +0.034 (−0.022 to +0.092) |
| A-ctrl | 0.6723 | 0.6213 | 0.9371 | +0.002 (−0.016 to +0.022) | −0.000 (−0.006 to +0.004) | −0.071 (−0.123 to −0.026) | +0.011 (−0.041 to +0.058) |
| B | 0.6758 | 0.6187 | 0.9364 | +0.005 (−0.002 to +0.015) | −0.001 (−0.002 to −0.000) | −0.024 (−0.035 to −0.015) | +0.023 (+0.015 to +0.032) |
| B-ctrl | 0.6759 | 0.6186 | 0.9364 | +0.005 (−0.002 to +0.015) | −0.001 (−0.002 to −0.000) | −0.027 (−0.039 to −0.019) | +0.023 (+0.014 to +0.031) |
| A+B | 0.6796 | 0.6315 | 0.9330 | +0.009 (−0.015 to +0.034) | −0.005 (−0.012 to +0.001) | −0.042 (−0.097 to +0.006) | +0.001 (−0.057 to +0.055) |

Every arm lowers the class-balanced log-odds and raises or keeps the all-window mean: the additions move probability toward the large classes (BCKG, ARTF) and away from the small ones (SPSW, EYEM).

Paired log-odds of the true class per class (mean over the class's windows; test count in the header):

| Comparison | SPSW (567) | GPED (4,677) | PLED (1,998) | EYEM (329) | ARTF (2,204) | BCKG (19,646) |
|---|---|---|---|---|---|---|
| A − T0 | −0.256 (−0.352 to −0.069) | −0.037 (−0.185 to +0.114) | +0.011 (−0.218 to +0.227) | −0.252 (−0.336 to −0.179) | +0.115 (+0.026 to +0.211) | +0.058 (−0.017 to +0.139) |
| A-ctrl − T0 | −0.250 (−0.428 to −0.159) | +0.035 (−0.192 to +0.237) | −0.158 (−0.288 to −0.016) | −0.199 (−0.251 to −0.147) | +0.129 (+0.051 to +0.203) | +0.020 (−0.033 to +0.070) |
| **A − A-ctrl** | −0.006 (−0.148 to +0.317) | −0.072 (−0.282 to +0.102) | **+0.169 (+0.019 to +0.311)** | −0.054 (−0.131 to +0.016) | −0.014 (−0.072 to +0.051) | +0.038 (−0.002 to +0.089) |
| B − T0 | −0.116 (−0.172 to −0.092) | +0.056 (+0.026 to +0.089) | −0.090 (−0.127 to −0.053) | −0.030 (−0.040 to −0.019) | +0.003 (−0.018 to +0.021) | +0.034 (+0.027 to +0.043) |
| B-ctrl − T0 | −0.129 (−0.194 to −0.100) | +0.041 (+0.012 to +0.072) | −0.083 (−0.115 to −0.050) | −0.032 (−0.041 to −0.022) | +0.005 (−0.015 to +0.024) | +0.037 (+0.029 to +0.046) |
| **B − B-ctrl** | +0.014 (+0.008 to +0.028) | +0.015 (+0.013 to +0.018) | −0.007 (−0.013 to −0.002) | +0.002 (+0.000 to +0.004) | −0.002 (−0.004 to −0.000) | −0.002 (−0.004 to −0.001) |
| A+B − T0 | −0.377 (−0.539 to −0.270) | +0.217 (−0.024 to +0.431) | −0.016 (−0.141 to +0.129) | −0.068 (−0.150 to +0.018) | +0.037 (−0.042 to +0.108) | −0.041 (−0.107 to +0.016) |

One-vs-rest AUC per class:

| Arm | SPSW | GPED | PLED | EYEM | ARTF | BCKG |
|---|---:|---:|---:|---:|---:|---:|
| T0 | 0.9372 | 0.9740 | 0.9278 | 0.9963 | 0.8654 | 0.9240 |
| A | 0.9249 | 0.9700 | 0.9432 | 0.9941 | 0.8805 | 0.9381 |
| A-ctrl | 0.9303 | 0.9743 | 0.9236 | 0.9950 | 0.8676 | 0.9314 |
| B | 0.9372 | 0.9735 | 0.9232 | 0.9961 | 0.8642 | 0.9241 |
| B-ctrl | 0.9372 | 0.9734 | 0.9238 | 0.9961 | 0.8642 | 0.9239 |
| A+B | 0.9075 | 0.9756 | 0.9248 | 0.9957 | 0.8624 | 0.9320 |

A − A-ctrl in AUC: mean +0.005 (+0.000 to +0.012); PLED +0.020 (+0.009 to +0.032), ARTF +0.013 (+0.006 to +0.022), BCKG +0.007 (+0.001 to +0.013), EYEM −0.001 (−0.002 to −0.000); SPSW and GPED within the interval of zero. B − B-ctrl in AUC: at most 0.0006 in any class, no interval excludes zero.

Description only (argmax recall, test): T0 SPSW 0.028, GPED 0.816, PLED 0.599, EYEM 0.736, ARTF 0.679, BCKG 0.889; A 0.058, 0.823, 0.615, 0.733, 0.676, 0.902; A-ctrl 0.023, 0.836, 0.577, 0.729, 0.674, 0.889; B 0.011, 0.829, 0.579, 0.723, 0.676, 0.895; B-ctrl 0.011, 0.824, 0.582, 0.723, 0.676, 0.896; A+B 0.011, 0.874, 0.594, 0.754, 0.675, 0.881. T2's SPSW recall of 0.215 is not reproduced by any add-on arm.

## Training

| Arm | Config | Learning rate | Selected epoch (of 5) | Validation kappa | Ledger record | `best.pt` SHA-256 |
|---|---|---:|---:|---:|---|---|
| A | [tuev-addon-long](../../configs/model/tuev-addon-long.yaml) | 1e-3 | 2 | 0.6058 | `fd1cc1e46ec2b6fef5ac` | `ab26ba19552808fe64cc8b96da0b5b805f7240d93b5443559bfb3919f41f838d` |
| A-ctrl | [tuev-addon-long-shift](../../configs/model/tuev-addon-long-shift.yaml) | 1e-3 | 5 | 0.5954 | `f29bb46e81b79d06bac2` | `8c21e7c89118c654883e65dd46d1d6d442ff1bd8b6fcfee3bc82fe8535e31f82` |
| B | [tuev-addon-align](../../configs/model/tuev-addon-align.yaml) | 1e-4 | 1 | 0.6089 | `33bcde9ba9218317112b` | `e66abf245373bb0dd30e6d04d6bfe5eb0c9298dc2cf8067ae3af4704b0187d90` |
| B-ctrl | [tuev-addon-align-power](../../configs/model/tuev-addon-align-power.yaml) | 1e-4 | 1 | 0.6079 | `74a42de096bb66a3c9a9` | `e27ff71581966bffbcfad3bec87e60d0dcca5cd91beeaf5ddb9076a728d2756f` |
| A+B | [tuev-addon-both](../../configs/model/tuev-addon-both.yaml) | 1e-4 | 1 | 0.6019 | `8952619c0b28cf6fcdc9` | `fd56c513244dfc4c47759a4617a1ccbe14d784b668da31183d53853cbd82e2a7` |

- T0's validation kappa is 0.6108. Every arm starts there (recorded at the start of each run, equal to T0's stored value) and is below it at every later epoch. The checkpoint is the best trained epoch; by the plan the starting model is not a candidate.
- Pilot (validation only, 5 epochs): best validation kappa A 0.6058 at 1e-3 and 0.6034 at 1e-4; B 0.6066 at 1e-3 and 0.6089 at 1e-4. The rule gave 1e-3 for A and A-ctrl, 1e-4 for B, B-ctrl and A+B, 5 epochs for all. The final A run reproduced the pilot's validation curve exactly.
- Learned additions. A: the 5 s half of the projection has Frobenius norm 2.82 (starts at 0) and the 0.25 s half moved 2.92 from the identity. A-ctrl: 1.82 and 3.38. A+B: 0.45 and 0.61; alignment vector 0.08–0.18 per band. B: alignment vector 0.16–0.45 per band; B-ctrl: 0.15–0.45.
- B-ctrl's affine map, from 512 train windows: scale 0.1557, shift 0.2033 (coupling scalar mean 0.316, standard deviation 0.054; band-power statistic mean 0.725, standard deviation 0.344; correlation of the two 0.077).

## Checks

- Loading: 139 tensors of T0 loaded and compared in every arm; in every selected checkpoint all T0 tensors are unchanged.
- Step 0, first 256 test windows, all five arms (job 26592165) and the pilot configs (job 26588440): maximum absolute logit difference against T0 0.0; T0 rebuilt against its recorded test scores 0.0.
- The model has no layer with running statistics.
- Test scores were read once per arm, from the selected checkpoint, after the plan and the recipe were pushed.
- Tests: `tests/test_frozen_addon.py` (11 tests); the full suite passes (289 passed, 4 skipped).

## Limits

- One training run per arm. The intervals cover test sampling, not the randomness of the add-on's training.
- The selected epochs differ between arms (A epoch 2, A-ctrl epoch 5), each chosen by its own validation kappa as planned.
- A-ctrl keeps the size of the 5 s moment for strictly periodic slow rhythms and only turns its angle.
- These are T2's components as built, not the redefined ones of the method audit. The test set has been used by earlier audits.
- The PLED result for A is one class out of six, found on a secondary reading; it was not a preregistered prediction on its own.

## Compute

Torch only; host 145 was not used. All jobs: 1 GPU, 4 CPUs. Source: `git archive` of the commit, SHA-256 verified at the start of every job. Times are EST, 2026-12-14.

Probe (11:38, `sbatch --test-only`, 2 h, 24G): `torch_pr_637_general` on `l40s_public` 12-17 03:09; `torch_pr_637_tandon_priority` on `l40s_public` 12-18 22:14, `a100_tandon` 12-15 13:12, `h100_tandon` 12-15 10:37. Twins were placed on `a100_tandon`. Every job started on `torch_pr_637_general` / `l40s_public` (NVIDIA L40S) within 51 minutes of submission and its twin was cancelled by the start lock, so each task ran once.

| Job (twin) | Task | Source | Limit | Memory | Start | Elapsed | Max RSS |
|---|---|---|---|---|---|---:|---:|
| 26588440 | step-0 check, pilot configs | `b1dda15` | 0:15 | 24G | 11:42 | 0:00:41 | 1.6G |
| 26588441 | smoke A, 20 steps | `b1dda15` | 0:15 | 24G | 11:43 | 0:00:57 | 12.2G |
| 26588442 | smoke B, 20 steps | `b1dda15` | 0:15 | 24G | 11:45 | 0:01:16 | 12.7G |
| 26588788 (26588789) | pilot A, 1e-3 | `b1dda15` | 1:15 | 20G | 11:47 | 0:49:18 | 12.7G |
| 26588790 (26588791) | pilot A, 1e-4 | `b1dda15` | 1:15 | 20G | 11:47 | 0:48:48 | 6.7G |
| 26588793 (26588794) | pilot B, 1e-3 | `b1dda15` | 1:15 | 20G | 11:50 | 0:48:18 | 12.7G |
| 26588795 (26588796) | pilot B, 1e-4 | `b1dda15` | 1:15 | 20G | 11:51 | 0:48:18 | 12.7G |
| 26592165 | step-0 check, all configs | `aa328cf` | 0:15 | 24G | 12:43 | 0:00:46 | 1.7G |
| 26592166 (26592167) | A | `aa328cf` | 1:20 | 20G | 12:53 | 0:50:38 | 16.5G |
| 26592168 (26592169) | A-ctrl | `aa328cf` | 1:20 | 20G | 12:53 | 0:50:07 | 10.6G |
| 26592170 (26592171) | B | `aa328cf` | 1:20 | 20G | 12:58 | 0:49:24 | 16.4G |
| 26592172 (26592173) | B-ctrl | `aa328cf` | 1:20 | 20G | 13:32 | 0:49:46 | 16.5G |
| 26592174 (26592175) | A+B | `aa328cf` | 1:20 | 20G | 13:32 | 0:50:58 | 16.5G |

- Smoke: 0.247 s per step (A) and 0.243 s (B); peak GPU memory 8.8 GB and 8.6 GB.
- Total 7.5 GPU hours of the 20 budgeted (pilot 3.25, final arms 4.18). All jobs completed with exit code 0.
- B-ctrl's constants were computed on the login node with memory-mapped reads (a first attempt that preloaded the train split was killed by the node's memory limit).
- The ssh login expired once while the final arms ran; the jobs were not affected.

## Ledger

[runs.csv](../runs.csv): 1,777 → 1,786 records, none lost or changed. Five are the final arms. Four are the pilot runs, recorded without a test score (`incomplete_status_unknown`): they were validation-only by design.

Raw results, test scores, logs and the request log are in `.local/workspace/maintenance/op-frozen-addon-20261215/`.
