# Independent review of the CfFT manuscript

**The revised component and window scores belong to the two-axis encoder. The headline has a different problem.** The October classifier that scored κ = 0.693214 uses a local, first-harmonic vector moment. The introduction describes a physical-grid harmonic regression tokenizer. A separate ledger run actually implements that tokenizer and scores κ = 0.703982. CBraMod is the strongest baseline **displayed in the manuscript's October comparison**. Another pretrained REVE recipe on the same named TUEV cohort scores 0.718846 at seed 0.

I reviewed the 1,677-line `papers/pac/main.tex` at `3b4c92cae549808d9118bf0c77ddbfd0ef05b5b5`, its parent diff, the full 1,763-row ledger, the two evidence manifests and the associated local audits. All paths below are relative to `/Users/mr.z/Projects/CFM4EEG/cfm-operator` unless they begin with `/tmp`. Clinical endpoints used 64 distinct ledger records plus two native CBraMod audit receipts. All 12 TeX tables were checked, covering 241 result or support cells in 79 rows, in addition to the prose. These counts exclude axis labels, settings, seed labels and headers. Repeated values at different locations were checked against the same source.

## Part A. Numerical review

### Corrections and qualifications

| Location in main.tex | Printed | What the source supports |
|---|---|---|
| 34–36, 111–114, 497–501 | 0.693/0.6932, CBraMod 0.677/0.6769, +0.0163 and +2.4% | The values and arithmetic match the October seed-0 block. “Strongest evaluated baseline” exceeds its scope. The earlier pretrained REVE seed-0 record `ac9c34c3b0ab585a0e34` scores 0.718846 on `shared16_29421`. CfFT is 0.025633 lower in this cross-recipe comparison. See Part B for checkpoint policy and a separately labeled tokenizer control. |
| 1418–1421 | “current **23-channel CHB-MIT** and earlier 16-channel” | The accepted corrected natural-grid and earlier enriched protocols both use **16** channels, 200 Hz and 10-s windows. Their test sets have 17,224/114 and 17,386/276 total/positive windows, respectively. The native23 protocol at lines 1406–1407 is TUEV. No clinical source supports the stated 23-channel CHB-MIT comparator. `docs/DATA.md` lines 29–42 and `experiments/audits/chbmit-protocol/numeric-replay.json`. |
| 1553 | IIIC BIOT seed-0 measured − identity **+0.120921** | 0.399552642279 − 0.278632171840 = 0.120920470439 → **+0.120920**. |
| 1557 | CHB-MIT BIOT seed-0 measured − identity **−0.211413** | 0.473791511526 − 0.685205017566 = −0.211413506040 → **−0.211414**. Both one-unit last-digit discrepancies result from subtracting already-rounded cells. Lines 1568–1569 acknowledge that convention. All host means, sample SDs and directions survive full-precision calculation. |
| 1070–1073 | GPU peak allocation “approximately 112 and 240 MB” | The audit driver divides bytes by 1024². The observations are 111.8950 and 239.5742 **MiB**, or 117.3304 and 251.2118 decimal **MB**. Label them approximately 112 and 240 MiB. `.local/workspace/review/cfc-ready-20261029/gpu_check.py` line 34 and `review/CFC_OPERATOR_READY_20261029.json` under `cuda.records`. |

Thus **239/241 table cells agree at printed precision**. Both exceptions are paired differences in the BIOT appendix. The incorrect CHB channel count and memory unit occur in prose. No experimental score lacks a source after consulting the local audits. Two specifically named baseline rows require audit evidence beyond a direct ledger metric match.

**Model identity.** I joined all 24 entries in `papers/pac/evidence/two-axis-numbers.csv` to `experiments/runs.csv` by record ID and checked the scores, supplementary metrics, protocol, status, seed and encoder field. Every row specifies time / joint electrode×band and a configuration with `space_over_bands=true` and `freq_mixer=none`. The 12 retired three-axis records in `papers/pac/evidence/three-axis-numbers.csv` supply no remaining own-model classification score. The archived three-axis window PDF still exists but has no active inclusion in this TeX file. The fixed-checkpoint interventions and both included filter figures are two-axis, as verified below. Named baselines, WavePatch and the BIOT/CBraMod host transfers are identified as such. **IIIC's positive measured-versus-identity result in the introduction is specifically a BIOT-host result**. The abstract and introduction also leave the standalone measurement results too closely associated with the local-moment clinical result. Neither case warrants relabeling a three-axis score.

### Benchmark, controls and clinical prose

