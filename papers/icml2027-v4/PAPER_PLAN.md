# Paper plan (v4): Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization

Venue ICML 2027 preprint style; main body ≤ 8 pages through the Conclusion; one self-contained `main.tex`; data figures inline pgfplots/TikZ. Input: `NARRATIVE_REPORT.md` (claim ids below refer to it). Base text: `main_v3_source.tex`.

## Thesis
The coupling that neuroscience discards as waveform-shape artifact is, in clinical scalp EEG, the diagnostic signal. Measured PAC there is cross-band phase alignment at sharp, repeated events, not nested rhythms. That fixes what a foundation-model tokenizer must keep, and Couplet is built from it.

## Claims–evidence matrix
| # | Claim | Evidence (narrative id) | Section |
|---|---|---|---|
| 1 | FMs encode coupling moderately yet depend on it; predicting it fails | C1 | §1 |
| 2 | Neuroscience treats waveform-driven PAC as spurious | C2 | §1, §2 |
| 3 | PAC carries label information beyond band power and AAC on TUEV | M1 | §3.1 |
| 4 | It concentrates in periodic discharges; non-brain coupling is at background | M2 | §3.2 |
| 5 | 0.1% nested; 83.5% of pathological units are sustained repeated broadband complexes | M3, M4 | §3.3 |
| 6 | PAC here = cross-band phase alignment at sharp events; band power cannot see it | M3, M4, illustration, Kovach 2018 | §3.4 |
| 7 | Coupling matters where labels are morphology; class-level; task-dependent; partly learned implicitly | D1–D4 | §4 |
| 8 | Four design principles | P1–P4 | §5 |
| 9 | Couplet core implements them with zero fusion parameters | core | §6.1–6.3 |
| 10 | Two morphology operators follow from the measurement (definitions; results pending) | operators, plan | §6.4 |
| 11 | Explicit coupling becomes readable in tokens while other families are preserved | I1 | §7.1 |
| 12 | Task-trained tokenizers come to carry the pooled statistic; pretrained ones carry little | I2 | §7.1 |
| 13 | The model depends on each window's own coupling tensor | I3 | §7.2 |
| 14 | 1.2M parameters without pretraining reach TUEV κ 0.7134 and ISRUC 0.7680 | I4, I5 | §7.3 |
| 15 | Sleep contrast and FM probe are the next analyses | pending | §7.4 |

## Sections
**Abstract** (≈170 words): problem; neuroscience view; flip; four measured numbers (κ 0.344 and +0.102; 4.37×; 0.1%; 83.5%); four principles in one clause; Couplet core + two operators; readout and benchmarks (0.7134, 0.7680, 1.2M). No T2.

**§1 Introduction.** ¶1 coupling as physiological prior and its place in EEG FMs (C1). ¶2 neuroscience: waveform shape produces PAC without nesting; treated as spurious (C2). ¶3 the flip: discharges are defined by shape; hence this coupling is the diagnostic signal and per-band power destroys it. ¶4 what we measure (M1–M4 headline numbers) and what it means. ¶5 does it matter + four principles (one sentence each). ¶6 Couplet and results. Contributions (4 bullets): measurement and reinterpretation; when coupling matters; principles and Couplet with two morphology operators; evidence for FMs.

**§2 Related Work.** EEG tokenizers and FMs; CFC and its confounds (spurious-coupling literature, bispectrum, mechanism dissociation in intracranial/MEG); rotational conditioning.

**§3 What Coupling Is in Clinical EEG.** 3.1 label information (M1). 3.2 source (M2). 3.3 mechanism (M3, M4). 3.4 Morphology, not nesting: plain statement; Fig. 1 illustration; the argument that a sharp event is a superposition of phase-aligned components, so band-pass views show fast amplitude locked to slow phase; (b) vs (c) differ only in cross-band phase.

**§4 Does Coupling Matter for Downstream Tasks?** Four short paragraphs D1–D4, stated as findings about when cross-band relations matter.

**§5 Design Principles.** P1–P4, each: principle, reason from §3, evidence. Table: phase ablations (v3 `tab:phase`).

**§6 Couplet.** 6.1 filterbank and analytic split. 6.2 local moment. 6.3 rotation, proposition, encoder (compressed from v3 §4). 6.4 morphology operators: normalized coefficient, shape-code argument, concordance, repetition, verification plan, Table (pending cells). Figures: architecture; operator trace.

**§7 Insights for Foundation Models.** 7.1 coupling becomes readable, other families preserved (Fig. profile; cross-model readout). 7.2 dependence. 7.3 compact and competitive (Table published; shared protocol). 7.4 next analyses (sleep contrast, FM probe; `\pending`).

**§8 Conclusion.** Three sentences.

Impact Statement, AI Use Statement (v3 wording), references.

**Appendix.** v3 appendix with the model renamed; the coupling-selection study (T0–T3, S0–S2, including T2 and the v3 extension figure) only here; add a short section with full definitions of the two operators and the phase-scrambled control; no frozen add-on material.

