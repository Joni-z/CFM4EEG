# Round 2 cold review — "Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization"

Reviewed: `main.pdf` (32 pages, body pp. 1–8) and `main.tex` only. Out of scope by owner decision and not counted: absence of limitations/concessions/hardware/seed prose, single-run results, the red `[pending: ...]` placeholders, and arm T2 being appendix-only.

## Summary

The paper measures phase–amplitude coupling (PAC) on the TUEV test set and reports that δ–β PAC concentrates in periodic discharges (GPED 4.37×, PLED 1.89× background), carries label information beyond coarse band power (+0.102 κ), and almost never meets a nested-rhythm criterion (0.1% of 52,202 coupled units), which it reads as waveform-morphology coupling being diagnostic signal. From this it states four tokenizer principles and builds Couplet, a 1.2M-parameter scratch model whose tokens are rotated by a conjugate-aligned phase reference computed from a 0.25 s phase–amplitude moment over 16 Sinc bands, plus two proposed morphology operators (phase concordance, repetition). Experiments report tokenizer readouts, coupling-swap dependence tests and benchmarks (TUEV κ 0.7134, ISRUC κ 0.7680).

## Strengths

- The reframing is clear and worth making: what the PAC-methods literature removes as a confound is, for shape-defined clinical events, the thing of interest. Figure 2 (same spectrum, different phases) makes the point in one picture.
- The measurement is careful for its kind: indicators and thresholds fixed on synthetic data before test statistics, row rules validated per band pair, θ–γ and α–γ rows dropped from the main text because validation failed, nested stated as an upper bound, block-bootstrap intervals throughout. All unit counts and shares are arithmetically consistent across text, Figure 1 and the appendix tables (checked: 52,202 = 39,489 + 11,222 + 1,491; 0.1/4.9/25.5/69.5; 11.1% of 470,736 units).
- Section 4 and Section 7.2 are restrained: the body states task dependence of rotation, class-level (not within-class) readout, and dependence on the window's own coupling tensor, and does not state that the tokenizer separates mechanisms or sources, or that rotation helps clinical prediction in general.
- The operator definitions in Section 6.5 are mathematically correct (the Cauchy–Schwarz bound and the |R| bound hold) and each has a matched control.
- Abstract, text, captions, tables and appendix agree on every headline number I checked.

## Issues

### CRITICAL

**C1. Proposition 1(ii) says the core rotation is invariant to the preferred coupling phase, while the text says the rotation injects it.**
Location: Section 6.3, "injecting the preferred phase with zero fusion parameters"; Section 4, "writes local coupling phase into each token by guarded rotation"; Principle 1, "Keep the coupling phase"; Figure 5 caption, "the coupling phase from all slower bands redistributes envelope content". Proposition 1(ii): "independent real constant phase shifts p_i(t) → e^{iδ_i} p_i(t) ... leave u_j invariant, and therefore leave h_j invariant".
A constant shift δ_i of the source phase with the target envelope fixed is exactly a shift of the preferred phase arg Z_ij by δ_i (peak-locked versus trough-locked bursts). Because η_ij = Z_ij*/|Z_ij| cancels it, u_j = Σ α_ij η_ij p̃_i encodes the source phase trajectory relative to where the target envelope sits in the patch, and not arg Z_ij. The rotation therefore uses the coupling phase as an alignment and removes it from the rotated token. This also changes the reading of Table 1: "Magnitude only (drop edge angles)" (u_j = Σ α_ij p̃_i) is the variant that is not aligned, so its −0.0516 shows that conjugate alignment helps, not that the coupling phase is kept; and the variant that does write arg Z_ij into tokens (additive α_ij η_ij, Block B) is the best row of its block (0.7041).
Fix: (a) replace "injecting the preferred phase" by "aligning each lower band's phase to its coupling with band j; by Proposition 1(ii) the resulting reference does not depend on the preferred phase itself"; (b) rename Principle 1 to "Use the coupling phase" and state what the evidence shows: "the complex coefficient is needed: dropping its angle costs 0.0516 κ, and writing the coefficients additively scores 0.7041"; (c) open Section 6.5 with the true motivation, which is stronger than the current one: "By Proposition 1(ii) the core's reference is invariant to the preferred phases arg Z_ij. Phase concordance writes them."

### MAJOR

