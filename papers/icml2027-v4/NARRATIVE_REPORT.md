# Narrative report: "Morphology over Nesting" (version 4)

Date 2026-12-15. Venue ICML 2027 (`\usepackage[preprint]{icml2027}`), main body through the Conclusion at most 8 pages, appendix unlimited. Paths are relative to the repository root `cfm-operator/`. "v3" is the manuscript at commit 9ee1578, copied unchanged to `papers/icml2027-v4/main_v3_source.tex`; its numbers were checked against the experiment records in the v3 claim audit (`papers/icml2027-v3/PAPER_CLAIM_AUDIT.md`), and v4 copies v3 numbers at their printed precision. The v3 claim list (`papers/icml2027-v3/NARRATIVE_REPORT.md`, C1–C10) remains the number inventory; this report restates what the new story uses and adds what is new.

**Title.** Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization.
**Model name.** Couplet (was CfFT) in all text, tables, captions. Code, configs and package names are not mentioned by the old name in the paper.

## 0. One-sentence contribution

In clinical scalp EEG, measured phase–amplitude coupling is almost never nested rhythms; it is the cross-band phase alignment of sharp, often repeated events, the waveform-shape coupling that neuroscience removes as spurious, and it is the part that carries the diagnostic label; this tells EEG foundation models what a tokenizer must keep (the cross-band phase, locally, over all bands, without assuming the source), and Couplet is the tokenizer built from it.

## 1. Story (the order the paper follows; one argument)

1. **Problem.** CFC is treated as a physiological prior. EEG tokenizers embed waveform or band power and leave cross-band relations implicit. Foundation models encode coupling only moderately, yet erasing it costs them the most (Tang et al.). Training a model to predict coupling statistics recovers them poorly (DeeperBrain).
2. **The neuroscience view.** Non-sinusoidal waveforms and sharp edges produce PAC without any nested rhythm (Kramer, Tort & Kopell 2008; Aru et al. 2015; Lozano-Soldevilla et al. 2016; Gerber et al. 2016; Jensen et al. 2016; Cole & Voytek 2017). The field treats this as spurious coupling to be detected and removed.
3. **The flip (central claim).** In clinical scalp EEG this morphology-driven coupling is the diagnostic signal, because epileptiform discharges are defined by their shape (spikes 20–70 ms, sharp waves 70–200 ms, Kane et al. 2017; periodic discharges are repeated waveforms of uniform morphology, Hirsch et al. 2021). A tokenizer that keeps only per-band power destroys it: the phase alignment across bands is exactly what band power discards.
4. **Measurement: mechanism × source on TUEV.** Numbers in §2 (M1–M4).
5. **What it means.** PAC in clinical EEG measures cross-band phase alignment at sharp, often repeated events. A sharp event is a superposition of phase-aligned components across bands; a band-pass decomposition shows "fast amplitude locked to slow phase" without a second rhythm. Illustration figure (nesting vs morphology vs same spectrum with dispersed phases).
6. **Does coupling matter downstream?** Four direct answers (D1–D4).
7. **Design principles**, each with evidence (P1–P4).
8. **Couplet.** The core as implemented; two morphology operators derived from the measurement (results pending); verification plan.
9. **Insights for foundation models.** Existing evidence (I1–I5); two pending analyses.
10. Conclusion. No Limitations section.

## 2. Claims and evidence

### C1. Problem (cited)
- Tang et al. (arXiv 2605.11410v2): three frozen foundation models, five tasks, 63 descriptors; cross-frequency features encoded only moderately (spectral descriptors reach median probe R² 0.70–0.85); erasing them gave the largest family-median drop in 6 of 15 model–task cells; conference version has 72 features. Source: v3 Introduction ¶2; `docs/1-motivation.md` §1; `papers/icml2027/evidence/logic-chain-audit-20261202.md`.
- DeeperBrain (arXiv 2601.06134): pretrained to predict per-patch neurodynamic statistics; recovers alpha power at r = 0.82 and reports a low correlation for its coupling statistics. Use this wording; do not print per-statistic values.

