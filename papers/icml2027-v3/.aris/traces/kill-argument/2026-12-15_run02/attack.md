# Reviewer trace: kill-argument attack memo (final text; owner scope applied)

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: aabf012104f5b9567
- saved: 2026-12-14T19:27:14.914425Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

**Rejection memo**

The paper's causal chain breaks at every link, on its own evidence.

- **Measurement to design.** Sec. 3.2 finds pathological coupling sustained (55.9%, median nine slow cycles), yet consequence (ii) prescribes a 0.25 s moment. Table 6 shows that moment detects delta-beta coupling at chance (AUC 0.526, phase MAE 27 degrees). Replacing it with 5 s changes TUEV kappa by +0.003 (Table 11).
- **Phase claim.** Coupling phase does not "outperform every alternative": additive coefficients score 0.7041 vs 0.6736 (Table 2), and the H1 reference (0.7040 vs 0.6932) and geometric transport (0.6969 vs 0.6846) also win (Table 11).
- **Readability claim.** "PAC linearly readable at no cost" is not what the appendix shows. Validation R² is 0.000 for delta-beta and theta-gamma (Table 10). Within-class R² is at most 0.068 in every event class (App. H). The encoder-layer effect reverses (-0.087 [-0.108, -0.058]). Scratch LaBraM and TFM tokenizers read PAC as well or better (Table 9). Erasing PAC equals erasing shuffled targets (0.4629 vs 0.4711). H2 failed one of ten tests.
- **Tokenizer credit.** A CBraMod stem on the same encoder reaches 0.7381, above CfFT's 0.7134 (Table 7). Rotation lowers IIIC and CHB-MIT (-0.060; BIOT -0.1645).
- **Extension.** T2's +0.032 is smaller than the 0.043 spread of the identical reference across hardware (0.7134, 0.6736, 0.6706; App. H), and T2 (0.7022) is below the headline.

**Rejection points**

P_1. "Estimate locally... follows" from the measurement (Sec. 3.3 ii) is contradicted: coupling is sustained, the 0.25 s moment is at chance on delta-beta (Table 6), and the 5 s and 1 s windows change kappa by +0.003 and -0.007.

P_2. "Coupling phase outperforms every alternative rotation reference on TUEV" (abstract, contribution 3) is contradicted by additive coefficients (+0.0305), the H1 reference (+0.0108) and geometric transport (+0.0123) in Tables 2 and 11.

P_3. "Makes PAC linearly readable... at no cost" (abstract, Sec. 5.2, Conclusion) is contradicted by zero validation R² (Table 10), near-zero within-class R², the encoder-level reversal, and the failed H2 test.

P_4. "Existing tokenizers leave coupling implicit / encoders struggle to recover it" (Intro) is contradicted by Table 9, where scratch TFM (0.458/0.397/0.309) and LaBraM tokenizers match or exceed CfFT's PAC readout; Table 8 shows PAC erasure is indistinguishable from shuffled erasure.

P_5. The headline 0.7134 credited to the "Tokenizer" contribution is undercut by Table 7 (CBraMod stem on the same encoder, 0.7381) and by rotation hurting IIIC and CHB-MIT (Table 13), where Sec. 3.1 claims PAC is informative.

P_6. "Measurement-driven extension... raises kappa by +0.032, which supports designing tokenizers from what coupling is" (Conclusion) is unsupported: the same reference spans 0.6706-0.7134 across hardware, and T2 is assigned to consequence (iii) although its 5 s window is consequence (ii) and uses no source information.

P_7. "83.5%... fit none of the three known mechanisms" and "rarely nested (0.1%)" (Intro, Sec. 3.2) overstate: App. G says the waveform/transient split is "unresolved", thresholds come from synthetic signals only, and "broadband discharge morphology" is a post hoc reading; App. I shows cross-frequency features add -0.0069 on TUEV over a spectral baseline, undermining "keep the coupling phase".
