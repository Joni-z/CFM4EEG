# Paper Writing Pipeline Report

**Input**: `NARRATIVE_REPORT.md` (built from `docs/1–4`, `experiments/audits/`, `experiments/runs.csv`, `papers/icml2027/evidence/` and the previous manuscript)
**Venue**: ICML 2027, `\usepackage[preprint]{icml2027}`
**Assurance**: submission
**Submission-ready**: provisional. The verifier exits 0 with `overall_assurance: provisional`: every reviewer and auditor is Fable, the same model family as the executor, so no audit counts as independently accepted. Two audits end at WARN (claim audit, kill argument); a WARN from the kill argument asks for the owner's explicit acknowledgement.
**Forensics**: skipped. The integrity-forensics sweep runs pinned GPT auditors through Codex, which the task rules out ("Do not use Codex"; every auditor slot is Fable). No opt-out flag was passed, so by the skill's own rule this row is not green; it is reported here instead of being run.
**Date**: 2026-12-15

## Pipeline Summary

| Phase | Status | Output |
|---|---|---|
| 0. Assurance setup | done | `.aris/assurance.txt` = submission |
| 1. Paper plan | done; plan review 5/10, PLAN_READY: no; all fixes adopted in the plan's revision section | `PAPER_PLAN.md`, `.aris/traces/plan-review/` |
| 1.5 Acceptance contract | accepted after 3 rounds; later amended by three owner waivers (W1–W3) | `PAPER_ACCEPTANCE_CONTRACT.md`, `.aris/traces/contract-negotiation/` |
| 2. Figures | done; figure review 7/10, no number mismatch | inline pgfplots/TikZ in `main.tex`; `.aris/traces/figure-review/` |
| 2b. Illustration | skipped (`illustration: false`) | two existing PDF figures reused |
| 3. LaTeX writing | done by the Gemini 4 Neon writer over six briefs | `main.tex` (single file), `WRITER_NOTES.md`, `.aris/writer/` |
| 4. Compilation | success, tectonic | `main.pdf`, 30 pages |
| 4.5 Proof audit | PASS | `PROOF_AUDIT.{md,json}` |
| 4.7 Claim audit (pre-loop) | FAIL on two wording-level labels, no wrong number; both fixed | `.aris/traces/paper-claim-audit/preloop_phase4.7.md` |
| 5. Improvement loop | 4/10 → 4/10 (two rounds; the final text was not scored) | `PAPER_IMPROVEMENT_LOG.md` |
| 5.5 Final claim audit | WARN (two missing-evidence rows, no mismatch) | `PAPER_CLAIM_AUDIT.{md,json}` |
| 5.6 Kill argument | WARN (1 answered, 6 partially answered, 0 unresolved) | `KILL_ARGUMENT.{md,json}` |
| 5.8 Citation audit | PASS after two fixes (56 of 56 KEEP) | `CITATION_AUDIT.{md,json}` |
| 5.9 Integrity forensics | skipped (see above) | none |
| 6.0 Verifier | all four OK, exit 0, provisional | `.aris/audit-verifier-report.json` |

## Scores per round

| Stage | Reviewer | Score | Verdict |
|---|---|---|---|
| Plan review | Fable | 5/10 | not ready; restructure consequences (ii) and (iii) |
| Figure review | Fable | 7/10 | numbers clean; captions and labels to fix |
| Improvement round 1 | Fable | 4/10 | No |
| Improvement round 2 (cold) | Fable | 4/10 | No |
| Final text | not scored | | |

Both improvement reviewers tied their ceiling to single-run evidence and to the then-pending add-on results. The owner has since removed the add-on test and ruled seed count out of scope, and the text changed substantially after round 2, so the two scores do not describe the final text.

## Owner decisions received during the run (through the coordinator)

1. Lead with the single best TUEV run, κ 0.7134; the three-seed mean appears once, in §5.1.
2. Drop the frozen add-on test from the paper; at most one sentence on attribution as future work.
3. Remove all defensive writing, including the Limitations section, sentences on where CfFT trails, and environment or single-run caveats in prose.

These override parts of the original brief (pending placeholders; "trails on TUEV balanced accuracy and on TUAB" in prose; the three-fact statement about T2; limits stated in a Limitations section). The numbers behind every removed sentence remain in the tables and appendix. The sentence the brief asked to correct ("did not separate from the run-to-run spread") is gone; the three environment values survive as one protocol sentence in the appendix description of the selection study.

## Acceptance contract (Phase 6.0, row 0)

Satisfied: A1, A2, A3 (a–d and f as results), A5, A14, A15 (remaining floats; the operator trace is in the main body), A16, A17. Waived by the owner: A4, A6, A8, A9, A10, A12, A18, part of A7, A11, A13 and A15 (W1–W3 in the contract file). No undisputed assertion is violated.