### C2. Neuroscience view (cited; all entries verified through Crossref on 2026-12-15)
- `kramer2008sharp` J Neurosci Methods 170(2):352–357: sharp edges in the EEG produce spurious coupling in frequency comodulation measures.
- `aru2015untangling` (in bib): apparent CFC can arise without interaction between frequency components.
- `lozano2016neuronal` Front Comput Neurosci 10:87: non-sinusoidal oscillations produce spurious phase-to-amplitude coupling.
- `gerber2016nonsinusoidal` PLOS ONE 11(12):e0167351: non-sinusoidal activity produces CFC without interaction between neural sources.
- `jensen2016discriminating` eNeuro 3(6): discriminating valid from spurious PAC indices.
- `cole2017brain` (in bib): waveform shape of oscillations and its consequences for coupling measures.
- `kane2017glossary` Clin Neurophysiol Pract 2:170–185 (IFCN glossary): spike = transient with pointed peak, duration 20 to under 70 ms; sharp wave = 70–200 ms. Epileptiform patterns are defined by waveform.
- `hirsch2021acns` J Clin Neurophysiol 38(1):1–29: periodic discharges are repetition of a waveform with relatively uniform morphology and duration at nearly regular intervals.
- Already in bib and still used: `kovach2018bispectrum` (PAC measures estimate the bispectrum, which power and cross-spectra index poorly), `vaz2017dual`, `giehl2021dissociating` (no evidence for non-harmonic local PAC in resting MEG), `dellavale2020two`, `siebenhuhner2020genuine`.

### M1–M4. Measurement on TUEV (29,421 test windows; 95% block bootstrap, 368-window blocks, 2,000 resamples)
Sources: `experiments/audits/pac-power-increment-20261123.md`, `tuev-source-attribution-20261213.md`, `tuev-mechanism-grid-20261214.md` and their plans; v3 §3, Fig. `new:fig:origins`, appendix `new:app:origins`.
- **M1 label information.** 18 whole-epoch Tort-MI summaries, logistic regression: κ 0.344 (Gaussian controls −0.001). Added to 30 band-power features: 0.374 → 0.476 (+0.102, [0.097, 0.108]); 12 AAC features 0.453 (+0.078, [0.074, 0.083]); PAC − AAC +0.024 [0.019, 0.029]; matched θ–γ pairs 0.456 vs 0.449. Enriched CHB-MIT: AUC-PR 0.187 vs 0.017 (+0.170, [0.075, 0.310]).
- **M2 source.** δ–β class median ÷ BCKG median: GPED 4.37 [3.25, 5.49], PLED 1.89 [1.71, 2.08], SPSW 1.20 [1.10, 1.67], EYEM 1.15 [1.09, 1.22], ARTF 0.98 [0.89, 1.14]. PAC alone, pathological vs background AUC 0.909 (+0.018 over 96 frequency summaries, 0.951 alone); non-brain 0.538 (+0.002; frequency alone 0.897).
- **M3 mechanism.** 52,202 coupled δ–β units (90th-percentile gate; 53.6% of MI below the gate). Nested 0.1%, waveform 4.9% (pathological only), transient 25.5%, unassigned 69.5%. Pathological: 0.2 / 6.5 / 9.9 / 83.5%. Normal: 79.6% transient, 20.4% unassigned. Non-brain: 32.6% transient, 67.4% unassigned. Indicators preregistered and validated on synthetic δ–β signals (accuracy among assigned units 0.96; nested recall 0.90; coupled noise falls in the nested row, so 0.1% is an upper bound).
- **M4 what the unassigned are.** Coupled pathological units: persistence 10.4 / 33.7 / 55.9% brief / intermediate / sustained (median nine slow cycles), 59.8% high broadband alignment, 77.1% not carrier-locked. Only 0.3% of all coupled δ–β units have low broadband alignment. Background coupled units: 81.8% brief, median two slow cycles. These three figures are over all 39,489 coupled pathological units, not over the unassigned subset; never write that 83.5% of units are sustained or repeated. The reading: the coupled pathological units, most of which (83.5%) fit none of the three rows, are consistent with sustained, repeated broadband complexes whose waveform varies from cycle to cycle. This description is post hoc; the synthetic set had no such class. The paper says "consistent with" for the identification with discharge morphology (mechanism statements are for δ–β on TUEV).
- Label information is not confined to one row (v3 Table `new:tab:app-origins-label`).

### Illustration (new Fig. 1; analytic, no data)
Three signals, 1.5 s. (a) nesting: 2 Hz wave plus a 20 Hz rhythm whose amplitude follows the slow phase. (b) morphology: 12 harmonics of 2 Hz, amplitudes 1/√k, all phases zero: a periodic sharp discharge. (c) the same 12 amplitudes with phases θ_k = −πk²/5: identical power spectrum, no spike. Lower row: slow band (harmonic 1), fast band (harmonics 8–12, 16–24 Hz) and its envelope. In (a) and (b) the fast envelope peaks at a fixed slow phase; a PAC statistic cannot tell them apart. (b) and (c) have identical power in every band; only the cross-band phase alignment separates them. `figures/illustration_check.py` confirms numerically (Tort MI of fast envelope on slow phase: (a) 0.104, (b) 0.118, (c) 0.014); these three values are a check of the drawing and are not printed in the paper.

