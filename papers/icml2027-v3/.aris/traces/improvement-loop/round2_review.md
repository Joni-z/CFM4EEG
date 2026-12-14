# Reviewer trace: improvement loop round 2 review (cold)

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: a52c111540d4ea123
- saved: 2026-12-14T19:04:30.686987Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

**Review: "CfFT: Cross-Frequency Fusion for EEG Tokenization"**

**1. Overall score: 4/10** (5 if the fixes below are made and the add-on results arrive)

**2. Summary.** The paper measures what δ–β PAC is on TUEV (discharge-concentrated, almost never nested), derives three design consequences, and builds a zero-parameter phase-rotation tokenizer with a 1.2M scratch encoder. It then tests the design with ablations, a single-run extension (T2) and a pending preregistered attribution test. The measurement is careful and the reporting unusually honest, but several links in the chain do not follow, and the two headline tokenizer claims (PAC-specific readout, "phase matters") are stated more specifically than the paper's own numbers allow.

**3. Strengths (ranked)**
1. The source-by-mechanism measurement (Sec. 3.2) is a real contribution: preregistered indicators, synthetic validation, and scope held to δ–β.
2. Unfavourable numbers are kept in the tables (TUEV BAcc, TUAB, CHB-MIT sign, CBraMod-stem 0.7381, additive 0.7041).
3. The frozen add-on design is sound: neutral start, matched twins, failure conditions fixed in advance. The red placeholders are handled honestly.
4. A 1.2M scratch model is competitive on TUEV/ISRUC κ.

**4–5. Weaknesses and fixes**

**CRITICAL 1. The step from "what coupling is" to "compute coupling" is missing.** Sec. 3 concludes that TUEV PAC is broadband discharge morphology, i.e. waveform shape. The paper never argues why a coupling moment is then needed instead of a waveform stem that sees the transient directly. Its own appendix supports the alternative:
- A CBraMod stem on the same encoder reaches 0.7381, above CfFT's 0.7134.
- Scratch LaBraM and TFM tokenizers match or exceed CfFT's tokenizer PAC readout (δ–β 0.415 and 0.458 vs 0.444, Table 12).
- PAC adds +0.018 AUC over frequency summaries and −0.0069 over the richer spectral baseline.

The abstract says tokenizers are "omitting" coupling; the introduction says "implicit". Only the second is supported.

*Fix:* State the goal difference in the Introduction and Sec. 3.3: CfFT offers an explicit, parameter-free, testable handle on event-locked cross-band alignment, not the only route to accuracy. Bring the Table 12 and CBraMod-stem numbers into Sec. 5.2 and 5.1 as that comparison. Change "omitting" to "leave implicit".

**CRITICAL 2. "Rotation writes PAC into tokens" is not PAC-specific.** In Table 28, seed 2, Frequency (+0.170) and Time domain (+0.171) rise more than PAC (+0.142), and cross-channel rises +0.104 in both seeds. H2 is framed as non-inferiority ("at little cost"), which undersells those gains and oversells specificity. Two further points sit only in the appendix or go unexplained:
- Within-class readout is ≤0.068, and the sign reverses at the encoder layer.
- Validation-split tokenizer R² is 0.000 for δ–β and θ–γ in every arm (Table 14), while test is 0.444.

*Fix:* Claim "rotation raises linear readout across descriptor families, PAC included (+0.156/+0.142)" in the abstract, contributions and Sec. 5.2. Explain the validation/test discrepancy in one sentence.

**MAJOR 3. Consequence (ii) does not follow, and its test is null.** The measured pair is δ–β and pathological units are sustained (median nine cycles). A 0.25 s moment spans under one δ cycle (synthetic AUC 0.526). "Each complex is local" is inferred from post hoc unassigned units. The 5 s replacement is a tie (0.6964 vs 0.6932) and 1 s gives −0.007.

*Fix:* Say what Z is at 0.25 s: an event-timing alignment feature, not a δ-phase estimator. Report the window ablation as equivalence, which justifies the local choice by cost and resolution.

**MAJOR 4. T2 does not act on consequence (iii).** The 5 s window is the epoch-scale half of (ii), and the alignment scalar is a mechanism axis; neither concerns source. "Do not assume the source" is also satisfied by doing nothing.

*Fix:* Restate (iii) positively ("expose mechanism axes instead of gating by source"), or attribute the 5 s window to (ii). Rename Sec. 6 and the abstract sentence to match. "T2" is undefined jargon in the abstract; describe it.

