# Reviewer trace: paper-claim-audit, pre-loop (Phase 4.7)

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: ae3b21f91a4584c10
- saved: 2026-12-14T18:57:24.913132Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

**Numerical claim audit: `/Users/mr.z/Projects/CFM4EEG/cfm-operator/papers/icml2027-v3/main.tex`**

**Claims checked:** about 400 (my estimate, not a tally), covering abstract through Conclusion with all main-body figure coordinates, captions and tables, plus the three new appendix passages (Training recipe, Environments and attribution, `app:addon`).

**Result:** no `number_mismatch` and no `aggregation_mismatch`. Every number traced to an evidence value, exactly or by correct rounding from the unrounded ledger. Two statements attach a wrong label to a correct number, and five are weakly mapped or weakly sourced.

**Claims that are not exact_match / rounding_ok**

| # | Line | Claim | Evidence | Class | Fix |
|---|---|---|---|---|---|
| 1 | 287 | "PAC alone distinguishes pooled pathological windows from BCKG at AUC 0.909 (+0.018 over frequency), against 0.538 (+0.002) for non-brain" | `tuev-source-attribution-20261213.md`, one-vs-background table: PAC(18) 0.909, Frequency(96) 0.951, "Both − frequency" +0.018; non-brain 0.538, 0.897, +0.002 | config_mismatch (direction) | The increments are frequency+PAC minus frequency. PAC alone is below frequency (0.909 vs 0.951; 0.538 vs 0.897). Write "adding PAC to the 96 frequency summaries raises AUC by +0.018 (frequency alone 0.951)" and likewise "+0.002 (0.897)". |
| 2 | 576, and caption 551 | AAC trails PAC by −0.0315, "a single-run difference without an interval"; "Only rotation against identity has a paired test-window interval" | `cfft-aac-control-20261123.md`: PAC − AAC κ +0.0315, 95% interval [0.0235, 0.0393], paired test-window resampling, 2,000 resamples | config_mismatch (label) | Report the interval, noting it is an i.i.d.-window rather than block bootstrap, or say "no block-bootstrap interval". Correct the caption sentence. The error understates rather than inflates. |
| 3 | 2336 | "Four failure conditions were fixed in advance: (1)…(4)" | `frozen-addon-plan-20261215.md`, Failure conditions: four bullets, partitioned differently | ambiguous_mapping | The paper splits the plan's first bullet into (1) and (2) and drops the fourth ("P1 or P2 holds but P3 or P4 does not: class pattern reported without a mechanism reading"). Add the omitted condition or drop the count. |
| 4 | 578 | 5 s moment "κ = 0.6964 versus 0.6932 … (separately trained seed-0 models, single runs)" | `pac-window-5s-20261203.md`: the 0.6932 control is the host-145 rebuild (`ad7761798165111082e2`) | ambiguous_mapping | Lines 576 and 582 use 0.6846 (MI210) for the same recipe at seed 0. Add "host-145 rebuild" so two seed-0 values are not confused. |
| 5 | 582 | "erasure matches shuffled targets, 0.4629 vs 0.4711", placed beside the swap κ 0.173/0.182 | `cfc-erase-20261122.md`: CfFT TUEV encoder layer 4, original 0.6932 (seed-0 rebuild). Swap values come from the MI210 seed 0/2 checkpoints (`tuev-source-attribution-20261213.md`) | ambiguous_mapping | State that erasure is at encoder layer 4 of the seed-0 rebuild checkpoint (original κ 0.6932). Tokenizer-site erasure in the same table is 0.6924 vs 0.6921, i.e. no drop. |
| 6 | 402 | "BIOT reports means and SDs for its six-corpus row (Tables 5–6) but specifies five seeds for Tables 2–3" | The `published-baselines.md` source list gives BIOT Tables 2, 5, 6. The local transcription `a-biot-labram-eegpt.md` lists "5 seeds" for the Table 6 row. No file records the Tables 2–3 nuance. | missing_evidence | Re-check the BIOT PDF, or simplify to what the transcription supports. |
| 7 | 764 | "29,421 test windows come from 3,243 waveforms" | Found only in `papers/icml2027/evidence/claims.csv` and `paper-review-20261202.md` (8,650 / 1,028 / 3,243 distinct signal hashes). The primary integrity audit is not among the listed evidence. | missing_evidence (weak) | Cite or commit the primary TUEV integrity audit. |

