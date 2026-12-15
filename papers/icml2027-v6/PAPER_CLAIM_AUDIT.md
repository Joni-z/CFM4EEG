# Couplet v6 numerical claim audit

**Pass for the reviewed claims.** The [manuscript](../icml2027/main.tex) agrees with the experiment records on all 171 checked numeric fields in the four new tables. All four new figures reproduced from the aggregate records. No unresolved numerical discrepancy was found in the reviewed text or captions.

The checks distinguish three different questions.

- Whole-window PAC improves five of six test point estimates. Four descriptive 95% block intervals lie above zero. The individual tasks use different metrics.
- In two matched TUEV pairs, rotation increases clipped token PAC readout. Equal weighting of distinct waveforms reduces those gains to +.1140 and +.0980. The seed-0 lower endpoint is +.0001104, close to zero and sensitive to resampling variation.
- After grouping copies, both classifier differences have intervals spanning zero. With equal weight per annotation, the adjusted persistence slope changes sign between seeds in both GPED and PLED. With equal total weight per waveform, both GPED slopes are positive and the PLED slopes still change sign. All eight adjusted intervals span zero. The association between persistence and recall change remains unresolved in both classes.

## Scope and methods

The audited SHA-256 of `papers/icml2027/main.tex` is `492b0a4c12c2f7b01a4aedce40faece6fee2717a2deacd73d87da99667a3ca53`. The review compared the abstract, main results, captions, changed appendix passages and new plots against the [experiment records](../../experiments/audits/), the [run ledger](../../experiments/runs.csv) and the analysis code. It also checked the revisions to the encoder selection rule, the permutation reference, the treatment of repeated waveforms and the scope of the reproduced benchmark comparison.

| Manuscript label | Numeric fields checked | What was compared |
|---|---:|---|
| `tab:atlas` | 90 | Three test scores, two paired changes and bounds, regularization, split sizes and validation results for six tasks |
| `tab:bridge` | 36 | Three slopes and their bounds for each of two classes and two seeds |
| `tab:readout-sensitive` | 24 | Token and classifier changes and bounds for two weightings and two seeds |
| `tab:sleep` | 21 | Synthetic detections, worst negative counts and observed numerators and denominators at both gates |

The count excludes row identifiers, seeds, column headings, prose and figure coordinates. The review recalculated contrasts, summary statistics and denominators from unrounded records, checked stored interval endpoints at printed precision and regenerated the figures. The original records contain the bootstrap and prediction replay checks. This audit did not reconstruct the full resampling distributions from remote arrays, retrain models or independently verify published values against external papers. It used the [v5 audit](../icml2027-v5/PAPER_CLAIM_AUDIT.md) for retained comparisons and did not cover every unchanged appendix entry.

## A1–A9. Whole-window probes

The [atlas](../../experiments/audits/v6-atlas.json) contains the individual scores, resampling results and verification receipts. In each task, the [probe code](../../scripts/experiments/v6_atlas.py) selects the regularization parameter C by validation performance on 96 spectral features F. All eight arms use that value. The primary contrast subtracts the score of F from that of F plus 18 PAC summaries P. The permutation contrast substitutes the mean score of five F-plus-shuffled-P probes as the reference. The recorded verifications cover 48 individual point scores and 480 sampled bootstrap scores. Maximum errors are below 10⁻¹².

| ID / task | Test n | Test increment [95%] | Over permuted [95%] | Δ validation | Plotted MI numerator / reference sample size and ratio [95%] |
|---|---:|---|---|---:|---|
| A1 TUEV κ | 29,421 | +.0680 [.0384,.0986] | +.0679 [.0380,.0987] | −.0088 | GPED+PLED / BCKG 6,675/19,646, 3.117 [2.163,4.234] |
| A2 IIIC κ | 15,780 | +.0514 [.0323,.0700] | +.0525 [.0332,.0711] | +.0542 | LPD+GPD / Other 4,646/2,900, 1.682 [1.400,1.950] |
| A3 ISRUC κ | 8,700 | −.0048 [−.0131,.0027] | −.0039 [−.0125,.0037] | −.0007 | N2 / wake 3,120/1,348, .942 [.739,1.063] |
| A4 TUSZ PR-AUC | 46,091 | +.0170 [.0049,.0347] | +.0173 [.0052,.0352] | +.0115 | Seizure / non-seizure 2,727/43,364, .935 [.830,1.064] |
| A5 CHB-MIT enriched PR-AUC | 17,386 | +.1320 [.0501,.2192] | +.1343 [.0524,.2212] | +.0325 | Seizure / non-seizure 276/17,110, 1.843 [1.558,4.027] |
| A6 TUAB legacy AUROC | 36,945 | +.0009 [−.0011,.0027] | +.0010 [−.0010,.0027] | +.0016 | Abnormal / normal 17,038/19,907, 1.026 [.980,1.072] |