**MAJOR 5. Ablation deltas sit inside the paper's own environment spread.** The same recipe and seed gives 0.7134, 0.6736 and 0.6706. That 0.043 spread exceeds the AAC (−0.0315), identity (−0.014) and T2 (+0.032) effects. Other calibration problems in Sec. 5.3:
- Identity beats magnitude-only and own-phase, so those controls show that wrong rotations hurt, not that phase helps.
- Additive coefficients (+0.0305) are waved off while the equal-sized AAC gap counts as evidence.
- The Sec. 5.4 title says "and Encoder", but the text denies an encoder interaction.

*Fix:* Retitle 5.3 to its supported scope (cross-band phase vs. magnitude and own-phase). Treat additive symmetrically as a tradeoff (higher κ in one block, 4,096 parameters, untested readout). Drop "and Encoder". State the environment spread once in Sec. 5 as the noise scale.

**MAJOR 6. Benchmark headline.** Table 1 bolds the best of three seeds against baseline multi-seed means. The mean margin over CSBrain (0.6988 vs 0.6833) is about one SD, and two of the three seed-2 environments fall below it.

*Fix:* Make the three-seed mean the bolded primary row and lead with it in the abstract. The claim "above every reported mean" remains true.

**MAJOR 7. Narrative weight and stacked caveats.** Sec. 6 spends about 1.5 pages on a single-run +0.032, and the conclusion ends on "or neither". The single-run, no-training-variance and two-components caveat appears in the abstract, introduction, Sec. 6.1 (three times), the Fig. 4 caption, Limitations and Conclusion. Defensive clauses outside Limitations include:
- "does not estimate natural-prevalence performance"
- "does not isolate a PAC increment"
- "not shown to be physiological nesting"
- "not use of coupling as label information"

*Fix:* State each caveat once where the number appears and once in Limitations. Specific cuts and moves:
- Move the swap/erasure sentence (Sec. 5.4) to the appendix.
- Compress the TUSZ S1/S2 paragraph to two sentences.
- Move the −0.0069 explanation out of consequence (i) and into Sec. 3.1.
- End the conclusion on the measurement and tokenizer.

Page 8 has about 0.4 page free for the arguments in points 1 and 3.

**MINOR**
- Notation: `i` is both band index and imaginary unit in Eqs. 3–6; `p` is both patch index and phase vector; MI is both modulation index and part of "MI210".
- Proposition parts (i)/(ii) collide with consequences (i)/(ii) ("Implementing (i) over all lower bands (ii)").
- "Zero fusion parameters" appears three times in Sec. 4.3. The Proposition is near-trivial and could be one sentence.
- Hardware names (MI210, A100, L40S, "environment B") serve as experimental conditions and are used before they are defined. Rename them Env-1/2/3.
- "Mechanism rows" is used in the abstract and introduction before the grid is defined.
- In the abstract, "nested in only 0.1%, consistent with broadband morphology" attaches the inference to the wrong statistic (it belongs to the 83.5% unassigned).
- The Sec. 3.1 CIs (±0.005) appear to use a different bootstrap from the block bootstrap used elsewhere; say which.
- Sec. 5.4 offers no reason for the CHB-MIT reversal, even a measurement-based hypothesis marked as such.

**6. Missing references**
- Spurious PAC from waveform shape: Kramer et al. 2008; Lozano-Soldevilla et al. 2016; Gerber et al. 2016; Jensen et al. 2016.
- ACNS critical-care EEG terminology (Hirsch et al. 2021) for periodic discharges.
- Probing controls and linear erasure: Hewitt & Liang 2019; Elazar et al. 2021; Belrose et al. 2023 (LEACE).

**7. Visual review**
- **Fig. 1:** At 3 cm it is too small. The labels and markers for PLED, SPSW, EYEM and ARTF crowd between 1 and 2. The Nested and Waveform segments are invisible in panel (b). It floats on p.4 but is discussed on p.3.
- **Fig. 2:** Equations inside the boxes are unreadable at 0.78 width.
- **Fig. 3:** Cramped y-labels; the H2 shading is barely visible.
- **Fig. 4:** The T2 value label sits left of its interval while the others sit right. The panel gap is large. The "L40S, A100 / MI210" labels are tiny.
- **Table 1:** Column groups are visually misaligned. TUEV wF1 abuts TUAB BAcc, and TUAB AUROC abuts ISRUC BAcc.
- **Table 3:** Mostly red, which is acceptable; the "Scores" header wraps.
- **Layout:** The fragment "no arm enters the main model." is orphaned under the floats on p.8.
- **Citation order:** The first figure cited in the main text is "Figure 12a", and key evidence is cited as Tables 9, 21, 25 and 26. Consider promoting Fig. 12a.
- **Colour:** Semantics shift between figures. Vermilion means pathological in Fig. 1, seed 2 in Fig. 3 and T2 in Fig. 4.

**8. Verdict: No.** The fixes are all framing and structure, but points 1 and 2 change what the paper claims, and the final section needs its results.