**Specific checks requested**

- **Rounding inflation:** none. The A100 block (0.6736 / 0.6421 / 0.6608 / 0.7041; Δ −0.0315 / −0.0128 / +0.0305) matches the unrounded ledger. `injection-controls-torch-20261205.md` shows 0.6735 / 0.6420 / 0.6607 / 0.7040, but those are truncated there and the paper is right.
- **Best-seed selection:** 0.7134 is labelled single run, seed 2, and is always accompanied by the three-seed mean 0.6988 ± 0.0144. That mean also exceeds the best baseline (CSBrain 0.6833).
- **Deltas and intervals:** all reproduce. This covers T2 +0.032 [+0.001, +0.065], T1, T3, S1, S2, rotation minus identity at both seeds, the feature-profile H1/H2 intervals, the PAC/AAC power increments, and CHB-MIT +0.170 [0.075, 0.310]. The 0.0256 drop (0.6787→0.6532) is correct from unrounded values.
- **Seed and environment labels:** true. The three seed-2 runs (MI210, A100, L40S) differ in `config_json` only by `name`, `group` and `max_hours`, as the paper states.
- **Counts:** correct for windows (29,421 / 17,386 / 46,091), class and unit counts, parameters (1,224,486; 1,259,430; 32,896; 2,048; 34,944), 120 pairs, 5,120 tokens, 63 descriptors, and 14 baseline families.
- **Implicit counts:** "9 of 10 tests", "five pretrained baselines" above 0.6404 balanced accuracy, and "every compared baseline" are all correct.
- **Direction of comparisons:** correct everywhere except item 1.
- **Frozen add-on:** no test result of any arm is stated. Only pilot validation κ (0.6108 / 0.6058 / 0.6089), the step-0 check (0.0) and the B-ctrl constants appear, all matching the plan addendum. The `\pending` cells are intact.
- **Training recipe and Environments paragraphs:** fully match `docs/2-method-data.md`, the ledger and `coupling-selection-20261214.md`.

**Evidence files opened** (under `/Users/mr.z/Projects/CFM4EEG/cfm-operator/` unless noted)

- `experiments/audits/`:
  - `pac-power-increment-20261123.md` and `.json`
  - `cfc-pac-closure-20261122.md`
  - `cfc-erase-20261122.md`
  - `pac-readout-chbmit-twoaxis-20261204.md`
  - `tuev-source-attribution-20261213.md`
  - `tuev-mechanism-grid-20261214.md`
  - `feature-profile-tuev-20261213.md`
  - `feature-profile-preregistration-20261213.md`
  - `feature-priors-step1-20261209.md` (grep)
  - `cfft-aac-control-20261123.md`
  - `injection-controls-torch-20261205.md`
  - `identity-controls-20261203.md`
  - `pac-window-5s-20261203.md`
  - `coupling-selection-20261214.md`
  - `frozen-addon-plan-20261215.md`
  - `tuev-main-checkpoint-20261123.md`
- `experiments/runs.csv`: 18 records by id, including a config diff of `55ab79f8…`, `45f54552…` and `10086a63…`
- `docs/3-experiments.md` (cards C1, F2, F6, H1, I1), `docs/2-method-data.md`, `docs/1-motivation.md` (grep)
- `papers/icml2027/evidence/`:
  - `published-baselines.md`
  - `comparability.md` (grep)
  - `main-table.csv`
  - `host-transfer-audit-20261204.md` (grep)
  - `logic-chain-audit-20261202.md` (grep)
  - `cfc-reading-list-20261210.md` (grep)
  - `claims.csv` and `paper-review-20261202.md` (grep)
- `/Users/mr.z/Projects/CFM4EEG/.local/workspace/maintenance/op-published-baselines-20261205/`: `a-biot-labram-eegpt.md`, `b-cbramod-csbrain.md`, `c-reve-tfm.md`

**Not opened:** `coupling-selection-plan-20261214.md`, and the JSON twins of the audits other than `pac-power-increment`. Their `.md` reports were used instead.

Overall verdict: FAIL

The FAIL rests on the two config_mismatch items (1 and 2); both are wording-level and fixable without changing any number.
