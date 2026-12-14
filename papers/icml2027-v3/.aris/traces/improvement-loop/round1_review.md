# Reviewer trace: improvement loop round 1 review

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: a4fc04eeccc7a9de7
- saved: 2026-12-14T18:55:11.288716Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

**1. Overall Score: 4/10** (reject as it stands; 5–6 is reachable through restructuring alone)

**2. Summary**
The paper measures what δ–β PAC is on TUEV (discharge-concentrated, 0.1% nested), derives three tokenizer design consequences, builds a parameter-free phase-rotation tokenizer (CfFT, 1.2M parameters, scratch), and tests it by ablation, an extension (T2) and a preregistered frozen add-on test that is still pending. The record is honest and the measurement section is interesting. The inferential chain is thin at two joints, the headline rests on single best-seed runs the paper itself says are not due to the method, and compression has made the body hard to follow.

**3. Strengths (ranked)**
1. The source-by-mechanism measurement (Sec. 3.2, Fig. 1) is the most original and best-supported piece: fixed indicators, block-bootstrap intervals, a clear finding.
2. The frozen add-on design: neutral start, matched twins, failure conditions fixed in advance, informative under any outcome. Pending cells are handled honestly ("no test number of any add-on arm exists yet").
3. Preregistered feature profile (Fig. 3): H1 holds in two seeds with intervals; the within-class null is disclosed.
4. No unfavourable number is hidden (BAcc, TUAB, identity, the 0.7381 CBraMod stem, additive coefficients).
5. Compact model, parameter-free operator, clean proposition.

**4–5. Weaknesses and fixes**

**CRITICAL 1. The headline is built on a result the paper disowns.**
- The abstract, intro and Table 1 lead with "exceeds every author-reported pretrained κ" (0.7134).
- Sec. 5.1 then says the standing "cannot be credited to rotation or coupling"; a CBraMod stem on the same encoder gets 0.7381.
- 0.7134 is the best of three seeds and three environments, set against multi-seed baseline means. The three-seed mean 0.6988 still exceeds CSBrain's 0.6833, but by about one SD.
- *Fix:* demote the benchmark to "compact and competitive", stated once with the mean first. Lead the abstract with the measurement, then the supported tokenizer result (PAC readout ΔR² +0.156/+0.142, phase ablations). Title Sec. 5.1 as a sanity check on the host, and reword "cannot be credited" positively: "the encoder and recipe set the level; Secs. 5.2–5.4 isolate the tokenizer".

**CRITICAL 2. The measurement-to-consequence step is partly a non sequitur.**
- (i) Keep phase: "discharge morphology appears as cross-band phase alignment" is asserted, not shown. The supporting PAC-over-AAC margin is +0.024 from whole-epoch features, and Sec. 3.1 itself reports a cross-frequency family gain of −0.0069 on TUEV, with no reconciliation.
- (ii) Estimate locally: the measurement finds pathological units mostly sustained (55.9%, median nine cycles). Sec. 6.1 uses that to motivate a 5 s window. The same evidence is used for 0.25 s in Sec. 3.3 and against it in Sec. 6.1.
- (iii) Do not assume source: non-brain PAC is at background (AUC 0.538), which equally argues that source handling is unnecessary.
- *Fix:* state (ii) as a two-scale consequence: individual complexes are local and broadband, so all lower bands per patch; repetition is epoch-scale, so a long window. Base CfFT implements the first half and T2 the second. This also makes Sec. 6.1 follow instead of reading as a patch.
- For (i), cite the post hoc numbers (59.8% broadband-aligned, 77.1% not carrier-locked) as the evidence, and reconcile −0.0069 in one sentence (different feature set, validation split).
- For (iii), say plainly that the measurement gives no reason to gate, which predicts the null gates in Sec. 6.3.

**MAJOR 3. Sec. 6 mismatches its framing, and its order buries the pending test.**
- T2 (long window plus alignment scalar) acts on mechanism and timescale, i.e. on (ii), not on "source". Only T1, T3, S1 and S2 are source-directed, and they are null or negative.
- *Fix:* reorder to source arms first (short; "as the measurement predicts, gating does not help"), then T2, then the add-on test as the closing section. Rename (iii) or split it.

**MAJOR 4. Self-defence and stacked hedges outside Limitations.** Remove or move:
- Intro: "not a chronological account of how it was built".
- The intro T2 sentence ("excluding zero… but omitting… while… and…").
- Sec. 4.3: "We retain rotation even though additive… scored higher… remain untested". Either argue the choice (zero parameters, norm-preserving, +0.29 readout) or move it.
- Sec. 5.2: "However, re-scoring…".
- Sec. 5.4: "do not isolate…" and the swap caveat.
- Sec. 6.1: "Three facts govern this result" (state the interval caveat once, in the Fig. 4 caption).
- "Advance limits are…" belongs in the appendix.
- The conclusion ends on "though rotation's sign varies" and an unresolved clause. End on the measurement finding and what the add-on test decides.

