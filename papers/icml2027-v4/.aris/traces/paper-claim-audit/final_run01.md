# Paper claim audit, final run 01 (2026-12-15)

Target: `papers/icml2027-v4/main.tex` (2,446 lines). Zero-context audit against raw records.
Scope: main body (abstract to Conclusion, captions, tables, typed pgfplots coordinates) exhaustively; appendix by broad sample (about 1,500 numbers; every cell of the tables listed in section C), plus every sentence of `app:trace`, `app:morph-ops` and every cell of `tab:app-tokenizer-readout`.
Out of scope by owner decision and not reported: seed counts, missing caveats, `\pending{}` placeholders, frozen add-on test, T2 placement.

Abbreviations for sources (root `cfm-operator/`):
- PWR = `experiments/audits/pac-power-increment-20261123.md`
- SRC = `experiments/audits/tuev-source-attribution-20261213.md`
- MECH = `experiments/audits/tuev-mechanism-grid-20261214.md` / `.json`
- PROF = `experiments/audits/feature-profile-tuev-20261213.md`
- SEL = `experiments/audits/coupling-selection-20261214.md` (+ plan)
- AAC = `experiments/audits/cfft-aac-control-20261123.md`
- INJ = `experiments/audits/injection-controls-torch-20261205.md`
- IDC = `experiments/audits/identity-controls-20261203.md`
- W5 = `experiments/audits/pac-window-5s-20261203.md` / `.json`
- TOK = `experiments/audits/pac-token-readout-twoaxis-20261113.json`
- RE = `experiments/audits/real-eeg-pac-tuev-20261110.json`
- TFM = `experiments/audits/real-eeg-pac-tfm-20261115.json`
- CTP = `experiments/audits/cfc-tokenizer-pac-20261116.csv`
- FT = `experiments/audits/finetuned-cfc-readout-20261116.md` / `.csv`
- CHB = `experiments/audits/pac-readout-chbmit-twoaxis-20261204.md`
- ERA = `experiments/audits/cfc-erase-20261122.md` / `.json`
- CLO = `experiments/audits/cfc-pac-closure-20261122.md`
- SYN = `experiments/audits/pac-measurement/analysis-report.md`
- CKPT = `experiments/audits/tuev-main-checkpoint-20261123.md`
- FP = `experiments/audits/feature-priors-step1-20261209.md`
- RUNS = `experiments/runs.csv` (record id prefix given)
- PUB = `papers/icml2027/evidence/published-baselines.md`
- MT = `papers/icml2027/evidence/main-table.csv`
- HOST = `papers/icml2027/evidence/host-transfer-table-20261204.csv`
- CA = `papers/icml2027/evidence/claim-audit.md` (earlier audit of the v3 text, used only where it cites a raw file under `.local/legacy`)
- MOT = `docs/1-motivation.md`; LCA = `papers/icml2027/evidence/logic-chain-audit-20261202.md`; M2 = `docs/2-method-data.md`

Status values: exact_match, rounding_ok, number_mismatch, config_mismatch, aggregation_mismatch, missing_evidence, unsupported_statement.

## Verdict

**WARN.** No number, configuration or aggregation mismatch was found. Three wording-level statements are not supported by the record they cite, and two literature facts have no record in the repository.

## A. Main body (exhaustive)

