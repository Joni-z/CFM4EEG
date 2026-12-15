# Morphology operators of Couplet: gated test, results (2026-12-15)

Plan, pushed before any G1 number: [morphology-operators-plan-20261215.md](morphology-operators-plan-20261215.md) (commit `86e2df1`; G1 addendum and the G2 scope `2daed9b`, pushed before any model was trained). All numbers, intervals, per-class values and job records: [morphology-operators-20261215.json](morphology-operators-20261215.json).

The two planned operators of [2 method and data, A9](../../docs/2-method-data.md) went up a ladder of gates, each cheaper than the next: G0 synthetic validity (CPU), G1 whether the frozen reference already holds the information (validation splits), G2 a frozen add-on (only the new write-in trains). An operator that fails a gate stops there.

## Outcome

Neither operator reaches from-scratch training. No test split was opened.

| Operator | G0 synthetic | G1 new information | G2 frozen add-on | |
|---|---|---|---|---|
| Concordance (A9.1) | fails (AUC 0.44 and 0.53 against a criterion of 0.90) | not run | not run | dropped |
| Repetition (A9.2) | passes (AUC 0.95 and 0.98; period found in 0.885) | TUEV fails; IIIC passes, +0.0015 AUC (+0.0002 to +0.0035) | IIIC: no trained epoch reaches the frozen reference on validation; stopped before the twin and before the test split | not passed |

- The repetition descriptor does what it was defined to do and carries the classes it was built for. The trained model already holds that information: adding the descriptor to the frozen embedding changes target-class AUC by 0.001–0.002 on IIIC and by nothing resolvable on TUEV, and training the write-in on the frozen IIIC reference does not raise validation kappa.
- The concordance |κ_j| does not separate sharp events from nested coupling or from phase-scrambled signals: it is near 0.87 for every signal, noise included.
- No G3 run list is proposed.

## G0: synthetic validity

600 signals per class, 5 s at 200 Hz, 1/f noise at 0–20 dB, through the Sinc bank of the trained TUEV reference and the 0.25 s moment. Criteria were written in the script before its first run; one run, seed 20261215.

| | Statistic and contrast | Value | Criterion | |
|---|---|---:|---:|---|
| C1 | K = max over patches of mean over j ≥ 2 of \|κ_j\|; sharp transients against nested single-pair coupling | 0.443 | ≥ 0.90 | fails |
| C2 | K; sharp transients against the same signals with Fourier phases scrambled | 0.531 | ≥ 0.90 | fails |
| R1 | M = max over τ = 2..8 of mean Re r(τ); periodic discharges against one isolated transient | 0.950 | ≥ 0.90 | holds |
| R2 | M; periodic discharges against their phase-scrambled pattern (moduli repeat) | 0.980 | ≥ 0.90 | holds |
| R3 | periods ≥ 1 s: first lag reaching 0.8 of the maximum is within one patch of the true period | 0.885 (chance 0.41) | ≥ 0.80 | holds |

**Why concordance fails.** K has the same distribution in every class: median 0.873 for sharp transients, 0.878 for nested coupling, 0.869 for the phase-scrambled signals, 0.874 for noise. All three synthetic cases break, and they break the same way, so the fault is in the definition and not in one generator.
- κ_j is a modulus-weighted sum of the Z~_ij over the slower bands i. The reference's six slowest bands lie between 0.5 and 3.2 Hz and overlap (coherence of neighbours on white noise 0.80–0.99). They share one phase whatever the signal, and they carry the largest moduli (|Z~| 0.2–0.55, against 0.03–0.17 for sources above 11 Hz). The sum is therefore dominated by terms that agree by construction, and |κ_j| is near 1 without any event.
- Removing those terms does not rescue it. Weighting pairs by spectral non-overlap gives AUC 0.39 (against nested) and 0.49 (against scrambled); keeping only sources above 3.2 Hz or above 5.9 Hz gives at most 0.70 per band.
- With the spike's patch known and noise 30–40 dB down, |κ_j| at the spike is 0.58–0.77 for j ≥ 8, against 0.46–0.73 at another patch of the same signal (AUC 0.60–0.79). Inside one 0.25 s patch the slow phases barely move and the narrow-band envelopes outlast the patch, so a sharp event does not align the preferred phases of the slower bands the way A9.1 assumes.
- No principled redefinition was found, so the operator was dropped. The shape code s_j was not tested on its own.

**Repetition.** M has median 0.195 for periodic discharges, 0.047 for one isolated transient, 0.032 for the scrambled twin, 0.054 for noise. R1 is 0.915 below 10 dB and 0.986 from 10 dB. Discharges of alternating polarity give Re r = −0.15 at the period against +0.17 for equal polarity, so the operator reads the phase pattern and not only its size.

## G1: is the information new? (validation splits, repetition only)