- **TUEV benchmark, lines 34–36, 111–114 and 470–510.** The October rebuild is `ad7761798165111082e2`, seed 0, checkpoint SHA `8da3e24c…`. From full precision, 0.693213532460 − 0.676883368706 = **0.016330163754**, or **2.412552%** relative to CBraMod. Against TFM's 0.599407785335, the difference is **0.093805747125**. CfFT leads on κ and W-F1 within those nine displayed systems. Adapted LaBraM leads on balanced accuracy (0.654663813 against 0.612351051). The October pretrained REVE entry, 0.582950120, has its own run ID, checkpoint and training recipe. The separate project-main audit selects September checkpoint `55ab79f81fa6a6377b3e` with κ 0.713350160. Its three same-recipe scores average 0.698825518, sample SD 0.014377091. This establishes which run each figure describes, without changing the paper's seed choice. Sources include `experiments/audits/tuev-main-checkpoint-20261123.{md,json}`, `papers/pac/README.md`, and the row register below.
- **Native CBraMod receipts for lines 483 and 489.** Scratch BA/κ/W-F1 are 0.565584829 / 0.574899235 / 0.774669101, checkpoint `81beffca…`. See `.local/workspace/maintenance/cell-audit-tracker-20261022/approved-cells.json` and its archived `metric_selfcheck.json`. The released-weight scores are 0.595968515 / 0.676883369 / 0.830454665, checkpoint `9c8b1c17…`, in `.local/workspace/maintenance/status-20261026/biot-audit/cb-tuev-approved.json`. Both receipts specify 29,421 rows. The pretrained κ also recurs in `experiments/audits/cfc-erase-20261122.md`. A historical CBraMod scratch result of 0.575503 in the host appendix is a different training run.
- **Cohort, recipe and scale, lines 398–413, 418–449, 473, 506–507, 518, 539–542, 1278–1349 and 1396–1410.** The TUEV integrity audit gives 68,445 / 15,487 / 29,421 annotation rows and 8,650 / 1,028 / 3,243 distinct signal hashes. All three pairwise cross-split exact-hash intersections are zero. Six classes, 16 electrodes, 5 s at 200 Hz, and 50-sample patches give 20 patches, 256 electrode–band rows and 5,120 CfFT tokens against 16 rows and 320 WavePatch tokens. The parameter-group sum is 9,760 + 2,048 + 17,408 + 1,194,240 + 1,030 = **1,224,486**, or approximately 1.22M. Local-moment configuration and trained filter source support 16 bands, 201 taps, padding 100, filter range 0.5–75 Hz, width 128 with 64-dimensional coordinate projections, 6 blocks, 4 heads, FFN width 256. The October optimizer settings, epoch selection and five augmentation specs agree with the recorded config. The 0.2 channel mask is a configuration fraction: its implementation masks floor(16 × 0.2) = 3 channels (18.75%) when selected. The 5/10-s **regression** durations at lines 398–403 describe the physical-grid variant. The headline's estimation window is 50 samples. Sources include `.local/workspace/maintenance/own-model-audit-20261024/tuev-live-integrity.json`, `paclock_bench/models/paclock/augment.py`, the diagnostic parameter groups and `ad7761798165111082e2.config_json`. Model-specific cohort evidence is in the CB receipts above, the same October directory's EEGPT/LaBraM audits, `status-later-20261026/tuev-tfm-single/approval.json`, and `numbers-sync-20261026/reve-tuev/approval.json` under `.local/workspace/maintenance/`.
- **WavePatch contrasts, lines 524–542.** CfFT minus WavePatch with augmentation is +0.055385824 κ and +0.032620106 BA. Without augmentation it is +0.045846734 κ and +0.046903141 BA. The same two-axis Transformer is used with different frontends, grids and computation. These results support the advantage over this linear waveform-patch control for both augmentation settings.
- **Five seed-2 TUEV constructions, lines 545–560 and 1441–1470.** Exact row bindings appear below. Full minus envelope-only, identity, weights-only and own-phase gives +0.009725626, +0.014273491, +0.051554291 and +0.112842533 κ. In displayed order the validation peak indices are **5, 3, 1, 3, 5** in 20 evaluations at a 20-epoch cap. All five arms are present. A separate electrode-pooled-angle run in the same dated group also exists (`ae8220545f4e9e44a635`, κ 0.682491835). Thus “all arms” can refer to these defined constructions. The reason for including/excluding other variants is not independently inferable from scores.
- **Identity pairs, lines 562–568 and 1474–1501.** Measured minus identity on TUEV is +0.068210434 and +0.014273491 at seeds 0 and 2. On enriched CHB-MIT the differences are −0.059888383 and −0.026631462 AUC-PR. The seed-2 CHB identity run stopped at its 11-hour limit after 182 recorded validation evaluations. Measured stopped by patience after 350. Their original source records point to AMD and 145 respectively. At seed 2, measured has *higher* BA (0.630230 vs 0.597738). The archived reduced-precision replay returns 0.604624814 for seed-0 measured, against the original 0.604655374; `docs/CHBMIT_SCORE_AUDIT.md` explains the stored float16 logits. The manuscript correctly uses the original score. A natural-grid rescore of the same predictions gives 0.403813680 and cannot replace the enriched score.
- **Window pairs, lines 601–609, 1314–1322 and 1505–1522.** In table order the 200-minus-50 primary changes are −0.007185769 κ, −0.012010103 AUC-PR, −0.016617203 κ, +0.004429770 κ, +0.002319076 BA, −0.054387812 BA and +0.053422138 AUROC. Three increases, four decreases. TUEP BA is 0.588701453 → exactly 0.500 at the default threshold. The seven pairs exhaust the completed `range_twoaxis_measured_m200_20260917` family. Each pair has the same seed, test count and recorded data timestamp; the saved configs differ only in run name and `pac_patch_len`. The TUEV durations are 0.25/1 s; Sleep-EDF is 100 Hz with 0.5/2 s and a 49-Hz filter maximum. Six datasets carry `protocol_not_bound`. TUAR, Sleep-EDF, ADFD and CAUEEG have different source-host paths in their two arms. Cohort-hash and hardware matching cannot be inferred for all seven pairs.
- **BIOT and CBraMod, lines 581–597 and 1527–1580.** The BIOT table's two individual-cell corrections are above. Recomputing paired differences first, then the mean and sample SD, gives TUEV +0.201230929 ± 0.007376730 κ, IIIC +0.117518315 ± 0.030006092 κ and enriched CHB-MIT −0.164466682 ± 0.065721935 AUC-PR. All three seed signs agree within each task. For CBraMod, TUEV pairing gives +0.037765867, +0.000526234, +0.031380189, mean +0.023224097 ± 0.019914542. IIIC gives −0.019857297, −0.010177711, −0.005293843, mean −0.011776284 ± 0.007412160. The adapter joins 16 bands, pools four 50-sample patches per 200-sample host window, and uses widths 256/200 and hops 100/200 for BIOT/CBraMod. The frozen host adapter source is `.local/legacy/code/twoaxis-runtime/paclock_bench/models/foundation/quad_range_adapter.py`. BIOT TUEV measured peak indices are 0/0/0 and all stop at epoch 6 under patience 5. Identity peaks 2/12/0 and trains for 8/18/6 epochs. On IIIC and CHB-MIT all BIOT peak indices exceed zero. CBraMod TUEV replacement peaks 0/4/0 and IIIC replacement peaks 43/26/43. Host outcomes belong to native host encoders.
- **CBraMod seed-level lookup for lines 1571–1578, outside any table.** TUEV replacement seeds 0/1/2 are `ffabf1d980267c7e1ecd`, `e8622ac70ec988a0ab71`, `5941e653b0a08f5cb1c9`; TUEV native `db929df3cc0f104c0951`, `de9784b3a715dba4b597`, `1788fa7bc27b523c7473`. IIIC replacement `d143030ae0ee3a08829b`, `2cb9f0093b956b3478e8`, `8c7aeb2c252e184a2556`; IIIC native `0271cc155e0c0f1c5bec`, `11a8bdbf33d99fba75a6`, `0d8e6fa28c0b06bfa3cc`. All 12 six-decimal seed scores match the ledger.
- **Fixed predictor and trained filters, lines 570–577, 611–618 and 1584–1656.** Checkpoint `e6529e50…` belongs to two-axis TUEV seed 0, row `491c3b552f8c14fbfcad`. I recomputed all 18 intervention cells from the six archived confusion matrices. The original κ is 0.684600667 and the shuffled κ is 0.174058906 (drop 0.510541761). Batch size 32 on 29,421 windows leaves 13 windows in the final batch. Identity predicts background 29,421 times, giving κ = 0, BA = 1/6. The response archive gives 16 ordered nominal centers and 120 eligible source–target pairs. The top ten *relative enrichments* have nominal-center ratios 4.7121–16.4536 and maximum response overlap 0.00000447253. Recomputed Spearman ρ = −0.019848601. Removing two patches at each edge changes the largest absolute mean-weight difference by 0.001893894. The included PDFs are byte-identical to this two-axis diagnostic release. Source directory `.local/legacy/workspaces/CFM4EEG-paper-manual/full-audit-20260919/diagnostics/`, specifically `full/summary.json`, `full/diagnostics.npz`, `responses/responses.npz` and `derived.json`. The manuscript companion `papers/pac/figures/src/cfft_analysis_input.json` has the same two-axis intervention hash; its separate unused window section contains the retired three-axis data.