| # | Location | Claim | Recorded value | Source | Status |
|---|---|---|---|---|---|
| 1 | Abstract l.82 | PAC predicts class, κ = 0.344 | 0.3437 (0.344) | PWR, CLO | rounding_ok |
| 2 | Abstract | adds +0.102 to band power | +0.102 [0.097, 0.108] | PWR | exact_match |
| 3 | Abstract | δ–β PAC: generalized 4.37×, lateralized 1.89× background | GPED 4.37, PLED 1.89 | SRC | exact_match |
| 4 | Abstract | nested rhythms 0.1% of coupled δ–β units | 0.00138 of 52,202 | MECH json | rounding_ok |
| 5 | Abstract | 83.5% of coupled pathological units fit none of three rows | 0.83499 of 39,489 | MECH json | exact_match |
| 6 | Abstract | 0.25 s moment, 16 Sinc bands, 1.2M core | 50 samples, 16 bands, 1,224,486 | M2 A4, CKPT | rounding_ok |
| 7 | Abstract | TUEV κ = 0.7134, ISRUC κ = 0.7680 from scratch | 0.713350 (55ab79f8), 0.768045 (bb3b9758) | RUNS | rounding_ok |
| 8 | Intro l.88 | Tang: three models, five tasks, 63 descriptors; spectral median R² 0.70–0.85; largest drop in six of 15 cells | same | LCA §1, MOT §1 | exact_match |
| 9 | Intro l.88 | DeeperBrain alpha power r = 0.82, low on coupling statistics | 0.82; 0.01 / 0.01 / 0.03 | MOT §1 | exact_match |
| 10 | Intro l.92; §5 l.395 | Spikes 20–70 ms, sharp waves 70–200 ms (Kane 2017) | no record in repository (standard IFCN glossary values) | none | missing_evidence |
| 11 | Intro l.94 | TUEV 29,421 test windows | 29,421 | PWR, SRC | exact_match |
| 12 | Intro l.94 | κ = 0.344; +0.102 κ over 30 band-power features; AAC +0.078 | 0.344; +0.102; +0.078 [0.074, 0.083] | PWR | exact_match |
| 13 | Intro l.94 | "adds +0.018 AUC over 96 frequency summaries" (stated next to the six-class κ, no contrast named) | +0.018 [+0.008, +0.030] is the pooled pathological-vs-BCKG one-vs-background AUC only; non-brain is +0.002, SPSW +0.001 | SRC Q1 | unsupported_statement |
| 14 | Intro l.94 | δ–β PAC 4.37× background in GPED, near background in non-brain | 4.37; EYEM 1.15, ARTF 0.98 | SRC | exact_match |
| 15 | Intro l.94 | mechanism grid specified before test statistics, three rows | plan pushed (`cc03c1d`) before test statistics | MECH | exact_match |
| 16 | Intro l.94 | nested 0.1% of 52,202 coupled (window, channel) δ–β units | 0.138% of 52,202 | MECH json | rounding_ok |
| 17 | Intro l.94 | 83.5% of coupled pathological units outside the three rows | 83.5 of 39,489 | MECH | exact_match |
| 18 | Intro l.96 | 0.25 s, 16 bands, six-block encoder, 1.2M, scratch | same | M2, CKPT | exact_match |
| 19 | Intro l.96 | TUEV 0.7134 and ISRUC 0.7680 above every compared pretrained κ | max pretrained 0.6833 (CSBrain), 0.7500 (REVE) | PUB | exact_match |
| 20 | Contributions l.100–102 | 0.1% nested; four findings; four principles; 1.2M | as above | MECH | exact_match |
| 21 | §3.1 l.120 | 18 MI summaries, six channel summaries × three pairs | 18 = 3 × 6 | PWR | exact_match |
| 22 | §3.1 | κ = 0.344 vs −0.001 for five Gaussian controls | 0.3437 vs −0.0007 (five draws) | CLO | rounding_ok |
| 23 | §3.1 | 30 band-power features (six summaries, five bands); 0.374 → 0.476 (+0.102 [0.097, 0.108]) | same | PWR | exact_match |
| 24 | §3.1 | 12 AAC features 0.453, +0.078 [0.074, 0.083]; PAC − AAC +0.024 [0.019, 0.029] | same | PWR | exact_match |
| 25 | §3.1 | Gaussian controls 0.374 ± 0.002 | 0.374 ± 0.002 | PWR | exact_match |
| 26 | §3.1 | matched θ–γ pairs 0.456 vs 0.449 | 0.456 / 0.449 | PWR | exact_match |
| 27 | §3.1 | enriched CHB-MIT raw PAC AUC-PR 0.187 vs 0.017; diff +0.170 [0.075, 0.310] | 0.18675, 0.01704; +0.16971 [0.07453, 0.30981] | CHB | rounding_ok |
| 28 | §3.1 | 16-descriptor baseline: PAC+AAC −0.0069 (TUEV), +0.0567 (IIIC) | −0.0069, +0.0567 | FP | exact_match |
| 29 | Fig. origins (a) class counts | ARTF 2,204, EYEM 329, SPSW 567, PLED 1,998, GPED 4,677 | same | SRC | exact_match |
| 30 | Fig. origins (a) CI coordinates | GPED 3.25–5.49, PLED 1.71–2.08, SPSW 1.10–1.67, EYEM 1.09–1.22, ARTF 0.89–1.14 | same | SRC | exact_match |
| 31 | Fig. origins (a) points and labels | 4.37, 1.89, 1.20, 1.15, 0.98 | same | SRC | exact_match |
| 32 | Fig. origins (b) unit counts | All 52,202, Non-brain 1,491, Normal 11,222, Pathological 39,489 | same | MECH | exact_match |
| 33 | Fig. origins (b) Nested bars | 0.2 / 0.0 / 0.0 / 0.1 | same | MECH | exact_match |
| 34 | Fig. origins (b) Waveform bars | 6.5 / 0.0 / 0.0 / 4.9 | same | MECH | exact_match |
| 35 | Fig. origins (b) Transient bars | 9.9 / 79.6 / 32.6 / 25.5 | same | MECH | exact_match |
| 36 | Fig. origins (b) Unassigned bars and 10 node labels | 83.5 / 20.4 / 67.4 / 69.5 | same | MECH | exact_match |
| 37 | Fig. origins caption | 29,421 windows; 95% block-bootstrap CIs; 53.6% of MI below gate | same | MECH | exact_match |
| 38 | Fig. origins caption | Nested 0.1% (0.2% pathological); Waveform 4.9% only pathological; Normal 79.6% Transient; 69.5% (83.5% pathological) Unassigned | same | MECH | exact_match |
| 39 | §3.2 l.282 | 368-window blocks, 2,000 resamples | same | SRC, MECH | exact_match |
| 40 | §3.2 l.282 | δ–β synthetic: assigned accuracy 0.96, nested recall 0.90, waveform recall 0.63 | 0.963, 0.899, 0.629 | MECH json | rounding_ok |
| 41 | §3.2 l.282 | "misses unassigned" (W misses) | 26 W misses: 20 unassigned, 5 in N, 1 in T | MECH synthetic table | unsupported_statement |
| 42 | §3.2 Source l.285 | GPED 4.37 [3.25, 5.49]; PLED 1.89 [1.71, 2.08]; SPSW 1.20 [1.10, 1.67]; EYEM 1.15 [1.09, 1.22]; ARTF 0.98 [0.89, 1.14] | same | SRC | exact_match |
| 43 | §3.2 Source | AUC 0.909 pathological vs BCKG (+0.018 over 0.951); 0.538 non-brain (+0.002 over 0.897) | same | SRC | exact_match |
| 44 | §3.2 Mechanism l.288 | 52,202 coupled units; 53.6% MI below gate | same | MECH | exact_match |
| 45 | §3.2 Mechanism | 0.1% nested, 4.9% waveform (pathological only), 25.5% transient, 69.5% unassigned | same (denominator 52,202) | MECH | exact_match |
| 46 | §3.2 Mechanism | of 39,489: 83.5 / 9.9 / 6.5 / 0.2; GPED supplies 35,496 | same | MECH | exact_match |
| 47 | §3.2 Mechanism | normal 79.6 / 20.4; non-brain 32.6 / 67.4 | same | MECH | exact_match |
| 48 | §3.2 Mechanism | pathological persistence 55.9 / 33.7 / 10.4; 59.8% high broadband; 77.1% not carrier-locked (denominator 39,489) | 0.5589 / 0.3374 / 0.1037; 0.5980; 0.7710 | MECH json | exact_match |
| 49 | §3.2 Mechanism | 0.3% of all coupled units low alignment; background 81.8% brief | 0.33%; 81.75% | MECH json | rounding_ok |
| 50 | §3.2 Mechanism | "(median nine slow cycles)" / "(median two cycles)" attached to persistence | value 9 / 2 is the median number of δ cycles present in the 5 s window (`_cep` phase wraps), not a persistence measure; median persistence is 10.5 of 20 patches | MECH json, `scripts/experiments/mechanism_indicators.py` l.66–74 | unsupported_statement |
| 51 | Fig. nesting caption and coordinates | 2 Hz + 20 Hz; 12 harmonics of 2 Hz, amplitudes 1/√k; 16–24 Hz envelope (harmonics 8–12); phases −πk²/5 | typed coefficients equal 1/√k; typed phases equal −36°·k² mod 360 for k = 1…12; envelope of (c) has four comparable peaks per cycle (0.72–0.97) against one of 1.59 in (b) | recomputed from the typed expressions | exact_match |
| 52 | §3.3 l.336 | nested criteria 0.1% | 0.138% | MECH | rounding_ok |
| 53 | §3.3 l.338 | 77.1% not carrier-locked; 6.5% of pathological (4.9% of all) in waveform row | same | MECH | exact_match |
| 54 | §4 l.344 | five cohorts, four findings | TUEV, TUSZ, ISRUC, IIIC, CHB-MIT | IDC | exact_match |
| 55 | §4 l.350 | pooled R² 0.224 (s0), 0.239 (s2); background 0.166, 0.214; at most 0.068 in event classes | same | SRC Q2, PROF | exact_match |
| 56 | §4 l.353 | TUEV +0.0682 [+0.002, +0.138] s0; +0.0143 s2 | +0.068210, [+0.002, +0.138]; +0.014273 | IDC, SRC | exact_match |
| 57 | §4 l.353 | TUSZ +0.0054; ISRUC +0.0100; IIIC −0.0266; CHB-MIT −0.0599 s0, −0.0266 s2 | +0.005428; +0.009996; −0.026623; −0.059888; −0.026631 | RUNS, IDC | rounding_ok |
| 58 | §4 l.356 | identity 0.6991 at seed 2 vs 0.7134 | 0.699077, 0.713350 | RUNS b2b022d7, 55ab79f8 | rounding_ok |
| 59 | §4 l.356 | encoder-layer PAC ΔR² −0.029 [−0.107, +0.056] s0; −0.087 [−0.108, −0.058] s2 | same | PROF | exact_match |
| 60 | §5 l.364 | 0.25 s moment over 120 learned pairs | 16·15/2 = 120 | M2 | exact_match |
| 61 | Tab. phase Block A κ and Δκ | 0.7134; 0.6991 (−0.0143); 0.6618 (−0.0516); 0.6005 (−0.1128) | 0.713350; 0.699077; 0.661796; 0.600508; Δ −0.014273, −0.051554, −0.112843 | RUNS 55ab79f8, b2b022d7, 195d7f4c, abd035fc | rounding_ok |
| 62 | Tab. phase Block A readout | rotation 0.444 / 0.257 / 0.231; identity 0.154 / 0.059 / 0.113; magnitude 0.332 / 0.220 / 0.192; own 0.058 / 0.000 / 0.149 | 0.4444 / 0.2568 / 0.2307; 0.1539 / 0.0586 / 0.1126; 0.3323 / 0.2199 / 0.1920; 0.0576 / 0 / 0.1493 | TOK | rounding_ok |
| 63 | Tab. phase Block B | 0.6736; AAC 0.6421 (−0.0315); identity 0.6608 (−0.0128); additive 0.7041 (+0.0305) | 0.673568; 0.642084; 0.660761; 0.704067; Δ −0.031484, −0.012807, +0.030499 | RUNS 45f54552, a4b42d83, 063df42c, d7b92317 | rounding_ok |
| 64 | Tab. phase caption | single runs, seed 2; bold best per block; Block B not probed | all eight rows seed 2; bold entries are the block maxima | RUNS, TOK | exact_match |
| 65 | §5 P1 l.392 | raw PAC above AAC over band power | 0.476 vs 0.453 | PWR | exact_match |
| 66 | §5 P1 | PAC − AAC +0.0315, paired [0.0235, 0.0393] | same | AAC | exact_match |
| 67 | §5 P1 | PLED recall 0.379 (AAC) to 0.654 (PAC) | same | AAC | exact_match |
| 68 | §5 P1 | PAC − AAC: +0.0154 TUSZ, +0.0234 ISRUC, +0.0279 CHB-MIT, −0.0187 IIIC | same | AAC | exact_match |
| 69 | §5 P1 | additive, 4,096 weights, 0.7041 | 4,096; 0.704067 | INJ, RUNS | rounding_ok |
| 70 | §5 P2 l.395 | 50 samples at 200 Hz | 50 | M2 | exact_match |
| 71 | §5 P2 | Spearman ρ = 0.791–0.968 | clean: 0.791, 0.968, 0.895, 0.964, 0.956 | SYN | exact_match |
| 72 | §5 P2 | clean AUC 0.909–0.994 at 5 s vs 0.525–0.723 at 0.25 s (seed 0) | 0.909 / 0.981 / 0.994; 0.525 / 0.662 / 0.723 | W5 | exact_match |
| 73 | §5 P2 | κ 0.6964 vs 0.6932 | 0.696356; 0.693214 | RUNS c1c3ed0b, ad776179 | rounding_ok |
| 74 | §5 P2 | "Coupled pathological units persist over a median of nine slow cycles" | the recorded 9 is the median count of δ cycles in the window, not a duration of coupling | MECH json; `mechanism_indicators.py` | unsupported_statement |
| 75 | §5 P3 l.398 | 0.3% low alignment (all coupled); 59.8% high alignment (pathological) | 0.33%; 59.80% | MECH json | exact_match |
| 76 | §5 P3 | seed 2; T0 κ = 0.6706; T1 −0.004 [−0.033, 0.028] | same | SEL | exact_match |
| 77 | §5 P4 l.401 | 1.15× EYEM, 0.98× ARTF | same | SRC | exact_match |
| 78 | §5 P4 | T3 +0.013 [−0.017, 0.047]; S2 clean AUC-PR −0.023 [−0.044, −0.003] | same | SEL | exact_match |
| 79 | Fig. architecture caption | 16 filters, 201 taps, 0.25 s, six blocks, 1.22M | 1,224,486 | M2 A4 | rounding_ok |
| 80 | §6 Method constants | 0.5–75 Hz, 200 Hz, ε_a 1e−6, L = 50, c_Z = 100, K = 64, d = 128, ε_z 1e−8, ε 1e−6 | same | M2 A2 | exact_match |
| 81 | §6.4 l.479 | 16 × 16 × 20 = 5,120 tokens; four heads, width 256, dropout 0.35; 1,224,486 parameters | same | M2 A3–A5, CA row 244 | exact_match |
| 82 | §6.5 | 120 pairs; τ_max = 10 patches = 2.5 s; 1/120 normalisation | arithmetic consistent (10 × 0.25 s) | definitions | exact_match |
| 83 | Tab. morph-ops core row | 0.7134; IIIC 0.467; TUSZ 0.658 | 0.713350; 0.466509; 0.658069 | RUNS 55ab79f8, 5debb593, 3a0d527c | rounding_ok |
| 84 | Tab. published, BIOT row (8 values) | 0.5281 0.5273 0.7492 0.7959 0.8815 0.7527 0.7192 0.7790 | same | PUB | exact_match |
| 85 | Tab. published, EEGPT, TFM rows (10 values) | 0.6232 0.6351 0.8187 0.7983 0.8718; 0.5974 0.6189 0.8010 0.8032 0.8870 | same | PUB | exact_match |
| 86 | Tab. published, LaBraM-Base, LaBraM-Huge rows (13 values) | 0.6409 0.6637 0.8312 0.8140 0.9022 0.7633 0.7231 0.7810; 0.6616 0.6745 0.8329 0.8258 0.9162 | same | PUB | exact_match |
| 87 | Tab. published, CBraMod, REVE-Base, CSBrain rows (24 values) | as printed | same | PUB | exact_match |
| 88 | Tab. published, Couplet row | 0.6404 0.7134 0.8513; 0.8039 0.8843; 0.7921 0.7680 0.8198 | 0.640409 0.713350 0.851335; 0.803912 0.884346; 0.792112 0.768045 0.819753 | RUNS 55ab79f8, 940d4d1f, bb3b9758 | rounding_ok |
| 89 | Tab. published bold and caption | best per column; TUEV seed 2, TUAB seed 2, ISRUC seed 0; parameter counts | bold entries are column maxima; seeds as recorded | PUB, RUNS | exact_match |
| 90 | Fig. profile coordinates, seed 0 (7 points, 14 bounds) | PAC 0.156 [0.053, 0.242]; AAC 0.038 [−0.036, 0.148]; Freq 0.072 [−0.016, 0.249]; Time 0.109 [0.071, 0.163]; TF 0.031 [−0.000, 0.115]; Complexity 0.043 [−0.024, 0.219]; Cross-chan 0.104 [0.056, 0.156] | same, y positions match the tick labels | PROF | exact_match |
| 91 | Fig. profile coordinates, seed 2 (7 points, 14 bounds) | 0.142 [0.083, 0.190]; 0.061 [0.006, 0.134]; 0.170 [0.076, 0.250]; 0.171 [0.127, 0.211]; 0.034 [0.010, 0.090]; 0.087 [0.012, 0.195]; 0.104 [0.067, 0.140] | same | PROF | exact_match |
| 92 | Fig. profile caption | 29,421 windows; 368-window blocks; 2,000 resamples; 63 descriptors; H1 +0.156, +0.142; H2 all five in seed 2, four of five in seed 0 (Complexity −0.024) | same | PROF | exact_match |
| 93 | §7.1 l.673 | TUEV 29,421 and enriched CHB-MIT 17,386 windows | same | PROF, CHB | exact_match |
| 94 | §7.1 | H1 +0.156 [0.053, 0.242] s0; +0.142 [0.083, 0.190] s2 | same | PROF | exact_match |
| 95 | §7.1 | H2 held in 9 of 10 tests; complexity s0 +0.043 [−0.024, 0.219] | nine lower bounds above −0.02, one at −0.024 | PROF | exact_match |
| 96 | §7.1 | seed 2 time-domain +0.171, frequency +0.170 | same | PROF | exact_match |
| 97 | §7.1 | per-pair seed 2: 0.154 → 0.444, 0.059 → 0.257, 0.113 → 0.231 | same | TOK | exact_match |
| 98 | §7.1 | CHB-MIT δ–β 0.087 → 0.220 (s0); 0.089 → 0.184 (s2) | same | CHB | exact_match |
| 99 | §7.1 cross-model, single-dataset setup | LaBraM 0.415, reproduced TFM 0.458, CBraMod 0.393, Couplet seed 2 0.444 | 0.415 (scratch), 0.458 (project-reproduced, seed 0), 0.393 (scratch), 0.444 | RE, TFM `project_reproduced`, TOK | exact_match |
| 100 | §7.1 cross-model, released-weights setup | TFM 0.421 (author-released task weights), LaBraM 0.083, CBraMod 0.151; after fine-tuning 0.087 and 0.007 | 0.421 (`author_released_task`), 0.083, 0.151 (`author_released`); 0.0867, 0.0071 (`official_pretraining_then_task`) | CTP, FT | exact_match |
| 101 | §7.1 | task-trained range 0.393–0.458; the two setups are not mixed | min 0.393, max 0.458 over the five task-trained rows | RE, TFM, TOK, CTP | exact_match |
| 102 | §7.2 l.681 | random swap 0.685 → 0.173 (s0), 0.713 → 0.182 (s2) | same | SRC | exact_match |
| 103 | §7.2 | same-class κ 0.245, 0.253; pathological recall 0.037, 0.050 vs 0.498, 0.547 | same | MECH swap | exact_match |
| 104 | §7.3 l.686 | TUEV κ 0.7134, wF1 0.8513 above CSBrain 0.6833 and REVE-Base 0.8451 | maxima of the pretrained rows are 0.6833 and 0.8451 | PUB | exact_match |
| 105 | §7.3 | ISRUC κ 0.7680, wF1 0.8198 above REVE-Base 0.7500 and CBraMod 0.8011 | maxima are 0.7500 and 0.8011 | PUB | exact_match |
| 106 | §7.3 | TUSZ 0.658 (FFCL 0.545 ± 0.030); IIIC 0.467 (REVE 0.436 ± 0.003); CHB-MIT 0.614 ± 0.014 | 0.6581; 0.5449 ± 0.0296; 0.4665; 0.4363 ± 0.0030; 0.6142 ± 0.0135 | MT | rounding_ok |
| 107 | Conclusion l.700 | GPED 4.37×, PLED 1.89×, nested 0.1%, 1.2M, 0.7134, 0.7680 | as above | SRC, MECH, RUNS | exact_match |
| 108 | Consistency | abstract, introduction, §3, captions, Conclusion and appendix tables give the same values for every repeated number (4.37, 1.89, 0.1%, 83.5%, 0.344, +0.102, 0.7134, 0.7680, 1.2M) | no divergence found | main.tex | exact_match |

