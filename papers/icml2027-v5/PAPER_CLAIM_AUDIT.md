# Numeric claim audit: papers/icml2027-v5/main.tex (2026-12-15)

**Verdict: FAIL.** No number in the main body or in the audited appendix passages disagrees with a record. The FAIL comes from one caption sentence that the table under it contradicts (Table 1, block C). Two items are ambiguous and one literature value has no local record.

| Verdict | Claim groups |
|---|---:|
| exact_match | 36 |
| rounding_ok | 28 |
| mismatch | 1 |
| unsupported | 1 |
| ambiguous | 2 |
| total | 68 |

A row is a claim group: one statement, table block or figure panel, often holding several numbers that share one record. `rounding_ok` means the written value is the record rounded to the printed precision. Derived values were recomputed from unrounded record values.

## Issues

### 1. Table 1 caption (main body, tab:phase) (mismatch, severity low)

- Written: Each block shares one training environment and seed; delta-kappa is against the block's first row
- Record: Block C contains two same-environment pairs: 0.25 s vs 1 s at seed 2 (MI210) and 0.25 s vs 5 s at seed 0 (host 145). The 5 s row's +0.0031 is 0.696356 - 0.693213, against the third row; against the first row it would be -0.0170. All numbers in the block are correct.
- Source: paper Table 1; experiments/audits/pac-window-5s-20261203.md; experiments/runs.csv
- Correction: Caption: 'Blocks A, B and D each share one training environment and seed; block C holds two same-environment pairs (seed 2 and seed 0). Delta-kappa is against the 0.25 s (Couplet) row of the same seed, which is the first row in A, B and D.'

### 2. §1 para 3 and §4.1 principle 2 (unsupported, severity low)

- Written: spikes last 20-70 ms, sharp waves 70-200 ms (20-200 ms)
- Record: No record in experiments/ or papers/icml2027/evidence/. Literature value attributed to kane2017glossary.
- Source: none
- Correction: No change to the number; confirm against the IFCN glossary and add it to the evidence folder.

### 3. Appendix Table tab:app-encoder-readout (ambiguous, severity low)

- Written: Couplet theta-gamma 0.378 in bold
- Record: The added CBraMod (released) row is 0.379 in the same column; the source record bolds 0.379. Bold is not defined in this caption.
- Source: experiments/audits/cfc-stage-comparison-20261116.md
- Correction: Either unbold 0.378, or state in the caption that bold marks the best value within the single-dataset block.

### 4. Main body: Table 1 block C and Fig. 4a vs §5.4 and §6.2 (ambiguous, severity low)

- Written: Couplet 'seed 0' is 0.6932 in Table 1 C / Fig. 4a and 0.685 (0.6846) in §5.4 / §6.2
- Record: Two recorded seed-0 checkpoints: host-145 rebuild ad7761798165111082e2 (0.6932) and MI210 run 491c3b552f8c14fbfcad (0.6846). Both numbers are correct; the main body does not say they are different runs.
- Source: experiments/runs.csv
- Correction: Label the Table 1 C / Fig. 4a model 'seed-0 rebuild' as the appendix captions already do.

## Scope and method

- Main body: abstract, sections 1-7, five figures (including TikZ coordinates and captions) and two tables.
- Appendix: the repetition-descriptor section, the coupling-selection text, figure and table, the released-weight rows of the encoder-readout table, the Couplet row of the reproduced-vs-reported table, the "Unassigned units (post hoc)" paragraph and the full published-benchmark table.
- Records: `experiments/audits/`, `experiments/runs.csv`, `papers/icml2027/evidence/`. Method constants were also read from `configs/model/tuev-scratch.yaml` and the frontend code. Three-axis rows were not used.
- Not flagged, by the owner's instruction: absence of hedging, single-run reporting, the best single TUEV run, and results kept in appendix tables only.
- Not verified here: the published baseline values against the original papers (checked against `published-baselines.md` only), and the literature numbers in section 1 beyond the earlier local audits.

## All claim groups