Frozen references with their learned Sinc bands: TUEV `10086a63fc0a16499b0e` (seed 2) and IIIC `5debb59344678e8d4308` (seed 0, copied to Torch from the local archive); both reproduce their recorded validation kappa on Torch (0.6108, 0.5388). Logistic readouts fitted on 30,000 train windows, scored on every validation window (TUEV 15,487; IIIC 15,778). The descriptor is the lag spectrum r(τ), τ = 1..8, pooled to 40 values per window. Intervals: paired block bootstrap, blocks of 368 contiguous windows, 2,000 resamples.

Pass rule: mean one-vs-rest AUC over the target classes, embedding + descriptor minus embedding + scrambled descriptor, with a 95% interval excluding 0.

| Dataset | Target classes | Difference | 95% interval | |
|---|---|---:|---|---|
| TUEV | GPED, PLED | −0.0064 | −0.0418 to +0.0074 | fails |
| IIIC | LPD, GPD | +0.0015 | +0.0002 to +0.0035 | passes |

Validation AUC of each readout:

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

- Alone, the descriptor reaches AUC 0.84 and 0.88 on GPED and PLED and 0.80 and 0.91 on LPD and GPD, far above its scrambled twin; on IIIC it is above the modulus-only twin by 0.095 on the target classes (0.070 to 0.126). The phases matter.
- On top of the embedding it adds almost nothing. IIIC: +0.0012 macro AUC over the embedding (+0.0004 to +0.0022); on the target classes +0.0012 (−0.0001 to +0.0029), carried by GPD. TUEV: −0.0036 on the target classes (−0.0235 to +0.0054).
- TUEV has 291 GPED and 669 PLED validation windows; 116 of 2,000 resamples lacked a class and were discarded, and the intervals are wide.

## G2: frozen add-on on IIIC (validation only)

Arm R: the IIIC reference with its 139 tensors frozen, plus the repetition write-in of A9.2 (r(τ) for τ = ±1..±8 per channel and patch, 32 values, through a zero-initialized 128 × 32 linear map added to all band tokens of that channel and patch). 4,096 trainable parameters. Recipe of the add-on audit: 5 epochs, AdamW on the new parameters, cosine schedule, seed 0, batch size 32. Step-0 check: logits of all four configs equal the reference's on the first 256 test windows (maximum absolute difference 0.0; no metric computed).

Validation kappa (reference 0.5388):

| Learning rate | Epoch 1 | Epoch 2 | Epoch 3 | Epoch 4 | Epoch 5 | Best − reference | Ledger record | Job |
|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1e-3 | 0.5370 | 0.5370 | 0.5378 | 0.5386 | 0.5384 | −0.0001 | `7a3679805dea32eebb8a` | 26616750 |
| 1e-4 | 0.5376 | 0.5367 | 0.5361 | 0.5359 | 0.5359 | −0.0012 | `a94ad1420b898c58572d` | 26616752 |

The write-in never reaches the reference at any epoch at either rate. Train loss moves from 0.793 to 0.789 (1e-3) and from 0.794 to 0.791 (1e-4). On this evidence the gate was closed: the phase-scrambled twin was not trained and the test split was not read. G2 is reported as not passed; the plan's test-split predictions were not evaluated.

## What this leaves

- The measurement stands: repeated cross-frequency phase patterns mark periodic discharges and can be read from the 0.25 s moment (descriptor alone, G0 and G1).
- As an addition to the trained Couplet it is redundant on TUEV and IIIC; the time-axis attention over the patches already has it, the risk named in the plan.
- Not tested: from-scratch training with the operator, TUSZ, a concordance defined on a longer window or on non-overlapping bands.

## Compute and code

Torch, `torch_pr_637_general` / `l40s_public`, 1 NVIDIA L40S and 4 CPUs per job, 3.63 GPU hours in total: G1 26615446 and 26615449; step 0 26616554; smoke 26616555; arm R 26616750 and 26616752. The `torch_pr_637_tandon_priority` twins (26615448, 26615450, 26616751, 26616753) were cancelled by the start lock. Host 145 was not used.

Shared code, additive and off by default (the model is unchanged and no parameter is allocated when off):
- `paclock_bench/models/paclock/frontend/morphology.py` (new): `normalized_moment`, `repetition`, `scramble_phase`.
- `paclock_bench/models/paclock/frontend/triaxial.py`: `repetition: none | add | scrambled`, `repetition_max_lag` (default 8), parameter `repetition_weight`.
- `paclock_bench/models/paclock/build.py`: passes the two keys from `model_kwargs` when set.

Tests: `tests/test_morphology_operators.py`, `tests/test_repetition_operator.py`. Scripts: `scripts/experiments/morphology_{operators,g0,g1_extract,g1_readout,g2,g2_report}.py`, `morphology_operators.slurm`. Configs: `configs/model/iiic-morph-rep-*.yaml`. Ledger: 1,786 → 1,788 records (the two validation-only runs, no test scores).
