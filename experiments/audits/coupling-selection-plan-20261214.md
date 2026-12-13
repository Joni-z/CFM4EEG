# Coupling selection: plan (2026-12-14)

Written and pushed before any arm was trained; no validation or test number of any arm existed. Framework: [PAC origins](../../papers/icml2027/evidence/pac-origins-20261213.md). Step-1 results this plan builds on: [TUEV source attribution](tuev-source-attribution-20261213.md) and [feature profile](feature-profile-tuev-20261213.md).

## Question

Measured PAC mixes mechanisms (nested rhythm, waveform shape, sharp transient) and sources (pathological, normal, non-brain). CfFT rotates tokens by one local 0.25 s moment and treats all of it alike. Can training treat different kinds of coupling differently, and does that help or hurt?

- On TUEV the non-brain classes are targets, so nothing should be suppressed; the arms give the model the means to tell mechanisms apart.
- On TUSZ the task is seizure against everything else, so coupling from eye movement and artifacts is a possible shortcut; the arms try to make the model less sensitive to it.

## Arms

Single seed 2, one run per arm. Two-axis CfFT, measured rotation, 16 bands, 0.25 s tokens. Every arm differs from its reference only as listed; all arms of a dataset run in the same environment (Torch, same source tree, same Python environment).

| Arm | Config | Change against the reference | Wave |
|---|---|---|---|
| T0 | [tuev-select-reference](../../configs/model/tuev-select-reference.yaml) | TUEV reference. Recipe of ledger record `45f54552dcdcf8d5522b`; only name, group and the wall-clock cap differ. | 1 |
| T2 | [tuev-select-mechanism](../../configs/model/tuev-select-mechanism.yaml) | Mechanism-resolved coupling, no labels. (a) A second estimation window of 5 s (the whole TUEV window, `pac_patch_len: [50, 1000]`): tokens rotated by the 0.25 s moment and tokens rotated by the 5 s moment are concatenated and projected. (b) Broadband alignment: one scalar per electrode and 0.25 s patch, the mean over all 120 slow-to-fast band pairs of \|Z_ij\| / std_t(A_j) (each term in [0, 1]); it is large only when many pairs are coupled at once, the signature of a sharp transient. It enters as a learned per-band vector added to the tokens. | 1 |
| S0 | [tusz-select-reference](../../configs/model/tusz-select-reference.yaml) | TUSZ reference. Recipe of ledger record `3a0d527cd2686f53f7ea` at seed 2; only name, group, seed and the wall-clock cap differ. | 1 |
| S1 | [tusz-select-artifactmix](../../configs/model/tusz-select-artifactmix.yaml) | Artifact augmentation. Each training window, with probability 0.3, has one TUEV train-split EYEM or ARTF window added (5 s, uniformly random offset inside the 10 s window, scale uniform in [0.5, 1.5]). Label unchanged. | 1 |
| T1 | [tuev-select-pairgate](../../configs/model/tuev-select-pairgate.yaml) | Learned pair gate: one log-gain per (target band, source band) multiplies \|Z_ij\| before the alignment weights are normalized. No labels. | 2 |
| T3 | [tuev-select-sourcegate](../../configs/model/tuev-select-sourcegate.yaml) | Source-supervised gate: a small network reads the 0.25 s coupling magnitudes of each electrode and patch and predicts the source group of the window (pathological SPSW/GPED/PLED, normal BCKG, non-brain EYEM/ARTF; auxiliary cross-entropy, weight 1, group weights N / (3 n_group), train split). Its posterior mixes three pair-gain tables trained by the task loss. | 2 |
| S2 | [tusz-select-sourcegate](../../configs/model/tusz-select-sourcegate.yaml) | S0 with the T3 gate (network and tables) loaded and frozen. | 2 |

Wave 2 is appendix material and is queued only after wave 1 is submitted.

Neutral start. Every added parameter starts so that the arm computes its reference: gate tables and the alignment vector at zero, the two-window projection as "pass the 0.25 s window". Added modules are built on a forked random stream, so every tensor shared with the reference has the same initial value. Checked in `tests/test_coupling_selection.py`.

T2 changes three things at once (long window, projection, alignment input). The budget has no arm that separates them; the learned weights (norm of the long-window half of the projection, norm of the alignment vector per band) are reported as description only.