Denominator check requested by the owner: 83.5%, 55.9%, 59.8%, 77.1% and 6.5% are fractions of the 39,489 coupled pathological δ–β units; 4.9%, 0.3% and 0.1% are fractions of all 52,202 coupled δ–β units; 35,496 of the 39,489 are GPED. Every occurrence in the text uses the right denominator (rows 4, 5, 16, 17, 38, 45, 46, 48, 49, 53, 75).

## B. Appendix: sections audited in full

### B1. `app:trace` (every sentence)

| # | Location | Claim | Recorded value | Source | Status |
|---|---|---|---|---|---|
| 109 | l.760, caption | one real TUEV test window, class SPSW, channel F4–C4 | test index 20078, label 0 (SPSW), channel 13 = F4-C4 in the 16-channel bipolar order | `.local/workspace/maintenance/operator-figure-20261213/operator_trace.json`; `presentations/20261211-group-meeting/operator_trace.py` | exact_match |
| 110 | caption | trained seed-2 Couplet operator | band edges in the trace (3.109–4.278, 20.258–27.694 Hz) equal those of checkpoint `1fb2b132…` (seed 2) and differ from seed 0 | `operator_trace.npz`, checkpoint state dict | exact_match |
| 111 | caption (b), (c) | slow band 3.1–4.3 Hz; fast band 20–28 Hz | 3.109–4.278; 20.258–27.694 | `operator_trace.npz` | rounding_ok |
| 112 | caption (d) | moment per 0.25 s patch, large only at the event near 2.4 s | maximum in patch 9 (2.25–2.50 s); the next largest patches are 0.42 and 0.35 of it | `operator_trace.npz` | exact_match |
| 113 | caption (d) | grey: a background window at the same scale | BCKG window 7387, median of the same statistic | `operator_trace.py` l.73–81 | exact_match |
| 114 | caption (e, f) | 64 complex coordinates; norms unchanged by rotation | (20, 64); max difference of moduli 2.4e−7 | `operator_trace.npz` | exact_match |
| 115 | caption | window selected for high δ–β PAC | SPSW window with the highest channel δ→β MI | `operator_trace.py` l.75–76 | exact_match |

