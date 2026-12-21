# Review of the CFC atlas plan and `cfc_atlas_features.py` · 2026-12-21

Read-only review. The simulations import the extractor unchanged and contain **no coupling between bands**: `sim.py`/`sim.out`, `sim2.py`/`sim2.out`, `sim3.py`/`sim3.out`. Settings: 16 TUH channels, 10 s, 1/f noise.

## Ranked issues

### 1. FATAL: circular FFT filtering puts a broadband transient at both window edges, and only `real` keeps it aligned across bands
`analytic()` filters each window with a brick-wall filter on the FFT, which treats the window as periodic. A real window is cut from a longer recording, so `x[-1] ≠ x[0]`. That step rings in every band at t = 0 and t = end at the same moment. `real` keeps the slow and fast edges together. `perm` and `shift` move them apart.
- 1/f noise taken from a longer series (sim A): **AAC δ–β re|mean is +0.299 for real, −0.011 for perm, −0.019 for shift** (t = 87). AAC δ–γ shows the same. PAC δ–γ |abs| has real − perm = +0.013 (t = 17), and PFC δ–γ has +0.012 (t = 12). With periodic noise of the same kind, every difference is ≤ 0.003.
- The size of the effect tracks the edge step (r = 0.22 with |x[-1] − x[0]|). The step depends on drift, slow waves, artefacts and electrode pops, so it carries label information. A 5 s TUEV window has a larger share of edge, so it is affected more. The temporal end patches and the cross-channel families have the same problem.
- **Fix:** take the analytic signal from padded context (the cache margins if they exist, otherwise mirror padding plus a taper). Drop at least 1 s at each end, or one slowest cycle, from every statistic and from the permutation domain. Then repeat E0 with noise cut from longer series instead of periodic noise.

### 2. MAJOR: brick-wall bands that touch turn one source into "coupling"
A single rhythm whose spectrum crosses a band border shows up in both bands with linked envelopes. Perm breaks that link, so the result counts as specific gain. It says nothing about two interacting rhythms.
- **Sim B:** one α oscillator drifting around 8 Hz gives **AAC θ–α = −0.90 for real and +0.08 for perm**, and AFC θ–α = −0.51 against +0.02.
- **Sim C2a/C3:** independent 1/f slow activity plus one bursting β source (14–29 Hz carrier). The burst envelope spreads the spectrum across 30 Hz. AAC β–γ is +0.19 when the burst τ is 0.30 s and +0.05 when τ is 0.45 s. In a classification task where the classes differ only in τ, M + real beats M + perm by **+0.0108 bit in 5/5 folds** (H(Y|M) = 0.050). The placebos shift-vs-perm (+0.0008) and perm2-vs-perm (−0.0001) are both about zero. The temporal family gains +0.0103 bit.
- This affects all four adjacent pairs and the PPC ratios near a border. M's `fsd` does not capture where a peak sits relative to a border, or how wide it is.
- **Fix:** add guard gaps between bands (at least the envelope bandwidth, about 1–2 Hz), or keep adjacent pairs out of the main Holm family. Add a placebo: the same coefficient between two halves of one band (e.g. β 13–21 against 21–30). Add drifting and bursting oscillators at each border to E0.

### 3. MAJOR: specific gain also rewards any single broadband event, and W hardly controls for it
Spikes, EMG bursts, movement artefacts and harmonics of non-sinusoidal waves all line up slow and fast samples in time. None of them involves two oscillators. The plan's §5 already says this. The problem is that W, the control meant to remove it, has only whole-window shape statistics. These are weak at detecting one 0.2 s event in 10 s, so gate ③ will rarely remove anything.

On perm itself, the news is good. For local coefficients I could not show that cutting into ~1 s pieces leaks single-band information: shift ≈ perm ≈ perm2 in C2a. The leaks that did show up are edges (#1) and borders (#2).

**Fix:** add broadband temporal descriptors to W, measured per 0.25 s patch: the coefficient of variation and lags of the 0.5–45 Hz envelope, and the maximum line length and Teager energy. Then gate ③ asks something meaningful.

### 4. MAJOR: evaluation details that can create or hide a "pass"
- **Holm with 1,000 bootstraps.** The first Holm threshold is 0.05/24 = 0.0021, which is close to the resolution of 1,000 resamples, and the plan does not say how p is computed. **Fix:** use p = (#≤0 + 1)/(B + 1) with B = 10,000, or a studentised normal p. The family should have 20 tests, not 24, because CHB-MIT has no interval.
- **Too many uncorrected tests.** E2 (10 pairs × 4 relations × 6 tasks = 240 tests), E3, E4 and gate ① are uncorrected, so the "useful band pair" list will contain false positives. **Fix:** apply BH-FDR within each experiment.
- **Temperature.** If the temperature is fitted on the same validation rows that are scored and bootstrapped, the result is slightly optimistic. Temperature alone also cannot correct an intercept shift between train and validation, so ΔV mixes calibration with discrimination. **Fix:** fit temperature plus bias, cross-fitted on patient halves of validation, and refit inside each bootstrap resample.
- **ΔV / log₂K is not a common scale.** Binary tasks and 5–6-class tasks have different maxima, and saturated tasks (ISRUC) shrink the value. **Fix:** report bits, plus ΔV / H(Y|M).
- **Shared C from M.** Fine for real against perm. Ranking by total gain favours AAC (120 columns) over the complex relations (180).

### 5. MAJOR: E6 greedy selection on the "last 20% of training rows"
- **Leakage.** A contiguous row block is only clean if the rows are grouped by patient or recording. Overlapping TUSZ windows, IIIC duplicate waveforms and 368-row blocks all cross a row cut. Patient-fingerprint features (spatial, cross-channel) would then win.
- **Instability.** There is one split, the TUSZ block holds few seizure patients, and the best of about 40 candidates is chosen 5 times, so the winner's curse is large. The plan does not state the selection criterion. If it is total gain, it will pick edge and border artefacts.
- **Fix:** use patient-grouped 5-fold inside train, report how often each feature is selected, and use the specific gain (real − perm) as the criterion.

### 6. MINOR: formulas and other points
- **The formulas are correct.** PAC, PPC, PFC, AFC and FFC are proper (power-)weighted correlations, bounded by Cauchy–Schwarz. Centring PPC removes the product of phase means, which is correct. Instantaneous frequency is computed as Re(z̄·z_f)/|z|². The two-sided orthogonalisation is correct for real instantaneous mixing, but not for lagged leakage.
- **Unstable normalisation for δ.** Dividing by √(1 − |ū|²) is unstable when δ completes fewer than about 3 cycles in a window (5 s TUEV). The |abs| values for δ pairs get noisy.
- **Direction (re/im) on bipolar montages.** Neighbouring derivations have opposite polarity at the shared electrode, so the slow phase flips by π from one channel to the next. The channel summaries of re/im partly cancel, so the claim "direction adds information" is underestimated and cannot be read anatomically. **Fix:** align phase per channel, or summarise |re| and |im|.
- **Missing link.** The plan links `calibration.md`, but that file is not in `cfc-atlas-20261221/`.

## Most useful cheap control
**Recompute real and perm on edge-safe windows (padded or mirrored filtering, 1 s trimmed at each end) and report how much the specific gain changes.** It costs one feature pass and could overturn any AAC/PAC/PFC-δ conclusion. A close second is the within-band split placebo (#2). Both belong in E0 before any score is computed.
