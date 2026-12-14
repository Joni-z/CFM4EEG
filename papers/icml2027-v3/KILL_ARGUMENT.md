# Kill Argument

- Verdict: **WARN** (`partial_critical_or_repeated_major`)
- Reviewer: claude-fable-5-2 (fresh Fable subagent; same family as the executor, so provisional)
- Traces: `.aris/traces/kill-argument/2026-12-15_run02/`
- Generated: 2026-12-14T19:31:24Z

Attack memo of 7 points adjudicated against the final text: 1 answered, 6 partially answered (5 at major), 0 unresolved. Verdict computed from the counts.

## Details

```json
{
 "note": "Attack and defense are two fresh Fable subagents (Agent tool, model override 'fable'). By the paper owner's decision relayed by the coordinator, seed counts, absent caveats/Limitations and the absent component-attribution experiment were out of scope for both. After the adjudication, seven sentences were reworded along the adjudicator's recommended fixes for P_1, P_3, P_4, P_5 and P_7 (post_defense_rewordings.diff); the verdict below is the adjudication BEFORE those rewordings and was not re-run. Not adopted: crediting T2 to consequences (ii) and (iii) in the abstract (P_6; the coordinator's story assigns it to the third consequence), and adding the IIIC PAC-minus-AAC value to the prose (P_2 residual; the number is in the table). An earlier attack memo on the pre-owner-revision text is in .aris/traces/kill-argument/2026-12-15_run01/.",
 "attack_thread_id": "aabf012104f5b9567",
 "defense_thread_id": "a1076a2c2a9e860ca",
 "attack_memo": "**Rejection memo**\n\nThe paper's causal chain breaks at every link, on its own evidence.\n\n- **Measurement to design.** Sec. 3.2 finds pathological coupling sustained (55.9%, median nine slow cycles), yet consequence (ii) prescribes a 0.25 s moment. Table 6 shows that moment detects delta-beta coupling at chance (AUC 0.526, phase MAE 27 degrees). Replacing it with 5 s changes TUEV kappa by +0.003 (Table 11).\n- **Phase claim.** Coupling phase does not \"outperform every alternative\": additive coefficients score 0.7041 vs 0.6736 (Table 2), and the H1 reference (0.7040 vs 0.6932) and geometric transport (0.6969 vs 0.6846) also win (Table 11).\n- **Readability claim.** \"PAC linearly readable at no cost\" is not what the appendix shows. Validation R² is 0.000 for delta-beta and theta-gamma (Table 10). Within-class R² is at most 0.068 in every event class (App. H). The encoder-layer effect reverses (-0.087 [-0.108, -0.058]). Scratch LaBraM and TFM tokenizers read PAC as well or better (Table 9). Erasing PAC equals erasing shuffled targets (0.4629 vs 0.4711). H2 failed one of ten tests.\n- **Tokenizer credit.** A CBraMod stem on the same encoder reaches 0.7381, above CfFT's 0.7134 (Table 7). Rotation lowers IIIC and CHB-MIT (-0.060; BIOT -0.1645).\n- **Extension.** T2's +0.032 is smaller than the 0.043 spread of the identical reference across hardware (0.7134, 0.6736, 0.6706; App. H), and T2 (0.7022) is below the headline.\n\n**Rejection points**\n\nP_1. \"Estimate locally... follows\" from the measurement (Sec. 3.3 ii) is contradicted: coupling is sustained, the 0.25 s moment is at chance on delta-beta (Table 6), and the 5 s and 1 s windows change kappa by +0.003 and -0.007.\n\nP_2. \"Coupling phase outperforms every alternative rotation reference on TUEV\" (abstract, contribution 3) is contradicted by additive coefficients (+0.0305), the H1 reference (+0.0108) and geometric transport (+0.0123) in Tables 2 and 11.\n\nP_3. \"Makes PAC linearly readable... at no cost\" (abstract, Sec. 5.2, Conclusion) is contradicted by zero validation R² (Table 10), near-zero within-class R², the encoder-level reversal, and the failed H2 test.\n\nP_4. \"Existing tokenizers leave coupling implicit / encoders struggle to recover it\" (Intro) is contradicted by Table 9, where scratch TFM (0.458/0.397/0.309) and LaBraM tokenizers match or exceed CfFT's PAC readout; Table 8 shows PAC erasure is indistinguishable from shuffled erasure.\n\nP_5. The headline 0.7134 credited to the \"Tokenizer\" contribution is undercut by Table 7 (CBraMod stem on the same encoder, 0.7381) and by rotation hurting IIIC and CHB-MIT (Table 13), where Sec. 3.1 claims PAC is informative.\n\nP_6. \"Measurement-driven extension... raises kappa by +0.032, which supports designing tokenizers from what coupling is\" (Conclusion) is unsupported: the same reference spans 0.6706-0.7134 across hardware, and T2 is assigned to consequence (iii) although its 5 s window is consequence (ii) and uses no source information.\n\nP_7. \"83.5%... fit none of the three known mechanisms\" and \"rarely nested (0.1%)\" (Intro, Sec. 3.2) overstate: App. G says the waveform/transient split is \"unresolved\", thresholds come from synthetic signals only, and \"broadband discharge morphology\" is a post hoc reading; App. I shows cross-frequency features add -0.0069 on TUEV over a spectral baseline, undermining \"keep the coupling phase\".",
 "decomposed_points": [
  {
   "id": "P_1",
   "label": "0.25 s window vs sustained coupling",
   "verdict": "partially_answered",
   "severity_if_unresolved": "major"
  },
  {
   "id": "P_2",
   "label": "coupling phase vs alternatives",
   "verdict": "answered_by_current_text",
   "severity_if_unresolved": "minor"
  },
  {
   "id": "P_3",
   "label": "PAC readability",
   "verdict": "partially_answered",
   "severity_if_unresolved": "major"
  },
  {
   "id": "P_4",
   "label": "'encoders struggle' motivation",
   "verdict": "partially_answered",
   "severity_if_unresolved": "major"
  },
  {
   "id": "P_5",
   "label": "tokenizer credit for 0.7134",
   "verdict": "partially_answered",
   "severity_if_unresolved": "major"
  },
  {
   "id": "P_6",
   "label": "extension and consequence (iii)",
   "verdict": "partially_answered",
   "severity_if_unresolved": "major"
  },
  {
   "id": "P_7",
   "label": "'fit none of three mechanisms'",
   "verdict": "partially_answered",
   "severity_if_unresolved": "minor"
  }
 ],
 "counts": {
  "answered_by_current_text": 1,
  "partially_answered": 6,
  "still_unresolved": 0
 },
 "net_assessment": "The revisions removed the two flatly false sentences ('every alternative', 'no cost'), and the appendix reports every adverse number the memo cites. The main text kept wording stronger than its own appendix in five places (the 0.25 s moment 'registers alignment', the readability claim, the 'encoders struggle' motivation, tokenizer credit for 0.7134, T2 assigned to consequence (iii)); all are rewordings, none needs a new experiment.",
 "top_action_items": [
  "State the readability claim as a pooled test-split tokenizer gain over identity and reword the motivation sentence (done in part: 'raises the linear readout', 'weakly encoded')",
  "Describe the 0.25 s moment by what the synthetic table supports (done: strength tracking rho 0.791-0.968) and credit T2 to consequences (ii) and (iii) (not adopted)",
  "Credit 0.7134 to CfFT plus the two-axis encoder (done in contribution 2) and say 'left unassigned' (done)"
 ]
}
```
