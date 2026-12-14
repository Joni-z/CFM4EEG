# Paper claim audit, pre-loop (Phase 4.7), on `papers/icml2027-v4/main.tex`

Date: 2026-12-15. Scope: main body (abstract through Conclusion, captions, tables, figure coordinates) checked against raw records; appendix sections `app:trace` and `app:morph-ops` spot-checked. Zero-context: only the manuscript and the evidence files were read. No file other than this one was edited.

Out of scope by the owner's decision and not reported: seed counts, missing caveats or comparability prose, `\pending{...}` placeholders, absence of a frozen add-on test.

## Verdict

**WARN.** No recorded number is misquoted. Two statements attach a correct number to the wrong sign or denominator, three are wording or citation problems, and two appendix items are low-severity.

| Status | Count |
|---|---:|
| exact_match | 75 |
| rounding_ok | 9 |
| number_mismatch | 0 |
| config_mismatch | 3 |
| missing_evidence | 1 |
| unsupported_statement | 3 |

Paths below are relative to `/Users/mr.z/Projects/CFM4EEG/cfm-operator`. "audits/" means `experiments/audits/`.

## Non-matching items

| # | Line | Claim (quoted) | Recorded | Source | Status | Corrected wording |
|---|---:|---|---|---|---|---|
| 1 | 388 | "PAC outperforms AAC rotation ($0.6736$ vs. $0.6421$, $\Delta\kappa = -0.0315$; paired 95\% interval $[0.0235, 0.0393]$)" | PAC − AAC = +0.0315, interval [0.0235, 0.0393]. The interval belongs to the positive difference; −0.0315 is the table's AAC-minus-reference entry and lies outside the quoted interval. | audits/cfft-aac-control-20261123.md | config_mismatch (sign) | "PAC outperforms AAC rotation ($0.6736$ vs. $0.6421$; PAC minus AAC $+0.0315$, paired 95\% interval $[0.0235, 0.0393]$)" |
| 2 | 336 | "real discharges vary cycle to cycle ($77.1\%$ of coupled pathological $\delta$--$\beta$ units on TUEV are not carrier-locked), hence only $4.9\%$ enter the waveform row" | 4.9% is the share of all 52,202 coupled units; of the 39,489 coupled pathological units (the denominator of 77.1%) the waveform row holds 6.5%. | audits/tuev-mechanism-grid-20261214.md, occupancy δ→β | config_mismatch (denominator) | "..., hence only $6.5\%$ of them ($4.9\%$ of all coupled units) enter the waveform row" |
| 3 | 82, 696 | "$\delta$--$\beta$ PAC concentrates in periodic discharges ($4.37\times$ background)" (abstract and Conclusion) | 4.37× is GPED alone; PLED, also a periodic discharge, is 1.89×. | audits/tuev-source-attribution-20261213.md, Q1 | config_mismatch (class) | "concentrates in periodic discharges (GPED $4.37\times$, PLED $1.89\times$ background)" |
| 4 | 648 | "separates two setups (\cref{tab:app-tokenizer-readout}) ... In the released-weights setup ..., tokenizer $R^2$ is $0.083$ for LaBraM and $0.151$ for CBraMod" | The values are right (0.0834, 0.1511, `author_released`), but the cited table has no released-before-fine-tuning row for LaBraM or CBraMod; its lower block lists only TFM author-released and the two fine-tuned rows. | audits/cfc-tokenizer-pac-20261116.csv; main.tex lines 1143–1151 | unsupported_statement (table does not show it) | Add two rows to the lower block of `tab:app-tokenizer-readout`: "LaBraM & Author-released (pretrained) & 0.083 & 0.005 & 0.027" and "CBraMod & Author-released (pretrained) & 0.151 & 0.000 & 0.122". |
| 5 | 391 | "a separately trained single-window $5$\,s model ... does not raise $\kappa$ ($0.6964$ vs.\ $0.6932$ for $0.25$\,s)" | The 5 s model is 0.003 higher (0.6964 against 0.6932); the record says it "did not drop", not that it is not higher. | audits/pac-window-5s-20261203.md | unsupported_statement (direction) | "leaves $\kappa$ essentially unchanged ($0.6964$ vs.\ $0.6932$ for $0.25$\,s)" |
| 6 | 790 (app:morph-ops) | "The mean modulus ... equals $c_Z$ times the broadband-alignment scalar of arm T2" | The implemented T2 scalar already multiplies $|Z_{ij}|$ by `NORM_CONST = 100` (= $c_Z$) before dividing by the envelope standard deviation, so it equals the mean modulus itself (each term in [0, 1], as the plan states). The sentence holds only against the description at line 2215, which omits $c_Z$. | paclock_bench/models/paclock/frontend/triaxial.py:557–571; audits/coupling-selection-plan-20261214.md (T2) | unsupported_statement | "The mean modulus $\frac{1}{120}\sum_{i<j}|c_{ij}^{(p)}|$ of $\mathbf{c}^{(p)}$ is the broadband-alignment scalar of arm T2 in \cref{new:tab:select}." and at line 2215: "the mean over all 120 band pairs of $c_Z|Z_{ij}|$ divided by the temporal standard deviation of $A_j$" |
| 7 | 756, 762 (app:trace) | "trained seed-2 Couplet core"; "sharp event near 2.4\,s" | No evidence file records the checkpoint seed or the event time. SPSW, F4–C4, 3.1–4.3 Hz and 20–28 Hz appear only in `presentations/20261211-group-meeting/make_operator_figure.py`. Unchanged from the previous version, where it had the same status. | presentations/20261211-group-meeting/make_operator_figure.py, operator_trace.py | missing_evidence | Keep the wording; record the checkpoint SHA or seed, window index and event time in an audit note or experiment card. |