### Measurement, recovery and engineering numbers

These experiments have no clinical encoder score. A standalone regression fit, an analytic finite-window check, and a trained local-moment checkpoint answer different questions.

| Lines | Independent check and disposition |
|---|---|
| 285–321, 924–952, 956–990 | Five archived configurations each have 5,500 release records at 5 s / 200 Hz. Each contains 7 × 500 positive, 2 × 500 null and 2 × 500 stress records. Inputs were reused across arms. All 3,500 positives were valid in each configuration. Group means reproduce all 4 factorial and 16 condition-table values below. With H1+H2 fixed, (0.05130399785 − 0.02881186282)/0.05130399785 = 43.8409%. Earlier H1 versus refined H1+H2 gives 71.0811%. The five H1-only conditions average 0.022239309 vs 0.024389383 in the refined H1 and H1+H2 arms. The independent NumPy audit reports 44 cases, maximum coefficient error 6.8751347 × 10⁻⁸. The frequency/depth/SNR ranges and central 40–60% scoring convention are specified in the release generator. Sources: `review/CFC_OPERATOR_{CONTROLS,VALIDATION}_20261028.json`, `scripts/experiments/cfc_operator_benchmark.py`, and `.local/workspace/review/cfc-second-audit-20261028/downloaded-evidence/arms/*/records.json.gz`. |
| 670–676, 710–747 | Each of the 30 maximum supported orders matches the finite-filter support mask at six source anchors × five target centers. H1 is available on 25 pairs and H2 on 11. The six search-cell limits match after rounding. This is the physical-grid specification for the configured filters. Source: `.local/workspace/maintenance/paper-cfc-operator-20261030/physical-support.json` and the `configuration` in the operator validation audit. |
| 313–317, 992–1035 | Matched raw/stabilized record hashes and seeds for all 2,688 ten-second records. Each of 21 conditions has 128 records. All table entries below reproduce. Mean RMSE 0.0636076310 → 0.0611092836, reduction 3.92775%. Weak-group 512-record mean 0.0361284665 → 0.0264925081, reduction 26.67137%. Repeating the condition-stratified, paired 2,000-draw bootstrap gives [0.00235927, 0.00262495]. The separate random-carrier result has 768 unique signals across 6 conditions. It reports *error* increasing for strong single and mixed examples (mixed RMSE 0.06177 → 0.06791). “Increases bias” at 1033–1034 needs a signed bias or a bias–variance decomposition; “increased mean curve error in some conditions” is supported. `review/CFC_OPERATOR_READY_20261029.json`; `.local/workspace/review/cfc-ready-20261029/{baseline-confirm,uncertain-confirm}/records.json.gz` and `carrier-confirm/result.json`. |
| 319–321, 1037–1046 | With 2,000 calibration scores at nominal 5%, rank 1,901 gives 0.047082186 and 199 strict exceedances among 4,000 fresh scores, 4.975% (4.98% at two decimals). Wilson 95% interval 4.34333–5.69306%. The 95% tolerance rule gives rank 1,917, threshold 0.049947202, 161/4,000 = 4.025%, Wilson 3.45872–4.67950%. Both rules used the **same** holdout. Nulls were an iid independent-envelope/AAC-only mixture, 10 s, target-band SNR 10 dB. `review/CFC_OPERATOR_READY_20261029.json` and `.local/workspace/review/cfc-ready-20261029/{calibration-10s-fixed,calibration-confirm-10s}/records.json`. |
| 1048–1065 | At 5/10/20 s, single-harmonic validity is 320/480, 400/480, 400/480. Double-harmonic truth-supported-and-valid counts are 96/480, 176/480, 176/480. At depths 0.02, 0.05, 0.1, 0.25 the capability-suite true-pair counts are 0/128, 6/128, 25/128, 127/128. The original release's separate stress threshold gives 42/500 common transients and 256/500 nonsinusoidal records, or 8.4% and 51.2%. All reported rates match. `review/CFC_OPERATOR_CAPABILITIES_20261029.json` and `review/CFC_OPERATOR_VALIDATION_20261028.json`, backed by `.local/workspace/review/cfc-capabilities-20261029/{grid-confirm,recovery-confirm}/records.json.gz` and the archived refined-H2 release records. |
| 1067–1076 | CPU forward/gradient shapes [2,16,1000] and [2,16,2000]. RTX 6000 Ada test shapes [1,16,1000] and [1,16,2000]. CPU–CUDA maximum stabilized-feature differences 4.0978193 × 10⁻⁷ and 5.2899122 × 10⁻⁷ agree. Counts, hardware and discrepancies match `review/CFC_OPERATOR_READY_20261029.json` under `cpu` and `cuda.records`. Memory units require the correction above. These timings and memory numbers describe the measurement operator. |
| 1191–1215, 1225–1274 | The reference-moment diagnostic uses 200 Hz, modulation depth 0.6, preferred phase 1.1 radians, 128 uniformly spaced initial phases, diagnostic scale 1 and production scale 0.01. The 4 frequencies × 5 durations give 20 combinations. I evaluated 1 − abs(mean(exp(iωt)))² on each discrete window. The largest deviation from the saved ensemble fraction was 1.16 × 10⁻⁷, inside the stated 3 × 10⁻⁶. All 12 selected fractions match. The ideal constant-envelope test gives zero, and the second-harmonic full-cycle diagnostic gives zero up to numerical precision. The 6-Hz / 40-Hz filter experiment has 4/12/24-Hz target bandwidths, 201 taps, 14-s signals, 2-s edge trims, and ten 1-s windows. Saved carrier-normalized fractions 0.000679310 / 0.500704162 / 0.999593097 give 0.0007 / 0.5007 / 0.9996. These are controlled test filters. Sources: `papers/pac/figures/src/measurement_diagnostic.json` and the retained driver `.local/workspace/review/cfc-paper-20261027/measurement_diagnostic.py`. |