### B2. `app:morph-ops` (every sentence)

| # | Location | Claim | Recorded value | Source | Status |
|---|---|---|---|---|---|
| 116 | l.775–783 | bound on c_ij ≤ 1 by Cauchy–Schwarz and \|p_i\| ≤ 1; \|R(τ)\| ≤ 1 by the triangle inequality | derivation rechecked; consistent with Eq. local-moment and Eq. norm-coeff (c_Z cancels) | main.tex equations | exact_match |
| 117 | l.786 | τ_max = 10, 2.5 s at 0.25 s per patch; terms with p + τ ≥ P set to zero, no wraparound | arithmetic consistent; matches §6.5 | main.tex | exact_match |
| 118 | l.789–791 | controls: phase-scrambled concordance (moduli and parameter count kept, phases redrawn each pass); phase-free repetition R_mag; each trained from scratch | definitions; consistent with §6.5 "Verification plan". No experiment record exists yet (results are `\pending`, out of scope) | main.tex | exact_match |
| 119 | l.794 | mean modulus of c equals the broadband-alignment scalar of arm T2 up to the fixed normalisation of Z | T2 scalar: mean over 120 pairs of \|Z_ij\| / std_t(A_j) | SEL plan l.19 | exact_match |

### B3. `tab:app-tokenizer-readout` (all 30 cells) and its paragraph