| # | Location | Written | Record | Source | Verdict |
|---:|---|---|---|---|---|
| 1 | Abstract; §1 contrib. 1; §3.2 Source; Fig. 1a | GPED 4.37x background [3.25, 5.49] | 4.37 [3.25, 5.49] | `experiments/audits/tuev-source-attribution-20261213.md (Q1 signal)` | exact_match |
| 2 | Abstract; §1; §3.2; Fig. 1b; §7 | nested = 0.1% of coupled delta-beta units (0.2% pathological) | 0.138% all; 0.2 pathological | `experiments/audits/tuev-mechanism-grid-20261214.json grid.occupancy.delta-beta` | rounding_ok |
| 3 | Abstract; §1; Fig. 2 caption; §4; §6.3; §7 | 1.2M / 1.22M / 1,224,486 parameters | 1,224,486 (9,760+2,048+17,408+1,194,240+1,030 recomputed) | `experiments/audits/tuev-main-checkpoint-20261123.md` | exact_match |
| 4 | Abstract; §1; §4.1; Fig. 3 caption | H1 PAC dR2 +0.156 [0.053, 0.242] (s0), +0.142 [0.083, 0.190] (s2) | same | `experiments/audits/feature-profile-tuev-20261213.md` | exact_match |
| 5 | Abstract; §1; Table 1 A/C; Table 2; §5.1; §6.3; §7 | TUEV kappa 0.7134, wF1 0.8513 | 0.713350, 0.85133 (record 55ab79f81fa6a6377b3e) | `experiments/runs.csv; experiments/audits/tuev-main-checkpoint-20261123.md` | rounding_ok |
| 6 | Abstract; §1; Table 2; §6.3; §7 | ISRUC kappa 0.7680, wF1 0.8198 | 0.768045, 0.8198 (record bb3b9758768984586dd5) | `experiments/runs.csv; papers/icml2027/evidence/published-baselines.md` | rounding_ok |
| 7 | §1 para 1 | Tang: 63 descriptors, 3 models, 5 tasks, median R2 0.70-0.85, six of 15 cells | same (earlier audit against arXiv 2605.11410v2) | `papers/icml2027/evidence/claims.csv row 1; papers/icml2027/evidence/claim-audit.md:240` | exact_match |
| 8 | §1 para 1 | DeeperBrain alpha power r = 0.82 | r = 0.82 (Fig. 6) | `papers/icml2027/evidence/cfc-reading-list-20261210.md` | exact_match |
| 9 | §1 para 3; §4.1 principle 2 | spikes 20-70 ms, sharp waves 70-200 ms (20-200 ms) | no local record; literature value (IFCN glossary), not checked here | `none` | unsupported |
| 10 | §1 para 2; §3.1 | Power 0.374 -> Power+PAC 0.476, +0.102 [0.097, 0.108] | 0.37404 -> 0.47645; +0.1025 [0.0967, 0.1083] | `experiments/audits/pac-power-increment-20261123.json` | rounding_ok |
| 11 | §1 para 2; §3.1 | Power+AAC 0.453, +0.078 | 0.45253; +0.0785 | `experiments/audits/pac-power-increment-20261123.json` | rounding_ok |
| 12 | §3.1 | PAC minus AAC +0.024 [0.019, 0.029] | +0.0240 [0.0190, 0.0289] | `experiments/audits/pac-power-increment-20261123.json` | rounding_ok |
| 13 | §3.1 | PAC alone kappa 0.344 vs -0.001 Gaussian | 0.3437 vs -0.0007 | `experiments/audits/cfc-pac-closure-20261122.md` | rounding_ok |
| 14 | §3.1 | 18 PAC summaries, 30 band-power features, 29,421 test windows | 18, 30, 29,421 | `experiments/audits/pac-power-increment-20261123.md` | exact_match |
| 15 | §3.1 | CHB-MIT AUC-PR 0.187 vs 0.017, +0.170 [0.075, 0.310] | 0.18675 vs 0.01704; 0.16971 [0.07453, 0.30981] | `experiments/audits/pac-readout-chbmit-twoaxis-20261204.md` | rounding_ok |
| 16 | §3.1 | cross-frequency increment +0.057 IIIC, +0.018 TUSZ, +0.006 ISRUC (validation) | +0.0567, +0.0178, +0.0063 (placebo-adjusted, as in the paper's Table tab:app-feature-families) | `experiments/audits/feature-priors-step1-20261209.md` | rounding_ok |
| 17 | §3.1 | AUC increment over 96 frequency summaries: GPED +0.021 [0.009, 0.036], PLED +0.024 [0.011, 0.039] | same | `experiments/audits/tuev-source-attribution-20261213.md` | exact_match |
| 18 | Fig. 1a coordinates and caption | ratios 4.37/1.89/1.20/1.15/0.98 with CIs [3.25,5.49] [1.71,2.08] [1.10,1.67] [1.09,1.22] [0.89,1.14]; n = 4,677/1,998/567/329/2,204 | same | `experiments/audits/tuev-source-attribution-20261213.md` | exact_match |
| 19 | Fig. 1b coordinates and caption | N 0.2/0.0/0.0/0.1; W 6.5/0/0/4.9; T 9.9/79.6/32.6/25.5; U 83.5/20.4/67.4/69.5; units 39,489/11,222/1,491/52,202; 53.6% of MI below gate | same | `experiments/audits/tuev-mechanism-grid-20261214.md` | exact_match |
| 20 | §3.2 intro | 368-window blocks, 2,000 resamples; synthetic accuracy 0.96, recall 0.90/0.63/0.96 | same (0.963; 0.899/0.629/0.957) | `experiments/audits/tuev-mechanism-grid-20261214.json synthetic.evaluation` | rounding_ok |
| 21 | §3.2 Source | SPSW 1.20x, EYEM 1.15x, ARTF 0.98x; PAC-alone AUC 0.909 pathological, 0.538 non-brain | same | `experiments/audits/tuev-source-attribution-20261213.md` | exact_match |
| 22 | §3.2 Mechanism | 52,202 coupled units: 0.1/4.9/25.5/69.5%; 1.1% nested at 75th-percentile gate | 0.14/4.89/25.50/69.47; 1.11 | `experiments/audits/tuev-mechanism-grid-20261214.json` | rounding_ok |
| 23 | §3.2; §3.2 last para; §4.1 principle 3; §7 | 99.7% intermediate or high broadband alignment (derived) | 33.430% + 66.243% = 99.672% (low = 0.328%) | `experiments/audits/tuev-mechanism-grid-20261214.json rule_conditions_post_hoc.delta-beta.all` | rounding_ok |
| 24 | §4.1 principle 3 | 66.2% high broadband alignment | 66.24% | `experiments/audits/tuev-mechanism-grid-20261214.json` | rounding_ok |
| 25 | §3.2 Coupling type | sustained: GPED 55.6, PLED 60.5, BCKG 2.1, SPSW 12.1% | 55.60, 60.53, 2.15, 12.12 | `experiments/audits/tuev-mechanism-grid-20261214.json` | rounding_ok |
| 26 | §3.2 Coupling type | high alignment: GPED 60.5, PLED 51.9, BCKG 90.7% | 60.48, 51.93, 90.70 | `experiments/audits/tuev-mechanism-grid-20261214.json` | rounding_ok |
| 27 | §3.2 Coupling type | unassigned pathological: 29.9 / 28.1 / 19.0% | 29.95 / 28.11 / 19.02 | `experiments/audits/tuev-mechanism-grid-20261214.json pathological.unassigned_top` | rounding_ok |
| 28 | §3.2 repetition para | descriptor AUC 0.84, 0.88, 0.80, 0.91; scrambled 0.21, 0.42 | 0.8422, 0.8779, 0.7950, 0.9109; 0.2062, 0.4239 | `experiments/audits/morphology-operators-20261215.md (G1)` | rounding_ok |
| 29 | §3.2 repetition para | IIIC embedding AUC 0.93, 0.95; adding descriptor +0.001 IIIC, -0.004 TUEV | 0.9305, 0.9492; +0.0012, -0.0036 | `experiments/audits/morphology-operators-20261215.md (G1)` | rounding_ok |
| 30 | Fig. 2 code and caption | 2 Hz + 20 Hz nesting; 12 harmonics of 2 Hz, amplitudes 1/sqrt(k), phases -pi k^2/5; 16-24 Hz envelope | recomputed: all 11 amplitudes and 12 phases (mod 360 deg) correct; harmonics 8-12 = 16-24 Hz | `recomputed` | exact_match |
| 31 | §4.1 principle 2; §6.1 Estimation window; Table 1 C | 1 s: 0.7062, -0.0072 / -0.007; 5 s: 0.6964 vs 0.6932, +0.0031 / +0.003 | 0.706164 - 0.713350 = -0.00719; 0.696356 - 0.693213 = +0.00314 | `experiments/runs.csv (0035fa1c..., c1c3ed0b..., ad776179...); experiments/audits/pac-window-5s-20261203.md` | rounding_ok |
| 32 | §4 (method); Fig. 2 caption; App. impl | 16 bands, 201 taps, 0.5-75 Hz, 200 Hz, L = 50 (0.25 s), d = 128, K = 64, 4 heads, depth 6, dropout 0.35, eps 1e-6 / 1e-8, c_Z = 100 | same | `configs/model/tuev-scratch.yaml; paclock_bench/models/paclock/frontend/{analytic,triaxial}.py; experiments/audits/cfft-aac-control-20261123.md` | exact_match |
| 33 | §4.5 | 16 x 16 x 20 = 5,120 tokens | 5,120 (recomputed) | `recomputed` | exact_match |
| 34 | Fig. 3 coordinates | 14 point estimates and 28 CI ends, seeds 0 and 2, seven families | all equal the record | `experiments/audits/feature-profile-tuev-20261213.md` | exact_match |
| 35 | §4.1; Fig. 3 caption | H2 holds in 9 of 10 tests; Complexity lower bound -0.024 (seed 0) | 5 of 5 (s2) + 4 of 5 (s0) = 9 of 10; -0.024 | `experiments/audits/feature-profile-tuev-20261213.md` | exact_match |
| 36 | §4.1; Table 1 A readout | delta-beta token readout 0.444 / 0.332 / 0.058 | 0.4444 / 0.3323 / 0.0576 | `experiments/audits/pac-token-readout-twoaxis-20261113.json` | rounding_ok |
| 37 | §1 contrib. 2; §5.2; Fig. 4a coordinates | LaBraM 0.083 -> 0.283; CBraMod 0.151 -> 0.383; TFM 0.421 -> 0.537; Couplet 0.391 -> 0.589 | same | `experiments/audits/cfc-stage-comparison-20261116.md` | exact_match |
| 38 | §5.2 comparative | Couplet encoder 'highest readout of the four models (0.589)' | 0.589 > 0.537, 0.383, 0.283: true | `paper Fig. 4a / experiments/audits/cfc-stage-comparison-20261116.md` | exact_match |
| 39 | §5.2 comparative | LaBraM and CBraMod tokenizers 'read PAC worse' than Couplet (0.083, 0.151 vs 0.391-0.444) | true | `experiments/audits/cfc-stage-comparison-20261116.md` | exact_match |
| 40 | Fig. 4b coordinates and caption; §5.3 | T +0.093 [0.033, 0.179] / +0.123 [0.063, 0.162]; U +0.053 [0.028, 0.110] / +0.042 [0.016, 0.090]; W +0.039 [-0.016, 0.113] / +0.021 [-0.025, 0.082]; uncoupled +0.000 [0.000, 0.006] / [0.000, 0.005]; windows 2,142 / 6,090 / 91 / 21,098 | same | `experiments/audits/tuev-mechanism-grid-20261214.md (token readout)` | exact_match |
| 41 | §5.3 | transient + unassigned rows hold 95% of coupled units (derived) | 25.497% + 69.472% = 94.97% | `experiments/audits/tuev-mechanism-grid-20261214.json` | rounding_ok |
| 42 | §5.4 | kappa 0.685 -> 0.173 (s0), 0.713 -> 0.182 (s2); same-class 0.245, 0.253 | same | `experiments/audits/tuev-source-attribution-20261213.md; tuev-mechanism-grid-20261214.md` | exact_match |
| 43 | §5.4 | pathological macro recall 0.498, 0.547 -> 0.037, 0.050 | same | `experiments/audits/tuev-mechanism-grid-20261214.md (same-class swap)` | exact_match |
| 44 | §5.4 | within-class R2 at most 0.068 in the five event classes | tokenizer, rotation: max 0.068 (ARTF, seed 2) | `experiments/audits/tuev-source-attribution-20261213.md (Q2 tokenizer)` | exact_match |
| 45 | Table 1 A | 0.7134 / 0.6618 (-0.0516) / 0.6005 (-0.1128) | 0.713350 / 0.661796 (-0.05155) / 0.600508 (-0.11284) | `experiments/runs.csv; experiments/audits/pac-token-readout-twoaxis-20261113.json` | rounding_ok |
| 46 | Table 1 B; §6.1 | 0.6736 / 0.6421, -0.0315 [-0.0393, -0.0235]; PLED recall 0.379 -> 0.654 | 0.673567 / 0.642084, -0.03148; same interval; 0.379 / 0.654 | `experiments/audits/cfft-aac-control-20261123.md` | rounding_ok |
| 47 | Table 1 C; §6.1 | synthetic clean delta-beta AUC 0.525 vs 0.909 | same | `experiments/audits/pac-window-5s-20261203.md` | exact_match |
| 48 | Table 1 D; §6.1 | 0.6706; pair gate 0.6669, -0.004 [-0.033, 0.028]; source gate 0.6839, +0.013 [-0.017, 0.047] | same | `experiments/audits/coupling-selection-20261214.md` | exact_match |
| 49 | Table 1 caption | 'Each block shares one training environment and seed; delta-kappa is against the block's first row' | Block C holds two pairs (seed 2 on MI210, seed 0 on host 145); the 5 s row's +0.0031 is against the third row (0.6932), not the first (0.7134), which would give -0.0170 | `paper Table 1 block C; experiments/audits/pac-window-5s-20261203.md` | mismatch |
| 50 | §6.2 | rotation minus identity: TUEV +0.068 [+0.002, +0.138] (s0), +0.014 (s2); ISRUC +0.010; TUSZ +0.005 | +0.0682 [0.002, 0.138]; +0.0143; +0.0100; +0.0054 | `experiments/runs.csv; experiments/audits/tuev-source-attribution-20261213.md` | rounding_ok |
| 51 | §1 contrib. 4; §6.2 comparative | rotation gain 'largest on TUEV' | true of the paper's Table tab:rotation-effect (native: +0.0682, +0.0143 vs +0.0100, +0.0054, negative elsewhere) | `paper Table tab:rotation-effect` | exact_match |
| 52 | Table 2 (8 baselines x 4 columns) | 32 published values | all equal the record | `papers/icml2027/evidence/published-baselines.md` | exact_match |
| 53 | §6.3; abstract comparative | 'above every compared' kappa (CSBrain 0.6833) and wF1 (REVE-Base 0.8451) on TUEV; above REVE-Base 0.7500 and CBraMod 0.8011 on ISRUC; bold = column best | true of Table 2 in all four columns | `papers/icml2027/evidence/published-baselines.md` | exact_match |
| 54 | §6.3 reproductions | +0.113 TUSZ (0.658 vs FFCL 0.545); +0.030 IIIC (0.467 vs REVE 0.436); +0.029 TUEV (vs REVE 0.685); +0.014 ISRUC (vs CBraMod 0.754) | +0.1132 (0.6581 vs 0.5449); +0.0302 (0.4665 vs 0.4363); +0.0288 (0.7134 vs 0.6846); +0.0140 (0.7680 vs 0.7540) | `experiments/audits/cfft-aac-control-20261123.md (2026-11-24 table)` | rounding_ok |
| 55 | Main body, 'seed 0' Couplet | Table 1 C and Fig. 4a use seed 0 = 0.6932 (host-145 rebuild); §5.4 and §6.2 use seed 0 = 0.685 / 0.6846 (MI210) | both are recorded; two different seed-0 checkpoints, not distinguished in the main body | `experiments/runs.csv (ad776179..., 491c3b55...)` | ambiguous |
| 56 | App. repetition: synthetic validation | 600 signals per class, 5 s, 200 Hz, 0-20 dB; AUC 0.950 and 0.980; period within one patch 0.885 (chance 0.41); M = max over tau 2..8 | same | `experiments/audits/morphology-operators-20261215.md (G0)` | exact_match |
| 57 | App. repetition: definition | eps = 1e-6, population SD, lags 1..8, 40 pooled values, 120 pairs | same (variance floor 1e-12 = SD floor 1e-6; 8 lags x 5 statistics = 40) | `paclock_bench/models/paclock/frontend/morphology.py; scripts/experiments/morphology_g1_extract.py` | exact_match |
| 58 | App. repetition: readouts text | 15,487 and 15,778 validation windows; 30,000 train windows; +0.0012 [-0.0001, +0.0029] IIIC; -0.0036 [-0.0235, +0.0054] TUEV | same | `experiments/audits/morphology-operators-20261215.md (G1)` | exact_match |
| 59 | App. Table tab:app-repetition | 16 AUC values (4 feature sets x 4 classes) | all equal the record | `experiments/audits/morphology-operators-20261215.md (G1)` | exact_match |
| 60 | App. coupling-selection text | T2 +0.032; recall SPSW 0.215 vs 0.028, EYEM 0.833 vs 0.736, PLED 0.666 vs 0.599; T1 -0.004; T3 +0.013; S2 -0.023; swap kappa 0.193-0.197; 0.7134 / 0.6736 / 0.6706; 80 blocks, 2,000 resamples; 120 band pairs | same | `experiments/audits/coupling-selection-20261214.md` | exact_match |
| 61 | App. Fig. fig:extension coordinates and caption | kappa 0.6706 / 0.6669 / 0.7022 / 0.6839 with intervals; differences -0.004 [-0.033, 0.028], +0.032 [0.001, 0.065], +0.013 [-0.017, 0.047] | same | `experiments/audits/coupling-selection-20261214.md` | exact_match |
| 62 | App. Table new:tab:select | T0-T3 kappa, CI, balanced accuracy, delta; S0 0.6787 [0.578, 0.751]; S2 0.6556 [0.555, 0.731], -0.023 [-0.044, -0.003]; 46,091 windows, 2,727 seizure | same | `experiments/audits/coupling-selection-20261214.md` | exact_match |
| 63 | App. Table tab:app-encoder-readout, released rows | LaBraM 0.283 / 0.362 / 0.305; CBraMod 0.383 / 0.379 / 0.385 | same | `experiments/audits/cfc-stage-comparison-20261116.md` | exact_match |
| 64 | App. Table tab:app-encoder-readout, bold | Couplet theta-gamma 0.378 in bold | the added CBraMod (released) row has 0.379 in the same column; bold is not defined in the caption, and the sibling tokenizer table bolds the whole-column best | `paper table; experiments/audits/cfc-stage-comparison-20261116.md (bolds 0.379)` | ambiguous |
| 65 | App. Table tab:app-repro-vs-reported, Couplet row | 0.713 / 0.884 / 0.768 | 0.7134 / 0.8843 / 0.7680 | `experiments/runs.csv (55ab79f8..., 940d4d1f..., bb3b9758...)` | rounding_ok |
| 66 | App. 'Unassigned units (post hoc)' | 69.5%, 83.5%, 30.1% of MI vs 16.3% for N+W+T; 0.3% low alignment | 69.47, 83.5, 30.15; 0.04 + 2.17 + 14.07 = 16.28; 0.33 | `experiments/audits/tuev-mechanism-grid-20261214.json` | rounding_ok |
| 67 | App. 'Unassigned units (post hoc)' | sustained GPED 55.6, PLED 60.5, SPSW 12.1, EYEM 9.1, ARTF 12.3, BCKG 2.1; high alignment 60.5, 51.9, 97.0, 72.7, 52.4, 90.7; 29.9 / 28.1 / 19.0 | 55.60, 60.53, 12.12, 9.09, 12.25, 2.15; 60.48, 51.93, 96.97, 72.73, 52.42, 90.70; 29.95 / 28.11 / 19.02 | `experiments/audits/tuev-mechanism-grid-20261214.json` | rounding_ok |
| 68 | App. Table tab:app-published-full | 64 baseline values; Couplet 0.6404 / 0.7134 / 0.8513 / 0.8039 / 0.8843 / 0.7921 / 0.7680 / 0.8198; bold per column | all equal the record; bold is the column best in all eight columns (CSBrain 0.6903 and 0.7925, REVE 0.8315 and 0.9245, Couplet elsewhere) | `papers/icml2027/evidence/published-baselines.md; experiments/runs.csv` | exact_match |