### Table-by-table source register

The register lists every numerical result/support row. Column order follows the manuscript. Each row shows the values **as printed**, including the two discrepancies, and its ledger ID, audit arm or calculation. For a paired difference the sources are the two indicated lines. `CB-scratch` and `CB-pretrained` refer to the two native receipts given above. Numerical audit outputs with unrounded comparison values are also retained in `/tmp/cfm-paper-review/numbers.txt`.

**Factorial curve recovery** (4 cells)

| TeX line | Printed values | Source |
|---:|---|---|
| 303 | 0.10576 | fixed_h1 / review/CONTROLS |
| 304 | 0.09465 | refined_h1 / review/CONTROLS |
| 305 | 0.05130 | fixed_h2 / review/CONTROLS |
| 306 | 0.02881 | refined_h2 / review/CONTROLS |

**TUEV benchmark** (27 cells)

| TeX line | Printed values | Source |
|---:|---|---|
| 481 | 0.380, 0.569, 0.766 | `e3200830185721d7fd2b` |
| 482 | 0.530, 0.578, 0.783 | `0dcc6e0f8727c4f27b31` |
| 483 | 0.566, 0.575, 0.775 | CB-scratch receipt |
| 484 | 0.568, 0.599, 0.791 | `7122d48bd073c920f2b5` |
| 487 | 0.655, 0.602, 0.797 | `f48f767a23f2b3e80c23` |
| 488 | 0.594, 0.634, 0.812 | `f665930d6c77908903b9` |
| 489 | 0.596, 0.677, 0.830 | CB-pretrained receipt |
| 490 | 0.533, 0.583, 0.784 | `ffafd04e8c239187cace` |
| 492 | 0.612, 0.693, 0.838 | `ad7761798165111082e2` |

**TUEV augmentation** (12 cells)

| TeX line | Printed values | Source |
|---:|---|---|
| 524 | 0.580, 0.638, 0.815 | `67a2c1b7f63b6e9fb6d8` |
| 525 | 0.612, 0.693, 0.838 | `ad7761798165111082e2` |
| 527 | 0.507, 0.639, 0.808 | `1b48eb22007145e2a62d` |
| 528 | 0.554, 0.685, 0.834 | `53d07a10fd43943104a0` |

**Maximum harmonic order** (30 cells)

| TeX line | Printed values | Source |
|---:|---|---|
| 732 | 2, 2, 2, 2, 2 | finite FIR support, 200 Hz |
| 733 | 1, 2, 2, 2, 1 | finite FIR support, 200 Hz |
| 734 | 1, 1, 2, 2, 1 | finite FIR support, 200 Hz |
| 735 | 1, 1, 1, 2, 1 | finite FIR support, 200 Hz |
| 736 | 0, 1, 1, 1, 0 | finite FIR support, 200 Hz |
| 737 | 0, 0, 1, 1, 0 | finite FIR support, 200 Hz |

**Condition-level curve recovery** (16 cells)

| TeX line | Printed values | Source |
|---:|---|---|
| 966 | 0.01557, 0.00896 | single20 / review/VALIDATION |
| 967 | 0.03653, 0.02908 | single10 / review/VALIDATION |
| 968 | 0.01566, 0.00896 | offgrid / review/VALIDATION |
| 969 | 0.34004, 0.04245 | double10 / review/VALIDATION |
| 970 | 0.21174, 0.03728 | mixed10 / review/VALIDATION |
| 971 | 0.03999, 0.03470 | pac_aac / review/VALIDATION |
| 972 | 0.03789, 0.04025 | chirp / review/VALIDATION |
| 974 | 0.09963, 0.02881 | seven equal groups |

**Stabilization** (18 cells)

| TeX line | Printed values | Source |
|---:|---|---|
| 1016 | 0.03547, 0.02036 | depth/0.0 / READY |
| 1017 | 0.03468, 0.02241 | depth/0.02 / READY |
| 1018 | 0.03667, 0.02975 | depth/0.05 / READY |
| 1019 | 0.03769, 0.03345 | depth/0.1 / READY |
| 1020 | 0.03613, 0.02649 | depth/0.0, depth/0.02, depth/0.05, depth/0.1 / READY |
| 1021 | 0.07431, 0.07711 | mixed / READY |
| 1022 | 0.07639, 0.07753 | nonlinear / READY |
| 1023 | 0.13984, 0.14588 | snr/0.0 / READY |
| 1025 | 0.06361, 0.06111 | all 21 / READY |