- **A7.** The 2,000 paired draws use consecutive blocks of 368 rows, including the final short block. Doubling block length gives the same four intervals above zero. The IIIC LPD and GPD ratios are 1.676 [1.408,1.956] and 1.690 [1.184,2.370]. [IIIC preprocessing](../../preprocessing/iiic.py#L105-L110) excludes tied vote maxima. The label order matches the [atlas plan](../../experiments/audits/v6-atlas-plan.md). Removing 540 IIIC test windows with flat channels leaves 15,240 and Δκ +.0530 [.0333,.0720]. ISRUC subject resampling yields −.0048 [−.0142,.0035]. Enriched CHB-MIT contains two test subjects and 162 additional positive windows. Legacy TUAB has three subjects shared by training and validation.
- **A8.** The [post hoc TUEV grouping analysis](../../experiments/audits/v6-atlas-coblock.json) uses the original prediction and report hashes. Under 10,000 draws from 77 groups, annotation weights yield Δκ +.0680 [.0307,.1089] and a periodic-to-background ratio of 3.117 [1.990,4.458]. Giving each waveform total weight one yields +.0803 [.0458,.1187] and 1.999 [1.722,2.389]. These weights affect evaluation only.
- **A9.** The [initial TUEV power study](../../experiments/audits/pac-power-increment-20261123.json) and [PAC-only analysis](../../experiments/audits/cfc-pac-closure-20261122.md) support the earlier .344 PAC score, .374 to .476 increase of +.102 [.097,.108] and .453 for power plus AAC. That study used 30 power summaries, a different probe recipe and a window bootstrap. The [individual class analysis](../../experiments/audits/tuev-source-attribution-20261213.md) gives GPED and PLED one-vs-background AUC gains of +.021 [.009,.036] and +.024 [.011,.039]. Its corresponding MI ratios are 4.37 [3.25,5.49] and 1.89 [1.71,2.08].

## B1–B5. Matched TUEV windows

The [within-class results](../../experiments/audits/v6-bridge.json) use the four checkpoint and probe prediction digests in the [feature profile](../../experiments/audits/feature-profile-tuev-20261213.json). The test signal and label hashes agree with the atlas. For each seed, recall change equals 100 times the difference in correctness proportions between rotation and independently trained identity. The four primary adjusted slope intervals use Bonferroni correction. The other slope intervals are descriptive. All four primary and four waveform-weighted adjusted intervals span zero.

| ID | Gated group / seed | Normalized probe error reduction | Recall Δ pp | Adjusted pp per four patches [98.75%] | Waveform-weighted adjusted [95%] |
|---|---|---:|---:|---|---|
| B1 | GPED / 0 | +1.274 | +22.28 | −6.09 [−29.30,18.53] | +2.69 [−9.73,15.11] |
| B2 | GPED / 2 | +.972 | −11.10 | +9.69 [−11.23,22.29] | +8.08 [−3.16,14.97] |
| B3 | PLED / 0 | +.008 | −4.20 | −6.04 [−15.51,8.33] | −7.12 [−13.38,1.45] |
| B4 | PLED / 2 | −.004 | −1.08 | +9.81 [−10.62,29.42] | +2.33 [−6.93,11.76] |

**B5.** GPED contributes 3,954 gated rows from 519 waveforms in 27 blocks, plus 723 ungated rows. PLED contributes 1,475 gated rows from 517 waveforms in 22 blocks, plus 523 ungated rows. The two largest GPED blocks contribute 886 + 877 = 1,763 gated rows. On these same 3,954 gated GPED annotations, rotation reduced probe error in both pairs while recall rose by 22.28 percentage points in seed 0 and fell by 11.10 points in seed 2. The normalized squared error reduction uses each target's full-test variance. A subgroup mean can therefore exceed one. Pooling the six class means with annotation counts gives unclipped changes of .152479 and .141378. Clipping each output's R² at zero before averaging gives .155534 and .141721.

## R1–R5. Sensitivity to repeated waveforms

The [post hoc readout study](../../experiments/audits/v6-readout-sensitivity.json) assigns each exact copy to the block containing the waveform's first appearance. The shift moves 11,890 annotations and leaves 77 occupied blocks. All 10,000 draws are valid for each comparison. The [implementation](../../scripts/experiments/v6_readout_sensitivity.py) recomputes the weighted target variances, clips R² by output and recomputes κ using weighted class margins.

| ID | Weight unit | Seed | Token ΔR² [95%] | Classifier Δκ [95%] |
|---|---|---:|---|---|
| R1 | Annotation | 0 | +.1555 [.0015,.2544] | +.0682 [−.0237,.1649] |
| R2 | Annotation | 2 | +.1417 [.0492,.2036] | +.0143 [−.0250,.0579] |
| R3 | Waveform | 0 | +.1140 [.0001,.1993] | +.0405 [−.0301,.1158] |
| R4 | Waveform | 2 | +.0980 [.0163,.1596] | +.0209 [−.0129,.0581] |

**R5.** Of the 3,243 distinct test waveforms, 144 carry multiple labels across 2,156 rows. Each row retains its original label. Under waveform weighting, its weight is the reciprocal of the waveform's full-split multiplicity. The intervals remain conditional on the four fitted checkpoints. The grouped blocks approximate local dependence and cannot quantify patient or training-run uncertainty.

## C1–C2 and D1–D3. Profiles, gates and sample counts

- **C1.** The [three-profile partition](../../experiments/audits/v6-cluster.json) uses 5,246 gated waveform–channel pairs from 1,227 waveforms. Profile sizes are 1,382/2,472/1,392 and missing carrier counts are 519/130/0. Among gated pathological units, 32,973 of 39,489 (83.5%) are unassigned. Profiles B+C account for 89.1% of that residual group under inverse multiplicity weighting and 81.4% under annotation weighting. The weighted shares among all gated GPED, PLED and background units are 78.8%, 90.7% and 8.8%.
- **C2.** The 100 waveform bootstrap refits give median held-out adjusted Rand indices of .972/.954/.909 for k=2/3/4. Full-data silhouette scores are .393/.311/.283. The k=3 percentile range is [.899,.984]. Agreement falls to .270 without the carrier coordinate and .380 after refitting at q75. The profiles describe measured features and do not identify physiological generators.
- **D1.** The [sample counts](../../experiments/audits/v6-support.json) and [mechanism grid](../../experiments/audits/tuev-mechanism-grid-20261214.json) support 72/52,202 nested assignments at q90, representing 7/5,246 distinct waveform–channel pairs. At q75 the counts are 1,178/106,142 and 195/12,806. At q90, 10,858 gated units have fewer than four cycles. The resulting percentages measure detector outputs. The [indicator code](../../scripts/experiments/mechanism_indicators.py#L84-L107) uses seven sub-bands covering 2–45 Hz. It sums unit phasors for sub-bands whose amplitude reaches twice their window median, then averages the sum’s magnitude with positive instantaneous coupling contributions as weights.
- **D2.** In the δ–β simulation, detection of the nested class is 133/201 overall and 133/148 after the gate. Waveform and transient conditional recalls use 44/70 and 111/116. Four of five gated noise signals meet the nesting criterion. Of 30 gated periodic sharp waves, 19 enter the waveform row, two the nested row, one the transient row and eight remain unassigned. At θ–γ and α–γ, 97/184 and 61/190 gated waveform examples enter the nested row, with simulated nesting precision .65/.55 respectively.
- **D3.** The 2,142 transient and 6,090 unassigned annotations represent 172 and 1,032 distinct signals. Their historical token ΔR² estimates are +.093/+.123 and +.053/+.042. All four original intervals exclude zero. The original block scheme splits 1,336 waveforms accounting for 19,972 rows. The pathological-versus-background cross-fit has 75 waveforms spanning folds, affecting 1,456 rows. Unrestricted and same-class swaps retain identical signals 13 and 68 times respectively.

## S1–S4. Sleep detector

The [sleep results](../../experiments/audits/v6-sleep.json) match the [verification digest](../../experiments/audits/v6-sleep-verification.json) and the ISRUC atlas manifest and held-out array hashes. Thresholds use 69,420 training epochs. Testing covers 8,700 epochs from ten subjects. The audit recomputed Wilson bounds and the maximum negative count across five families. Each synthetic count uses 600 evaluation signals.

| ID | Detector | Sustained | Packets | Worst negative | q90 hits / gated | q75 hits / gated |
|---|---|---:|---:|---:|---:|---:|
| S1 | 5 s δ–β | 555 | 0 | 46 | 99/26,891 | 1,101/66,713 |
| S2 | 5 s slow–sigma | 260 | 0 | 2 | 460/31,059 | 1,657/76,371 |
| S3 | 30 s slow–sigma | 593 | 598 | 14 | 31/5,228 | 40/13,039 |

The short protocols use two aligned packets and the full protocol uses eight. The 30 s detector finds only 17/600 sparse two-packet examples. The short and full protocols use different indicators. Their hit rates cannot estimate relative physiological prevalence.

**S4.** The q90 full-epoch detector finds 31 candidates among 52,200 valid channel–epochs, with 26 in N2 and five in wakefulness. Stage rates and contrasts weight the ten subjects equally. N2+N3 minus wake is +.0365 percentage points [−.0655,.1261]. Mean MI ×1,000 changes by −.2061 [−.4971,.1253]. Exact sign-flip p values .50/.25 both adjust to .50 under Holm. Both intervals span zero.

## L1–L5. Earlier comparisons

- **L1.** The [run ledger](../../experiments/runs.csv) entries `491c3b552f8c14fbfcad`, `930fc363622fe0f4f996` and `55ab79f81fa6a6377b3e` share recipe `d803dadf8dc80958`. Mean TUEV κ is .6988255 with sample SD .0143771. Seed 2 leads validation at .638660 and has test κ .713350. ISRUC `bb3b9758768984586dd5` gives .768046. The separate front-end control `e6f294c75a922850317b` gives .738096 and changes token count, embeddings and parameter count.
- **L2.** The [ridge code](../../scripts/experiments/feature_profile_ridge.py#L117-L131) selects a layer and penalty per descriptor and model. The four archived selection receipts give X001/X002/X003 layers 6/2/2, 1/2/3, 6/2/6 and 1/4/4 for rotation and identity in seeds 0 and 2, respectively. The final text reflects that selection rule. The earlier [single-target stage comparison](../../experiments/audits/cfc-stage-comparison-20261116.md) uses a different readout.
- **L3.** The magnitude, own-phase and AAC classifiers give Δκ −.0516, −.1128 and −.0315 against their matched references. The 1 s and 5 s contrasts are −.0072 and +.0031. The 5 s reference is the .6932 rebuild `ad7761798165111082e2`. The [.525 to .909 synthetic comparison](../../experiments/audits/pac-window-5s-20261203.md) uses separately trained filters. In the separate [coupling-selection study](../../experiments/audits/coupling-selection-20261214.md), both gate intervals include zero, with T1 at −.004 [−.033,.028] and T3 at +.013 [−.017,.047]. T2 combines a second moment window and broadband alignment, giving +.032 [.001,.065] against T0.
- **L4.** The [feature profile](../../experiments/audits/feature-profile-tuev-20261213.md) gives token gains +.156 [.053,.242] and +.142 [.083,.190]. Exploratory encoder differences are −.029 [−.107,.056] and −.087 [−.108,−.058]. Nine of the ten prespecified H2 comparisons across five families satisfy the margin. AAC is separate.
- **L5.** The [published benchmark transcription](../icml2027/evidence/published-baselines.md) and the reproduced baseline tables answer different questions. The manuscript now scopes the count of four higher Couplet scores to the displayed reproductions for TUSZ, IIIC, TUEV and ISRUC. Enriched CHB-MIT and TUAB have higher displayed baseline scores. Training recipes, validation caps, preprocessing and sleep context differ between comparisons. These ranks describe complete classifiers.

## F1–F4. Figure verification

The audit compared actual plotted coordinates and interval endpoints with the source records. It checked the axis limits, labels and treatment of units. The figure generator's SHA-256 is `5a7bb66ef041e6991dea37371fe4d77e6f91a3fd55238009f87b1b02bf69bd35`.

| ID / PDF | Checks | SHA-256 |
|---|---|---|
| F1 [Atlas](../icml2027/figures/v6_atlas.pdf) | 12 points and 24 bounds | `52e5006e2e2aec46f9035c4f3f163d069a224ed3c538fa366913a88f17dc8ca8` |
| F2 [Bridge](../icml2027/figures/v6_bridge.pdf) | 14 points and 28 bounds or quartiles | `dfddc991eb602bf278921fc8a50642f2c4738cfc12aaa4e80e5e8e423a9d6710` |
| F3 [Profiles](../icml2027/figures/v6_profiles.pdf) | 12 means, four weighted shares, four raw shares and eight bounds | `7e439f92328cc55e3fb4ad61c118a6c392eef9395c2394287b61732c83f3e7e0` |
| F4 [Sleep](../icml2027/figures/v6_sleep.pdf) | Nine points and 18 bounds | `63714ce8bcdf710ea090f579c5514f0e99885a3c03ae56e948ae2700e27cb1a1` |

The final run of the [figure generator](../icml2027/evidence/make_v6_figures.py) reproduced all four PDFs byte for byte with Matplotlib 3.11.2, NumPy 2.5.1 and pubfig 0.3.0. An earlier regeneration changed the embedded font subset in the profiles PDF. Page drawing commands, extracted text and 300-dpi pixels remained identical. The profile share intervals use the complement of the A interval with endpoints reversed.

To regenerate the plots from a checkout containing the audited sources and installed dependencies, run the following from the repository root. The output directory is temporary.

```sh
out=$(mktemp -d)
python3 papers/icml2027/evidence/make_v6_figures.py --out "$out"
```