**M1. The central claim is stated for epileptiform discharges in general; the evidence supports it for periodic discharges on TUEV, and the "morphology-driven" attribution is inferred, not tested.**
Location: Abstract, "epileptiform discharges are defined by shape, so morphology-driven coupling is diagnostic signal"; Introduction, "Waveform-driven coupling is therefore diagnostic signal in clinical scalp EEG, not an artifact to remove" followed by "Direct measurement ... confirms this"; Section 3.3 title "Morphology, Not Nesting".
(i) The class that is the textbook shape-defined event, the isolated spike/sharp wave (SPSW), shows δ–β PAC at 1.20× [1.10, 1.67] (the same as EYEM, 1.15×), 1.8% coupled units, and a PAC increment over frequency summaries of +0.001 [−0.007, +0.007] (Table 21). The effect is carried by GPED (35,496 of 39,489 coupled pathological units). (ii) "Therefore" in the Introduction deduces the claim from definitions before any measurement. (iii) What is measured is: PAC is diagnostic, and PAC is rarely nested. That the diagnostic part is waveform-driven rests on a post hoc profile; the preregistered waveform row holds 6.5%, Appendix J says "the split between W and T is unresolved for most TUEV coupling", and Table 26 shows PAC summaries separate pathological from background at AUC 0.857 in windows with no coupled channel. (iv) "Clinical scalp EEG" is one test set and one band pair.
Fix: Abstract: "In clinical scalp EEG, periodic discharges are defined by a repeated shape, so coupling produced by that shape is diagnostic signal that band power discards." Introduction: "We therefore expect waveform-driven coupling to be diagnostic ... Measurement on TUEV supports this for periodic discharges." Replace "Measured PAC in clinical scalp EEG is therefore consistent with" by "Measured δ–β PAC on TUEV is consistent with". To close the inference, add one direct test: recompute the PAC increment over band power on phase-randomized (spectrum-preserving) surrogates of the test windows, the real-data counterpart of Figure 2(b)/(c); and run the grid on IIIC, which contains LPD/GPD and is the natural replication cohort.

**M2. The opening premise "weakly encoded" is contradicted by the paper's own cross-model table, and waveform tokenizers do not discard phase.**
Location: Abstract, "leaving phase–amplitude coupling (PAC) implicit and weakly encoded"; Introduction, "find cross-frequency features moderately encoded"; Abstract, "band power discards it".
Table 12: tokenizers trained from scratch on TUEV without any coupling computation read δ–β PAC as well as Couplet (LaBraM 0.415, TFM-Tokenizer 0.458, CBraMod 0.393 versus Couplet 0.444); only the released pretrained LaBraM and CBraMod tokenizers are low (0.083, 0.151). Abstract and Introduction also disagree ("weakly" versus "moderately"). Separately, the "discard" argument is true of band power, but the foundation models cited embed waveform patches, which retain all cross-band phase; Section 4 itself shows the encoder recovers the summary without rotation.
Fix: Abstract first sentence: "EEG foundation models embed waveforms or spectra and leave phase–amplitude coupling (PAC) implicit; the released LaBraM and CBraMod tokenizers carry little of it (δ–β R² 0.083 and 0.151)." State the problem as explicit versus implicit coupling, and keep "discards" for band power and AAC only.

**M3. Sections 3–4 do not yield the four principles; Section 4's answer is close to "explicit injection is optional".**
Location: Section 5, "Sections 3 and 4 yield four tokenizer principles"; Section 4 closing, "The principles that follow therefore concern what a tokenizer must not discard."
Section 4 finds that rotation helps on three cohorts and hurts on two, and that the encoder recovers the summary without it. Principles 2–4 (estimate locally, all lower bands, no source gate) are choices about how to compute coupling explicitly, not statements about what must not be discarded, so the bridge sentence does not cover them.
Fix: "Coupling carries label information where periodic discharges define the classes. When a tokenizer computes it explicitly, four choices follow from the measurement; each is tested inside the model."