**MAJOR 5. "Phase Matters" is stronger in the title than in the evidence.**
- Rotation minus identity at seed 2 is +0.014 [−0.018, +0.050].
- The large drops (own-band −0.113, magnitude-only −0.052) are single runs that may reflect harmful perturbation, not missing phase.
- Additive coefficients beat rotation by +0.0305.
- *Fix:* the claim "cross-band phase carries more than magnitude or AAC on TUEV" is supported in direction by three controls and by the seed-0 interval [+0.002, +0.138]. State exactly that. Present additive as "phase helps through either route; rotation is the zero-parameter one".

**MAJOR 6. Sec. 5.4 has no argumentative duty as written.** It is a list of signs with a disclaimer, and it reads as a defeat. *Fix:* tie the sign to the measurement. The effect is positive on the datasets with discharge or event targets (TUEV, TUSZ, ISRUC) and negative on enriched CHB-MIT and native IIIC. State it as a task dependence in two sentences, with Table 18 or Fig. 7 in the body; otherwise shrink to one sentence.

**MAJOR 7. Self-containedness.**
- The first figure cited is Fig. 12a (appendix), and it carries the opening result.
- Tables 15, 18 and 30 and Figs. 6–7 carry the main evidence for Secs. 5.3–6.3, all in the appendix.
- The intro's Tang and DeeperBrain sentence is opaque ("a low correlation" has no number).
- Undefined on first use: H1/H2, "unit", "90th-percentile gate", "enriched CHB-MIT", "identity", MI210/A100/L40S, "53.6% of MI below".
- *Fix:* buy space by cutting Eq. 1's implementation details, the filter padding, and the Table 1 caption (about nine lines of seed bookkeeping; move to appendix). Spend it on definitions and one compact rotation-sign table.

**MINOR**
- Table 1 bolds the best-seed single run against means; add a three-seed-mean row.
- ISRUC compares single-epoch against 20-epoch protocols; keep the note in the caption.
- Proposition (ii), "patch p ⊂ W_p", reuses p for patch, phase and projection.
- "T0" is used for both the scratch reference and the frozen reference.
- "preregistered" is used five times without saying where it was registered.
- The abstract opens with "We measure" before stating the problem. Use: tokenizers omit cross-band relations → measured PAC is a mixture → what it is on TUEV → design → result.

**6. Missing references**
- Bispectrum and PAC equivalence beyond Kovach: Hyafil 2015 "Misidentifications…", Shahbazi/Zandvoort–Nolte.
- Jensen et al. 2016 and Gerber et al. 2016 on non-sinusoidal or transient PAC.
- Lozano-Soldevilla 2016.
- SincNet-style EEG front ends (e.g. Sinc-ShallowNet/EEG-Sinc).
- Complex-valued and phase-aware networks (Trabelsi et al. 2018).
- Scattering/phase harmonics is already cited.

**7. Visual review**
- Fig. 1: legible. In (a) the CI labels for 1.15 and 0.98 crowd the dashed line, and the legend box sits close to the SPSW/EYEM rows. In (b) the Nested and Waveform segments are invisible at this scale; state so or add an inset.
- Fig. 2: box-internal text is unreadable at print size (about 4 pt). Enlarge or strip the formulas.
- Page 3: large vertical gaps between the (i)/(ii)/(iii) paragraphs (column stretch). Page 4 is equation-dense.
- Fig. 3: sits on p. 5 above text about Table 1, ahead of its Sec. 5.2 reference. y-labels are cramped, and the "PAC (H1)" seed-0 bar overlaps the legend row.
- Table 1: floats on p. 6, one page after Sec. 5.1. The 0.6404 BAcc sits unbolded next to a bolded row label, which is fine, but the caption is longer than the table is tall.
- Table 2: good.
- Fig. 4(a): the "0.6706" label collides with the three-environment markers, and the 0.7022 and 0.6839 labels overlap their bars.
- Table 3: sits on p. 8 after Sec. 6.3 and Limitations, split from Sec. 6.2. The red pending cells are clear.
- Limitations breaks across pp. 7–8 with a float between. The body ends with roughly half of p. 8 free, which is room for the fixes in Major 7.

**8. Verdict: No** (Almost, once Critical 1–2 and Major 3–4 are restructured and the add-on results land).
