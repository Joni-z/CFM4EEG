# Morphology operators of Couplet: gated plan (2026-12-15)

The two planned operators of [2 method and data, A9](../../docs/2-method-data.md) are tested on a ladder of gates. A gate is cheaper than the next one and tests the reason the next one could fail; an operator that fails a gate stops there. No model is trained unless G0 and G1 have passed for that operator. This file is pushed before any G1 number exists; the G1 results and the fixed G2 recipe are added as addenda, each pushed before the next gate produces a number, and before any test number of any arm.

It follows D-067 (plan before data), D-068 (one component per change, three checks) and D-078 (the two operators).

## Why these runs, and why they could work

**Concordance (A9.1).** The rotation of Couplet turns each token by the phase of an aggregate reference and divides its magnitude away. Two things are therefore not written into the tokens: how many slower bands couple to band j with the same preferred phase (|κ_j|), and the phase pattern over the single pairs (s_j). A sharp event aligns all bands at once; nesting couples one pair. Expected to help classes defined by single sharp events: SPSW on TUEV, possibly EYEM. Risk: the joint band attention already reconstructs this from the rotated tokens.

**Repetition (A9.2).** Coupling concentrates in periodic discharges (δ→β PAC of GPED is 4.37 times background), and 83.5% of pathological coupled units are sustained, repeated broadband complexes ([mechanism grid](tuev-mechanism-grid-20261214.md)). In the [frozen add-on](frozen-addon-20261215.md) the 5 s window beat its coupling-destroyed twin only on PLED (log-odds +0.169). IIIC labels (seizure, LPD, GPD, LRDA, GRDA, other) are defined largely by periodicity, and rotation was negative on IIIC (−0.027), so a repetition prior has the most room there. Expected to help GPED and PLED on TUEV and LPD and GPD on IIIC. Risk: time attention over the 20 (TUEV) or 40 (IIIC) patches already learns periodicity.

Refinements made while writing the plan:
- Both risks are the same statement: the frozen reference may already hold the information. G1 tests exactly that, on the reference's own embedding, before any training.
- A second risk is in the definitions themselves: A9 claims that |κ_j| is large only for sharp events and that r(τ) peaks only for repeated phase patterns. Neither had been measured. G0 tests both on signals with known content, through the reference's learned filters.
- The repetition operator compares 0.25 s patches. A period that is not a multiple of 0.25 s puts successive discharges at different positions inside their patches, so the operator can only work if the pattern v depends little on that position. G0 draws periods continuously for this reason.

## Lag range

T is set from physiology, not from data: periodic discharges repeat at about 0.5–3 Hz, so periods are 0.33–2 s. **T = 8 patches (±2 s at 0.25 s) on both datasets**; lags that leave the window are 0. The write-in has 4T = 32 inputs.

## Code

Pure functions of the local moment, no parameters: [`scripts/experiments/morphology_operators.py`](../../scripts/experiments/morphology_operators.py) (`normalized_moment`, `concordance`, `repetition`, `scramble_phase`); tests in `tests/test_morphology_operators.py`. `paclock_bench` is not changed before G2.

## G0: synthetic validity (CPU)

[`scripts/experiments/morphology_g0.py`](../../scripts/experiments/morphology_g0.py). 600 signals per class, 5 s at 200 Hz on 1/f noise at 0–20 dB, from the generators of `mechanism_synthetic.py` plus periodic discharges (period uniform in 0.33–2 s; spike, biphasic or sharp-and-slow wave; per cycle the width and the amplitude vary by ±20% and the time by 3% of the period). Signals pass through the Sinc bank of the trained TUEV reference, the analytic signal and the 0.25 s moment, as in the model. Statistics use the interior patches 2–17 (the zero-padded 201-tap filters make the outer 0.5 s an edge).

Criteria, written in the script before its first run:

| | Statistic | Criterion |
|---|---|---|
| C1 | K = max over patches of mean over j ≥ 2 of \|κ_j\|; sharp transients against nested single-pair coupling | AUC ≥ 0.90 |
| C2 | K; sharp transients against the same signals with Fourier phases scrambled (identical power spectrum) | AUC ≥ 0.90 |
| R1 | M = max over τ = 2..8 of the mean over patch pairs of Re r(τ); periodic discharges against one isolated transient | AUC ≥ 0.90 |
| R2 | M; periodic discharges against their own phase-scrambled pattern (moduli of v repeat, arguments random) | AUC ≥ 0.90 |
| R3 | periods ≥ 1 s: the first lag in 2..8 that reaches 0.8 of the maximum is within one patch of the true period | ≥ 0.80 of signals |

An operator passes when all of its criteria hold. A definition is changed only if the change is principled; otherwise the operator is dropped.

### G0 result

Seed 20261215, one run, no criterion or statistic changed afterwards. Output: `.local/workspace/maintenance/op-morphology-operators-20261215/g0/g0.json`.

| | Value | Criterion | |
|---|---:|---:|---|
| C1 | 0.443 | ≥ 0.90 | fails |
| C2 | 0.531 | ≥ 0.90 | fails |
| R1 | 0.950 | ≥ 0.90 | holds |
| R2 | 0.980 | ≥ 0.90 | holds |
| R3 | 0.885 (358 signals; chance 0.41) | ≥ 0.80 | holds |

**Repetition passes G0.** M has median 0.195 for periodic discharges, 0.047 for one isolated transient, 0.032 for the scrambled twin and 0.054 for noise. R1 is 0.915 below 10 dB and 0.986 from 10 dB; by period it is 0.98 (0.33–0.5 s), 0.99 (0.5–1 s), 0.93 (1–1.5 s) and 0.92 (1.5–2 s). For periods of 0.5–1 s the first-peak rule finds the period in 0.59 of the signals (not part of R3: with two or three patches per period the neighbouring lags are not separated). Discharges of alternating polarity give Re r = −0.15 at the period against +0.17 for equal polarity (medians), so the operator reads the phase pattern and not only its size.

**Concordance fails G0 and is dropped.** K has the same distribution in every class: median 0.873 for sharp transients, 0.878 for nested coupling, 0.869 for the phase-scrambled signals and 0.874 for noise. Diagnosis (`g0/diagnose.txt`, `g0/diagnose2.txt`; run after the result, on the same seed, not used to change a criterion):
- The reference's six slowest bands lie between 0.5 and 3.2 Hz and overlap (white-noise coherence of neighbouring bands 0.80–0.99). They share one phase whatever the signal, and they carry the largest |Z~| (0.2–0.55 against 0.03–0.17 for sources above 11 Hz). κ_j is a modulus-weighted sum, so it is near 1 by construction.
- Removing that does not rescue it. Weighting source pairs by spectral non-overlap gives AUC 0.39 (against nested) and 0.49 (against scrambled). Keeping only sources above 3.2 Hz or above 5.9 Hz gives per-band AUC of at most 0.70.
- With the spike's patch known and the noise 30–40 dB below the signal, |κ_j| at the spike is 0.58–0.77 for j ≥ 8 against 0.46–0.73 at another patch of the same signal (AUC 0.60–0.79). In a 0.25 s patch the slow phases move little and the narrow-band envelopes are longer than the patch, so the preferred phases of the slower bands are not aligned by a sharp event the way A9.1 assumes.
- No principled redefinition was found. A9.1's claim "|κ_j| is near 1 only when many slower bands couple with the same phase" does not hold for the 0.25 s moment of the learned filter bank. The shape code s_j was not tested separately: G0 was the gate for the operator.

## G1: is the information new? (validation splits only)

Repetition only. Scripts: [`morphology_g1_extract.py`](../../scripts/experiments/morphology_g1_extract.py), [`morphology_g1_readout.py`](../../scripts/experiments/morphology_g1_readout.py). The test splits are not opened.

