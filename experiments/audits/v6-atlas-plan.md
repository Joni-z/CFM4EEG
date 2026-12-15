# S1 · Six-cohort PAC atlas, frozen analysis plan

**2026-12-15.** Freeze this file and its SHA-256 before obtaining any new S1 test results (D-067, D-079). This is a descriptive reanalysis of established splits. Previous test results and exploratory analyses including [TUEV source attribution](tuev-source-attribution-20261213.md), [clinical identity controls](identity-controls-20261203.md) and [validation-only feature forecasts](feature-priors-step1-20261209.md) are already known. This plan does not make the data a new independent holdout.

## Question and cohorts

How much test discrimination does whole-window phase–amplitude coupling (PAC) add to a rich spectral probe within each task? Where is PAC enriched relative to that task's reference label? A signal-level probe cannot attribute a model improvement to rotation. Interpret any comparison to prior task-specific rotation effects as descriptive only.

| Corpus | Train | Validation | Test | Native score | Class order with reference in bold |
|---|---:|---:|---:|---|---|
| TUEV shared16 | 68,445 | 15,487 | 29,421 | Cohen κ | SPSW, GPED, PLED, EYEM, ARTF, **BCKG** |
| IIIC | 73,637 | 15,778 | 15,780 | Cohen κ | **Other**, SZ, LPD, GPD, LRDA, GRDA |
| TUSZ shared16 | 326,668 | 156,395 | 46,091 | Trapezoidal PR-AUC | **Non-seizure**, Seizure |
| CHB-MIT enriched | 316,205 | 21,184 | 17,386 | Trapezoidal PR-AUC | **Non-seizure**, Seizure |
| ISRUC subgroup I | 69,420 | 9,360 | 8,700 | Cohen κ | **W**, N1, N2, N3, REM |
| TUAB legacy | 297,103 | 75,407 | 36,945 | ROC AUC | **Normal**, Abnormal |

Use the canonical Torch feature-priors cache for TUEV, IIIC, TUSZ and ISRUC. Pin all six manifests and check each label histogram, signal dimensions and row counts. For TUAB and CHB-MIT require the manifest SHA-256 to match the archived data_reference JSON files. Exclude the TUAB rebuilt train/validation split and the CHB-MIT natural grid. Legacy TUAB has three subjects shared between train and validation per the project records, with the test split held out. CHB-MIT has only two test subjects and 162 augmented seizure windows in test. Flatten ISRUC 20-epoch sequences in storage order, with each 30 s epoch analyzed separately. TUEV uses 5 s event-centred annotation windows. Others use 10 s windows. No row subsampling. On a cohort mismatch, isolate the affected lane until resolved and report missing results explicitly. No pooling across tasks.

## Measurements and probes

1. Follow [the feature definitions](feature-priors-features-20261209.md) at 200 Hz. Use the 16 frequency features (log and relative energies of five bands, three log ratios, normalized entropy, centroid, 95% edge) and the first three cross-frequency features X001–X003, 18-bin Tort modulation index (MI) for δ→β, θ→γ and α→γ. Bands are left-closed, right-open with edges 0.5, 4, 8, 13, 30, 45 Hz. Cap γ at 35 Hz for ISRUC and 40 Hz for IIIC. Use native preprocessing including per-channel Q95 scaling for CHB-MIT. No AAC, smoothing, or test-driven band changes.
2. For TUAB and CHB-MIT compute the two feature blocks with the same DFT convention, float64 computation and float32 storage. Check implementation numerically against existing features, including flattening, on deterministic sampled rows. Replace nonfinite entries with the corresponding training window-channel median. Check existing imputation metadata on the four reused datasets. Summarize each feature across channels by mean, population SD, minimum, maximum, median and IQR. The feature-major blocks contain 96 spectral and 18 PAC columns.
3. Fit class-balanced L2 logistic regression on training rows only, using a training-fitted standard scaler, scikit-learn L-BFGS, tolerance 1e-5 and up to 1,200 iterations (retry at 5,000 on nonconvergence, report unresolved failures). Use the spectral-only validation score to choose C among 0.0001, 0.001, 0.01, 0.1, choosing the smallest in an exact tie. Reuse this C for every arm in a dataset. No refitting on validation. Check against the four archived spectral validation baselines. Investigate mismatches before interpreting the figures.
4. Evaluate spectral-only **F**, PAC-only **P**, **F+P** and five **F+permuted P** probes. For each permutation seed 4311–4315 use one NumPy default RNG, shuffling PAC rows jointly across its 18 columns independently in train, validation, test order. Permutations diagnose whether additional columns by themselves give similar gains. They also disrupt cross-block correlations and do not isolate a physiological cause.
5. The primary contrast is test score(F+P) minus test score(F). Use argmax predictions for κ and the positive-class probability for the binary scores. Integrate precision against recall by trapezoids with tied scores grouped, using the scikit-learn PR curve. The secondary contrast subtracts the average score of the five permuted controls from F+P. Report validation and test separately. Keep all negative and inconclusive results. No ranking of raw increments across unlike metrics, no transfer of signal-level effects to downstream performance claims.

## Label map and uncertainty

For every test class and band pair, compute the median over windows of the channel-mean MI relative to its reference median (ratio, lower median convention as in the TUEV source audit). δ→β is primary. Also pool TUEV pathological (SPSW, GPED, PLED) and non-brain (EYEM, ARTF) labels separately against BCKG, and report periodic-discharge groups GPED+PLED for TUEV and LPD+GPD for IIIC. Label groups are observational strata. Do not assign brain or artifact sources to other datasets. Do not equate a high MI ratio with nested rhythms. Avoid comparisons of raw MI across window lengths.

For both score contrasts, all three unpermuted scores, and the δ→β ratios, report paired percentile 95% intervals from 2,000 draws of contiguous nonoverlapping blocks of 368 test rows with replacement, keeping the final short block and the original row weights. Each replicate draws the original number of blocks. Draw identical block counts within a dataset for all probes and strata using NumPy default RNG seed 20261215. Exclude and count replicates missing either binary class, a ratio numerator or denominator, or an undefined score. Report point estimates only when fewer than 90% of replicates are usable. These are descriptive intervals conditional on fits, C, split and permutation seeds. The six source caches lack a common row-level subject key. Blocks do not confer subject-level inference. Vary block length to 736 for the primary contrast as a sensitivity check. For TUEV also give a test-only sensitivity that gives each distinct exact raw waveform equal total weight while preserving all its annotation labels. Training remains unchanged.

## Delivery

Retain script, aggregate results, frozen plan and hash receipts. Verify all primary scores independently from saved predictions and check tied-score bootstrap computations against materialized resamples. Do not publish raw windows, labels, predictions, patient identifiers or checkpoints. Use Torch CPU jobs only. No neural training or alteration of the clinical ledger.