## Checked claims that match

### Abstract, Introduction, Conclusion

| Line | Claim | Recorded | Source | Status |
|---:|---|---|---|---|
| 82, 94, 120, 345 | whole-epoch PAC κ = 0.344 | 0.344 (0.3437) | audits/pac-power-increment-20261123.md; cfc-pac-closure-20261122.md | exact_match |
| 82, 94, 345, 388 | PAC adds +0.102 κ to band power | +0.102 [0.097, 0.108] | pac-power-increment-20261123.md | exact_match |
| 94, 388 | AAC +0.078 | +0.078 [0.074, 0.083] | same | exact_match |
| 82, 94, 100, 334, 391, 696 | nested 0.1% of coupled δ–β units | 0.138% → 0.1% of 52,202 | tuev-mechanism-grid-20261214.md/.json | rounding_ok |
| 94 | 52,202 coupled δ–β units | 52,202 | same | exact_match |
| 82, 94, 286 | 83.5% of coupled pathological units outside the three rows | 83.5% of 39,489 (unassigned) | same | exact_match |
| 94 | 29,421 test windows | 29,421 | tuev-source-attribution-20261213.md | exact_match |
| 94 | 4.37× in GPED, near background in non-brain classes | 4.37; EYEM 1.15, ARTF 0.98 | same | exact_match |
| 82, 96, 696 | TUEV κ 0.7134, ISRUC κ 0.7680 | 0.71335, 0.76805 | experiments/runs.csv `55ab79f8…`, `bb3b9758…` | rounding_ok |
| 96 | "above every compared author-reported pretrained κ" | max TUEV 0.6833 (CSBrain), max ISRUC 0.7500 (REVE) | papers/icml2027/evidence/published-baselines.md | exact_match |
| 82, 96, 102, 696 | 1.2M parameters, 16 Sinc bands, 0.25 s, six blocks | 1,224,486; 16; 50 samples at 200 Hz; depth 6 | runs.csv; cfft-aac-control-20261123.md | rounding_ok |
| 88 | three models, five tasks, 63 descriptors; six of 15 cells; 72 features; R² 0.70–0.85; r = 0.82 | as stated | docs/1-motivation.md; papers/icml2027/evidence/logic-chain-audit-20261202.md; unchanged from main_v3_source.tex | exact_match |

### Section 3.1 Label information