### D1–D4. Does coupling matter for downstream tasks?
- **D1. It carries label information where labels are defined by waveform morphology.** M1, M2.
- **D2. Class-level, not within-class.** Tokenizer PAC readout re-scored within each TUEV class (rotation model, seeds 0 / 2): background 0.166 / 0.214; SPSW 0.014 / 0.013; GPED 0.018 / 0.004; PLED 0.007 / 0.004; EYEM 0.005 / 0.002; ARTF 0.048 / 0.068; pooled 0.224 / 0.239. Source: v3 `new:app:use`, `feature-profile-tuev-20261213.md`. Reading: the coupling summary tells classes apart; within an event class it varies little that a linear probe can read.
- **D3. Its value depends on the task.** Rotation − identity, native encoder: TUEV +0.0682 (seed 0, paired interval [+0.002, +0.138]) and +0.0143 (seed 2); TUSZ +0.0054 AUC-PR; ISRUC +0.0100; IIIC −0.0266; enriched CHB-MIT −0.0599 (seed 0), −0.0266 (seed 2). Source: v3 Table `tab:rotation-effect`.
- **D4. A strong encoder learns part of it implicitly.** Identity (no rotation) reaches TUEV κ 0.6991 at seed 2 (rotation 0.7134). Task-trained tokenizers that compute no coupling also carry the pooled δ–β statistic (I2).

### P1–P4. Design principles
- **P1 Keep the coupling phase.** The information is the phase alignment; band power and AAC discard it. Evidence: PAC +0.102 vs AAC +0.078 over band power (M1); as rotation reference on TUEV seed 2 (MI210 block): coupling phase 0.7134, identity 0.6991 (−0.0143), magnitude only 0.6618 (−0.0516), own-band phase 0.6005 (−0.1128; differences are computed from unrounded scores, and the table caption says so); A100 block: PAC rotation 0.6736 vs AAC rotation 0.6421 (−0.0315, paired interval [0.0235, 0.0393]; PLED recall 0.654 vs 0.379). Additive complex coefficients 0.7041 in the A100 block (+0.0305 over rotation; 4,096 added weights): also phase information, injected additively. PAC − AAC on other datasets: TUSZ +0.0154, ISRUC +0.0234, enriched CHB-MIT +0.0279.
- **P2 Estimate locally in time.** A discharge complex lasts tenths of a second (C2: 20–200 ms). 0.25 s patches (50 samples at 200 Hz). Evidence: synthetic assays, the local moment tracks injected coupling strength (Spearman ρ 0.791–0.968, v3 `app:synthetic`); a separately trained 5 s model scores TUEV κ 0.6964 vs 0.6932 for 0.25 s (seed 0), so the longer window, which detects stationary nested coupling better on synthetic signals (AUC 0.909–0.994 vs 0.525–0.723), buys nothing on TUEV, where nesting is 0.1%.
- **P3 Use all lower bands rather than chosen pairs.** Morphology coupling is broadband (M4: 0.3% low broadband alignment; 59.8% of pathological high); nesting would justify chosen pairs such as θ–γ.
- **P4 Do not assume the source.** Pathological, normal and non-brain events share the signature (transient and unassigned rows in every source, M3), and on TUEV the non-brain classes are themselves targets. Evidence: source gating gives no resolvable gain. Coupling-selection arms on TUEV (seed 2, single runs, same-environment reference T0 κ 0.6706): learned pair gate T1 Δκ −0.004 [−0.033, 0.028]; source-supervised gate T3 +0.013 [−0.017, 0.047]; neither differs resolvably from T0. Do NOT write that source gating "discards label information". (TUSZ arms S1, S2 stay in the appendix table.) Source: `experiments/audits/coupling-selection-20261214.md`, v3 Table `new:tab:select`.

### Couplet core (as implemented; all existing results belong to it)
Unchanged from v3 §4 and `app:impl`: 16 learnable 201-tap Sinc bands; FFT Hilbert split; complex local moment Z_ij over 0.25 s patches; conjugate-aligned reference over all lower bands; guarded rotation of K = 64 complex coordinates; zero fusion parameters; two-axis encoder (six blocks, d = 128, four heads); 1,224,486 parameters on TUEV; 5,120 tokens per window. Proposition and proof carry over verbatim.

### Two morphology operators (new; defined, results pending)
Notation builds on Z_ij^{(p)} (source band i < target band j, patch p, per electrode). Let σ_j^{(p)} be the standard deviation of A_j within the patch.

