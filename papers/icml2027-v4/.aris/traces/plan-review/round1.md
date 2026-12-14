# Plan review, round 1 (2026-12-15)

Reviewed: `PAPER_PLAN.md`, `NARRATIVE_REPORT.md`, `main_v3_source.tex`, and the four audits (`tuev-mechanism-grid-20261214.md` and its JSON, `tuev-source-attribution-20261213.md`, `coupling-selection-20261214.md`, `pac-power-increment-20261123.md`).

Out of scope by the owner's decision and not raised: seed count, a Limitations section, the pending operator results, the sleep contrast, the foundation-model probe, T2 in the appendix, the absent frozen add-on test.

Numerical claims about the operators were checked with a short script (2 Hz and 1 Hz slow phase, a 35 ms fast envelope, 0.25 s patch at 200 Hz, 120 pairs). Its output is quoted where used.

## What is correct

- **Numbers.** Every number I checked in the narrative matches its source at the printed precision:
  - M1: 0.344, −0.001, 0.374 → 0.476, +0.102, +0.078, +0.024, 0.456 vs 0.449, CHB-MIT 0.187 vs 0.017.
  - M2: 4.37 / 1.89 / 1.20 / 1.15 / 0.98 with intervals; 0.909, +0.018, 0.951; 0.538, +0.002, 0.897.
  - M3: 52,202 units, 53.6% below the gate, 0.1 / 4.9 / 25.5 / 69.5%, pathological 0.2 / 6.5 / 9.9 / 83.5%, normal and non-brain rows, synthetic accuracy 0.96 and nested recall 0.90.
  - M4: the post hoc percentages and the median cycle counts.
  - D2, D3, P1, P2, P4, I1–I5: all values match the v3 tables and the audits.
- **Normalized coefficient.** With `c_Z = 100` in the v3 moment, `c_ij = (1/L) Σ (A_j − Ā_j) p_i / max(σ_j, ε_a)`. The bound `|c_ij| ≤ 1` holds by Cauchy–Schwarz when σ_j is the population standard deviation over the patch, and also when the guard is active.
- **Concordance vector.** 16 bands give 120 ordered pairs. Zero-initialized gains make the model start as the core. T2's scalar is the mean of `|Z_ij| / σ_j`, which is the mean modulus of `c_ij` up to the constant `c_Z`, so "the magnitude-only summary it generalizes" is right.
- **Repetition operator.** `|R(τ)| ≤ 1` holds.
- **Appendix-only T2 and the "consistent with" rule** are handled consistently in the plan, the narrative and the contract.

## Findings

### A. False or unsupported statements

**A1. "83.5% of pathological units are sustained repeated broadband complexes" (plan claim 5, abstract number, narrative M4) is not what the evidence says.**
The post hoc table describes all coupled pathological units, not the unassigned subset. Of those units 55.9% are sustained (33.7% intermediate, 10.4% brief) and 59.8% have high broadband alignment (40.0% intermediate). The joint share is not reported and cannot exceed 55.9%. The audit's own sentence is "sustained or intermediate in time, broadband-aligned, and not carrier-locked", and it adds that the W against T split is unresolved for most TUEV coupling.
Fix: pair 83.5% with "fit none of the three rows", and give the description with its own numbers (55.9% sustained, median nine slow cycles, 59.8% high broadband alignment, 0.3% low). Or compute the three conditions inside the unassigned pathological subset from the stored indicators (the audit reports about 8 CPU minutes for extraction) and print that.

**A2. "The diagnostic signal" and "the part that carries the diagnostic label" (thesis, narrative §0 and story step 3) go beyond the evidence.**
- 96 frequency summaries alone reach AUC 0.951 for pathological against background; PAC alone reaches 0.909 and adds +0.018.
- The +0.102 κ is over 30 coarse five-band power features. Against the 16-descriptor spectral baseline the PAC+AAC family shifts TUEV validation score by −0.0069 (v3 `app:feature-families`). The narrative drops this number.
- The label information is not tied to the morphology units: PAC separates pathological from background at 0.857 among windows with no coupled channel, and 53.6% of δ–β MI lies below the gate, where no mechanism is assigned.

What the evidence does support is an elimination: the nested row holds 0.0% of MI and no window, so none of PAC's label information comes from nesting.
Fix: write "a diagnostic signal" or "carries diagnostic information"; state the flip as "what is removed as artifact is where PAC's label information lies, and none of it is nested"; word claim 3 as "beyond five-band power", with the +0.018 AUC over 96 frequency summaries next to it.

