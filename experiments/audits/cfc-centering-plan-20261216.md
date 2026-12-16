# L1 · Does the phase of stronger patches help distinguish repeated waveforms?

16 December 2026 · Exploratory validation plan before inspecting L1 scores · [D-089](../../docs/4-decisions.md#d089)

## Question and scope

[The atlas](v6-atlas.md) compared whole-window Tort MI by event label. [The cluster analysis](v6-cluster.md) used contributions centered on the window. Couplet centers its local complex moment on each patch. Test whether the difference carries information about periodic discharges (PD) beyond within-patch coupling, envelope variation, a broken phase pairing and matched amplitude coupling. This concerns a property of an estimator. The labels and time scales cannot establish physiological causation. Prior aggregate test results motivated the question. Use train and validation only.

- IIIC is primary. Use [K1](iiic-shape/analysis-report.md) order, 73,637 training and 15,778 validation windows. Positive versus negative pairs are LPD vs LRDA and GPD vs GRDA. Average their AUROCs equally. Also report LPD vs GPD and LRDA vs GRDA as spatial checks.
- TUEV shared16 is supportive. Use 68,445 training and 15,487 validation annotations. Contrast pooled GPED/PLED against SPSW, BCKG and ARTF separately. Retain every label. Primary TUEV summaries weight each exact signal equally within a pair, using inverse multiplicity. Also show unweighted results. Group exact repeats in the same validation block. Check train/validation overlap by complete waveform digest.
- Use the manifest, waveform, label and feature summary hashes in [v6-atlas.json](v6-atlas.json). Check all counts, finite inputs, order and split identity. Store individual rows and digests privately. Do not use the test partition or select checkpoints.

## Measurements

Hold the lead, filtered input, 200 Hz sampling and non-overlapping 50-sample patches fixed. First use the analytic rectangular FFT bands [0.5,4) and [13,30) Hz. Repeat with one pair from the frozen Sinc bank per dataset. Select the learned passband midpoints closest to 2.25 and 21.5 Hz, requiring ordered indices. Report the actual band edges. Use the [H3](morphology-operators-20261215.md) references IIIC 5debb59344678e8d4308 and TUEV 10086a63fc0a16499b0e. This checks transfer to a learned band pair, not all 120 edges or an end-to-end rotation.

For fast envelope A, slow phase vector p and patch k, define

    L_k = mean_k[(A − mean_k A) p]
    B_k = (mean_k A − mean_window A) mean_k p
    G_k = mean_k[(A − mean_window A) p] = L_k + B_k

Check this identity against separately computed G before any nonlinear pooling. Require maximum error below 1e−9 times max(1, peak envelope) in double precision. No magnitude statistic is assumed additive.

- Baseline F is the 96 spectral summaries and the 16 left-right log-power differences from K1. Validate against its published IIIC pair scores. Also replay F plus the six fixed δ→β MI columns.
- The local baseline adds lead summaries of the magnitude and concentration of L, fast-envelope level, between-patch spread, maximum and peak count, mean absolute B, and concentration of B magnitudes across time (maximum share). This controls for amplitude scale and phase-vector length before testing phase directions.
- Each competing addition has one scalar per lead, pooled to six columns (mean, standard deviation, median, quartiles and maximum). True phase adds the resultant |Σ B| / Σ |B|. Report undefined denominators and channels with maximum share above one half. Treat missing lead values using training medians. Shuffled phase retains each signed envelope offset and each phase mean's length but permutes directions across patches within the window, with a common permutation across leads per window. AAC adds absolute Pearson correlation between the slow and fast patch-mean envelopes. Also fit AAC plus true phase. A diagnostic adds true phase on top of the local baseline plus all six whole-window δ→β MI features.
- For the fixed bands compare single vs multiple peaks in the mean squared fast envelope across leads and patch samples. Count distinct local maxima including endpoints at least half the largest, counting a plateau once. Match on log total energy and log maximum using one-to-one nearest neighbors within each true label, without replacement, within 0.25 training SD on both variables. Report coverage and paired differences in mean lead resultant. Fewer than 30 matches in a class is inconclusive. This diagnostic does not define a physiological event.

## Estimation and decision before new training

Use training pair medians, standardization and balanced logistic regression (C=0.1, K1 solver), no validation tuning. Report fixed-fit paired percentile intervals using 2,000 joint validation draws of consecutive 368-window blocks, formed before filtering labels. Aggregate duplicates at first occurrence for TUEV. Record undefined draws. Check 736-window blocks and removal of windows containing flat leads. The resampling unit approximates local dependence, not a subject or network fit. The shuffle seed is 20261216, with separate fixed streams per dataset and shard. Preserve order. Publish job IDs, hashes and aggregate results.

The primary contrast is IIIC mean waveform AUROC for true vs shuffled phase on the local baseline. To proceed to a neural intervention require positive changes in both waveform pairs versus local, shuffled and AAC controls, a positive mean lower 95% bound versus all three on fixed bands, and a positive mean lower bound for true added to AAC. Require the same mean directions on the learned pair. Require no sign reversal of the primary mean under the sensitivity checks. Inspect the multiple-peak subgroup separately. A benefit confined to single peaks does not support a persistence interpretation. These are screening criteria, not multiplicity-adjusted claims. A failed screen retains the existing model. If passed, lock a separate paired training protocol before training (original L, G and disrupted pairing, same seed, recipe and initialization), including six-class κ and spatial errors. This stage estimates feature utility only.

## Execution

Torch Slurm CPU jobs, one private directory per attempt. Check input digests and filters, extract independent shards, verify contiguous coverage, fit the paired probes and check the estimates. Budget roughly 1–5 CPU hours plus scheduling for this screen. No new GPU training in the screen. Keep the IIIC six-class error analysis separate from the screen.
