# CFC structure · calibration plan · 2026-12-19

Frozen before simulation. Scope is the feature measurements, not a new classifier.
No clinical rows enter threshold setting or the simulated evaluation. Assumptions,
thresholds and nulls below govern interpretation even when a control fails.

## Reference and evaluation

- Generate single-channel 200 Hz records. The repeated unit is one independently
  generated record per family and duration. Calibration seed 121901, evaluation
  121902, descriptor controls 121903. Separate streams for every duration and
  family. Use 5, 10 and 30 s windows with 250 ms patches and the TUEV passband.
- Per duration, estimate MI q90, synchronous AAC q95 and PLV q95 on 512
  uncoupled colored Gaussian records with a 1/f-like spectrum. Hold these fixed.
  Simulated q90 is a diagnostic threshold. For 5 s also reproduce the historical
  training δ→β gate 0.023871256. Do not substitute these thresholds for cohort
  thresholds. Fixed legacy N/W/T decisions are only interpreted on 5 s.
- For each duration evaluate 256 records per family. Use variable spectral slope
  and additive colored noise with equal counts at 0 and 10 dB signal/noise
  power. Include colored noise alone, independently modulated slow/fast rhythms,
  imposed single and symmetric double phase modulation, low slow-cycle support,
  non-sinusoidal harmonic rhythms, isolated sharp events, regular and jittered
  events, sustained blocks, shared envelope modulation and imposed 2:1 phase
  locking. Randomize phases, frequencies or event placement across examples.
  Retain a common-transient challenge for AAC and a same-source second harmonic
  challenge for phase locking. These are tests of specificity to a generator.
- Extract measurements with the cohort feature code. Verify δ→β MI, P, B, H
  against the existing Tort and mechanism implementations on a deterministic
  subset. Compute the normalized length of the first centered complex moment as
  a check on whether MI and projection-based measurements see the same signal.
  Record all counts, above-gate counts, H missingness, unassigned counts and
  confusion rows (including below gate), plus both unconditional and conditional
  detection fractions. Missing H is never imputed in the calibration.

## Controlled signals and falsification checks

1. P must recover the number of equal same-direction contributions, and remain
   invariant under reordering. A symmetric two-lobed modulation at opposite
   phases can have positive MI and vanishing first moment.
2. B at exact phase alignment must track the count of active bands. Compare
   random versus aligned phases at fixed count and compare B to B/count,
   including one active band. Neither quantity alone identifies a transient.
3. Compare H, H² and (n H² − 1)/(n − 1) at n = 4, 8, 16, 32, 64 for independent
   uniform phases and for a correlated null. Evaluate H missingness separately.
4. Hold the set of patch vectors, P and total energy fixed across regularly
   spaced, jittered, contiguous and uniformly reordered contributions. Evaluate
   R (peak real normalized autocorrelation over lags 2–8), Rorder (subtract
   mean of eight re-maximized within-window permutation peaks), phase-randomized
   and envelope controls. Compare with the all-constant sequence. Rorder tests
   sensitivity to order, not a test against correlated noise.
5. Check AAC on shared versus independent envelopes, including a half-window
   offset. Test θ−2δ PLV on imposed locking, colored noise and harmonic sources.
   Recompute after shuffling θ patches, which alters phase evolution.

## Report and limits

For induced changes, give empirical AUROC with equal treatment of ties, 95%
record-bootstrap intervals (1,000 resamples) and counts. Use paired sampling
for matched vector controls. Give Wilson intervals for binary calibration
checks and separate results by noise and duration. Interpretation is descriptive,
conditional on these generators. No clinical prevalence or biological origin
can be inferred. Require the lower AUROC bound to exceed 0.5 at every tested
duration before describing a direction as consistent across lengths. Retain all
failed specificity checks. A candidate that also responds to a simpler matched
control cannot support the corresponding mechanism claim. If a null crosses a
q95 cutoff in more than 10% of records, flag that transfer failure. Do not fit
corrections on the evaluation draw. All outputs are aggregate only.