| # | Location | Claim | Recorded value | Source | Status |
|---|---|---|---|---|---|
| 120 | row 1 | Couplet seed 2 (κ 0.7134): 0.444 / 0.257 / 0.231 | 0.4444 / 0.2568 / 0.2307 | TOK | rounding_ok |
| 121 | row 2 | Couplet seed 0 (κ 0.6932): 0.391 / 0.209 / 0.211 | 0.3913 / 0.2086 / 0.2111 | RE, CTP | rounding_ok |
| 122 | row 3 | CBraMod scratch seed 0: 0.393 / 0.240 / 0.245 | same | RE | exact_match |
| 123 | row 4 | LaBraM scratch seed 0: 0.415 / 0.259 / 0.291 | same | RE | exact_match |
| 124 | row 5 | TFM reproduced single-dataset seed 0: 0.458 / 0.397 / 0.309 | 0.4581 / 0.3972 / 0.3093 | TFM `project_reproduced` | rounding_ok |
| 125 | row 6 | TFM author-released (task): 0.421 / 0.292 / 0.333 | 0.4210 / 0.2916 / 0.3332 | TFM `results`, CTP | rounding_ok |
| 126 | row 7 | LaBraM author-released: 0.083 / 0.005 / 0.027 | same | CTP | exact_match |
| 127 | row 8 | CBraMod author-released: 0.151 / 0.000 / 0.122 | same | CTP | exact_match |
| 128 | row 9 | CBraMod pretrained + fine-tuned seed 0: 0.007 / 0.000 / 0.101 | 0.0071 / 0 / 0.1007 | FT | rounding_ok |
| 129 | row 10 | LaBraM pretrained + fine-tuned seed 0: 0.087 / 0.011 / 0.025 | 0.0867 / 0.0112 / 0.0252 | FT | rounding_ok |
| 130 | bold | 0.458, 0.397 (reproduced TFM), 0.333 (released TFM) are column maxima | yes | table | exact_match |
| 131 | l.1137 | reproduced TFM, released TFM and scratch LaBraM exceed Couplet "on several or all pairs" | reproduced TFM on all three; released TFM and LaBraM on θ–γ and α–γ | table | exact_match |

## C. Appendix: sampled tables and text

