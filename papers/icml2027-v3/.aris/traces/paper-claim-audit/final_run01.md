# Reviewer trace: paper-claim-audit, final (Phase 5.5), on main_round2.tex

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: a58e6dc3ec756a86d
- saved: 2026-12-14T19:19:38.351370Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

**Audit of `/Users/mr.z/Projects/CFM4EEG/cfm-operator/papers/icml2027-v3/main.tex`** (read-only; no files edited)

## 1. Claims checked (approximate counts)

- **Main body** (abstract to Conclusion, including Table 1, the phase table, the add-on table and all three pgfplots figures' coordinates): about 440 numbers.
- **Required appendix passages:** about 135 numbers.
- **Spot checks elsewhere in the appendix:** about 170 numbers. These covered the dataset, seeds, reproduced-vs-reported, CHB-MIT readout, erasure, tokenizer/validation readout, coupling-selection, host and rotation-effect tables, the full design-study table, three shared-protocol cells, the Closure ratios and the AAC recalls.

No number_mismatch, config_mismatch or aggregation_mismatch was found. Everything not listed in section 2 is exact_match or rounding_ok. The requested checks came out as follows:

- **Table 1 mean row:** 0.6184 / 0.6988 / 0.8419 matches the seeds table and the ledger (rows 491c3b…, 930fc3…, 55ab79…). The sample SDs 0.0349 / 0.0144 / 0.0083 recompute.
- **Best-seed labelling:** 0.7134 is labelled "best single run" or "single run" at every use, and seed 2 does have the highest validation κ (0.6387).
- **Environment and seed labels:** MI210 0.7134 (55ab79…), A100 0.6736 (45f545…) and L40S 0.6706 (10086a…) are all correct. The plan confirms T0 differs from the A100 record only in name, group and wall-clock cap.
- **Deltas:** all recompute from unrounded ledger values (−0.0143, −0.0516, −0.1128, −0.0315, −0.0128, +0.0305, +0.0031, +0.032 from 0.03165).
- **Interval types:** each matches its source (window resampling for the power increment and PAC−AAC; 368-window block bootstrap for the source grid, profile and coupling selection; recording-level for CHB-MIT).
- **Implicit counts:** "9 of 10", "five pretrained baselines" (0.6409–0.6903), "14 baseline families", "120 pairs" and the 1,224,486 parameter breakdown all hold. So does 34,944 = 32,896 + 2,048 = 1,259,430 − 1,224,486.
- **"Only coupling phase matches or exceeds no rotation":** true among the rotation references (own-band, magnitude-only and AAC all fall below identity in their block).
- **Frozen add-on test:** no add-on test result is stated anywhere. Only T0's own scores, the pilot validation values (0.6108 / 0.6058 / 0.6089), the step-0 value 0.0 for arms A and B, and the B-ctrl constants appear, and all match the plan. No add-on result file exists in `experiments/audits/`.

## 2. Claims that are not exact_match or rounding_ok

| Line | Claim | Evidence | Class | Fix |
|---|---|---|---|---|
| 857 | "CBraMod, CSBrain and TFM use five seeds, EEGPT three" | `citation-audit.md` confirms only LaBraM (five), BIOT (five for Tables 2–3) and REVE (ten TUEV models); `claims.csv` row 19 repeats only the BIOT and REVE counts. No listed file states the counts for CBraMod, CSBrain, TFM or EEGPT. | missing_evidence | Add the four seed counts, with the table or section they come from, to `published-baselines.md`; otherwise soften the sentence. |
| 825 | Operator-trace caption: "seed 2", event "near 2.4 s" | No listed evidence file records the checkpoint seed or event time. SPSW, F4–C4, 3.1–4.3 Hz and 20–28 Hz are supported only by `presentations/20261211-group-meeting/make_operator_figure.py`. | missing_evidence | Record the checkpoint SHA or seed, window index, channel and event time in an audit note or experiment card. |
| 1198–1207 | Encoder-readout table, row "TFM-Tokenizer (reproduced) 0.503 / 0.338 / 0.308" | Found only in `claims.csv` row 18. The JSON it cites (`real-eeg-pac-tfm-20261115.json`) contains only the released checkpoint (0.537 / 0.333 / 0.342). The reproduced tokenizer values 0.458 / 0.397 / 0.309 are in `docs/3-experiments.md` line 238. | ambiguous_mapping | Point the row at the raw result of the reproduced checkpoint and add it to the audits. |
| 2339 | "so the plan expects B close to B-ctrl" | `frozen-addon-plan-20261215.md`: "the audit expects B to be close to B-ctrl. Predictions 2 and 4 state the claim under test, not that expectation." | ambiguous_mapping | Write "an independent audit expects B close to B-ctrl; P2 and P4 state the claim under test". |
| 725 | "nearly all coupled δ–β units are broadband-aligned (0.3% low)" | `tuev-mechanism-grid-20261214.md` post hoc row "all": low 0.3 / intermediate 33.4 / high 66.2. Line 290 uses "broadband-aligned (59.8% high)" for the same indicator. | ambiguous_mapping | Write "only 0.3% have low broadband alignment (66.2% high, 33.4% intermediate)". |
| 419–420 | Bold "best" weighted F1 0.8513 in the single-run row | True for seed 2 only. The three-seed mean 0.8419 (line 420) is below REVE-Base 0.8451. The κ bold holds for both rows (0.6988 > 0.6833). | ambiguous_mapping (best-seed-dependent bold; the row is labelled single run) | Remove the bold on weighted F1, or note in the caption that only κ leads on the three-seed mean. |
| 575 | "gives no difference in TUEV κ (0.6964 vs 0.6932)" | `pac-window-5s-20261203.md`: +0.0031 in a single run, smaller than the three-seed SD of 0.014. The appendix (line 1326) says "a small difference". | ambiguous_mapping (wording) | Write "a +0.003 difference, within seed variation". |

Observations that need no fix:

- **Additive block (lines 566–568, 1323):** `injection-controls-torch-20261205.md` prints truncated values (0.6607 / 0.6420 / 0.6735 / 0.7040). The paper's 0.6608 / 0.6421 / 0.6736 / 0.7041 are the correct roundings of the ledger values (0.66076 / 0.64208 / 0.67357 / 0.70407).
- **Line 124:** −0.0069 and +0.0567 are placebo-adjusted increments from `feature-priors-step1-20261209.md`; the raw increments are −0.0021 and +0.0562. The sign and reading are the same.
- **Lines 757 and 2261:** "30%" injected is 13,664 / 46,091 = 29.6%.

## 3. Evidence files opened

In `experiments/audits/`:
- `pac-power-increment-20261123.md`
- `cfc-pac-closure-20261122.md`
- `cfc-erase-20261122.md` and `.json`
- `pac-readout-chbmit-twoaxis-20261204.md`
- `pac-token-readout-twoaxis-20261113.json`
- `tuev-source-attribution-20261213.md`
- `tuev-mechanism-grid-20261214.md`
- `feature-profile-tuev-20261213.md`
- `feature-profile-preregistration-20261213.md`
- `cfft-aac-control-20261123.md`
- `injection-controls-torch-20261205.md`
- `identity-controls-20261203.md`
- `pac-window-5s-20261203.md` and `.json`
- `coupling-selection-20261214.md`
- `coupling-selection-plan-20261214.md`
- `frozen-addon-plan-20261215.md`
- `tuev-main-checkpoint-20261123.md`
- `feature-priors-step1-20261209.md`
- `finetuned-cfc-readout-20261116.md` and `.csv`
- `cfc-stage-comparison-20261116.md`
- `cfc-tokenizer-pac-20261116.csv`
- `real-eeg-pac-tuev-20261110.json`
- `real-eeg-pac-tfm-20261115.json`

Elsewhere under the repository root:
- `experiments/runs.csv` (about 30 records by id or run name)
- `experiments/two-axis.md`
- `docs/3-experiments.md`, `docs/2-method-data.md`, `docs/1-motivation.md`, `docs/4-decisions.md`
- `papers/icml2027/evidence/published-baselines.md`, `comparability.md`, `claims.csv`, `main-table.csv`, `citation-audit.md`, and grep hits in `paper-review-20261202.md` and `host-transfer-audit-20261204.md`
- `presentations/20261211-group-meeting/make_operator_figure.py` and `operator_trace.py` (provenance of the trace figure only)

`main_v2_source.tex` was not used.

## 4. Verdict

Overall verdict: WARN