| Line | Claim | Recorded | Source | Status |
|---:|---|---|---|---|
| 120 | 18 PAC summaries; 30 band-power; 12 AAC; five Gaussian controls | 18 / 30 / 12 / 5 seeds | pac-power-increment-20261123.md | exact_match |
| 120 | Gaussian κ −0.001 | −0.0007 | cfc-pac-closure-20261122.md | rounding_ok |
| 120 | 0.374 → 0.476, [0.097, 0.108] | same | pac-power-increment-20261123.md | exact_match |
| 120 | AAC 0.453, [0.074, 0.083]; PAC − AAC +0.024 [0.019, 0.029] | same | same | exact_match |
| 120 | Gaussian 0.374 ± 0.002; θ–γ 0.456 vs 0.449 | same | same | exact_match |
| 120 | CHB-MIT 0.187 vs 0.017; +0.170 [0.075, 0.310] | 0.18675, 0.01704, 0.16971 [0.07453, 0.30981] | pac-readout-chbmit-twoaxis-20261204.md | rounding_ok |

### Section 3.2 Source and mechanism, Figure 1

| Line | Claim | Recorded | Source | Status |
|---:|---|---|---|---|
| 156 | class counts 2,204 / 329 / 567 / 1,998 / 4,677 | same | tuev-source-attribution-20261213.md | exact_match |
| 173–196, 283 | ratios and intervals: 4.37 [3.25, 5.49]; 1.89 [1.71, 2.08]; 1.20 [1.10, 1.67]; 1.15 [1.09, 1.22]; 0.98 [0.89, 1.14] | same | same | exact_match |
| 218 | unit counts 52,202 / 1,491 / 11,222 / 39,489 | same | tuev-mechanism-grid-20261214.md | exact_match |
| 241–270 | bar values N 0.2/0.0/0.0/0.1; W 6.5/0/0/4.9; T 9.9/79.6/32.6/25.5; U 83.5/20.4/67.4/69.5 | same | same | exact_match |
| 275 | "Waveform (4.9%) occurs only in pathological windows" | W = 0.0 [0.0, 0.0] for normal and non-brain | tuev-mechanism-grid-20261214.json | exact_match |
| 275, 286 | 53.6% of MI below the gate | 0.5357 | same | exact_match |
| 280 | 368-window blocks, 2,000 resamples | same | both audits | exact_match |
| 280 | assigned accuracy 0.96, nested recall 0.90; noise enters nested | 0.96; 0.90; noise assigned to N | tuev-mechanism-grid-20261214.md, synthetic validation | exact_match |
| 283 | AUC 0.909; +0.018; 0.951 alone | 0.909; +0.018 [0.008, 0.030]; 0.951 | tuev-source-attribution-20261213.md | exact_match |
| 283 | non-brain 0.538; +0.002; 0.897 | same | same | exact_match |
| 286 | 0.1 / 4.9 / 25.5 / 69.5 | same | tuev-mechanism-grid-20261214.md | exact_match |
| 286 | pathological 0.2 / 6.5 / 9.9 / 83.5; normal 79.6 / 20.4; non-brain 32.6 / 67.4 | same | same | exact_match |
| 286 | persistence 10.4 / 33.7 / 55.9, median nine cycles; denominator all 39,489 coupled pathological units | 0.1037 / 0.3374 / 0.5589; 9; fractions are of all coupled units of the source | .json `grid/rule_conditions_post_hoc` | exact_match |
| 286, 394 | 59.8% high broadband alignment (pathological) | 0.5980 | same | exact_match |
| 286, 336 | 77.1% not carrier-locked (pathological) | 0.7710 | same | exact_match |
| 286, 394 | 0.3% of all coupled units have low broadband alignment | 0.0033 of 52,202 | same | exact_match |
| 286 | background 81.8% brief, median two cycles | 0.8175; 2 | same | exact_match |

### Section 4 Downstream

| Line | Claim | Recorded | Source | Status |
|---:|---|---|---|---|
| 348 | pooled R² 0.224 / 0.239; background 0.166 / 0.214; at most 0.068 in the five event classes | same; max is ARTF seed 2, 0.068 | tuev-source-attribution-20261213.md, Q2; feature-profile-tuev-20261213.md | exact_match |
| 351 | TUEV +0.0682 [+0.002, +0.138]; +0.0143 | same | identity-controls-20261203.md; tuev-source-attribution-20261213.md | exact_match |
| 351 | TUSZ +0.0054; ISRUC +0.0100; IIIC −0.0266; CHB-MIT −0.0599, −0.0266 | same | identity-controls-20261203.md | exact_match |
| 342 | five cohorts | TUEV, TUSZ, ISRUC, IIIC, CHB-MIT | same | exact_match |
| 354 | identity 0.6991 at seed 2 | 0.69908 | runs.csv `b2b022d7…` | exact_match |
| 354 | encoder-layer ΔR² −0.029 [−0.107, +0.056]; −0.087 [−0.108, −0.058] | same | feature-profile-tuev-20261213.md | exact_match |

