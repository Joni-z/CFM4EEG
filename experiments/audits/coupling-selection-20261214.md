# Coupling selection: results (2026-12-14)

Plan, frozen and pushed before any arm was trained: [coupling-selection-plan-20261214.md](coupling-selection-plan-20261214.md) (commit `6a05738`). All numbers, intervals, per-class values, learned gate tables and job records: [coupling-selection-20261214.json](coupling-selection-20261214.json).

Each arm is one training run at seed 2. Intervals are 95% paired block-bootstrap intervals over test windows (80 blocks, 2,000 resamples, none discarded); they do not include training noise. Two seeds of the same TUEV model have differed by 0.028 kappa.

## Outcome

| Prediction | Arm | Value | 95% interval | Result |
|---|---|---:|---|---|
| 1. kappa(arm) − kappa(T0) ≥ −0.01 | T1 | −0.004 | −0.033 to 0.028 | held, not resolved |
| | T2 | +0.032 | 0.001 to 0.065 | held |
| | T3 | +0.013 | −0.017 to 0.047 | held, not resolved |
| 2. drop(arm) − drop(S0) < 0 (PR-AUC) | S1 | −0.016 | −0.025 to −0.008 | held |
| | S2 | −0.003 | −0.008 to 0.001 | held, not resolved |
| 3. PR-AUC(arm) − PR-AUC(S0) ≥ −0.01 | S1 | −0.090 | −0.145 to −0.042 | **not held** |
| | S2 | −0.023 | −0.044 to −0.003 | not held, not resolved |

- On TUEV, giving the model the means to tell mechanisms apart did not hurt. T2 (5 s window plus broadband alignment) is 0.032 kappa above its reference; the gates (T1, T3) are within the interval of zero.
- On TUSZ, artifact augmentation (S1) made the model less sensitive to added artifacts but cost 0.09 clean PR-AUC, far more than the robustness it bought. The frozen TUEV gate (S2) changed little in either direction.

## TUEV (29,421 test windows)

| Arm | kappa | 95% interval | Balanced accuracy | arm − T0 kappa | Ledger record |
|---|---:|---|---:|---:|---|
| T0 reference | 0.6706 | 0.601 to 0.732 | 0.6245 | | `10086a63fc0a16499b0e` |
| T2 mechanism-resolved | 0.7022 | 0.641 to 0.758 | 0.6796 | +0.032 | `bbdc5f866e65f69beac4` |
| T1 pair gate | 0.6669 | 0.610 to 0.721 | 0.6133 | −0.004 | `bb00a25babbe85432de2` |
| T3 source-supervised gate | 0.6839 | 0.623 to 0.741 | 0.6378 | +0.013 | `91c6ba4edb6ae98d96ed` |

T0 repeats the recipe of record `45f54552dcdcf8d5522b` (kappa 0.6736, A100) and gives 0.6706 on an L40S.

Recall per class (test count in the header):

| Arm | SPSW (567) | GPED (4,677) | PLED (1,998) | EYEM (329) | ARTF (2,204) | BCKG (19,646) |
|---|---:|---:|---:|---:|---:|---:|
| T0 | 0.028 | 0.816 | 0.599 | 0.736 | 0.679 | 0.889 |
| T2 | 0.215 | 0.822 | 0.666 | 0.833 | 0.636 | 0.905 |
| T1 | 0.108 | 0.707 | 0.676 | 0.678 | 0.593 | 0.919 |
| T3 | 0.162 | 0.774 | 0.673 | 0.690 | 0.616 | 0.912 |

T2's gain over T0 is in SPSW (+0.19, interval 0.05 to 0.48), EYEM (+0.10, 0.01 to 0.18) and PLED (+0.07, 0.003 to 0.14). T1 and T3 raise SPSW and PLED recall and lower GPED and ARTF recall; their kappa is unchanged within the interval.

Description only:

- T2: the projection kept most weight on the 0.25 s window (Frobenius norm 10.86 for the 0.25 s half, 1.93 for the 5 s half, which started at 0). The alignment vector has norm 0.09 to 0.16 per band (started at 0). The run does not separate the three changes of T2.
- T1: learned log-gains stayed small (−0.09 to 0.11).
- T3: gain tables stayed within ±0.13. Mean posterior of the source network on test windows, (pathological, normal, non-brain): SPSW (0.54, 0.23, 0.24), GPED (0.50, 0.25, 0.25), PLED (0.52, 0.28, 0.20), EYEM (0.30, 0.41, 0.29), ARTF (0.18, 0.31, 0.52), BCKG (0.29, 0.48, 0.23). It separates the pathological classes and ARTF; it reads EYEM mostly as normal.
- With coupling exchanged between test windows, kappa falls to 0.19–0.20 for every arm (T0 0.197, T1 0.197, T2 0.193, T3 0.196), as step 1 found.

## TUSZ (46,091 test windows, 2,727 seizure)

Cache check before the arms: passed. Both caches hold the same 16 channels in the same order at 200 Hz, 0.3–75 Hz, 60 Hz notch, µV/100. The TUEV EYEM/ARTF train windows (11,537) have 2.12 times the median window standard deviation of TUSZ train windows, so at scale 0.5–1.5 the added window is usually larger than the signal it is added to.

Injection test: 13,664 of the test windows (30%) receive one TUEV test-split EYEM or ARTF window (2,533 available); the same plan for every arm.

| Arm | Clean PR-AUC | 95% interval | Clean AUROC | Injected PR-AUC | Drop | Drop, injected windows only | Ledger record |
|---|---:|---|---:|---:|---:|---:|---|
| S0 reference | 0.6787 | 0.578 to 0.751 | 0.9309 | 0.6532 | 0.0256 | 0.0760 | `1fd0b967f42817492afb` |
| S1 artifact augmentation | 0.5885 | 0.472 to 0.680 | 0.9180 | 0.5791 | 0.0094 | 0.0278 | `d59adeb33e75a22ff2e6` |
| S2 frozen T3 gate | 0.6556 | 0.555 to 0.731 | 0.9266 | 0.6335 | 0.0221 | 0.0703 | `411b0fb102efe3081644` |

| Arm − S0 | Clean PR-AUC | Clean AUROC | Drop (PR-AUC) | Injected PR-AUC |
|---|---:|---:|---:|---:|
| S1 | −0.090 (−0.145 to −0.042) | −0.013 (−0.020 to −0.007) | −0.016 (−0.025 to −0.008) | −0.074 (−0.124 to −0.030) |
| S2 | −0.023 (−0.044 to −0.003) | −0.004 (−0.008 to −0.0002) | −0.003 (−0.008 to 0.001) | −0.020 (−0.039 to −0.002) |

- S0 repeats the recipe of record `3a0d527cd2686f53f7ea` (seed 0, PR-AUC 0.658) at seed 2 and gives 0.679.
- The reference loses only 0.026 PR-AUC under injection (0.076 on the injected windows). There was little to gain, and S1 is below S0 even on the injected test set (0.579 against 0.653).
- S1's validation-best checkpoint is early (epoch 1, step 2,000; S0 and S2: epoch 1, step 5,200). All three stopped by patience in the third epoch.
- S2's source network, trained on TUEV, gives TUSZ seizure windows a mean posterior of (0.42, 0.27, 0.31) and non-seizure windows (0.36, 0.37, 0.27).

## Checks

- For every arm the evaluation script's logits on the clean test set equal the trainer's own test scores (maximum absolute difference 0.0).
- Checkpoints are validation-best; test numbers were read once, from that checkpoint.
- TUEV arms ran all 20 epochs; TUSZ arms stopped by patience. No run reached its wall-clock cap.

Checkpoint SHA-256 (`best.pt`, on Torch under `/scratch/zz5070/CFM4EEG-select-20261214/runs/<name>/seed2/`):

| Arm | Run name | SHA-256 |
|---|---|---|
| T0 | tuev-select_reference_torch_20261214 | `f59490a8162b1fcb0c6aab6214bf74bd2bac5ab5e9e5c5fce10f4776c9f116e7` |
| T2 | tuev-select_mechanism_torch_20261214 | `86bc2d7cb2f97ae1f9fea48b7135f8338eddcd10389dba10c5b65f3c19f5a5c8` |
| T1 | tuev-select_pairgate_torch_20261214 | `32b3ada76cab0bbbc3e6b9c03de38f7ecef6d50a5d5d9f49441e69d0dd8bc95e` |
| T3 | tuev-select_sourcegate_torch_20261214 | `414011c893b8405842a4c74ac01f70b329c72b5ab7c67858f89dc116deaf7a12` |
| S0 | tusz-select_reference_torch_20261214 | `77b953246e3dd4d4b8874771e7902d9165e5eb238e1d912ca88d0c3722fefb8f` |
| S1 | tusz-select_artifactmix_torch_20261214 | `6ccbfce2ad55bcb9297b4d8d39650b41b5a0fbb1a53eec62443976e5455902e0` |
| S2 | tusz-select_sourcegate_torch_20261214 | `b52facbf1d92a62e1e8189b60ba8ee3dc4c330f04d353cbcbde1c09de5819596` |

