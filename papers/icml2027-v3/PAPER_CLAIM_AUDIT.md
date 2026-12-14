# Paper Claim Audit

- Verdict: **WARN** (`missing_evidence_only`)
- Reviewer: claude-fable-5-2 (fresh Fable subagent; same family as the executor, so provisional)
- Traces: `.aris/traces/paper-claim-audit/`
- Generated: 2026-12-14T19:31:24Z

About 400 main-body numbers and 25 superlative/direction/count statements, plus about 165 appendix numbers, checked against experiments/audits, runs.csv, docs and papers/icml2027/evidence: no number_mismatch, config_mismatch or aggregation_mismatch. Two missing_evidence rows remain (operator-trace caption details: seed 2 and event time; seed counts of four published baselines), both carried over from the previous manuscript.

## Details

```json
{
 "note": "Route: fresh subagent via the Agent tool with model override 'fable' (user-selected; Codex not used). After the reviewer's last pass on the text, seven sentences were reworded to implement the kill-argument adjudicator's recommended fixes (diff in .aris/traces/kill-argument/2026-12-15_run02/post_defense_rewordings.diff); they change no number, citation key, equation or proof line. The auditor re-audited the full main body after the owner-directed rewrite (final_run02.md) and confirmed five corrected sentences (final_run03_delta.md).",
 "total_claims": 590,
 "mismatches": [
  {
   "location": "operator-trace caption (fig:operator-trace)",
   "claim": "trained operator of seed 2; event near 2.4 s",
   "cls": "missing_evidence",
   "evidence": "window, channel and bands appear only in presentations/20261211-group-meeting/make_operator_figure.py",
   "fix": "record checkpoint, window index and event time in an audit note"
  },
  {
   "location": "app:data, paragraph 'Seed counts and sources of the published baselines'",
   "claim": "CBraMod, CSBrain and TFM use five seeds, EEGPT three",
   "cls": "missing_evidence",
   "evidence": "papers/icml2027/evidence/citation-audit.md confirms LaBraM, BIOT and REVE counts only",
   "fix": "add the four counts with their source tables to published-baselines.md"
  }
 ],
 "earlier_runs": [
  "preloop_phase4.7.md: FAIL on two wording-level config_mismatch items, both fixed",
  "final_run01.md: WARN",
  "final_run02.md: WARN",
  "final_run03_delta.md: WARN"
 ],
 "result_files": [
  "experiments/audits/pac-power-increment-20261123.md",
  "experiments/audits/cfc-pac-closure-20261122.md",
  "experiments/audits/cfc-erase-20261122.md",
  "experiments/audits/pac-readout-chbmit-twoaxis-20261204.md",
  "experiments/audits/pac-token-readout-twoaxis-20261113.json",
  "experiments/audits/tuev-source-attribution-20261213.md",
  "experiments/audits/tuev-mechanism-grid-20261214.md",
  "experiments/audits/feature-profile-tuev-20261213.md",
  "experiments/audits/feature-profile-preregistration-20261213.md",
  "experiments/audits/cfft-aac-control-20261123.md",
  "experiments/audits/injection-controls-torch-20261205.md",
  "experiments/audits/identity-controls-20261203.md",
  "experiments/audits/pac-window-5s-20261203.md",
  "experiments/audits/coupling-selection-20261214.md",
  "experiments/audits/coupling-selection-plan-20261214.md",
  "experiments/audits/tuev-main-checkpoint-20261123.md",
  "experiments/audits/feature-priors-step1-20261209.md",
  "experiments/runs.csv",
  "docs/3-experiments.md",
  "docs/2-method-data.md",
  "papers/icml2027/evidence/published-baselines.md",
  "papers/icml2027/evidence/main-table.csv",
  "papers/icml2027/evidence/claims.csv"
 ],
 "hash_scope_note": "Only main.tex and references.bib are hashed: experiments/runs.csv and docs/ are being extended by a separate worker during this run."
}
```
