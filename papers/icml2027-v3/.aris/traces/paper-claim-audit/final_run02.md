# Reviewer trace: paper-claim-audit, final re-audit after owner rewrite

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: a58e6dc3ec756a86d
- saved: 2026-12-14T19:27:48.121559Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

**Re-audit of `/Users/mr.z/Projects/CFM4EEG/cfm-operator/papers/icml2027-v3/main.tex`** (rewritten version, 2,306 lines; read from scratch, read-only)

## 1. Claims checked (approximate counts)

- **Main body** (abstract to Conclusion, Table 1, the phase table, all three pgfplots figures and both image-figure captions): about 400 numbers and about 25 direction, superlative or count statements.
- **Required appendix paragraphs** ("Coupling-selection study" with its table, "Seed counts and sources", "Training recipe"): about 75 numbers.
- **Spot checks elsewhere in the appendix:** about 90 numbers (the seeds table, three cells of the shared-protocol table, and the full design-study and rotation-effect tables).

No number_mismatch, config_mismatch or aggregation_mismatch was found. Every number in the audited scope traces to the evidence apart from the two missing_evidence rows in section 2. The statements you asked about come out as follows:

- **"κ = 0.7134, above every compared author-reported pretrained model"** (abstract, Introduction): true for κ. The highest baseline is CSBrain at 0.6833, and the three-seed mean 0.6988 is also above it.
- **ISRUC κ 0.7680 and weighted F1 0.8198 "above every compared … mean":** true (REVE-Base 0.7500, CBraMod 0.8011).
- **"Raising TUEV κ from 0.6706 to 0.7022":** true; same seed and same L40S environment, difference 0.03165.
- **"T2 is the only arm whose paired interval lies above zero":** true on TUEV (T1 [−0.033, 0.028], T3 [−0.017, 0.047]).
- **"PAC also scores above AAC on TUSZ, ISRUC and enriched CHB-MIT":** true (+0.0154, +0.0234, +0.0279).
- **"PLED recall rising from 0.379 to 0.654":** true, AAC to PAC.
- **Additive coefficients "improve over no rotation" (0.7041 vs 0.6608):** true.
- **"Reduces the injection drop at a larger cost in clean AUC-PR":** true (0.016 against 0.090).
- **T0 sentence added to the appendix:** 0.7134 (MI210), 0.6736 (A100) and 0.6706 (L40S) all match the ledger.
- **"72 features" for the conference version:** matches `citation-audit.md` line 61.

## 2. Claims that are not exact or rounding matches, or are unsupported as worded

| Line | Claim | Evidence | Class | Fix |
|---|---|---|---|---|
| Abstract (82), Intro (~98) | "coupling phase outperforms **every** alternative rotation reference on TUEV" | True for own-band phase (−0.1128), magnitude-only (−0.0516), AAC (−0.0315) and identity. But the paper's own design-study table (line 1226) and the experiment card F5 show a harmonic H1 rotation reference scoring above CfFT's rotation: 0.7040 vs 0.6932, +0.0108, seed 0. | ambiguous_mapping: literally true only if the H1 reference counts as "coupling phase" | Name the references: "outperforms own-band phase, magnitude-only and AAC rotation". Contribution 3 already avoids "every". |
| Abstract (82), Intro (~98), Contribution 2, Conclusion (~731) | "at no cost to other descriptors / the other descriptor families" | `feature-profile-tuev-20261213.md`: all ten family-by-seed point estimates are positive, but the preregistered non-inferiority test failed for complexity in seed 0 (lower bound −0.024 against the −0.02 margin). The body (~line 541) says "9 of 10". | ambiguous_mapping: true on point estimates, not established by the preregistered test in 1 of 10 | State it on the tested basis, for example "with every other family's readout also rising (non-inferiority held in 9 of 10 tests)". |
| ~430 | "Across 14 baseline families … CfFT leads on TUSZ … and IIIC" | Shared-protocol table: CfFT is highest on both (0.658 vs at most 0.545; 0.467 vs at most 0.436). But only 13 families have a TUSZ score (LaBraM is "--") and 12 have an IIIC score (EEGNet and EEGConformer are "--"). | ambiguous_mapping (count) | "leads all baselines with a score on TUSZ (13) and IIIC (12)". |
| ~430 | TUEV "weighted F1 0.8513 … exceeding every compared … model (highest weighted F1 0.8451, REVE-Base)" | True for the reported seed-2 run. The seeds table gives a three-seed mean weighted F1 of 0.8419, below 0.8451, and the sentence gives the three-seed mean only for κ. | ambiguous_mapping: true as worded, but only for the selected seed | Keep the claim on κ, where it holds for both the run and the mean, or give the weighted-F1 mean beside it. |
| Intro (~100), Contribution 4 | "Source-directed gating leaves TUEV κ unchanged" | T1 −0.004 and T3 +0.013, both intervals include zero. Section 5.2 and the figure caption say "unchanged within its intervals". | ambiguous_mapping (wording) | Use the Section 5.2 wording. |
| ~718 | "nearly all coupled δ–β units are broadband-aligned (0.3% low)" | `tuev-mechanism-grid-20261214.md`: low 0.3 / intermediate 33.4 / high 66.2. The mechanism paragraph in Section 3.2 uses "broadband-aligned (59.8% high)". | ambiguous_mapping | "only 0.3% have low broadband alignment". |
| 322 (operator-trace caption) | "seed 2"; event "near 2.4 s" | No listed evidence file records the checkpoint seed or event time. SPSW, F4–C4, 3.1–4.3 Hz and 20–28 Hz appear only in `presentations/20261211-group-meeting/make_operator_figure.py`. | missing_evidence | Record the checkpoint, window, channel and event time in an audit note. |
| 812 | "CBraMod, CSBrain and TFM use five seeds, EEGPT three" | `citation-audit.md` confirms LaBraM (five), BIOT (five, Tables 2–3) and REVE (ten TUEV models) only. | missing_evidence | Add those four counts and their source tables to `published-baselines.md`. |

## 3. Files opened in this pass

- `papers/icml2027-v3/main.tex`: the full main body, the three required appendix paragraphs, and the seeds, shared-protocol, design-study and rotation-effect tables.
- `docs/3-experiments.md`: card F5.
- `papers/icml2027/evidence/citation-audit.md` and `claims.csv`.

All other values were compared against the evidence read in the first pass, none of which has changed:

- **Audits:** `pac-power-increment`, `cfc-pac-closure`, `cfc-erase`, `pac-readout-chbmit-twoaxis`, `pac-token-readout-twoaxis` (JSON), `tuev-source-attribution`, `tuev-mechanism-grid`, `feature-profile-tuev` and its preregistration, `cfft-aac-control`, `injection-controls-torch`, `identity-controls`, `pac-window-5s`, `coupling-selection` and its plan, `tuev-main-checkpoint`, `feature-priors-step1`.
- **Ledger and docs:** `experiments/runs.csv`, `experiments/two-axis.md`, `docs/2-method-data.md`.
- **Paper evidence:** `published-baselines.md`, `main-table.csv`.

## 4. Verdict

Overall verdict: WARN