**M4. Principle 2 ("Estimate locally in time") does not follow from its evidence, and the 0.25 s moment does not measure the δ–β coupling that Section 3 is about.**
Location: Principle 2; Section 5 opening, "the measurement uses whole-window Tort MI ... whereas Couplet computes a 0.25 s moment".
The cited test shows indifference, not a benefit: 5 s gives 0.6964 versus 0.6932. The synthetic support quotes only Spearman ρ; the same table gives clean δ–β AUC 0.526 at 0.25 s (chance) against 0.913 at 5 s, and Appendix E gives oracle recovery 0.050/0.189/0.595 at 0.5/1/2 Hz. A 0.25 s patch holds at most one δ cycle. So the link measurement → model is weakest exactly on the measured pair. "Sees one complex" also assumes patch-aligned events.
Fix: retitle "A 0.25 s moment suffices" and write: "A discharge complex lasts tenths of a second, so a 0.25 s moment matches the event scale. Lengthening the moment to 5 s recovers stationary synthetic nesting far better (clean AUC 0.909–0.994 versus 0.525–0.723) and leaves TUEV κ unchanged (0.6964 versus 0.6932): what the task uses is local." State in Section 5's opening sentence that the local moment is a different statistic from whole-window MI, not a short-window estimate of it.

**M5. Principles 3 and 4 rest on null results that do not test the stated principle.**
Location: Principle 3, "no pair selection is needed"; Principle 4, "On TUEV no source gate is needed".
T1 tests a learned re-weighting on top of all pairs; it does not compare all lower bands with chosen pairs, and α_ij already weights pairs by |Z_ij|. Its interval [−0.033, 0.028] is as wide as every effect in Table 1. For Principle 4, the T3 interval reaches +0.047, and the stronger evidence in the paper is not cited: on TUSZ the frozen source gate lowers clean AUC-PR by 0.023 [−0.044, −0.003]. "Non-brain coupling sits near background" argues that strength already separates sources, which reads against the principle. Broadband alignment is also not specific to discharges (Table 25: 90.7% high in normal units versus 59.8% pathological).
Fix: Principle 3: add one arm restricted to a chosen pair set (δ–β, θ–γ, α–γ sources only), or write "a learned pair re-weighting adds nothing (−0.004 [−0.033, 0.028])" and drop "no pair selection is needed". Principle 4: define it ("do not gate coupling by presumed brain or non-brain source") and cite S2: "a source-supervised gate leaves TUEV κ unchanged (+0.013 [−0.017, 0.047]) and lowers clean TUSZ AUC-PR by 0.023 [−0.044, −0.003]".

**M6. Section 7.1's readout claim is not specific to coupling and conflicts with the validation readout in the appendix.**
Location: Section 7.1 title "Rotation Raises Coupling Readout Without Cost to Other Families"; "Rotation does not trade the other families for PAC".
(i) At seed 2 rotation raises frequency (+0.170) and time-domain (+0.171) readout by more than PAC (+0.142), so H1 does not show that coupling in particular is written into tokens. (ii) Table 14 gives clipped validation R² of 0.000 for δ–β and θ–γ at the tokenizer in every Couplet arm, while Table 1 reports test R² 0.444 and 0.257 from a "validation-selected" ridge probe. A probe with zero validation R² and 0.44 test R² needs an explanation in the main text. (iii) At the encoder layer the sign reverses and "identity reads every family at least as well" (Appendix K).
Fix: title "Rotation Raises Tokenizer Readout of PAC and of Other Families"; sentence "Rotation raises tokenizer readout broadly: PAC +0.142, frequency +0.170, time domain +0.171 at seed 2." Add one sentence reconciling validation and test R² (class composition of the validation split, if that is the cause), or report the probe on a split where both are defined.

**M7. The benchmark numbers are presented as evidence for the principles, but the appendix attributes them to the encoder.**
Location: Abstract, "Couplet implements them ... reaches TUEV κ = 0.7134"; Contribution 3; Section 6, "every reported empirical result belongs to this core".
Table 10: a CBraMod patch stem with no coupling on the same two-axis encoder reaches κ 0.7381; identity reaches 0.6991. The sentence "every reported empirical result belongs to this core" is also false as written (Tables 10, 15, 30 report other arms).
Fix: describe the benchmark as a property of the compact model, separate from the coupling argument: "Couplet, a 1.2M-parameter model trained from scratch, reaches ..."; replace the Section 6 sentence by "every result in the main text uses this core".

### MINOR

**m1.** Abstract, "83.5% of coupled pathological units fall outside the three rows": "the three rows" has no antecedent. Fix: "fall outside all three preregistered mechanism rows (nested, waveform, transient)".

**m2.** "Three preregistered indicators" (Section 3.2), "Preregistered TUEV tokenizer feature profile" (Figure 4): no registry is cited; the appendix says "written and committed before its test-set statistics were computed". Fix: use "specified before test statistics" everywhere, as the Introduction does.