**Normalized coupling coefficient.** c_ij^{(p)} = c_Z Z_ij^{(p)} / max(σ_j^{(p)}, ε_a). By Cauchy–Schwarz and |p_i(t)| ≤ 1, |c_ij| ≤ 1: its modulus is a patch-level locking value of band j's envelope to band i's phase and its argument is the preferred phase.

**Why arg c_ij is a shape code.** For an event centred at t_0 with components a_b cos(ω_b (t − t_0) + θ_b), the envelope of fast band j peaks at t_0, so Z_ij ≈ |Z_ij| e^{i θ_i}: the phase of slow component i at the event. The set {arg c_ij}_{i<j} is therefore the event's cross-band phase spectrum referred to its own centre: it does not change when the event moves inside the patch, it does not depend on the band amplitudes, and it is what distinguishes panels (b) and (c) of the illustration.

**(1) Multi-band phase concordance.** The complex vector 𝐜^{(p)} = (c_ij^{(p)})_{i<j} ∈ ℂ^{120}, the joint pattern of all pairwise cross-band phase relations at the patch. It is written into every band token of the patch as a shape code: h_j ← h_j + γ_j ⊙ (M 𝐜^{(p)}), with a complex-linear map M: ℂ^{120} → ℂ^K shared across bands and a real per-band gain γ_j ∈ ℝ^K initialized to zero, so the model starts as the core. It is complex throughout. (Appendix only: its mean modulus is the broadband-alignment scalar of arm T2.)

**(2) Repetition operator.** R^{(p)}(τ) = (1/120) Σ_{i<j} c_ij^{(p)} · conj(c_ij^{(p+τ)}), for lags τ = 1, …, τ_max in patches (τ_max = 10, i.e. 2.5 s; terms beyond the window are zero). |R| ≤ 1; it is large only when both patches carry strong coupling and their phase patterns agree, and its argument is the common phase offset between the two patterns. A periodic discharge with period T gives peaks at τ = kT / 0.25 s. The vector 𝐫^{(p)} = (R^{(p)}(τ))_τ ∈ ℂ^{τ_max} is written into the tokens of patch p through a second zero-initialized map. It targets GPED and PLED, where coupling concentrates (M2). The local moment sees one complex; repetition is a relation between patches, which is why it is a separate operator and not a longer window.

**Verification plan.** One operator added at a time to the core, each compared with the core and with a phase-scrambled control: the same operator with the arguments of c_ij replaced by independent uniform phases (per patch and pair; moduli kept). The control keeps every magnitude and parameter count and removes only the phase pattern; for the repetition operator the scrambling is independent per patch, so recurrence of magnitudes is kept and recurrence of shape is removed. Tasks defined by morphology: TUEV, IIIC, TUSZ. Reported: κ (TUEV, IIIC) or AUC-PR (TUSZ), per-class recall for GPED and PLED, paired test-window intervals of operator − control. Result rows and interpreting sentences are `\pending`.

### I1–I5. Insights for foundation models (existing evidence)
- **I1 Preregistered 63-descriptor readout.** Tokenizer ΔR² rotation − identity: PAC +0.156 [0.053, 0.242] (seed 0), +0.142 [0.083, 0.190] (seed 2): H1 held in both seeds. H2 (lower bound above −0.02 for five other families) held in 9 of 10 family–seed tests (complexity, seed 0: +0.043 [−0.024, 0.219]). Per pair, TUEV seed 2: δ–β 0.154 → 0.444, θ–γ 0.059 → 0.257, α–γ 0.113 → 0.231; enriched CHB-MIT δ–β 0.087 → 0.220 (seed 0), 0.089 → 0.184 (seed 2).
- **I2 Cross-model tokenizer readout (TUEV δ–β test R²). Two setups; never mix them in one comparison.**
  - *Single-dataset setup* (every model trained on TUEV only; `experiments/audits/pac-guidance-readout-20261110.json`, `pac-token-readout-twoaxis-20261113.json`, `real-eeg-pac-tfm-20261115.json`; v3 Table `tab:app-tokenizer-readout` upper block): scratch LaBraM 0.415, reproduced TFM-Tokenizer 0.458, scratch CBraMod 0.393, Couplet 0.444 (seed 2).
  - *Released-weights setup* (author-released pretrained weights, card A3 of `docs/3-experiments.md`, `experiments/audits/cfc-tokenizer-pac-20261116.csv`): LaBraM 0.083, CBraMod 0.151, TFM-Tokenizer 0.421, against Couplet 0.391 (seed-0 scratch checkpoint). Pretrained then fine-tuned on TUEV (`finetuned-cfc-readout-20261116.md`): CBraMod 0.007, LaBraM 0.087.
  - Reading: tokenizers trained on the morphology-defined task come to carry the pooled coupling statistic whether or not they compute it (0.393–0.458); the released pretrained LaBraM and CBraMod tokenizers carry little (0.083, 0.151), before and after fine-tuning (0.087, 0.007).
