# IIIC waveform and spatial contrasts · frozen exploratory plan

2026-12-15, following [D-087](../../docs/4-decisions.md#d087) at `ad97086`. Freeze before new comparisons or model forward passes. We know previous validation scores and the [class-level test medians](v6-atlas.md). This analysis uses the original training and validation partitions only. No selection from or evaluation on the held-out test partition. Both checkpoints were selected on validation. All comparisons are exploratory.

## Question and inputs

Does local phase rotation improve separation of periodic discharges from rhythmic delta activity within each spatial label? If frozen tokens show a difference, do the six-way scores and actual mistakes show the same pattern?

- IIIC 16-channel bipolar, 200 Hz, 10 s, 73,637 train and 15,778 validation windows. Verify manifest `3c9d3e148c6cb3f07d4e7861d321bf5a47bbba9327897850b265b6f2d71ab715`, train/validation input hashes, counts, label order and the [vote-column mapping](v6-iiic.md). Do not infer row membership from a list of patients.
- Two independent [seed-0 fits](identity-controls-20261203.md) of the two-axis network. Measured `5debb59344678e8d4308` (MI210, SHA-256 `0cf6c9e5bd4241a49a3f2da6337570be607bf91eae86eb4494565cf9c901a269`), identity `5c70a5e64af509aed8be` (H100, `cd7a1d9717be7e99173a8fa494c8d033b3b348f7c21d9dfb8b674fc2fb8b42e8`). Hashes identify the files inventoried for this replay. Require strict loading and original validation Cohen κ rounded to 0.5388 and 0.5629 respectively. Resolve discrepancies before interpreting contrasts. Original training hardware differs.
- Preserve original order. The four focal labels are 2 LPD, 3 GPD, 4 LRDA, 5 GRDA. Include Other and SZ in six-way metrics and as error destinations. Validation class counts in order 0–5 are 2,901, 3,092, 2,240, 2,402, 2,407, 2,736.

## Endpoints

Take all windows with either **true** label in a pair. The first label is positive. Compute AUROC with half credit for ties from the first logit minus the second. Report each paired difference as measured minus identity. The **primary endpoint** is the equal mean of the LPD–LRDA and GPD–GRDA AUROC differences. Report both components. The spatial controls are LPD–GPD and LRDA–GRDA. Report their equal mean and the morphology mean minus the spatial mean. The labels index coarse spatial patterns. The groups do not match patients, spectral power or physiology.

Report overall six-way κ and both confusion matrices (counts and row percentages). For each true focal label classify predictions as correct, wrong waveform at the same spatial label, wrong spatial label at the same waveform, both attributes wrong, or Other/SZ. Divide by all windows of that true class and average the four row probabilities equally. Show both models and paired changes. A score ranking can improve even if decisions do not.

## Signal and frozen readouts

1. F is the 96 spectral summaries from [v6](v6-atlas-plan.md). B adds 16 absolute left–right log-power differences for the eight homologous bipolar pairs in δ and β. Verify channel order, FFT conventions and units. Reuse the archived training-imputed summaries. Treat unavailable asymmetries as missing. Compare B to F and B plus the six δ→β Tort MI channel summaries to B.
2. For each model average tokens across channels and patches before position embeddings, retaining 16 bands × 128 coordinates. Also take the measured model's content immediately before rotation in the same coordinates. Verify this extraction against the same weights with identity rotation on a fixture or replay batch. Fit separate B plus measured, B plus identity, and B plus pre-rotation content probes. Compare each to B. Compare measured with independently trained identity and, separately, with its own pre-rotation content. Never score forced unrotated inputs with the original measured classifier.
3. Each of the four label pairs has six binary probes. Impute remaining missing values by training-pair column medians, standardize on the same training pair, and use balanced L2 logistic regression with intercept, C = 0.1, L-BFGS, tolerance 1e-6, 5,000 iterations maximum. Retry only for nonconvergence with 20,000 iterations, record failures. Score validation only. Apply the same AUROC summaries as for the logits. All secondary endpoints are descriptive.

## Uncertainty and cross-checks

Use paired patient bootstrap only if row keys can be checked against source arrays, patient membership and labels. Without such keys use contiguous blocks of 368 **original ordered windows before class filtering** as a proxy for local dependence. Always report the 368- and 736-row schemes. For each scheme reset NumPy `default_rng(20261215)` and draw `integers(0, n, size=(2000, n))` over the sorted n groups. Share multiplicities across arms and contrasts. Recompute differences and means within draws. Drop undefined draws per statistic and report valid denominators. Use two-sided 95% percentile intervals. Apply the primary draws also after excluding validation rows containing any flat channel, without refitting. No multiplicity-adjusted discoveries are claimed. The main intervals condition on all fitted weights including probes, and block intervals do not quantify between-patient or neural-training uncertainty.

An additional precision check will vary **probe fitting rows** under the same full-order grouping while keeping the neural networks, feature extraction and feature scaling fixed. Refit the two morphology pairs' B, B+MI and three token probes under matched bootstrap training multiplicities with balanced class weights recomputed, and evaluate on the corresponding validation draws. Use independent training draws (NumPy `default_rng(20261216)`) and the same validation draws as above. Aim for 2,000 draws, in predetermined order. If compute limits bind, report the completed common prefix, elapsed cost and failed fits. Use the result as a sensitivity analysis only. Independently reconstruct logits, decisions, AUROCs and uncertainty from saved private predictions. Publish aggregate evidence only.

## Decision before any model change

Keep the existing architecture if readout and final scores both favor rotation, if only whole-window MI adds information, or if the apparent deficit concerns mainly different labels. A spatial advantage of comparable size precludes a claim of waveform specificity. Consider a **training-only auxiliary linear head** only if all of the following hold:

- Both morphology token differences versus independent identity are positive with a positive lower 95% bound for their mean. Both within-weight content checks agree in direction. The primary logit mean does not show the same benefit (point estimate at most zero).
- Among the four error categories in the measured six-way model, same-spatial-label waveform mistakes have the highest equally weighted row probability, strictly above every other category.
- The token direction and the primary decision do not reverse with the alternative block size or flat-channel exclusion. Treat unclear or failed checks as unresolved.

If eligible, check the auxiliary head on pooled tokens for balanced periodic vs rhythmic training, with no auxiliary loss on Other/SZ and removal at inference. Verify default-off equivalence, gradient paths and matched shared initialization. A formal four-arm rotation × auxiliary-loss comparison would require matched training conditions and full six-class evaluation. No new seed, full retraining, manuscript change or claim of physiological mechanism is part of this diagnostic.