**A3. "(b) vs (c) differ only in cross-band phase" (plan §3.4, narrative illustration) is false with the paper's own band split.**
The fast band is harmonics 8–12, and the quadratic phases change the relations inside that band. The fast envelope's standard deviation over mean is 0.90 in (b) and 0.29 in (c). An amplitude-only statistic of the fast band alone therefore separates the two panels. The statement that is true: equal power in every band over the window, different phase relations across frequencies.
The same panels are also separated by the modulus (MI 0.118 vs 0.014), not the argument. So "arg c_ij is what distinguishes (b) and (c)" is wrong too, and the phase-scrambled control, which keeps moduli, would not remove that difference.
Fix: reword to "phase relations across frequencies; band power over the window is identical". If the figure is to support P1 and the shape code, add a case where each band's envelope is kept and only the timing between bands changes (a per-band shift): equal moduli, different arguments.

**A4. Panel (b) depicts the minority row, not the measured majority.**
Twelve exactly repeated, phase-locked harmonics is the synthetic W class ("repeats one waveform exactly"): 4.9% of coupled units, 6.5% of pathological. The majority is 77.1% not carrier-locked. "A sharp event is a superposition of phase-aligned components" then reads as a description of W.
Fix: caption (b) as the idealized limit and say in §3.4 what the measured class keeps (fast-band energy arriving at a consistent slow phase across bands) and what it does not (cycle-to-cycle carrier locking).

**A5. Claim 12, "pretrained ones carry little", holds for two tokenizers at the tokenizer output only.**
- The released TFM-Tokenizer, which v3 groups under "Pretrained + TUEV fine-tuned" in the encoder table, reads 0.421 at the tokenizer.
- At the encoder the fine-tuned pretrained models read δ–β at 0.312 (LaBraM), 0.469 (CBraMod) and 0.537 (TFM-Tokenizer).

Fix: name the rows and the stage: "the LaBraM and CBraMod tokenizers, pretrained and fine-tuned, read 0.087 and 0.007 at the tokenizer output; their encoders read 0.312 and 0.469".

**A6. Claim 7, "coupling matters where labels are morphology", is contradicted by the plan's own classification.**
The verification plan lists IIIC as a morphology-defined task, and D3 reports rotation − identity of −0.0266 on IIIC.
Fix: keep D1 at the feature level (TUEV; IIIC validation +0.0567 for the PAC+AAC family is available) and state D3 as the model-level increment whose sign varies by task, IIIC included. Do not join them into one rule.

**A7. D2 ("class-level, not within-class") is false for background and is not a statement about downstream value.**
Within BCKG, 67% of the test windows, the readout is 0.166 / 0.214. The quantity is how well tokens encode the PAC summary inside a class; the label is constant there, so it cannot answer "does coupling matter downstream".
Fix: say "within event classes (at most 0.068)" and move D2 to §7.1 as a property of the readout.

**A8. D4's evidence does not show implicit learning.**
Identity κ 0.6991 shows the model does well without rotation, not that it learned coupling.
Fix: cite the readouts: identity tokenizer δ–β 0.154, and the encoder-peak readout within BCKG, where identity is above rotation (0.435 / 0.429 vs 0.297 / 0.327).

**A9. Small factual slips.**
- The M1–M4 header gives one bootstrap for all four. M1 resamples individual test windows 1,000 times; the 368-window block bootstrap applies to M2–M4.
- Claim 4 says non-brain coupling is "at background". EYEM is 1.15 [1.09, 1.22]. Use "near background", as the contract does.
- P2's "the longer window buys nothing on TUEV" sits next to an appendix where a 5 s second window is part of a +0.032 arm. Write "replacing 0.25 s by 5 s leaves κ unchanged (0.6964 vs 0.6932)".

### B. Operators: what must change for the mathematics to be true

**B1. The shape-code argument is not correct as stated. It needs three qualifications.**

1. *The signal model gives Z = 0.* One sinusoid per band, `a_b cos(ω_b (t − t_0) + θ_b)`, has a constant envelope, so `A_j − Ā_j = 0`. The event needs a packet per band: `a_j g_j(t − t_0 − d_j) cos(ω_j (t − t_0) + θ_j)`.
2. *What arg c_ij is.* It is the phase of slow band i at the peak of fast band j's envelope: `θ_i + ω_i d_j`, where `d_j` is the envelope delay of band j. The check gives +22°, +43°, +86° for delays of 5, 10, 20 ms at 12 Hz, equal to `ω_i d_j`. The carrier phase `θ_j` never enters. So the set is slow-phase against fast-envelope timing, not "the event's cross-band phase spectrum". It equals `θ_i` only when every band's envelope peaks at `t_0`.
3. *"It does not change when the event moves inside the patch" is false for slow sources.* The patch-mean subtraction leaves `Z ∝ e^{iφ_i(t_0)} − sinc(ω_i T/2) e^{iφ_i(t_c)}`, with `t_c` the patch centre. The second term vanishes only when the patch holds a whole number of slow cycles.

   | Source frequency | Change of arg c_ij as the event moves from 0.05 s to 0.20 s in the patch |
   |---|---|
   | 1 Hz | −65° to +65° |
   | 2 Hz | −40° to +40° |
   | 6 Hz | within ±13° |
   | 4, 8, 12 Hz | 0° |

   This agrees with v3's own synthetic assay: per-patch phase error 27.4° for δ–β against 3.2° and 2.6° for θ–γ and α–γ. δ–β is the headline pair of the measurement.