**Oracle finite-window fractions** (12 cells)

| TeX line | Printed values | Source |
|---:|---|---|
| 1241 | 0.050, 0.595, 0.984 | oracle diagnostic 0.5 Hz |
| 1242 | 0.189, 1.000, 1.000 | oracle diagnostic 1 Hz |
| 1243 | 0.595, 1.000, 1.000 | oracle diagnostic 2 Hz |
| 1244 | 0.955, 1.000, 1.000 | oracle diagnostic 6 Hz |

**Two-axis TUEV component arms** (15 cells)

| TeX line | Printed values | Source |
|---:|---|---|
| 1459 | 0.640, 0.713, 0.851 | `55ab79f81fa6a6377b3e` |
| 1460 | 0.627, 0.704, 0.842 | `04d318392c5f3a6b3460` |
| 1461 | 0.564, 0.699, 0.838 | `b2b022d79e77cb132bfd` |
| 1462 | 0.573, 0.662, 0.813 | `195d7f4cb940a1233a26` |
| 1463 | 0.531, 0.601, 0.789 | `abd035fcc31537b9e622` |

**Two-axis identity pairs** (16 cells)

| TeX line | Printed values | Source |
|---:|---|---|
| 1482 | 0.685, 0.637 | `491c3b552f8c14fbfcad` |
| 1483 | 0.616, 0.586 | `b9ede9479bf51f079902` |
| 1484 | 0.713, 0.640 | `55ab79f81fa6a6377b3e` |
| 1485 | 0.699, 0.564 | `b2b022d79e77cb132bfd` |
| 1487 | 0.605, 0.552 | `48fea7d9a2325051cf61` |
| 1488 | 0.665, 0.589 | `3bcd7d9ff0df48467fed` |
| 1489 | 0.624, 0.630 | `b9cffac1c80c09aa3090` |
| 1490 | 0.650, 0.598 | `ac965137018aef2d5c33` |

**Two-axis relation windows** (28 cells)

| TeX line | Printed values | Source |
|---:|---|---|
| 1516 | 0.713, 0.706, 0.640, 0.636 | `55ab79f81fa6a6377b3e`, `0035fa1c6db4a0bbf446` |
| 1517 | 0.658, 0.646, 0.668, 0.694 | `3a0d527cd2686f53f7ea`, `d82efb2ce207b7185258` |
| 1518 | 0.705, 0.688, 0.806, 0.800 | `ca32c729c4202cd824d6`, `2f6953dd9f6b138c70da` |
| 1519 | 0.684, 0.688, 0.677, 0.684 | `972ff053166858a0d174`, `d6742693db67911f2f9e` |
| 1520 | 0.476, 0.479, 0.476, 0.479 | `00ad695db26b261ac34e`, `eb7ac785e04bd4c9f4d6` |
| 1521 | 0.481, 0.426, 0.481, 0.426 | `ad9386590f6b54d4c00c`, `c1513e059f5d5bb2ba92` |
| 1522 | 0.761, 0.815, 0.589, 0.500 | `ffb0ba4626f19eb004cb`, `002f7317267215953542` |

**BIOT native host pairs** (45 cells)

| TeX line | Printed values | Source |
|---:|---|---|
| 1547 | 0.596107, 0.582874, 0.652658, 0.6105, 0.0371 | `c224bf70dfb8f34b0d3c`, `e9622af3887a49819b8b`, `57b506accee5e966099b` |
| 1548 | 0.399942, 0.385040, 0.442964, 0.4093, 0.0301 | `a648caa6f8503d41cbfe`, `5bb5420d490dbe52ff1c`, `58cb1fab54a2e98b0364` |
| 1549 | 0.196165, 0.197834, 0.209694, 0.2012, 0.0074 | L1547 − L1548 |
| 1551 | 0.399553, 0.366539, 0.389959, 0.3854, 0.0170 | `e4de08593e367d9446ad`, `66abd3ae72adf93bc72c`, `68d8758b68e5a7e0d0fd` |
| 1552 | 0.278632, 0.280583, 0.244281, 0.2678, 0.0204 | `90dbaddcada5b0db60bd`, `a00568ad4c6126b714da`, `617139f7e9506e36479a` |
| 1553 | 0.120921, 0.085956, 0.145678, 0.1175, 0.0300 | L1551 − L1552 · correction above |
| 1555 | 0.473792, 0.453602, 0.465113, 0.4642, 0.0101 | `2f016fd4f2e244e750b1`, `10d38891541ca6fbce55`, `df4ce8cdfbbf29af2308` |
| 1556 | 0.685205, 0.646232, 0.554469, 0.6286, 0.0671 | `66c32a65ddca3048f00e`, `2c4bd33bfe0a3ade4a7f`, `c5863fdfc1595e699e14` |
| 1557 | -0.211413, -0.192630, -0.089356, -0.1645, 0.0657 | L1555 − L1556 · correction above |

**Fixed two-axis checkpoint interventions** (18 cells)

| TeX line | Printed values | Source |
|---:|---|---|
| 1599 | 0.637, 0.685, 0.836 | measured / e6529e50… |
| 1600 | 0.167, 0.000, 0.535 | identity / e6529e50… |
| 1601 | 0.239, 0.216, 0.621 | own_phase / e6529e50… |
| 1602 | 0.445, 0.416, 0.689 | weights_only / e6529e50… |
| 1603 | 0.253, 0.174, 0.590 | shuffled_Z / e6529e50… |
| 1604 | 0.426, 0.623, 0.792 | envelope_only / e6529e50… |

## Part B. Claims

Quoted passages below render TeX typography as normal text; line numbers refer to `papers/pac/main.tex`. The replacement sentences are deliberately limited to what the cited comparison measures.

### 1. The paper assigns the method and the headline to different tokenizers

**Abstract 32–36.** “CfFT uses a PAC measurement operator to estimate these relationships and guide the joint rotation of waveform and amplitude-envelope features.” “Across our CfFT experiments, we obtain a Cohen's κ of 0.693 on TUEV, a 2.4% relative improvement over the strongest evaluated baseline, CBraMod (0.677).”