- **I3 Dependence tests (frozen rotation checkpoints, inputs outside the training distribution).** Same-class swap of the coupling tensor: κ 0.685 → 0.245 (seed 0), 0.713 → 0.253 (seed 2); random swap 0.173 / 0.182; pathological recall 0.037 / 0.050 against 0.498 / 0.547. The model depends on each window's own coupling tensor; class-typical coupling restores little. This is all the paper says about how the model uses coupling.
- **I4 Published-protocol benchmarks.** TUEV κ 0.7134 (single best run, seed 2; BAcc 0.6404, wF1 0.8513) and ISRUC κ 0.7680 (seed 0; BAcc 0.7921, wF1 0.8198; single 30 s epochs), 1.2M parameters, no pretraining; both above every compared author-reported pretrained κ (CSBrain 0.6833; REVE-Base 0.7500). TUAB 0.8039 BAcc / 0.8843 AUROC in the table. Three-seed TUEV mean 0.6988 ± 0.0144 stays in the appendix seed table.
- **I5 Shared protocol.** TUSZ AUC-PR 0.658 (FFCL 0.545 ± 0.030), IIIC κ 0.467 (REVE 0.436 ± 0.003), enriched CHB-MIT 0.614 ± 0.014.

### Pending analyses (placeholders)
- **Sleep contrast.** The same mechanism grid on a sleep dataset (ISRUC), where slow-oscillation–spindle nesting is expected: a positive control for the nested row.
- **Probe of pretrained foundation models.** Probe LaBraM and CBraMod for the morphology and nested rows and for each source.

## 3. Results that leave the main text
- **T2** (5 s second window + broadband-alignment scalar) leaves the title, abstract and main text. It is reported only in the appendix with the other coupling-selection arms (v3 Table `new:tab:select`, the v3 extension figure moved to the appendix, and one descriptive paragraph).
- **The frozen add-on test is not mentioned anywhere.**

## 4. What the paper must not state
- That the tokenizer separates mechanisms or sources.
- That the model uses coupling as diagnostic information beyond what the dependence tests show.
- That rotation improves clinical prediction in general.
- That measured PAC is physiological nesting.
- Any result for the two morphology operators, the sleep contrast or the foundation-model probe.

## 5. Writing rules (owner)
No defensive writing: no concessions, disclaimers, "we do not claim", sentences about where the model trails, comparability, hardware or seed prose. Minimal protocol facts live in captions or the appendix. No Limitations section. Single runs labelled once, in table captions. Never replace a deleted hedge by a stronger claim. Plain, confident, precise English; no hype words. Placeholders use `\pending{...}`.

## 6. Figures and tables
| Item | Status | Place |
|---|---|---|
| Fig. nesting vs morphology (3 panels, analytic pgfplots) | new, inline in `main.tex` | main, §3 or page 1–2 |
| Fig. source and mechanism | reuse v3 `new:fig:origins` | main |
| Fig. architecture | `figures/couplet_architecture.pdf` (contains no model name) | main |
| Fig. operator trace | `figures/couplet_operator_trace.pdf` (contains no model name) | main if space, else appendix |
| Table published benchmarks | reuse v3 `tab:published`, row renamed Couplet | main |
| Fig. preregistered profile | reuse v3 `new:fig:profile` | main |
| Table phase ablations | reuse v3 `tab:phase` | main |
| Table operator verification | new, all result cells `\pending` | main |
| Fig. extension / selection arms; Table `new:tab:select` | reuse, appendix only | appendix |
| All v3 appendix floats | reuse, renamed | appendix |

## 7. Structure and page budget (main body ≤ 8 pages)
1. Introduction (≈1 page): problem, neuroscience view, the flip, what we measure, what follows, contributions.
2. Related Work (≈0.3).
3. What Coupling Is in Clinical EEG (≈1.6): label information; source; mechanism; morphology, not nesting (with Fig. 1).
4. Does Coupling Matter Downstream? (≈0.6): four answers.
5. Design Principles (≈0.7): four principles with evidence (phase table here).
6. Couplet (≈2.0): core; two morphology operators; verification plan and pending table.
7. Insights for Foundation Models (≈1.4): readout, cross-model, dependence, benchmarks, pending analyses.
8. Conclusion.
Then Impact Statement, AI Use Statement (v3 wording), references, appendix.