| # | Location | Claim | Recorded value | Source | Status |
|---|---|---|---|---|---|
| 132 | app:impl l.725 | parameter breakdown 9,760 + 2,048 + 17,408 + 1,194,240 + 1,030 = 1,224,486; binary 1,223,970; ISRUC 1,207,717; 5,120 vs 320 tokens | same; ledger 1.2244M / 1.2239M / 1.2077M | M2 A4, RUNS | exact_match |
| 133 | app:impl l.754 | lr 1e−4, weight decay 0.05, clip 1.0, batch 32, smoothing 0.1, 20 epochs, augmentation 0.5 / 0.05 / 0.2 | same | M2 A5 | exact_match |
| 134 | Tab. app-datasets (18 counts) | TUEV 68,445 / 15,487 / 29,421; TUAB 297,103 / 75,407 / 36,945; ISRUC 69,420 / 9,360 / 8,700; TUSZ 326,668 / 156,395 / 46,091; IIIC 73,637 / 15,778 / 15,780; CHB-MIT 316,205 / 21,184 / 17,386 | same | M2 B1, FP, CHB | exact_match |
| 135 | l.800, l.826 | BIOT block 67,515 / 16,417 / 29,421; 113,353 windows; 8,650 / 1,028 / 3,243 distinct waveforms; 112,491 in prior papers | same | M2 l.395, `paper-review-20261202.md` l.27, PUB | exact_match |
| 136 | l.821 | seed counts: LaBraM, CBraMod, CSBrain, TFM five; EEGPT three; REVE "10 models"; TFM single-corpus TUAB 0.8152 / 0.8897 | same | `.local/workspace/maintenance/op-published-baselines-20261205/*.md`, PUB | exact_match |
| 137 | l.828 | ISRUC 87,480 vs 89,240 epochs | same | PUB | exact_match |
| 138 | l.828 | REVE Table 13 note on a chin electrode | not transcribed in any repository record | none | missing_evidence |
| 139 | l.829 | 162 positives appended to 17,224 grid; 17,386 windows; 276 positives; published rows 0.33–0.52 | same | CHB, PUB, M2 | exact_match |
| 140 | l.833 | native single-seed runs: 0.5685 / 0.3798 / 0.7656; 0.6020 / 0.6547 / 0.7966; 0.5779 / 0.5298 / 0.7832; 0.6343 / 0.5943 / 0.8121; TUSZ LaBraM 0.4752, 0.4754, 42,960 windows | same | `comparability.md` l.69–71, CA rows 256–259, MT | exact_match |
| 141 | Tab. app-tuev-seeds (12 cells + 3 means) | 0.6260 0.6366 0.6846 0.8358; 0.5971 0.5782 0.6985 0.8386; 0.6387 0.6404 0.7134 0.8513; means 0.6184 ± 0.0349, 0.6988 ± 0.0144, 0.8419 ± 0.0083 | 0.625957 0.636580 0.684601 0.835755; 0.597084 0.578195 0.698526 0.838584; 0.638660 0.640409 0.713350 0.851335; means recomputed | RUNS 491c3b55, 930fc363, 55ab79f8; CKPT | rounding_ok |
| 142 | Fig. published coordinates (13 baseline points, range bar, labels) | equal to Tab. published and Tab. app-tuev-seeds | same | PUB, RUNS | exact_match |
| 143 | Fig. published caption | exceeds all compared pretrained means (1.9M–369M); all five on ISRUC | true for κ | PUB | exact_match |
| 144 | Tab. same-pipeline (37 mean ± SD cells) | as printed | all 37 means and SDs equal the three-seed records; the higher initialisation is the one shown where both qualify | MT | rounding_ok |
| 145 | Tab. same-pipeline Couplet row, bold | 0.658, 0.467, 0.614 ± 0.014; TFM 0.627 bold on CHB-MIT | 0.6581; 0.4665; 0.6142 ± 0.0135; 0.6269 | MT | rounding_ok |
| 146 | l.967, Tab. app-repro-vs-reported (33 values) | 14 baseline families; all cells; ISRUC three rows above reported; CSBrain 0.8606 vs 0.9227 | same | PUB | exact_match |
| 147 | app:synthetic l.1020 | 34,500 signals; 1,600 / 100 / 400 / 200 per cell; depths, phases, noise levels | 5 × 3 × 2,300 = 34,500 | SYN | exact_match |
| 148 | Tab. app-synth-full (55 values) | all 11 rows | same | SYN | exact_match |
| 149 | l.1047 | ρ 0.791–0.968; 3.22°, 2.59°; AUC 0.526–0.661, 0.505–0.661; 13.63 / 25.81 / 29.88% at 2.00 / 4.50 / 3.25% | same | SYN | exact_match |
| 150 | l.1047 | 10 dB seed-0 models: AUC 0.510 / 0.660 / 0.719 and 0.902 / 0.981 / 0.992; phase 32.12 / 11.06 / 8.50 and 4.12 / 2.34 / 1.82 | 0.5096 / 0.6598 / 0.7191; 0.9020 / 0.9810 / 0.9917; 32.119 / 11.060 / 8.503; 4.116 / 2.340 / 1.822 | W5 json | rounding_ok |
| 151 | l.1047 | oracle recovery 0.050 / 0.595 / 0.984, 0.189 / 1.000 / 1.000, 0.595 / 1.000 / 1.000, 0.955 / 1.000 / 1.000; overlap ρ = −0.02; top ten below 5e−6 | 0.25 s column 0.050 / 0.189 / 0.595 / 0.955 confirmed; remaining values confirmed only through the earlier audit | LCA l.62, `paper-review-20261202.md` l.128–131, CA row 263 | exact_match |
| 152 | app:chbmit-readout l.1057 | 17,386 test, 21,184 validation, 31 recordings; shuffled 0.000000; Gaussian at most 0.000072 | same | CHB | exact_match |
| 153 | l.1057 | 0.18675 (val 0.03215) vs 0.01704 (five draws listed); +0.16971 [0.07453, 0.30981]; Closure 26.2–30.0% | same | CHB | exact_match |
| 154 | l.1057 | baseline Closure ranges: REVE 23.9–49.8; TFM 27.0–29.2; BIOT 26.8–37.4; LaBraM 32.3–59.0; CBraMod 38.8–264.3 | same (ranges over the listed seeds and initialisations) | CHB | exact_match |
| 155 | Tab. app-chbmit-readout (75 values) | five rows, 12 R² each, layers, full PR, Closure | same | CHB | exact_match |
| 156 | l.1077; Tab. app-tuev-controls top (15 values) | CBraMod stem 0.7381 / 0.6887 / 0.8622, 1.29M, 80 tokens; WavePatch and Couplet with and without augmentation | 0.738096 / 0.688659 / 0.862209, 1.2911M; 0.6378, 0.6387, 0.6932, 0.6846 | RUNS e6f294c7, 67a2c1b7, 1b48eb22, ad776179, 53d07a10 | rounding_ok |
| 157 | Tab. app-tuev-controls middle (15 values) | component ablation seed 2 | same | RUNS 55ab79f8, 04d31839, b2b022d7, 195d7f4c, abd035fc | rounding_ok |
| 158 | Tab. app-tuev-controls bottom (18 values) | fixed-checkpoint interventions, seed 0 | same | CA rows 220–225 (raw file `.local/legacy/…/diagnostics/full/summary.json`) | exact_match |
| 159 | l.1110 | erasure 0.6932 → 0.4629 vs 0.4711; excess +0.0081 / −0.0078; overlap 0.647 vs 0.141; tokenizer 0.6924 vs 0.6921; CHB-MIT +0.00003 [−0.00238, +0.00174], +0.00071 [−0.00059, +0.00286] | same; overlap 0.6471 vs 0.1406 | ERA md and json, CHB | exact_match |
| 160 | Tab. app-erase (60 values) | eight TUEV rows, two CHB-MIT rows | same | ERA, CHB | exact_match |
| 161 | Tab. app-encoder-readout (21 values) | scratch CBraMod 0.409 / 0.155 / 0.238; LaBraM 0.460 / 0.218 / 0.275; TFM reproduced 0.503 / 0.338 / 0.308; Couplet 0.589 / 0.378 / 0.414; fine-tuned LaBraM 0.312 / 0.206 / 0.226; CBraMod 0.469 / 0.295 / 0.333; TFM released 0.537 / 0.333 / 0.342 | same | RE, TFM, FT | exact_match |
| 162 | Tab. app-val-readout (48 values) and caption | all rows; 5 s encoder 0.665 / 0.281 / 0.378; 15,487 validation windows | same | TOK, RE, TFM, W5 | exact_match |
| 163 | Tab. design-study, Block 1 (12 values) | incl. envelope only 0.7036 (−0.0097), 1 s 0.7062 (−0.0072) | 0.703625, 0.706164; Δ −0.009726, −0.007186 | RUNS 04d31839, 0035fa1c | rounding_ok |
| 164 | Tab. design-study, Block 3 (10 values) | 0.6932; 5 s 0.6964 (+0.0031); H1 0.7040 (+0.0108); adapter 0.6126 (−0.0806); direct 0.6601 (−0.0331) | 0.693214; 0.696356; 0.703982; 0.612626; 0.660108 | RUNS ad776179, c1c3ed0b, 80ba96b1, 9e46a74f, 2069a1e9 | rounding_ok |
| 165 | Tab. design-study, Block 4 (6 values) | 0.6846; identity 0.6164 (−0.0682); transport 0.6969 (+0.0123), +24.9k | 0.684601; 0.616390; 0.696942; 1.2493M − 1.2244M | RUNS 491c3b55, b9ede947, 4c813e71 | rounding_ok |
| 166 | Tab. design-study, PAC vs AAC panel (15 values) | five datasets | same | AAC, RUNS ca8c8b2e, 0b4ba305, a6deedcf, 33d4496e | exact_match |
| 167 | Tab. design-study, window panel (20 values) | synthetic AUC and MAE; TUEV κ and BAcc; CHB-MIT PR and BAcc | same | W5 | exact_match |
| 168 | l.1286–1297 | text restating the panels; regression pair 0.6942 vs 0.6834 (+0.0108) | 0.694206; 0.683434; +0.010772 | RUNS 2039273e, 1fbb7097 | rounding_ok |
| 169 | Tab. app-window-200 (28 values); "three increase and four decrease" | seven datasets | same; Sleep-EDF, ADFD and TUEP increase | RUNS 0035fa1c, d82efb2c, ca32c729, 2f6953dd, 972ff053, d6742693, 00ad695d, eb7ac785, ad938659, c1513e05, ffb0ba46, 002f7317 | rounding_ok |
| 170 | app:aac-recall l.1324 | Closure 49.6 / 50.8 / 57.2 / 65.9%; 12 per-class recalls | same | CLO, AAC | exact_match |
| 171 | l.1328 | BIOT epochs (1, 1, 1; identity 3, 13, 1); historical references 0.3475 ± 0.0258, 0.5661 ± 0.0722, 0.6177; CBraMod 0.3169 ± 0.2050 (0.4148, 0.4546, 0.0813) | same | CA row 269, HOST | exact_match |
| 172 | Tab. app-hosts (45 per-seed values, 18 means and SDs) | all rows | all per-seed values equal the records at four decimals; means and SDs recomputed | HOST | rounding_ok |
| 173 | Tab. rotation-effect (21 native values, 4 BIOT rows) | native Δ +0.0682 / +0.0143 / +0.0054 / −0.0266 / +0.0100 / −0.0599 / −0.0266; BIOT +0.2012 / +0.1175 / +0.0044 / −0.1645 | +0.068210 / +0.014273 / +0.005428 / −0.026623 / +0.009996 / −0.059888 / −0.026631; +0.201229 / +0.117518 / +0.004446 / −0.164467 | IDC, RUNS, HOST | rounding_ok |
| 174 | Tab. transplants (22 values); Fig. rotation coordinates (11 bars, labels) | as printed; bar order and styles match the footnotes | same | HOST, IDC | rounding_ok |
| 175 | l.1559 | 0.611 vs 0.532 and 0.449; 0.3854 on three seeds and 0.3830 on the two shared with TFM (0.3538) | 0.6105; 0.5324; 0.4486; 0.3854; (0.3996 + 0.3665) / 2 = 0.3830; 0.3538 | HOST | rounding_ok |
| 176 | Tab. app-origins-strength (45 values) | five classes × three pairs with intervals | same | SRC | exact_match |
| 177 | Tab. app-origins-auc (63 values) | seven rows | same | SRC | exact_match |
| 178 | l.1610 | gates 0.02387, 0.003612, 0.001480; row thresholds 6, 10, 1.2, 0.6, 4.6, 3.0; 20 patches; seven sub-bands | same | MECH execution, plan | exact_match |
| 179 | l.1613; Fig. synth-confusion caption | "W recall is 0.63 and its misses are unassigned, not placed in another row"; "W misses go to Unassigned rather than another row" | of 26 δ–β W misses, 20 are unassigned, 5 are in N and 1 in T (same table, row δ–β W: 5 / 44 / 1 / 20) | MECH synthetic table; paper Tab. app-origins-synth | unsupported_statement |
| 180 | l.1613 | "For θ–γ and α–γ … most coupled W units are not detected as locked and fall into N" | θ–γ: 97 of 184 in N (53%); α–γ: 61 of 190 in N (32%), 74 stay in W, 55 unassigned | MECH synthetic table | unsupported_statement |
| 181 | Tab. app-origins-synth (60 values); Fig. synth-confusion (48 cells) | counts, recall, precision | same; precisions and recalls recomputed from the counts | MECH | exact_match |
| 182 | l.1772 | 0.1%; recall 0.90; 79.6%; 53.6%; 75th-percentile gate 22.5% and 1.1 / 3.0 / 19.0 / 76.9 | same | MECH | exact_match |
| 183 | Tab. app-origins-occ (10 rows, 150 values) | all rows | same | MECH | exact_match |
| 184 | Tab. app-origins-share (10 rows, 150 values) | all rows | same | MECH | exact_match |
| 185 | l.1823 | 69.5%, 83.5%, 30.1% vs 16.3%, 0.3% | same (0.0 + 2.2 + 14.1 = 16.3) | MECH | exact_match |
| 186 | Tab. app-origins-posthoc (44 values) | four rows | same | MECH | exact_match |
| 187 | l.1843; Tab. app-origins-label (63 values) and caption counts | 0.904, 0.427 vs 0.909, 0.538; 91 W windows; 377 / 1,575, 5,063 / 817, 1,711 / 17,254 | same | MECH | exact_match |
| 188 | Tab. app-origins-other (20 + 48 values) | window shares; θ–γ and α–γ occupancy by source | same | MECH | exact_match |
| 189 | l.1902 | within-class R² per class; pooled 0.224, 0.239; encoder Δ; ARTF +0.047 [+0.006, +0.175], +0.066 [+0.001, +0.142] | same | SRC Q2, PROF | exact_match |
| 190 | Tab. profile (28 values) | seven families × two seeds | same | PROF | exact_match |
| 191 | Fig. within-class coordinates (24 points, 48 bounds) and caption | all classes, rotation and identity, both seeds; pooled 0.224 / 0.068 and 0.239 / 0.097 | same; y positions match tick labels | SRC Q2, PROF | exact_match |
| 192 | l.2099; Tab. swap (56 values); Fig. swap (8 bars, 16 bounds) | κ, recalls, differences +0.072 [+0.051, +0.096], +0.071 [+0.039, +0.104], 0.440 [0.353, 0.512], 0.460 [0.378, 0.530] | same | SRC Q3, MECH swap | exact_match |
| 193 | l.2219–2225 | selection study text: 0.7134 / 0.6736 / 0.6706; probability 0.3; 13,664 of 46,091; 80 blocks; recalls 0.215 vs 0.028, 0.833 vs 0.736, 0.666 vs 0.599; 0.0256; −0.016; 0.090; 0.5791 vs 0.6532; −0.023; −0.003; 0.193–0.197 | same | SEL, SEL plan | exact_match |
| 194 | Fig. extension coordinates (4 + 7 points, 22 bounds) and caption | as printed | same | SEL | exact_match |
| 195 | Tab. select (44 values, P labels) | T0–T3, S0–S2 | same; daggers agree with "not resolved" in the record | SEL | exact_match |
| 196 | Fig. glance coordinates (8 + 12 bars) and caption | −0.0007, 0.229, 0.344, 0.374, 0.374, 0.453, 0.476, 0.492; token readouts | same | PWR, CLO, TOK | exact_match |
| 197 | app:feature-families; Tab. app-feature-families (24 values) | 16 / 10 / 11 / 7 / 5 / 14 descriptors; four datasets | same | FP | exact_match |