**m3.** Section 4, "+0.0682 κ at seed 0, paired 95% interval [+0.002, +0.138]" and Principle 1, "[0.0235, 0.0393]": neither interval appears in a table. Fix: add an interval column to Tables 15 and 18.

**m4.** The same configuration and seed appears with three κ values in the body (Table 1 Block A 0.7134, Block B 0.6736, T0 0.6706) and seed 0 with two (0.6846 in Section 4, 0.6932 in Principle 2). Fix: one clause at first use: "blocks are separate training environments; comparisons are within block", and "seed-0 rebuild" for 0.6932.

**m5.** Section 7 opening, "how models depend on it": only Couplet is tested in Section 7.2. Fix: "how Couplet depends on it". Also note in Section 7.2 that the swap keeps the window's own phases p̃_i, so it breaks the conjugate alignment of Eq. (5); the sentence "the model's dependence is on the patch-level tensor of the individual window" stays correct.

**m6.** Source paragraph: non-brain classes are "near background" at 1.15× [1.09, 1.22] while SPSW at 1.20× is listed with the pathological concentration. Fix: "SPSW (1.20×) and EYEM (1.15×) sit just above background; ARTF is at background (0.98×)".

**m7.** Unit definition differs: Section 3.2 "(window, channel) pair", Appendix J "(window, channel, band pair)". "(53.6% of MI below)" is unreadable in the Mechanism paragraph. Fix: "units below the gate hold 53.6% of total MI".

**m8.** Section 6.5 uses "slow band i" and "fast band j", but bands are learnable "without enforced ordering". Fix: "band i (initialized lower)". State whether R^(p)(τ) is computed per electrode. Forward-only lags leave the last 10 patches with truncated or empty lag vectors; state this or use symmetric lags.

**m9.** Concordance control: phases redrawn at every forward pass inject noise, so Δ mixes loss of phase pattern with noise injection. Fix: add a magnitude-only control (|c_ij| as real input, same M).

**m10.** "median nine slow cycles in coupled pathological units" is offered as "complex repetition"; persistence shows that coupling is spread over patches, not that a complex repeats. Fix: "coupling that persists over the window (median nine slow cycles), consistent with repeated complexes".

**m11.** Figure 2: the inline labels "slow / fast / envelope" overlap the traces in the lower panel (a) and are illegible in the PDF. Give the MI or |Z| of the three signals in the caption so that "the complex coupling coefficient can [distinguish (b) from (c)]" is shown, not asserted.

**m12.** Abstract, "zero-parameter guarded rotation"; the tokenizer has 9,760 parameters and L_p is learned. Fix: "a guarded rotation with no fusion parameters".

**m13.** Section 7.1, "author-released pretrained weights" for TFM-Tokenizer versus Table 12 "Author-released (task)". Make consistent; "Task-trained tokenizers carry the pooled statistic" depends on it.

**m14.** Proposition 1(ii), "on a patch p ⊂ W_p": p is an index elsewhere. T0/T1/T3, BAcc, and "Closure" are used before definition in the body. Figure 3's internal text is too small at print size.

**m15.** Layout: Table 2 (all pending) sits in Section 7 away from Section 6.5; the conclusion is split across pp. 7–8 by Table 3 with most of p. 8 empty. Citations to Tang et al. 2026 ("six of 15 model–task cells") and DeeperBrain ("r = 0.82") could not be verified from the paper; check against the sources.

## Structure and style

The order problem → neuroscience view → flip → measurement works through Section 3.3. The argument breaks at two joints: Section 4 → Section 5 (M3) and principles → operator (C1). Sections 4 and 5 use Couplet before it is defined; the one-sentence definition at the start of Section 4 is enough once C1 is fixed. Prose is plain and free of hype words; the Mechanism paragraph of Section 3.2 is a list of slashed numbers and should be cut to the four it needs.

## Score and verdict

**5 / 10 — Borderline** (within the stated scope). The measurement and the reframing are a real contribution. The score is held down by C1 (the core operator is described as doing the opposite of what its own proposition proves), by a central claim worded more broadly than its evidence (M1), and by principles that do not follow from Sections 3–4 (M3–M5). All of these are fixable by rewording plus two small analyses; with C1 and M1–M5 fixed and the pending operator results in, this is a weak accept.
