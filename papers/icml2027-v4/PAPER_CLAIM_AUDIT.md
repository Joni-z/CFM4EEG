# Paper Claim Audit

- Verdict: **WARN** (`missing_evidence_only`)
- Reviewer: claude-fable-5-2 (fresh Fable subagent; same family as the executor, so provisional)
- Traces: `.aris/traces/paper-claim-audit/`
- Generated: 2026-12-14T23:04:15Z

Final run: 197 claim rows (main body exhaustive including typed figure coordinates; about 1,500 appendix numbers): 146 exact_match, 43 rounding_ok, 0 number_mismatch, 0 config_mismatch, 0 aggregation_mismatch, 6 unsupported_statement (four wording items), 2 missing_evidence. All four wording items were corrected (slow-cycle count is cycles per window, not persistence; +0.018 AUC scoped to pathological versus background; W misses 20 of 26 unassigned; W leaking into N stated with counts). A delta check of all post-audit edits found no wrong number and three inaccurate sentences, all corrected. Remaining: two missing_evidence rows (spike and sharp-wave durations, confirmed against Kane et al. 2017 full text by the citation audit; the REVE chin-electrode note in the appendix, carried over from the previous manuscript).

## Details

```json
{
 "note": "Reviewer is a fresh Fable subagent (Agent tool, model 'fable'), same family as the executor, so the result is provisional. By the paper owner's decision, seed counts, absent caveats and pending results were out of scope.",
 "runs": [
  "preloop_phase4.7.md: WARN, 0 number mismatch, 7 wording/sign/denominator/citation fixes, all applied",
  "final_run01.md: WARN, 0 mismatch, 4 wording items fixed, 2 missing_evidence",
  "final_run02_delta.md: WARN, 0 wrong numbers, 3 inaccurate sentences fixed (abstract joint profile; additive arm wording; 'sustained coupling is specific')"
 ],
 "counts": {
  "exact_match": 146,
  "rounding_ok": 43,
  "number_mismatch": 0,
  "config_mismatch": 0,
  "aggregation_mismatch": 0,
  "missing_evidence": 2,
  "unsupported_statement": 6
 },
 "remaining_missing_evidence": [
  "operator-trace caption: 'seed 2' and 'near 2.4 s' are recorded only in the presentation script (carried over from v3)",
  "appendix: REVE Table 13 chin-electrode note has no evidence file"
 ]
}
```