Appendix numbers compared in section B and C: about 1,500 (all table cells of the listed tables), well above the 150 required.

## Counts per status

| Status | Rows |
|---|---:|
| exact_match | 146 |
| rounding_ok | 43 |
| number_mismatch | 0 |
| config_mismatch | 0 |
| aggregation_mismatch | 0 |
| missing_evidence | 2 |
| unsupported_statement | 6 |

(197 rows in total. The six unsupported_statement rows are four distinct issues: rows 50 and 74; row 13; rows 41 and 179, the same sentence in the main text and the appendix; row 180.)

## Non-matching items

1. **Rows 50, 74 (unsupported_statement).** §5, principle 2: "Coupled pathological units persist over a median of nine slow cycles, consistent with repeated complexes"; §3.2: "persistence is 55.9% sustained, 33.7% intermediate, and 10.4% brief (median nine slow cycles) … background units are 81.8% brief (median two cycles)".
   Record: the 9 and 2 are the median number of δ cycles found in the 5 s window of a coupled unit (`_cep` counts slow-phase wraps; `mechanism_grid.py` reports it as `slow_cycles`). It does not measure how long coupling lasts. Persistence is the participation ratio over the 20 patches; its median for pathological units is 10.5 patches (`tuev-mechanism-grid-20261214.json`, `grid/rule_conditions_post_hoc/delta-beta/pathological/median`).
   Corrected wording, §5: "Windows of coupled pathological units contain a median of nine δ cycles (two for background), and 55.9% of these units are sustained, consistent with repeated complexes". §3.2: "… and 10.4% brief (their windows hold a median of nine δ cycles) … background units are 81.8% brief (median two δ cycles per window)".