### Section 5 Design principles, Table 1

| Line | Claim | Recorded | Source | Status |
|---:|---|---|---|---|
| 373–376 | κ 0.7134 / 0.6991 / 0.6618 / 0.6005 | 0.71335 / 0.69908 / 0.66180 / 0.60051 | runs.csv `55ab79f8…`, `b2b022d7…`, `195d7f4c…`, `abd035fc…` | rounding_ok |
| 374–376 | Δκ −0.0143 / −0.0516 / −0.1128 (unrounded) | −0.01427 / −0.05155 / −0.11284 | same | exact_match |
| 373–376 | readout R² 0.444/0.257/0.231; 0.154/0.059/0.113; 0.332/0.220/0.192; 0.058/0.000/0.149 | 0.4444/0.2568/0.2307; 0.1539/0.0586/0.1126; 0.3323/0.2199/0.1920; 0.0576/0.0/0.1493 | audits/pac-token-readout-twoaxis-20261113.json | exact_match |
| 379–382 | A100 block 0.6736 / 0.6421 / 0.6608 / 0.7041 | 0.67357 / 0.64208 / 0.66076 / 0.70407 | runs.csv `45f54552…`, `a4b42d83…`, `063df42c…`, `d7b92317…` | rounding_ok |
| 380–382 | Δκ −0.0315 / −0.0128 / +0.0305 | −0.03148 / −0.01281 / +0.03050 | same | exact_match |
| 364 | both blocks seed 2, single runs | seed 2 in all eight records | runs.csv | exact_match |
| 388 | rotation raises readout on all three pairs | true against identity, magnitude-only and own-band | pac-token-readout-twoaxis-20261113.json | exact_match |
| 388 | PLED recall 0.379 → 0.654 | 0.379 (AAC), 0.654 (PAC) | cfft-aac-control-20261123.md | exact_match |
| 388 | 4,096 weights | 4,096 (1.228582M − 1.224486M) | injection-controls-torch-20261205.md; runs.csv | exact_match |
| 391 | Spearman 0.791–0.968 | 0.791 / 0.968 / 0.895 | audits/pac-measurement/analysis-report.md | exact_match |
| 391 | synthetic AUC 0.909–0.994 vs 0.525–0.723; κ 0.6964, 0.6932, seed 0 | same | pac-window-5s-20261203.md | exact_match |
| 394 | T1 Δκ −0.004 [−0.033, 0.028] | same | coupling-selection-20261214.md | exact_match |
| 397 | T0 0.6706 seed 2; T3 +0.013 [−0.017, 0.047] | same | same | exact_match |
| 397 | all sources occupy the transient and unassigned rows | T and unassigned non-zero for all three sources | tuev-mechanism-grid-20261214.md | exact_match |

### Section 6 Couplet

| Line | Claim | Recorded | Source | Status |
|---:|---|---|---|---|
| 408, 475 | 1.22M; 1,224,486 parameters | 1.224486M | runs.csv | exact_match |
| 475 | 16 × 16 × 20 = 5,120 tokens | arithmetic | — | exact_match |
| 491 | 120 pairs for 16 bands | C(16,2) = 120 | coupling-selection-plan-20261214.md | exact_match |
| 500 | τ_max = 10 patches = 2.5 s | arithmetic | — | exact_match |
| 518 | core row 0.7134 / 0.467 / 0.658 | 0.71335 / 0.46651 / 0.65807 | runs.csv `55ab79f8…`, `5debb593…`, `3a0d527c…` | rounding_ok |

### Section 7 Foundation models, Figure 4, Table 3