## Compute

Torch only; host 145 was not used. Source on Torch: `git archive` of `6a05738`, verified by SHA-256 at the start of every job.

Probe, 2026-12-13 16:09 EST (`sbatch --test-only`, 1 GPU, 4 CPUs; TUEV 6 h / 24G, TUSZ 9 h / 48G), estimated start for TUEV / TUSZ:

| Account | l40s_public | a100_tandon | h100_tandon | h200_public |
|---|---|---|---|---|
| torch_pr_637_general | 12-14 08:53 / 09:38 | invalid | invalid | 2027-01-25 |
| torch_pr_637_tandon_priority | 12-20 15:40 / 15:51 | 12-14 17:39 / 17:40 | 12-15 23:06 / 19:56 | 2027-03 |
| torch_pr_637_tandon_advanced | 12-21 01:51 / 02:04 | 12-14 19:24 / 19:26 | 12-16 04:28 / 04:29 | 2027-05 |

`rtx_pro_6000_public`, `a100_public`, `h100_public` and `b200_tandon_prem` were rejected for all three accounts. Chosen: `torch_pr_637_general` on `l40s_public` (earliest estimate, smallest card).

All jobs: one L40S (46 GB), 4 CPUs, submitted 2026-12-13 16:12 EST. Wave 2 was submitted after wave 1 with `--nice=100`; S2 waited for T3 (`afterok`). Times are EST.

| Job | Arm | Limit | Memory | Start | Elapsed | Max RSS |
|---|---|---|---|---|---:|---:|
| 26505742 | GPU smoke T2, 20 steps | 0:15 | 24G | 12-13 16:26 | 0:01:08 | 12.2G |
| 26505743 | GPU smoke S1, 20 steps | 0:30 | 48G | 12-13 16:12 | 0:01:37 | 41.7G |
| 26505744 | T0 | 6:00 | 24G | 12-13 16:27 | 3:40:20 | 14.0G |
| 26505745 | T2 | 6:00 | 24G | 12-13 16:27 | 3:52:11 | 15.7G |
| 26505746 | S0 | 9:00 | 48G | 12-13 16:13 | 6:22:19 | 48.0G |
| 26505747 | S1 | 9:00 | 48G | 12-13 16:23 | 6:16:49 | 48.0G |
| 26505748 | T1 | 6:00 | 24G | 12-13 16:48 | 3:40:20 | 15.8G |
| 26505749 | T3 | 6:00 | 24G | 12-13 16:48 | 3:41:04 | 15.5G |
| 26505753 | S2 | 9:00 | 48G | 12-13 20:32 | 6:15:29 | 48.0G |

- Total 33.85 GPU hours of the 40 budgeted. All jobs completed with exit code 0.
- Every job started within 37 minutes of becoming eligible, much earlier than the probe estimated, so no job was moved.
- A later request asked for twin jobs on `torch_pr_637_tandon_priority` for arms still pending. None was pending when it arrived, so no twin was submitted; each arm ran exactly once.
- Peak GPU memory in the 20-step smoke jobs: 12.0 GB (T2), 22.4 GB (S1).
- The TUSZ jobs' resident memory equals the 48G request: the memory-mapped train cache fills the allowance with page cache. No job was killed.

## Ledger

The seven runs are in [runs.csv](../runs.csv): 1,770 → 1,777 records, none lost or changed. `scripts/experiments/build_ledger.py` now skips pytest temporary directories; without that, nine synthetic test fixtures left under another task's folder would have been imported as clinical records.

Raw results, logits, logs and the request log are in `.local/workspace/maintenance/op-coupling-selection-20261214/`.