2. **Row 13 (unsupported_statement, wording).** Introduction: "Whole-epoch PAC predicts class (κ = 0.344), adds +0.102 κ over 30 band-power features (AAC +0.078), and adds +0.018 area under the ROC curve (AUC) over 96 frequency summaries."
   Record: +0.018 [+0.008, +0.030] is the pooled pathological-versus-background AUC only (`tuev-source-attribution-20261213.md`); the non-brain increment is +0.002.
   Corrected wording: "… and adds +0.018 AUC over 96 frequency summaries for pathological versus background windows."

3. **Rows 41, 179 (unsupported_statement, wording).** Appendix `new:app:origins`: "W recall is 0.63 and its misses are unassigned, not placed in another row"; Fig. synth-confusion caption: "W misses go to Unassigned rather than another row"; §3.2: "waveform recall 0.63, misses unassigned".
   Record: the paper's own Tab. app-origins-synth row δ–β W reads N 5, W 44, T 1, unassigned 20, so 6 of the 26 misses are in another row.
   Corrected wording: "W recall is 0.63; 20 of its 26 misses are unassigned (5 fall in N, 1 in T)". Main text: "waveform recall 0.63, most misses unassigned".

4. **Row 180 (unsupported_statement, wording).** Appendix: "For θ–γ and α–γ the harmonicity indicator fails: most coupled W units are not detected as locked and fall into N".
   Record: θ–γ 97 of 184 coupled W units fall into N; α–γ 61 of 190 (74 stay in W, 55 are unassigned).
   Corrected wording: "… many coupled W units are not detected as locked and fall into N (97 of 184 and 61 of 190)".

5. **Row 10 (missing_evidence).** "Spikes last 20–70 ms, sharp waves 70–200 ms" (Kane et al. 2017), used in the Introduction and §5. No repository record transcribes these values. They agree with the IFCN glossary as generally cited; add a transcription to `papers/icml2027/evidence/pac-origins-20261213.md` or check the source once before release.

6. **Row 138 (missing_evidence).** Appendix l.828: "REVE's Table 13 notes that its evaluation excluded a potential chin electrode in the baseline code". Not present in `op-published-baselines-20261205/c-reve-tfm.md` or any evidence file. Wording stands if confirmed against the REVE paper.

## Notes on method

- Ledger values were read from `experiments/runs.csv` by record id and differences were recomputed from the unrounded scores.
- Table means and sample SDs (TUEV seeds, host transplants, shared-protocol baselines) were recomputed from per-seed records.
- Figure coordinates were compared number by number with the same source as the corresponding table, including the mapping of y positions to tick labels.
- The closed-form expressions of Fig. nesting-morphology were evaluated numerically to confirm the caption.
- The operator-trace caption was checked against the saved trace arrays and the seed-2 checkpoint's filter edges.
- No file other than this report was written.