| Line | Claim | Recorded | Source | Status |
|---:|---|---|---|---|
| 582–632 | all 14 points and 14 intervals of the profile figure | identical to the two tokenizer tables | feature-profile-tuev-20261213.md | exact_match |
| 640, 645 | H1 +0.156 [0.053, 0.242]; +0.142 [0.083, 0.190] | same | same | exact_match |
| 640, 645 | H2 held in 9 of 10; complexity seed 0 +0.043 [−0.024, 0.219] | fails only for Complexity, seed 0 | same | exact_match |
| 645 | 17,386 CHB-MIT windows | 17,386 | pac-readout-chbmit-twoaxis-20261204.md | exact_match |
| 645 | CHB-MIT δ–β 0.087 → 0.220; 0.089 → 0.184 | same | same | exact_match |
| 648 | single-dataset: LaBraM 0.415, TFM reproduced 0.458, CBraMod 0.393, Couplet seed 2 0.444 | 0.4152, 0.4581, 0.3928, 0.4444; all trained on TUEV only | real-eeg-pac-tuev-20261110.json; real-eeg-pac-tfm-20261115.json (`project_reproduced`); pac-token-readout-twoaxis-20261113.json | exact_match |
| 648 | released weights: LaBraM 0.083, CBraMod 0.151 | 0.0834, 0.1511 (`author_released`) | cfc-tokenizer-pac-20261116.csv | exact_match |
| 648 | after fine-tuning 0.087 and 0.007 | LaBraM 0.087, CBraMod 0.007 | finetuned-cfc-readout-20261116.md | exact_match |
| 648 | the two setups are not mixed; range 0.393–0.458 covers only single-dataset rows | confirmed | above | exact_match |
| 653 | κ 0.685 → 0.173; 0.713 → 0.182 | same | tuev-source-attribution-20261213.md | exact_match |
| 653 | same-class swap 0.245, 0.253; pathological recall 0.037, 0.050 vs 0.498, 0.547 | same | tuev-mechanism-grid-20261214.md | exact_match |
| 668–675 | eight baseline rows, 56 cells | identical | papers/icml2027/evidence/published-baselines.md | exact_match |
| 677 | Couplet 0.6404 / 0.7134 / 0.8513 / 0.8039 / 0.8843 / 0.7921 / 0.7680 / 0.8198 | 0.64041 / 0.71335 / 0.85134 / 0.80391 / 0.88435 / 0.79211 / 0.76805 / 0.81975 | runs.csv `55ab79f8…`, `940d4d1f…`, `bb3b9758…` | exact_match |
| 660 | TUEV seed 2, TUAB seed 2, ISRUC seed 0 | same | runs.csv | exact_match |
| 668–677 | bold cells are column maxima | confirmed in all eight columns | table | exact_match |
| 682 | "above every compared ... κ (CSBrain 0.6833) and wF1 (REVE-Base 0.8451)" | column maxima are those two | table | exact_match |
| 682 | ISRUC "above every compared pretrained κ (REVE-Base 0.7500) and wF1 (CBraMod 0.8011)" | column maxima are those two | table | exact_match |
| 682 | TUSZ 0.658; FFCL 0.545 ± 0.030 | 0.6581; 0.5449 ± 0.0296 | runs.csv | exact_match |
| 682 | IIIC 0.467; REVE 0.436 ± 0.003 | 0.4665; 0.4363 ± 0.0030 | runs.csv | exact_match |
| 682 | CHB-MIT 0.614 ± 0.014 | mean 0.6142, sample s.d. 0.0135 of 0.6047, 0.6238 | runs.csv `48fea7d9…`, `b9cffac1…` | rounding_ok |

### Appendix spot checks

| Line | Claim | Recorded | Source | Status |
|---:|---|---|---|---|
| 762 | SPSW, F4–C4, 3.1–4.3 Hz, 20–28 Hz, 64 complex coordinates | as in the figure script; K = 64 | presentations/20261211-group-meeting/make_operator_figure.py | exact_match |
| 771–779 | bound $|c_{ij}| \le 1$ and $|R(\tau)| \le 1$ | derivation is correct; the code comment states the same bound | triaxial.py:557–571 | exact_match |
| 782 | τ_max = 10, 2.5 s, zero beyond the edge | consistent with line 500 (definition, no record yet) | — | exact_match |
| 786–787 | controls keep moduli and parameter count | definition, consistent with line 508 (runs pending) | — | exact_match |