**References, frozen, with their learned Sinc bands.**
- TUEV: `tuev-select_reference_torch_20261214`, seed 2, ledger record `10086a63fc0a16499b0e`, SHA-256 `f59490a8…f116e7`, validation kappa 0.6108, test kappa 0.6706.
- IIIC: `iiic-range_twoaxis_measured_20260917`, seed 0, ledger record `5debb59344678e8d4308` (two-axis, measured rotation, 0.25 s moment; trained on the AMD host), SHA-256 `0cf6c9e5…901a269`, validation kappa 0.5388, test kappa 0.4665. No IIIC Couplet checkpoint was on Torch; this one is copied there from the local archive. If its validation kappa on Torch differs from the recorded value by more than 0.005, IIIC is not used and that is reported.
- IIIC class order is 0 Other, 1 SZ, 2 LPD, 3 GPD, 4 LRDA, 5 GRDA (the SPaRCNet code plots classes 1–5 then 0; checked on the validation split: classes 2 and 4 have left–right power asymmetry 0.72 and 0.75, classes 3 and 5 have 0.15 and 0.17, and classes 4 and 5 have the largest delta share).

**Windows.** 30,000 train windows (fixed sample, seed 20261215) to fit the readouts; every validation window to score them (TUEV 15,487; IIIC 15,778).

**Per window.** The penultimate embedding (128 values, the input of the classifier's linear layer); Z~ from the reference's filters; the repetition spectrum r(τ) per channel and patch, pooled as fixed below; the same from a phase-scrambled Z~ (one draw per window); the same from |Z~| (modulus-only twin, description); pooled band power for scale.

**Pooling, fixed here.** For each lag τ = 1..8, over the patches p with p + τ inside the window: (a) mean over channels and patches of Re r, (b) of Im r, (c) of |r|, (d) maximum over patches of the channel mean of Re r, (e) spread over channels of the patch mean of Re r. 40 values. Negative lags are the conjugates of positive ones. Band power: per band, the mean over channels and patches of log mean envelope and the spread over patches of its channel mean, 32 values.

**Readout.** Features standardized with the train sample; multinomial logistic regression, class-balanced weights; C from {0.01, 0.1, 1, 10} by macro one-vs-rest AUC on the last fifth of the train sample, refitted on all of it; the same procedure for every feature set: embedding; embedding + descriptor; embedding + scrambled descriptor; descriptor; scrambled descriptor; band power; and, as description, embedding + modulus-only descriptor, modulus-only descriptor, embedding + band power.

**Metrics.** One-vs-rest AUC per class and their mean. Target classes: GPED and PLED on TUEV, LPD and GPD on IIIC. Intervals: paired block bootstrap over contiguous validation windows, blocks of 368, 2,000 resamples, seed 20261215, percentile 95%; resamples missing a class are discarded and counted. The processed arrays carry no recording identifier, so blocks are contiguous windows, as in the add-on audit.

**Pass rule.** Mean over the target classes of AUC(embedding + descriptor) − AUC(embedding + scrambled descriptor) is above 0 with a 95% interval excluding 0, on at least one dataset. If it fails on both, the frozen model already holds the information or it is not there; the operator is not trained and that is reported. G2 runs only on the datasets where G1 passed.

**Known limits.** The scrambled twin of A9.2 has near-zero r at every lag, so "embedding + scrambled" is close to "embedding alone"; the modulus-only twin is reported to show how much of a gain needs the phases. The embedding of train windows comes from a model fitted on them. The readout is linear in pooled statistics; the write-in of G2 is per channel and patch, so G1 can miss information that only the unpooled spectrum carries.

**Compute.** Torch, one job per dataset: 1 GPU, 4 CPUs, 16 GB, 30 minutes (inference only), `torch_pr_637_general` / `l40s_public` with a `torch_pr_637_tandon_priority` twin and the start lock of the add-on runs. Wrapper: [`morphology_operators.slurm`](../../scripts/experiments/morphology_operators.slurm). Host 145 is not used.

## G2: frozen add-on training (only for an operator and dataset that passed G1)

**Arms.** The reference with its weights frozen plus one new, zero-initialized linear map; only the new map trains.

| Arm | Addition | New parameters |
|---|---|---|
| R | Repetition write-in of A9.2: per channel and patch, r(τ) for τ = ±1..±8 as real and imaginary parts (32 values), detached, through a zero-initialized linear map without bias (128 × 32), added to all band tokens of that channel and patch after the rotation. | 4,096 |
| R-ctrl | Phase-scrambled twin: every Z~_ij keeps its modulus and gets an independent uniform phase before r is computed; same path, same zero start. The draws come from a generator of their own (training) or a fixed seed per forward pass (evaluation), so the twin sees the same batches, dropout and augmentation as R, and its validation and test scores are repeatable. | 4,096 |

The option is off by default in `paclock_bench`; when off no parameter is allocated and the model is the unchanged reference model. Unit tests cover the default, the zero start and the twin. Step-0 check on Torch: the logits of each arm on the first 256 test windows equal the reference's (maximum absolute difference at most 1e-5; no metric is computed), otherwise the experiment stops.

**Recipe.** The add-on recipe already validated: same data, augmentation, loss (cross-entropy, label smoothing 0.1), batch size 32, gradient clipping 1.0 and seed as the reference (TUEV 2, IIIC 0); AdamW on the new parameters only, weight decay 0, cosine schedule to zero. Learning rate and epochs by the existing validation-only rule: arm R at 1e-3 and at 1e-4 for 5 epochs without the test split; the rate with the higher best validation kappa (a tie gives 1e-4); 10 epochs if that run's best epoch is 4 or 5, otherwise 5. Checkpoint: the trained epoch with the highest validation kappa; the starting model is recorded but is not a candidate. Training is deterministic for a given source and seed (the add-on audit's final run reproduced its pilot curve exactly), so when the rule keeps 5 epochs the pilot run at the chosen rate is arm R and is not trained again; its test scores are read once, after the recipe is pushed. R-ctrl is trained with the same recipe. At most 4 runs per dataset.