The 5 s window is chosen over 2.5 s because step 1 found that 0.25 s barely detects sustained coupling, and [the 5 s window audit](pac-window-5s-20261203.md) measured that a 5 s window detects known sustained coupling far better (AUC 0.53–0.72 at 0.25 s, 0.91–0.99 at 5 s).

## Before the TUSZ arms

`scripts/experiments/coupling_selection_cache_check.py` compares the TUSZ and TUEV caches on Torch: channel names and order, sampling rate, band, notch, amplitude normalization, array shapes; it also reports amplitude statistics of a fixed sample of train windows. The preprocessing configs agree on all of these (16-channel TCP bipolar montage, 200 Hz, 0.3–75 Hz, 60 Hz notch, µV/100). If the caches do not, S1, S2's injection test and the injection test of S0 are skipped and the mismatch is reported.

## Evaluation

Checkpoint: validation-best, as in the reference recipes. Test numbers are read once, from that checkpoint.

**TUEV** (29,421 test windows). Cohen's kappa (primary), balanced accuracy, recall of each of the six classes. Every arm against T0: arm − T0.

**TUSZ** (46,091 test windows). PR-AUC (primary; trapezoid, the project convention) and AUROC on the clean test set. Robustness test: the same test windows, where a fixed 30% receive one TUEV test-split EYEM or ARTF window (fixed seed 20261214; same scale range, offset rule and probability as S1; the same injected windows, artifact rows, scales and offsets for every arm). The artifact-injection drop is clean − injected, on the full test set; the drop on the injected windows alone is reported beside it. Every arm against S0: arm − S0, for the clean metrics and for the drop.

**Intervals.** Paired block bootstrap over contiguous test windows: 80 blocks (368 windows on TUEV, 577 on TUSZ), 2,000 resamples, seed 20261214, the same resampled rows for every arm and quantity, percentile 95% intervals. Resamples missing a class are discarded and counted.

**Single seed.** Each arm is one training run at seed 2. The intervals describe test-set sampling only. Differences between two single runs include training noise that these intervals do not measure; in the 2026-12-13 audit two seeds of the same TUEV model differed by 0.028 kappa.

**Secondary, description only.** For TUEV arms, the same metrics with coupling exchanged between test windows (`sample_shuffle`, fixed order). Step 1 showed that this test collapses the model whatever the source, so it is not used for any prediction. For T1 and T3 the learned gain tables; for T3 and S2 the mean source posterior per class.

Scripts: `scripts/experiments/coupling_selection_eval.py` (logits under each condition, checked against the trainer's own test scores) and `scripts/experiments/coupling_selection_report.py` (metrics, intervals, predictions).

## Predictions

Judged on point estimates; the interval is reported beside each.

1. T1, T2 and T3 do not lower TUEV kappa by more than 0.01: kappa(arm) − kappa(T0) ≥ −0.01.
2. S1 and S2 reduce the artifact-injection drop of S0: drop(arm) − drop(S0) < 0, in PR-AUC.
3. S1 and S2 do not lower clean PR-AUC by more than 0.01: PR-AUC(arm) − PR-AUC(S0) ≥ −0.01.

Each is reported as held or not held, nulls included. A prediction whose point estimate holds while its interval includes the threshold is reported as "held, not resolved".

## Limits known in advance

- TUEV and TUSZ are both drawn from the TUH corpus. A subject of the TUEV train split may be a TUSZ evaluation patient and the reverse; the added windows carry no TUSZ label, and overlap is not checked.
- A TUEV EYEM or ARTF window is 5 s of EEG that contains the artifact, not the artifact alone: its background activity is added too.
- The injection test uses the same artifact family as S1's training augmentation (different windows and subjects: TUEV test split against train split). It measures robustness to this family, not to artifacts in general.
- T3's source label is the window's event label applied to every electrode and patch of the window.

## Compute

Torch only (host 145 is not used). One GPU, 4 CPUs per job; partition, account, memory and time limit chosen by `sbatch --test-only` probes for the earliest start, smallest card first; every probe and request is recorded in the result audit. Training and evaluation of an arm run in one job. The wall-clock cap inside the trainer (`max_hours`: 5.5 h TUEV, 8 h TUSZ) is below the job limit, so a run that reaches it still writes its best checkpoint and test scores and is reported as stopped by the time budget. Total budget 40 GPU hours.

## Deliverables

`coupling-selection-20261214.md` and `.json` in this directory: every planned number, checkpoint SHA-256, job ID, GPU hours, requests used. The seven clinical runs are imported into `experiments/runs.csv`.