## Figures and tables (main body)
Fig. 1 illustration (full width, ~3.6 cm high). Fig. 2 source × mechanism (full width). Fig. 3 architecture. Fig. 4 operator trace (appendix if over budget). Fig. 5 profile (single column). Table 1 phase ablations (single column). Table 2 operator verification (single column, pending). Table 3 published benchmarks (full width).

## Citations to add
kramer2008sharp, lozano2016neuronal, gerber2016nonsinusoidal, jensen2016discriminating, kane2017glossary, hirsch2021acns (all in `references.bib`, verified via Crossref).

## Risks to manage in writing
- "Diagnostic signal" must rest on M1–M2 and stay on TUEV/clinical event labels.
- The identification of the unassigned class with discharge morphology is "consistent with".
- §4 D2 and §7.2 must not contradict: the whole-epoch summary is class-level; the model's dependence is on the patch-level tensor.
- Nothing about operators beyond definitions and plan.

## Revision after plan review (Fable, 6/10, PLAN_READY: no; trace `.aris/traces/plan-review/round1.md`). All 14 fixes adopted; this section overrides anything above and in `NARRATIVE_REPORT.md` that it contradicts.

1. **83.5%** is the share of coupled pathological δ–β units outside the three preregistered rows. "Sustained" (55.9%), "high broadband alignment" (59.8%) and "not carrier-locked" (77.1%) are figures over all coupled pathological units and are printed with their own numbers.
2. **The flip, exact wording of its scope.** Morphology-driven coupling is diagnostic signal in clinical scalp EEG, not an artifact to remove: on TUEV the coupling that carries label information is almost never nested (0.1%). Do not write that coupling is "the" (sole) diagnostic signal; frequency summaries alone separate pathological from background at AUC 0.951 and PAC adds +0.018.
3. **Illustration (b) vs (c).** They have identical power spectra and differ only in the phases of their components. A descriptor built from time-averaged band power cannot tell them apart; the coupling coefficient (modulus and argument) can. Do not write "differ only in cross-band phase".
4. **Panel (b) is the idealized limit**: an exactly repeating waveform. Real discharges vary from cycle to cycle (77.1% of coupled pathological units are not carrier-locked), which is why the measurement's waveform row holds only 4.9%.
5. **Shape-code statement, corrected.** State only this: arg c_ij is the phase of slow band i at which fast band j's envelope concentrates within the patch. At a sharp event the fast envelopes of all bands peak together, so the arguments over all pairs record the phases of the slower components at the event: the cross-band phase pattern that defines its shape. Do NOT claim invariance to the event's position in the patch or independence from amplitudes.
6. **Controls.** Concordance: phase-scrambled control (each arg c_ij replaced by an independent uniform phase, moduli kept). Repetition: the phase-free counterpart R_mag^{(p)}(τ) = (1/120) Σ_{i<j} |c_ij^{(p)}| |c_ij^{(p+τ)}|, which keeps recurrence of coupling strength and removes recurrence of the phase pattern (independent scrambling would destroy both, so it is not used here). Each control is trained as its own model.
7. **Repetition wording.** |R| is large only when both patches carry strong coupling and their phase patterns agree; arg R is the weighted mean phase difference between the two patterns. A discharge repeating with period T raises |R| at the lags nearest kT/0.25 s.
8. **Cross-model readout.** Name setup, model and stage (tokenizer output) with every number; "carry little" applies to the released pretrained LaBraM and CBraMod tokenizers only.
9. **D1 is feature-level and on TUEV; D3 is model-level.** Do not write a general rule "coupling matters where labels are morphology-defined" as a model-level result (IIIC rotation − identity is −0.0266).
10. **D2 exact wording.** Within the five event classes the tokenizer readout of the whole-epoch PAC summaries is at most 0.068; within background it is 0.166 / 0.214; pooled 0.224 / 0.239. A property of the linear readout. **D4 evidence**: identity κ 0.6991 and the encoder-layer readout, where rotation minus identity PAC ΔR² is −0.029 [−0.107, +0.056] (seed 0) and −0.087 [−0.108, −0.058] (seed 2): the encoder recovers the summary from unrotated tokens.
11. **P3 evidence line**: 0.3% low and 59.8% high broadband alignment, plus the learned pair gate T1 (Δκ −0.004 [−0.033, 0.028]): learning which pairs to use gives no resolvable gain. P4 keeps T3. The dependence test (I3) is stated in one or two sentences as a property of the rotation model.
12. **Small.** M1 intervals resample test windows (not the block bootstrap). "Near background". The 5 s single-window model "does not raise κ (0.6964 vs 0.6932)".
13. **Order.** §4 opens with two sentences that introduce the instrument: Couplet (defined in §6) writes the local coupling phase into each token by a rotation; its identity control omits the rotation. §4 and §5 then use rotation-versus-identity results.
14. **Budget.** The operator trace figure moves to the appendix (new short appendix section, referenced once from §6). Main-body floats: illustration, source × mechanism, architecture, phase table, operator table, profile figure, benchmark table.