**Metrics** (test split, once per arm): Cohen's kappa, balanced accuracy, one-vs-rest AUC per class, and the paired per-window log-odds of the true class against the twin (per class, class-balanced mean, all windows), with the paired block bootstrap of the add-on audit (blocks of 368 contiguous test windows, 2,000 resamples, seed 20261215, percentile 95%). Each arm against the reference is reported as description.

**Predictions.** "Held" means the point estimate is on the predicted side and the interval excludes 0; "held, not resolved" when the interval includes 0; otherwise "not held".
1. R beats its twin: class-balanced paired log-odds of R against R-ctrl is above 0.
2. The gain is where repetition defines the class: the mean of the per-class log-odds of R against R-ctrl over GPED and PLED (TUEV), over LPD and GPD (IIIC), is above 0.
3. Description: R against the reference on the same measures.

**Failure conditions.**
- If prediction 2 is not held with a resolved interval on any dataset, the repetition operator is not shown to help through the repeated phase pattern; it does not go to from-scratch training and is not written as a result.
- If R and R-ctrl both exceed the reference by a similar amount, the gain belongs to the added path, not to repetition.
- G2 passes for the operator when prediction 2 is held on at least one dataset. Only then is a from-scratch run list (G3) proposed; G3 is not started here.

**Limits known in advance.** One training run per arm; the intervals cover test sampling, not the randomness of the add-on's training. The TUEV test split has been used by earlier audits. The IIIC reference was trained on other hardware than the add-on. The concordance operator is absent because it failed G0.

**Deliverables.** `morphology-operators-20261215.md` and `.json`, a card in `docs/3-experiments.md`, a line in `docs/5-progress.md`, the runs in `experiments/runs.csv`.

## Addendum 1: G1 result and the scope of G2 (2026-12-15, before any model was trained)

Source `86e2df1`, Torch, `torch_pr_637_general` / `l40s_public` (NVIDIA L40S); jobs 26615446 (TUEV, 3 min 59 s, 6.6 GB) and 26615449 (IIIC, 6 min 13 s, 11.0 GB); their twins 26615448 and 26615450 were cancelled by the start lock. Both references reproduce their recorded validation kappa exactly on Torch (TUEV 0.6108, IIIC 0.5388), so IIIC is used. No test split was opened. Files: `.local/workspace/maintenance/op-morphology-operators-20261215/g1/`.

Pass rule, mean one-vs-rest AUC over the target classes, embedding + descriptor minus embedding + scrambled descriptor:

| Dataset | Target classes | Difference | 95% interval | |
|---|---|---:|---|---|
| TUEV | GPED, PLED | −0.0064 | −0.0418 to +0.0074 | fails |
| IIIC | LPD, GPD | +0.0015 | +0.0002 to +0.0035 | passes |

**Repetition passes G1 on IIIC and fails it on TUEV.** By the rule G2 runs on IIIC only.

Validation AUC of each readout (macro; target classes):

| Features | TUEV macro | TUEV GPED | TUEV PLED | IIIC macro | IIIC LPD | IIIC GPD |
|---|---:|---:|---:|---:|---:|---:|
| embedding | 0.8687 | 0.9578 | 0.6781 | 0.8810 | 0.9305 | 0.9492 |
| embedding + descriptor | 0.8702 | 0.9571 | 0.6716 | 0.8822 | 0.9307 | 0.9513 |
| embedding + scrambled descriptor | 0.8752 | 0.9576 | 0.6839 | 0.8805 | 0.9302 | 0.9487 |
| embedding + modulus-only descriptor | 0.8631 | 0.9503 | 0.6543 | 0.8808 | 0.9304 | 0.9493 |
| embedding + band power | 0.8895 | 0.9385 | 0.7467 | 0.8812 | 0.9313 | 0.9504 |
| descriptor alone | 0.7158 | 0.8422 | 0.8779 | 0.7755 | 0.7950 | 0.9109 |
| scrambled descriptor alone | 0.4473 | 0.2062 | 0.4239 | 0.5426 | 0.6335 | 0.5846 |
| modulus-only descriptor alone | 0.6618 | 0.5728 | 0.7033 | 0.6818 | 0.6825 | 0.8326 |
| band power alone | 0.8168 | 0.7167 | 0.8174 | 0.8284 | 0.8575 | 0.9349 |

What this says, before training:
- The descriptor carries the classes it was built for and needs the phases to do so: alone it reaches AUC 0.84 and 0.88 on GPED and PLED and 0.80 and 0.91 on LPD and GPD, far above its scrambled twin, and on IIIC above the modulus-only twin by 0.095 on the target classes (0.070 to 0.126).
- The frozen embedding already holds almost all of it. On IIIC the descriptor adds 0.0012 macro AUC to the embedding (0.0004 to 0.0022); on the target classes the gain over the embedding itself is +0.0012 (−0.0001 to +0.0029), carried by GPD (+0.0021) and not by LPD (+0.0002). The redundancy risk named in the plan is largely borne out.
- On TUEV nothing is added on GPED or PLED. With 291 GPED and 669 PLED validation windows the intervals are wide (116 of 2,000 resamples lacked a class and were discarded); the validation split has few such windows and the reference's PLED validation AUC is low (0.68).
- IIIC passes by the rule, with an effect of 0.15 AUC points. G2 on IIIC therefore tests whether a write-in per channel and patch, which sees the unpooled spectrum, does more than the pooled readout; a large gain is not expected.
- The selected C was 0.01, the lower edge of the grid, for every embedding readout on both datasets.

**G2 as it will run.** IIIC only; reference `iiic-range_twoaxis_measured_20260917` seed 0, frozen. Arms R and R-ctrl as defined above; configs `configs/model/iiic-morph-rep-lr1e-{3,4}.yaml` (arm R, validation only) and `iiic-morph-rep-scr-lr1e-{3,4}.yaml` (R-ctrl; only the one at the selected rate is run). Three training runs at most: R at two rates, then R-ctrl. The IIIC reference has no stored test scores on Torch; they are computed once from the frozen reference when the arms' test scores are read (its recorded test kappa is 0.4665). Code: `repetition: none | add | scrambled` and `repetition_max_lag` in `model_kwargs`, off by default (`paclock_bench/models/paclock/frontend/morphology.py`, `frontend/triaxial.py`, `build.py`); tests `tests/test_repetition_operator.py`; the full suite passes (302 passed, 4 skipped). Checks and report: `scripts/experiments/morphology_g2.py`, `morphology_g2_report.py`.