Fix: state the packet model; define the code as slow phase at the fast-envelope peak; claim position invariance for sources with at least one full cycle per patch (4 Hz and above) and for events whose envelope lies inside the patch. "Does not depend on the band amplitudes" is correct.

**B2. The phase-scrambled control is sound for the concordance operator and unsound for the repetition operator.**
With independent phases per patch and pair, `R(τ)` becomes a sum of 120 random phasors. For identical patterns with `|c| = 1`, R falls from 1.000 to a mean modulus of 0.081; with `|c| = 0.5`, from 0.250 to 0.020. So "recurrence of magnitudes is kept" is false: the control removes the magnitude recurrence as well, and operator − control cannot be read as shape. Scrambling with one phase per pair held across patches leaves R exactly unchanged, so that is no control either.
Fix: use `R_mag(τ) = (1/120) Σ |c_ij^(p)| |c_ij^(p+τ)|` as the magnitude control, and add a patch-order permutation within the window (patterns kept, temporal structure removed). For both operators, state that the control is a separately trained model with phases redrawn at every forward pass; a scramble applied to a trained model is an out-of-distribution input, as I3 already notes.

**B3. Repetition operator, three statements to tighten.**
- "Its argument is the common phase offset": a time shift changes `arg c_ij` by `ω_i δ`, which differs per pair. Write "the modulus-weighted mean phase difference".
- "Peaks at τ = kT / 0.25 s": holds when T is a multiple of 0.25 s. Otherwise the event drifts inside the patch and, by B1.3, the δ and θ source entries change. Say R is evaluated at the nearest lags, and that coupling present in every patch gives a plateau, not peaks.
- M4 describes the majority class as having a waveform that "varies from cycle to cycle", while R is large only when patterns agree. This reads as a contradiction unless the text says that "not carrier-locked" concerns the fast carrier phase, which `c_ij` does not use; `c_ij` uses envelope timing, which the Tort MI shows to be consistent.

**B4. Position against existing arms.**
Operator (1) is close to the v3 "additive coefficients" arm (`α_ij η_ij` added through a zero-initialized map, 0.7041), which P1 cites. One sentence should say what differs: normalized locking value in place of relative weights, and all 120 pairs written to every band in place of the target band's own row.

### C. Argument as one line

The chain problem → flip → measurement → principles → model holds once A1–A4 are fixed. Two steps need work.

**C1. Measurement → P3.** P3 has a reason but no evidence line. Fix: cite T1 here (learned pair gate, log-gains stay within −0.09 to 0.11, Δκ −0.004 [−0.033, 0.028]): the model does not select pairs when allowed to.

**C2. Model → "insight" I3.** The swap changes every rotated token; the source-attribution audit states that it "cannot show how much of that dependence is the class's own PAC". It is a property of the rotation, true for any reference. Fix: one sentence in §7.2, not presented as evidence about coupling.

P4's evidence is correctly quoted. Its wording should be "a source gate gives no resolved gain on TUEV and costs AUC-PR on TUSZ", since T3's point estimate is positive.

### D. Claims–evidence matrix

No claim is left without an evidence id. Rows 5, 6, 7 and 12 cite evidence that does not support their wording (A1, A3–A4, A6, A5). Row 10 is definitions only and is labelled as such.

### E. Section order and page budget

**E1. §4 and §5 use the model before it exists.** D2–D4 rest on rotation − identity and on the tokenizer readout; P1's table is made of rotation variants. Both sit before §6.
Fix (preferred): keep D1 as the close of §3; state the four principles in §4 with their measurement reasons only (about 0.4 page); Couplet in §5; one results section holding the tests of the principles (phase table), D2–D4, and the foundation-model insights.
Minimum fix: open §4 with two sentences defining the probe model (rotation and identity variants) and a pointer to §6.

**E2. The budget has no slack.** The seven sections sum to 7.6 pages, before the title block and abstract (about 0.35 page) and the Conclusion. §6 at 2.0 pages cannot hold two full-width figures, the compressed core with its proposition, four operator equations, the shape-code argument, the verification plan and a table.
Fix: operator trace to the appendix by default; proposition statement in the body and proof in the appendix; §4 and §5 merged as in E1 (saves about 0.4 page); Related Work at 0.4 page, since it now carries the spurious-coupling literature.

## Score

6 / 10. The measurement and the story are strong and the numbers are clean. The plan is not ready because four of its central sentences are false as written (A1, A3, B1, B2) and three claims are worded past their evidence (A2, A5, A6). All are fixable in the plan text without new experiments, except the optional recomputation in A1.

PLAN_READY: no