**Introduction 93–101.** “CfFT turns this relation into a token-construction mechanism.” “A parameter-free CFC operator estimates phase-conditioned amplitude curves and returns coupling coefficients with explicit frequency support and measurement validity.” “The measured coupling supplies phase references that guide the joint rotation of these content features into tokens.” “Measurement context is decoupled from token duration to retain short content patches while estimating relationships over longer intervals.”

**Evidence.** The local-moment reference computes a centered complex first-harmonic statistic on learned bands. The headline configuration explicitly sets `tokenizer_mode=pac_interaction`, `patch_len=50` and `pac_patch_len=50`. Its content and estimation windows are **both 0.25 s**. The explicit support mask, H1/H2 fit, longer record context and physical-grid reference in the architecture caption (201–205) and Method (212–218, 259–279, 338–365, 398–403) describe the distinct `CFCFrontend`. Its ledger row `80ba96b1cc023e1d1146` sets `tokenizer_mode=cfc`, TUEV κ 0.703981506. The two-axis `space_over_bands` flag is true for **both**. The conclusion (639–644) and appendix (660–666, 1314–1318) correctly identify the local-moment benchmark. Overlap of the encoder or the word “PAC” cannot transfer the synthetic calibration to that classifier.

**Supported wording.** “The TUEV benchmark uses CfFT's patch-local phase–amplitude moment to rotate waveform and envelope features. We separately evaluate a harmonic regression operator with explicit frequency support on synthetic signals.” In the figure and Method name the physical-grid variant. In the reference description say “Longer local-moment windows were tested in the separate context experiment.”

**Introduction 104–109, 125–126.** “We first assess measurement using synthetic signals with known coupling.” “These tests connect the operator's outputs to known signal properties.” “An explicit harmonic PAC measurement operator, with controlled validation of coupling recovery and finite-record behavior.” These are accurate statements about the *standalone regression operator*. Following the current single-model description, they imply that the TUEV tokenizer attained the same recovery and null calibration. The original two-axis local-moment audit found patch-level coupled-versus-independent-envelope AUC 0.526/0.661/0.652 on clean δ–β/θ–γ/α–γ, and localization 56.9%/75.3%/54.6%. It also found rank sensitivity to modulation depth. Available evidence supports a well-defined statistic with measurable limitations. Source: `experiments/audits/pac-measurement/analysis-report.md`.

**Supported wording.** “Synthetic signals assess the standalone harmonic estimator. An additional assay of the original patch-local moment found sensitivity to modulation depth and limited discrimination against independently varying envelopes.”

### 2. The TUEV headline needs the comparison set and the checkpoint

**Abstract 34–36** (quoted above). **Introduction 111–114.** “On the fixed TUEV cohort, CfFT achieves Cohen's κ=0.693, exceeding the strongest evaluated baseline, CBraMod at 0.677, by a relative 2.4%.”

**Evidence.** This is arithmetically correct for the displayed October seed-0 block. In the complete ledger an earlier pretrained REVE recipe on `shared16_29421` has κ 0.718846 at seed 0. Its three recorded scores average 0.684613; that mean is a different comparison unit. REVE 0.582950 in the manuscript is the audited October recipe. Separately, the project lists an experimental CBraMod tokenizer attached to the compact two-axis encoder with κ 0.738096 (`e6f294c75a922850317b`), BA 0.688659 and W-F1 0.862209. This is a whole-frontend control with a different token resolution and ACPE, **not** the native CBraMod baseline. It qualifies any inference of a general advantage of the CfFT frontend. The headline checkpoint is also distinct from the September checkpoint designated as the project main model in `experiments/audits/tuev-main-checkpoint-20261123.md`. Neither the historical REVE score nor the September CfFT score should be silently substituted into the October block.

**Supported wording.** “In the October seed-0 comparison on the fixed TUEV cohort, local-moment CfFT achieved κ = 0.6932 and released-weight CBraMod achieved 0.6769, the highest baseline κ in that table (+0.0163, or 2.4% relative).” At 497–504, “highest displayed” is already the correct scope.

### 3. The physical-grid integration and an AAC comparison already exist

**Results 629–631.** “The reference tokenizer still uses subcycle local moments. Evaluating the new physical-grid operator inside a tokenizer remains a separate experiment.” **Related statements outside Results:** 917–920 (“No downstream training with this interface is included in the present results”), 1085–1086 and 1660–1666. The limited statement about what *is included in this paper* is defensible. The implication that downstream integration remains to be performed is stale. “Subcycle” describes low source frequencies at 0.25 s; a 6-Hz source spans 1.5 cycles in the same window.

**Evidence.** In addition to the matching TUEV `cfc` record, the two-axis CHB-MIT physical-grid integration has AUC-PR 0.351901 on the corrected 17,224-window grid (`57b4041ce2301aa7a90e`). These runs are indexed as completed in `experiments/two-axis.md` and the implementation consumes raw H1 from the joint fit in `paclock_bench/models/paclock/frontend/cfc.py`. Do not form a gain using the enriched CHB local-moment result. The natural-grid original control has no completed primary value (`27a336b8a88fcde6cc7a`).

**Supported wording.** “The benchmark reported here uses local moments, which can span less than a cycle at low frequencies. Completed downstream runs of a physical-grid variant are recorded separately.”

**Results 623–626.** “The evidence does not yet establish broad clinical superiority, PAC's advantage over matched AAC/PPC guidance, or superiority to a matched PAC-as-feature construction. Such claims require the specified comparisons in Appendix [Reproducibility and study scope].”

**Evidence.** Broad superiority and the matched PPC/PAC-as-feature gaps are defensible. Grouping AAC with untested comparisons obscures the completed like-for-like Torch TUEV comparison. The two-axis PAC/AAC records `45f54552dcdcf8d5522b` / `a4b42d8360b7d150f3ce` give 0.673568 / 0.642084 κ, Δ +0.031484. Four further comparisons with matched model settings mix training hardware; IIIC's direction reverses. The power-plus-PAC feature audit fits a separate classifier. It does not reproduce the same encoder with PAC appended to its content tokens. The appendix named in the sentence describes neither a new controlled AAC test nor a detailed comparison design. Sources: `experiments/audits/cfft-aac-control-20261123.{md,json}` and `experiments/audits/pac-power-increment-20261123.md`.

