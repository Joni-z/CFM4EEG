# PAPER_PLAN — Couplet preprint, v5 (2026-12-15)

Venue ICML 2027 (`\usepackage[preprint]{icml2027}`), main body at most 8 pages, appendix unlimited, anonymous.
Title (fixed): *Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization*. Model name: **Couplet**.
Source of truth: `.local/workspace/maintenance/research-framework-20261215/framework.md` (section 11 overrides), `evidence-map.md`.

## Thesis
Cross-frequency coupling measured in clinical scalp EEG is almost never rhythm nesting. It concentrates in pathological periodic discharges and is the cross-band phase structure produced by discharge morphology. Released foundation-model tokenizers read it worse than their encoders do; writing the local coupling phase into the token makes it readable at the token level while the other feature families are kept. The simplest structure selected by ablation, Couplet (1.2M parameters, no pretraining), reaches or exceeds large pretrained models.

## Four contributions
1. **Measurement.** A source-by-mechanism decomposition of coupling on labelled clinical EEG: nesting is rare (0.1% of coupled δ–β units at the 90th-percentile gate, 1.1% at the 75th), coupling concentrates in periodic discharges, and what marks them is a sustained, repeatable cross-band phase pattern.
2. **Representation.** Where EEG models represent coupling: released LaBraM and CBraMod tokenizers read δ–β PAC worse (0.083 / 0.151) than their encoders (0.283 / 0.383); an explicit local coupling phase makes it readable at the token (0.391–0.444) with the other feature families kept; the model depends on each window's own coupling.
3. **Design.** Principles from the measurement, then the simplest structure selected by ablation: keep the coupling phase, a 0.25 s moment, all lower bands, no source selection.
4. **Use.** A 1.2M-parameter scratch model competitive on clinical benchmarks, with the gain from explicit coupling largest where labels are defined by discharge morphology.

## Section plan (main body)
| # | File | Section | Budget | Floats |
|---|---|---|---|---|
| 0 | 01_abstract | Abstract | 170 words, at most 6 numbers | — |
| 1 | 02_intro | Introduction | 600 words | — |
| 2 | 03_related | Related Work | 250 words | — |
| 3 | 04_coupling | What Coupling Is in Clinical EEG | 800 words | fig_nesting, fig_origins |
| 4 | 05_couplet | Couplet | 550 words + equations | fig_arch |
| 5 | 06_representation | How Models Represent Coupling | 700 words | fig_profile, fig_stage |
| 6 | 07_design | Which Design Choices Matter and How Well It Works | 650 words | tab_design, tab_published |
| 7 | 08_conclusion | Conclusion | 100 words | — |

Appendix: implementation and proof; operator trace; datasets, protocols, full benchmark tables; synthetic assays; diagnostics; extended ablations; rotation across tasks; transplants; source and mechanism tables; within-class readout, swaps, coupling selection (T1–T3, S2); repetition descriptor; glance figure; feature-family increments.

## Claims–evidence matrix
| Claim | Evidence (record) | Where |
|---|---|---|
| PAC carries label information | TUEV κ 0.344; +0.102 over 30 band-power features; CHB-MIT AUC-PR 0.187 vs 0.017; validation family increments TUSZ +0.018, IIIC +0.057, ISRUC +0.006 | §3.1 |
| Coupling concentrates in periodic discharges | GPED 4.37×, PLED 1.89× background; non-brain 1.15× / 0.98×; AUC increments GPED +0.021, PLED +0.024 | §3.2, fig_origins |
| Nesting is rare | 0.1% (q90), 1.1% (q75) of coupled δ–β units | §3.2 |
| Sustained repeatable phase pattern marks periodic discharges | sustained 55.6% GPED, 60.5% PLED, 2.1% background; repetition descriptor AUC 0.84/0.88/0.80/0.91, scrambled 0.21/0.42 | §3.2 |
| Released tokenizers read PAC worse; encoders recover it | stage comparison 0.083→0.283, 0.151→0.383; Couplet 0.391→0.589 | §5, fig_stage |
| Rotation raises token PAC readout, other families kept | preregistered profile +0.156 / +0.142; H2 9 of 10 | §5, fig_profile |
| Readable in transient and unassigned windows | +0.093/+0.123, +0.053/+0.042 | §5, fig_stage |
| Model depends on each window's coupling | swaps 0.685→0.173, 0.713→0.182; same-class 0.245, 0.253 | §5 |
| Keep phase | 0.7134 vs 0.6618 vs 0.6005; PAC − AAC +0.0315 | §6, tab_design |
| 0.25 s selected | 1 s 0.7062 vs 0.7134; 5 s 0.6964 vs 0.6932 | §6 |
| No learned selection | pair gate −0.004, source gate +0.013, intervals include zero | §6 |
| Competitive at 1.2M | TUEV κ 0.7134 vs CSBrain 0.6833; ISRUC κ 0.7680 vs REVE 0.7500; same pipeline +0.113 / +0.030 / +0.029 / +0.014 | §6, tab_published |
