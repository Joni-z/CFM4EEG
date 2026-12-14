# Reviewer trace: kill-argument attack memo

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: a5e50f5a680747345
- saved: 2026-12-14T19:15:10.229381Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

**Rejection memo**

The paper's own controls show that its central object, the coupling-phase rotation, explains neither the accuracy nor the representation claims, and the last contribution is an unfinished experiment.

The "competitive" headline belongs to the encoder and recipe. Without rotation the model reaches 0.6991 against 0.7134 (Table 2; paired CI [-0.018, +0.050] includes zero). A scratch CBraMod stem on the same encoder reaches 0.7381 (Sec. 5.1). Additive coefficients beat rotation by +0.0305 (Table 2). Rotation hurts on IIIC and enriched CHB-MIT (Sec. 5.4). The same seed-2 recipe spans 0.6706 to 0.7134 across environments, a 0.043 spread larger than every claimed effect, including T2's +0.032 with CI [+0.001, +0.065].

The readout claim fails too. Frequency and time-domain gains (+0.170, +0.171) exceed PAC's +0.142. Implicit TFM-Tokenizer reads PAC better (0.458 vs 0.444). Validation readout is 0.000, within-event-class readout is at most 0.068, and the effect reverses at encoder layers (-0.087). PAC erasure equals shuffled-target erasure.

The measurement does not license the design. 83.5% of pathological units are unassigned, and they are mostly sustained, yet the tokenizer uses a 0.25 s moment that "is not an estimator of slow-phase coupling" (synthetic AUC 0.526). A 5 s window changes nothing (0.6964 vs 0.6932).

The attribution test (Table 3) is entirely pending.

**Rejection points**

P_1. The benchmark headline compares a single run (seed 2, also the best test seed) and a three-seed mean against author-reported means under different preprocessing, while CfFT trails on TUEV balanced accuracy and TUAB, and ISRUC is one run on a different input unit.

P_2. Accuracy is not attributable to the tokenizer: identity (0.6991), a CBraMod stem on the same encoder (0.7381) and additive coefficients (0.7041 vs 0.6736) match or beat rotation, and rotation's sign flips across tasks and hosts.

P_3. Same-seed environment variance (0.6706 / 0.6736 / 0.7134) exceeds every single-run ablation difference, so "only coupling phase matches or exceeds no rotation" and T2's +0.032 are within noise, and the AAC comparison sits in a different environment block from the other references.

P_4. The "token PAC readout" claim is not PAC-specific, is matched or beaten by implicit tokenizers, is zero on the validation split, is near zero within event classes, reverses at encoder layers, and is indistinguishable from shuffled-target erasure.

P_5. The measurement does not support the design consequences: 83.5% unassigned under thresholds set by eye on synthetic data that lack the relevant class, the "broadband discharge" reading is post hoc, and combined PAC+AAC adds -0.0069 over a fuller spectral baseline on TUEV.

P_6. Consequence (ii) contradicts the evidence: pathological coupling is sustained (55.9%, median nine cycles), the 0.25 s moment cannot detect delta–beta coupling (AUC 0.526 vs 0.913 at 5 s), and the 0.25 s vs 5 s ablation shows no kappa difference.

P_7. Contribution 4 is unsupported: the source gates do nothing, T2 confounds two components in one run, the attribution test has no results, its pilot did not exceed T0 on validation (0.6058 and 0.6089 vs 0.6108), and B's scalar is 75% predictable from band power.