**Supported wording.** “A matched TUEV run favored PAC over AAC. The available comparisons do not establish a general PAC advantage or resolve matched PPC or PAC-as-feature alternatives.”

### 4. Task-level sign changes are observed. An encoder interaction is not isolated

**Abstract 37–38.** “Component and host-model analyses further show that the benefits of measured guidance depend on the task and encoder.”

**Introduction 114–119, 127–129.** “Tokenizer and input-augmentation controls examine the sources of predictive gains, while component ablations and replacements in BIOT and CBraMod examine the role of coupling guidance.” “The effects depend on both task and encoder, with gains in event and pattern classification and a reversal in a seizure-detection host.” “Clinical, component, and host-model analyses that characterize both predictive performance and the conditions under which coupling guidance is useful.”

**Results 589–590, 593–595.** “Explicit guidance is consequently useful in some host–task combinations and harmful in another.” “CBraMod replacements give a smaller positive change on TUEV and a negative change on IIIC.”

**Conclusion 642–645.** “Current TUEV comparisons evaluate the reference local-moment tokenizer and support the complete model's predictive value; component and host analyses show that the contribution of measured guidance depends on the construction, task, and encoder.”

**Evidence.** Within the BIOT host the common measured–identity estimand favors measured on TUEV and IIIC and identity on enriched CHB-MIT in every reported pair. Reference CfFT has the *same* directions on the two tasks with identity pairs. The paper has no two-axis IIIC identity pair. CBraMod changes the native frontend and adapter together and has no corresponding CBraMod identity row on these tasks. Comparing its +0.0232 or −0.0118 against the BIOT contrasts cannot attribute their difference to the encoder. Task, dataset, protocol, objective and metric also vary across the clinical experiments. “Harmful” is supported only in the narrow sense of a lower held-out primary metric for a particular construction. No patient outcome was tested. Lines 594–597 and 1579–1580 already state the proper CBraMod limitation.

**Supported wording.** “Against identity rotation, the measured construction scored higher on TUEV and IIIC in BIOT and lower on enriched CHB-MIT. The two-axis CfFT contrasts had the same directions on TUEV and CHB-MIT. Replacing CBraMod's full frontend produced small changes of opposite sign on TUEV and IIIC.” For the contribution, say “reported outcomes for the tested constructions and hosts.” No encoder interaction or independent task effect is required for those observations.

### 5. Some comparisons called matched have a budget, provenance or metric qualification

**Results 554–556, 562–568.** “The component runs use the reference two-axis encoder in a training round separate from [the benchmark table]; within the round, arms differ only in token construction.” “Removing the rotation gives a task-dependent result.” “Measured rotation is therefore beneficial in the TUEV pairs and not in the CHB-MIT pairs.” **Appendix 1495–1498:** “Within each pair the configurations differ only in the token construction, except that the CHB-MIT seed-2 identity run had an 11-hour time limit, which ended it after 182 validation evaluations. Its measured counterpart stopped by patience after 350.”

**Evidence.** The five TUEV arms do have the stated recipe control. The identity cap and evaluations in the appendix are correct, and the original source-host paths also differ for CHB seed 2. CHB-MIT seed 2 favors measured on BA and identity on the stated primary AUC-PR. The result is especially protocol-sensitive: seizure enrichment changes the composition of the evaluated windows.

**Supported wording.** “The five TUEV ablations share the training recipe. Measured rotation scored higher on TUEV κ and lower on enriched CHB-MIT AUC-PR in the reported pairs. The CHB-MIT seed-2 identity run reached its time limit and the two arms came from different source hosts.” The phrase “reports all arms” at 568 is safe as “reports the prespecified/named contrasts” only if “prespecified” is documented; “reports these arms” suffices.

**Results 601–608.** “We lengthen only the relation-estimation window of the two-axis model, from 50 to 200 samples, and keep 50-sample tokens.” “Across the seven datasets with a matched pair, the primary metric rises in three and falls in four.” “The largest increase, on TUEP, comes with a default-threshold balanced accuracy of 0.500.”

**Evidence.** The configuration diff and three/four sign count are correct. Four of the pairs list different original source hosts, and six lack a bound protocol ID. Within each such pair the available data timestamps, window counts and configs agree. They do not certify execution on identical hardware or byte-identical sample membership. TUEP has the largest positive *numerical* change, but AUROC, κ, AUC-PR and BA have different meanings. An across-task effect-size ranking does not follow.

**Supported wording.** “With content patches fixed, we compared recorded runs configured with 50- and 200-sample relation windows. Three primary scores rose and four fell. On TUEP, AUROC rose from 0.761 to 0.815 while balanced accuracy fell from 0.589 to 0.500.” The observation that longer context did not consistently improve the reported scores is supported.

### 6. Filter overlap is a descriptive association

**Results 612–618.** “An archived two-axis checkpoint retains ordered nominal band centers but has overlapping low-frequency responses.” “Its strongest relative weight enrichments are not the pairs with the largest response overlap.” “This excludes a simple explanation for those particular large weights; it does not certify every measured pair as physiological coupling.”

**Evidence.** The first two sentences are supported for this checkpoint. The ten largest *relative enrichments* have small pairwise response cosines, and the overall association is ρ = −0.01985. Enrichment normalizes mean weight by the target-specific uniform expectation 1/j. It differs from the absolute weight. A descriptive summary cannot rule out leakage, harmonic structure, common transients, or other filter effects, and the exact claim about overlap does not require a causal verb.

**Supported wording.** “The ten largest relative enrichments occurred at pairs with little measured filter overlap in this checkpoint.” The appendix's own descriptive interpretation at 1629–1634 already captures the result.

### 7. A defined, measurable statistic is easier to defend than field-wide or physiological interpretability