A5 numbers taken only from an evidence file (not from the narrative report or the previous manuscript): PAC minus AAC paired interval [0.0235, 0.0393] (`experiments/audits/cfft-aac-control-20261123.md`); frequency-alone AUCs 0.951 and 0.897 (`tuev-source-attribution-20261213.md`); "72 features" for the conference version of Tang et al. (`papers/icml2027/evidence/citation-audit.md`).

## Page layout

30 pages. Main body pages 1–8 (the Conclusion ends on page 8). Impact Statement, AI Use Statement and the start of the references on page 9; references to page 11; appendix pages 12–30. Zero undefined references, zero undefined citations, zero overfull boxes.

Main-body floats: Fig. 1 source and mechanism; Fig. 2 architecture; Fig. 3 operator trace; Table 1 published-protocol benchmarks; Fig. 4 preregistered feature profile; Table 2 phase ablations; Fig. 5 extension and source-directed arms.

## `\pending` placeholders

None. The macro and all 13 placeholders were removed with the add-on test.

## Remaining issues

- Kill argument, partially answered at major: the 0.25 s window against the finding that pathological coupling is sustained; the readout gain is a pooled test-split effect (validation-split readout of δ–β and θ–γ is zero; within event classes it is at most 0.068; both now only in the appendix); the extension is assigned to the third consequence although its 5 s window answers the second; the benchmark level comes largely from the encoder (a CBraMod stem on the same encoder reaches 0.7381, appendix only).
- Claim audit, missing evidence: the operator-trace caption's "seed 2" and "near 2.4 s" are recorded only in a presentation script; the seed counts of CBraMod, CSBrain, TFM and EEGPT are not in `published-baselines.md`.
- Citation audit, non-blocking: BIOT is labelled "≈3.3M (as reported)" although the BIOT paper gives no count and later papers list 3.2M; the OpenReview URL of the conference Tang entry could not be opened.
- Two citation fixes were applied without separate confirmation (the citation site of the conference Tang entry; volume and pages of `lee2026sleeppacnet`).
- References suggested by reviewers and not added, because none was verified in this run: Kramer et al. 2008, Lozano-Soldevilla et al. 2016, Gerber et al. 2016 and Jensen et al. 2016 on waveform-shape PAC; Hirsch et al. 2021 (ACNS terminology); Hewitt and Liang 2019, Elazar et al. 2021 and Belrose et al. 2023 on probing and erasure.
- Figure 2's in-box equations are small at print size; the figure is the committed PDF and was not redrawn.
- The title was kept. The story now starts from the measurement; a title that says so is the owner's call.

## Deliverables

- `main.tex`, `main.pdf`: final.
- `main_round0_original.pdf`, `main_round1.pdf`, `main_round2.pdf`: the three loop PDFs.
- `PAPER_PLAN.md`, `PAPER_ACCEPTANCE_CONTRACT.md`, `PAPER_IMPROVEMENT_LOG.md`, `WRITER_NOTES.md`, `NARRATIVE_REPORT.md`.
- `PROOF_AUDIT`, `PAPER_CLAIM_AUDIT`, `CITATION_AUDIT`, `KILL_ARGUMENT` (`.md` and `.json`); `.aris/audit-verifier-report.json`; `.aris/traces/` (every reviewer response verbatim); `.aris/writer/` (the six writer briefs).
- `main_v2_source.tex`: the previous manuscript, kept as the source of carried-over floats and numbers.

## Commits

- Repository (`origin/main`): `0980cf1`, manuscript in `papers/icml2027/` plus this pipeline record.
- Overleaf clone: `07ab94f`, pushed to its `origin`.

## How the story and the paper changed (ten lines)

1. The paper now opens with a measurement of what coupling is in clinical scalp EEG, and the method follows from it; before, it opened with the tokenizer.
2. Section 3 ends with three design consequences, each with its evidence chain: keep the coupling phase; estimate locally over all lower bands; do not assume the source.
3. Consequence (ii) is stated as a two-scale reading: events are local and broadband, repetition is an epoch-scale property that a 0.25 s moment does not register.
4. CfFT is presented as an explicit, parameter-free handle on cross-band phase alignment at events, implementing the first two consequences.
5. Experiments are ordered by duty: compact and competitive; coupling written into the tokens; phase matters; the effect of rotation depends on task and encoder.
6. The T2 extension moved from the appendix to its own main-body section, derived from the two axes on which TUEV coupling differs (duration and broadband alignment), with its result +0.032 κ [+0.001, +0.065].
7. The source-directed arms and the TUSZ artifact trade-off are reported beside it as results of the same study.
8. The wrong sentence about the run-to-run spread is gone; the three environment values remain as one protocol sentence in the appendix.
9. By the owner's decisions during the run: the headline is the single best TUEV run 0.7134; the frozen add-on test is not in the paper; there is no Limitations section and no defensive caveat in prose, while every number stays in its table.
10. Audit-driven corrections made several claims exact: named rotation references instead of "every alternative", "little cost" instead of "no cost", "raises the linear readout" instead of "makes readable", and the Tang numbers cited to the arXiv version.
