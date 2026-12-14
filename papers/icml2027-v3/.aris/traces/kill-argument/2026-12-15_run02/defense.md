# Reviewer trace: kill-argument defense adjudication

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: a1076a2c2a9e860ca
- saved: 2026-12-14T19:30:25.774846Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

Adjudicated against the current `/Users/mr.z/Projects/CFM4EEG/cfm-operator/papers/icml2027-v3/main.tex` only; I did not open `main.pdf`. Out-of-scope grounds (seed counts, missing caveats, component attribution) were set aside.

### Point P_1: Measurement to 0.25 s window
**Attack claim**: "Estimate locally" does not follow: pathological coupling is sustained, the 0.25 s moment is at chance on δ–β, and 1 s / 5 s windows barely change κ.
**Verdict**: partially_answered
**Evidence (or lack of)**: L298 now names two timescales and says epoch-scale repetition needs a longer window; L578 gives the synthetic AUCs. But L298 and L346 say the 0.25 s moment "registers event-level alignment", citing an appendix that shows δ–β AUC 0.526, MAE 27° (L1021, L1038). Only 10.4% of pathological units are brief (L288).
**Severity if unresolved**: major
**If unresolved, recommended fix**: At L298 and L346 replace "registers event-level alignment" with what L1038 supports (tracks coupling strength, ρ 0.79–0.97, and θ–γ/α–γ phase within 3°), and retitle (ii) "estimate at patch and epoch scales".

### Point P_2: Coupling phase vs alternatives
**Attack claim**: "Outperforms every alternative rotation reference" is contradicted by additive coefficients (+0.0305), the H1 reference (+0.0108) and geometric transport (+0.0123).
**Verdict**: answered_by_current_text
**Evidence (or lack of)**: The "every alternative" wording is gone. L81, L94 and L102 name only own-band phase, magnitude and AAC, all supported by Table 2 (L562–571). L578 states the additive +0.0305 in the main text; L1286 reports H1 and transport. Residual: L578 lists the AAC wins and omits IIIC (−0.0187, L1245).
**Severity if unresolved**: minor
**If unresolved, recommended fix**: Add "and below AAC on IIIC (−0.0187)" to L578.

### Point P_3: PAC readability
**Attack claim**: "Linearly readable at no cost" is contradicted by zero validation R², near-zero within-class R², an encoder-level reversal and a failed H2 test.
**Verdict**: partially_answered
**Evidence (or lack of)**: "No cost" is now "little cost" and H2 9/10 is stated (L544), so that part is answered. Unanswered in the main text: validation R² is 0.000 for δ–β and θ–γ in every arm and α–γ favours identity (L1180–1183). Pooled readout comes "mostly from background" (L1891), and the encoder-layer difference is −0.087 (L1891). L546 says probes "confirm".
**Severity if unresolved**: major
**If unresolved, recommended fix**: Reword L81/L94/L101/L731 to "raises pooled test-split tokenizer PAC R² over identity (δ–β 0.154→0.444)" and retitle §5.2 accordingly.

### Point P_4: "Encoders struggle to recover coupling"
**Attack claim**: Table 9 shows scratch TFM and LaBraM tokenizers read PAC as well as or better than CfFT; PAC erasure is indistinguishable from shuffled-target erasure.
**Verdict**: partially_answered
**Evidence (or lack of)**: The appendix concedes both (L1128, L1138–1144; erasure 0.4629 vs 0.4711 at L1101). The main text has no response: L88 still infers that encoders struggle and cites published erasure as support. "Without computing a coupling statistic" is true. Only pretrained fine-tuned tokenizers read PAC poorly (0.007, 0.087; L1145–1146).
**Severity if unresolved**: major
**If unresolved, recommended fix**: Replace "Two findings indicate encoders struggle to recover it" (L88) with "Two published studies of pretrained models report coupling as their weakest-encoded family", and drop the erasure clause.

### Point P_5: Tokenizer credit for 0.7134
**Attack claim**: A CBraMod stem on the same encoder reaches 0.7381; rotation lowers IIIC and CHB-MIT, where the paper says PAC is informative.
**Verdict**: partially_answered
**Evidence (or lack of)**: This is a deliberate position: L401 separates "host model is a credible competitor" from what the tokenizer contributes, and L582 reports the IIIC/CHB-MIT losses in the main text. It is sustainable for the comparison with published numbers. It is not sustainable for contribution 2 (L101), which files 0.7134 under "Tokenizer" while 0.7381 appears only at L1068 and identity alone gives 0.6991 (L563).
**Severity if unresolved**: major
**If unresolved, recommended fix**: Reword L101 to "CfFT with the two-axis encoder reaches…", crediting the tokenizer only with the rotation-minus-identity differences.

### Point P_6: Extension and consequence (iii)
**Attack claim**: The +0.032 is within hardware spread of the reference, and T2 is credited to consequence (iii) though its 5 s window belongs to (ii) and uses no source information.
**Verdict**: partially_answered
**Evidence (or lack of)**: The hardware-spread part is run-variance and set aside; the paired same-environment interval is given (L721, L2210). The assignment part stands. L298 places the 5 s window under consequence (ii), yet L81, L96, L586 and L731 credit T2 to (iii). The source-directed arms are null (L727), and a 5 s window alone gives +0.003 (L1225).
**Severity if unresolved**: major
**If unresolved, recommended fix**: State at L81/L96/L586/L731 that T2 acts on consequences (ii) and (iii), and end L731 at the interval.

### Point P_7: "Fit none of three mechanisms"
**Attack claim**: The 83.5% and 0.1% figures overstate: the waveform/transient split is unresolved, thresholds are synthetic-only, the discharge reading is post hoc, and cross-frequency features add −0.0069 on TUEV.
**Verdict**: partially_answered
**Evidence (or lack of)**: The 0.1% is supported as an upper bound (L282). §3.2 says "unassigned", "post hoc" and "consistent with" (L288), and −0.0069 is in the main text (L122). But L90 says these units "fit none of the three known mechanisms", while L1602 and L1811 say waveform recall is 0.63 with misses unassigned and the split "unresolved".
**Severity if unresolved**: minor
**If unresolved, recommended fix**: Change L90 to "83.5% of coupled pathological units are left unassigned by the three-mechanism rule".

## Summary
Total rejection points: 7
- answered_by_current_text: 1
- partially_answered: 6
- still_unresolved: 0

## Net assessment
The revisions removed the two flatly false sentences ("every alternative", "no cost"), and the appendix reports every adverse number the memo cites. The paper would still not survive a senior area-chair read intact, because the main text keeps wording stronger than its own appendix in five places. These are the "registers alignment" claim for the 0.25 s moment, the readability claim, the "encoders struggle" motivation, the tokenizer credit for 0.7134, and the assignment of T2 to consequence (iii). None needs a new experiment; all are rewordings to what the tables already show. The memo's line that the chain "breaks at every link" is overstated: P2 is closed and P7 is nearly so.

## Top action items (in priority order, max 3)
1. Fix the readability claim (P3, P4): state it as a pooled test-split tokenizer gain over identity, and reword L88 so the motivation does not contradict L1128.
2. Align the measurement-to-design chain (P1, P6): describe the 0.25 s moment by what the synthetic table supports, and credit T2 to consequences (ii) and (iii).
3. Reattribute the headline (P5, P7): credit 0.7134 to CfFT plus the two-axis encoder at L101, and change L90 to "left unassigned".