**Abstract 24–27.** “Existing EEG tokenizers typically model these interactions through learned feature mixing, leaving the underlying coupling relationships implicit and difficult to quantify.” **Introduction 58–66.** “Existing EEG tokenizers commonly represent waveform or spectral content and model interactions through learned feature mixing.” “However, these learned interactions do not directly quantify a specified coupling relationship in the input signal.” “Their interpretation depends on the learned features and training objective, leaving the underlying signal dependence implicit.”

**Evidence.** The draft identifies concrete mechanisms for CBraMod and TFM. The local files do not contain a representative survey of tokenizers or a test of the difficulty of quantifying coupling. The absence of a specified PAC estimate at the tokenizer output is a defensible distinction. In `experiments/audits/cfc-stage-comparison-20261116.md`, TFM's TUEV tokenizer supports PAC readout R² 0.421, 0.292 and 0.333 for the three targets. Readability and explicitly returning a PAC estimate are different properties.

**Supported wording.** “CBraMod and TFM learn feature interactions without explicitly returning the phase–amplitude statistic used here.”

**Introduction 55–57, 70–75, 131–133; abstract 38–40; conclusion 645–647.** “Cross-frequency interactions describe how activity in one band depends on activity in another, beyond the information carried by either band alone.” “The measurement quantifies a defined relationship in the current recording, while learned projections determine which aspects of their content support prediction.” “More broadly, CfFT explores how interpretable statistical dependencies can guide learned content representations at the point of token construction.” The abstract's “Our work explores EEG tokenization in which interpretable statistical dependencies in the signal guide learned content representations” and the conclusion's “CfFT offers a concrete way to connect interpretable signal statistics with learned EEG representations” are supportable as design descriptions.

**Evidence.** Dependence concerns the joint distribution. These recordings alone do not establish incremental task information beyond either band in general, faithful estimation of every underlying interaction, or interpretability of the learned classifier. The two-axis seed-2 probe shows above-identity linear readability of three named Tort-MI targets, while the original-moment assay finds substantial finite-window and frequency-dependent limitations. For the October TUEV checkpoint a PAC eraser at the tokenizer changed κ from 0.6932 to 0.6924, with a similar shuffled-target control at 0.6921. These are distinct tests. Sources: `experiments/audits/pac-token-readout-twoaxis-20261113.json`, `experiments/audits/pac-measurement/analysis-report.md`, `experiments/audits/cfc-erase-20261122.md`.

**Supported wording where necessary.** “Cross-frequency interactions describe statistical dependence between bands. In reference CfFT, a sample estimate of first-harmonic phase–amplitude dependence guides a learned projection of band content.” The broader exploration statements can stay if “interpretable” clearly refers to the defined statistic.

### Claims the evidence supports

| Passage | Supported interpretation |
|---|---|
| 27–34, 68–75, 96–99, 121–126, 636–642 | The local moment's magnitude and conjugate direction enter the construction of a rotation of paired envelope and waveform coordinates. Projections and classifiers are learned. The standalone physical-grid estimator provides harmonic fits, support, validity and an uncertainty diagnostic. Both are concrete contributions when named separately. |
| 30–32, 77–91, 638–642 | Higher-order statistics motivate studying phase–amplitude dependence. The distinction in 1091–1188 matters: the exact bispectral identity concerns an auxiliary cubic power statistic under stated stationarity assumptions. The reference moment has correction terms, and H1 proportionality requires ideal coverage and fit conditions. No direct bispectral measurement by every short patch or clinical mechanism follows. The cited physiological literature is motivation. |
| 104–109, 285–324, 627–629, 639–642 | Known procedural modulation, fixed-pair recovery, independent matched nulls, stress families and grid coverage characterize the specified operator within its tested signals. The results support the paper's express limits on physiological validity and clinical gains. |
| 497–510 | The displayed TUEV complete-system comparison, its metric ordering, native recipe differences and the statement that this comparison cannot isolate PAC all hold. The parameter count establishes the scale of the model. It supplies no throughput estimate. |
| 516–543 | With the same encoder architecture and regularization recipe, CfFT exceeds *WavePatch* on κ and BA in both augmentation settings. Lines 541–543 correctly explain that changing token resolution, computation and the whole frontend prevents a PAC-specific attribution. |
| 547–560 | The ablation definitions agree with the frozen implementation. On TUEV seed 2 the two reported alternative phase constructions have larger κ deficits relative to full than removing the waveform coordinate. “Smaller effect in this run” is adequately bounded. |
| 570–577 | Reassigning whole moment tensors within batches reduces the fixed predictor's κ. This establishes sensitivity to its input construction. The caution about extrapolating to retraining is justified. The intervention changes the input distribution and performs no physiological surrogate test. |
| 584–591, 593–597 | The three BIOT contrasts are appropriately paired and directionally consistent by task. The CBraMod whole-frontend contrasts have the stated signs, and the paper explicitly acknowledges their different estimand. |
| 601–616, 620–632 | The seven within-dataset score directions and the TUEP default-threshold BA are correct. Longer configured context produced mixed outcomes. Learned filters retain ordered nominal centers and overlapping low-frequency responses. The paper's cautions about broad clinical performance, matched PPC, matched PAC-as-feature and computational efficiency are supported. The current *displayed* system benchmark is concentrated on TUEV; the project has additional recorded comparisons on other datasets. |
| 636–647 | The conclusion correctly names the clinical local-moment tokenizer and the standalone harmonic operator. Its claim of held-out predictive value is supported on the displayed TUEV benchmark. Restrict the final generalization about guidance to the available task/model comparisons. |

### Limits of verification

I compared the draft against the local research record as requested. I independently recomputed table aggregates, differences, relative changes, sample SDs, null thresholds, binomial intervals, bootstrap endpoints, and fixed-checkpoint confusion-matrix scores. This was a read-only review of retained experiments. I did not retrain predictors, rerun EEG inference, or independently reconstruct patient membership from raw EDF files. Original-run metadata or archived receipts supply some single-run values and the recorded engineering maxima. Six context datasets lack a bound protocol ID, and the files establish the five named ablations without establishing author selection motives. Outside literature claims were assessed for how the draft uses them; I did not independently review the cited papers. No repository file was changed.
