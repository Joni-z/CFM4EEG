# Paper Writing Pipeline Report (v4)

**Input**: `NARRATIVE_REPORT.md` (rewritten for the new story from `docs/1–4`, `experiments/audits/`, `experiments/runs.csv`, `papers/icml2027/evidence/` and the manuscript at 9ee1578)
**Title**: Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization
**Venue**: ICML 2027, `\usepackage[preprint]{icml2027}`
**Assurance**: submission
**Submission-ready**: provisional. The verifier exits 0 with `overall_assurance: provisional`: every reviewer and auditor is Fable, the same model family as the executor. Two audits end at WARN (claim audit: two missing-evidence rows, no wrong number; kill argument: five points partially answered before the final rewordings). A WARN from the kill argument asks for the owner's acknowledgement.
**Forensics**: skipped. The integrity-forensics sweep needs pinned GPT auditors through Codex, which the task rules out. No opt-out flag was passed, so this row is not green; it is recorded here instead of being run.
**Date**: 2026-12-15

## Pipeline summary

| Phase | Status | Output |
|---|---|---|
| 0. Assurance setup | done | `.aris/assurance.txt` = submission |
| 1. Paper plan | plan review 6/10, PLAN_READY: no; all 14 fixes adopted | `PAPER_PLAN.md`, `.aris/traces/plan-review/` |
| 1.5 Acceptance contract | accepted in round 2 (12 demands adopted); graded: A1–A19 satisfied, no waiver | `PAPER_ACCEPTANCE_CONTRACT.md` |
| 2. Figures | new analytic illustration (nesting, morphology, same spectrum with dispersed phases); figure review 6.5/10, fixes applied | inline pgfplots in `main.tex`; `figures/illustration_check.py` |
| 2b. Illustration | skipped (`illustration: false`); the two existing PDFs contain no model name and were renamed, not regenerated | `figures/couplet_*.pdf` |
| 3. LaTeX writing | Gemini 4 Neon writer, one session, four briefs | `main.tex`, `WRITER_NOTES.md`, `.aris/writer/` |
| 4. Compilation | tectonic, 32 pages | `main.pdf` |
| 4.5 Proof audit | PASS after wording fixes (run 2 found 2 MAJOR, 6 MINOR wording issues; all fixed) | `PROOF_AUDIT.{md,json}` |
| 4.7 Claim audit (pre-loop) | WARN, no wrong number, 7 wording fixes applied | `.aris/traces/paper-claim-audit/preloop_phase4.7.md` |
| 5. Improvement loop | 4.5/10 → 5/10 (two rounds; the final text was not scored) | `PAPER_IMPROVEMENT_LOG.md` |
| 5.5 Final claim audit | WARN: 0 number, config or aggregation mismatch; 4 wording items fixed; 2 missing-evidence rows | `PAPER_CLAIM_AUDIT.{md,json}` |
| 5.6 Kill argument | WARN: 2 answered, 5 partially answered, 0 unresolved | `KILL_ARGUMENT.{md,json}` |
| 5.8 Citation audit | PASS: 56 entries, 54 KEEP, 2 FIX at one site (applied) | `CITATION_AUDIT.{md,json}` |
| 5.9 Integrity forensics | skipped (needs Codex) | none |
| 6.0 Verifier | all four OK, exit 0, provisional | `.aris/audit-verifier-report.json` |

## Scores per round

| Stage | Reviewer | Score | Verdict |
|---|---|---|---|
| Plan review | Fable | 6/10 | not ready; 14 fixes |
| Figure review | Fable | 6.5/10 | fixes applied |
| Improvement round 1 | Fable | 4.5/10 | borderline, leaning weak reject |
| Improvement round 2 (cold) | Fable | 5/10 | borderline |
| Final text | not scored | | |

Both loop reviewers named the same route to a higher score: rewording (done) plus results that are pending by the owner's decision. The round-2 reviewer wrote that with its major items fixed and the operator results in, the paper would be a weak accept.

## Changes received during the run (coordinator)

1. Repository documents (docs/1–5, READMEs, AGENTS.md) moved to another worker. This run did not edit them; the decision entry exists there as D-078.
2. Three corrections from the record check: the cross-model tokenizer readout has two setups that are not mixed; source gating "gives no resolvable gain"; Δκ in the phase table is computed from unrounded scores.

## One technical correction found in the loop

By Proposition 1(ii) the core's phase reference is invariant to the preferred phases arg Z_ij. The core therefore uses the coupling phase to align lower bands; it does not write the preferred phases into the token. The text no longer says the rotation "injects" or "writes" the preferred phase. This is now the stated reason for the phase-concordance operator, which does write that pattern.

## Page layout

32 pages. Main body pages 1–8 (the Conclusion ends on page 8). Impact Statement, AI Use Statement and the start of the references on page 9; references to page 12; appendix pages 13–32. Zero undefined references, zero undefined citations, zero overfull boxes.

Main-body floats: Fig. 1 source and mechanism (p. 3); Fig. 2 nesting versus morphology (p. 4); Table 1 phase ablations (p. 4); Fig. 3 architecture (p. 6); Table 2 operator verification, pending (p. 7); Fig. 4 preregistered profile (p. 7); Table 3 published-protocol benchmarks (p. 8). The operator trace moved to the appendix. The T2 arm, its figure and the coupling-selection table are in the appendix only. The frozen add-on test appears nowhere.

## `\pending` placeholders (25)

| # | Location | Placeholder |
|---|---|---|
| 1–21 | Table 2 (`tab:morph-ops`), seven rows × three datasets (TUEV κ, IIIC κ, TUSZ AUC-PR): + concordance; magnitude only; phases scrambled; Δ; + repetition; phase-free; Δ | `\pending{run}` |
| 22 | §6.5, verification paragraph | `\pending{reading of the concordance rows}` |
| 23 | §6.5, verification paragraph | `\pending{reading of the repetition rows}` |
| 24 | §7.4, sleep contrast | `\pending{nested-row occupancy on ISRUC by sleep stage}` |
| 25 | §7.4, probe of pretrained foundation models | `\pending{probe results for LaBraM and CBraMod}` |

The "magnitude only" row was added at the proof auditor's request: scrambled phases also hide the moduli from a linear map, so the phase-pattern effect is read against the magnitude-only variant.

## Remaining issues

- Kill argument, partially answered at major before the final rewordings: the morphology reading rests on the unassigned row (83.5%), described post hoc; label information beyond spectral summaries is resolved for periodic discharges and not for isolated spikes (SPSW +0.001 AUC); the core is invariant to the preferred phases that the first principle names. The final text states each of these as a fact with its number; the adjudication was not re-run.
- Not adopted from the kill argument: "should be diagnostic signal" in the abstract. The abstract keeps "is diagnostic signal"; the Introduction states it as an expectation that the TUEV measurement supports for periodic discharges.
- Reviewer requests that need new experiments and were not run: a phase-randomized surrogate for the PAC increment; the mechanism grid on IIIC; a chosen-pairs arm for the third principle.
- Reviewer requests declined under the owner's writing rules: the CBraMod-stem result (0.7381), erasure against shuffled targets, validation-split readout and TUAB in main-body prose. All remain in the tables and appendix.
- Claim audit, missing evidence: the operator-trace caption's "seed 2" and "near 2.4 s" are recorded only in a presentation script; the appendix note on REVE's chin electrode has no evidence file. Both are carried over from the previous manuscript.
- The architecture PDF still has small in-box formulas; it was enlarged, not redrawn.
- The abstract is 197 words.

## Deliverables

- `main.tex`, `main.pdf`, `references.bib`, `figures/couplet_architecture.pdf`, `figures/couplet_operator_trace.pdf`: final.
- `main_round0_original.pdf`, `main_round1.pdf`, `main_round2.pdf`; sources of the three rounds in `.aris/main_round*.tex`.
- `NARRATIVE_REPORT.md`, `PAPER_PLAN.md`, `PAPER_ACCEPTANCE_CONTRACT.md`, `PAPER_IMPROVEMENT_LOG.md`, `WRITER_NOTES.md`.
- `PROOF_AUDIT`, `PAPER_CLAIM_AUDIT`, `CITATION_AUDIT`, `KILL_ARGUMENT` (`.md` and `.json`); `.aris/audit-verifier-report.json`; `.aris/traces/` (every reviewer response); `.aris/writer/` (the writer's briefs).
- `main_v3_source.tex`: the previous manuscript, source of carried-over floats and numbers.

## Commits

- Repository (`origin/main`): `e29d960`, manuscript in `papers/icml2027/` plus this pipeline record in `papers/icml2027-v4/`.
- Overleaf clone: `f7efe0b`, pushed to its `origin`; the old `cfft_*` figure files were renamed there.

## The story as it now reads (ten lines)

1. EEG foundation models leave cross-frequency coupling implicit; published probes find it moderately encoded yet costly to erase, and a model trained to predict it recovers it poorly.
2. The PAC literature treats coupling produced by waveform shape as a confound; Cole and Voytek argue shape is informative. The paper takes that view to clinical scalp EEG, where discharges are defined by shape.
3. On TUEV, PAC alone reaches κ 0.344 and adds +0.102 over band power, ahead of AAC; it concentrates in periodic discharges (GPED 4.37×, PLED 1.89× background) and sits near background in non-brain classes.
4. Only 0.1% of coupled δ–β units are nested; 83.5% of coupled pathological units fit none of the three synthetic mechanisms and have the profile of repeated complexes that vary from cycle to cycle.
5. So measured PAC there is consistent with cross-band phase alignment at sharp, repeated events; an analytic figure shows that nesting and a sharp waveform give the same signature, and that a discharge and its phase-dispersed twin share one power spectrum.
6. Does it matter downstream? It carries label information for periodic discharges; the linear readout is class-level; rotation helps on TUEV, TUSZ and ISRUC and not on IIIC and CHB-MIT; a strong encoder recovers the summary without rotation (identity κ 0.6991).
7. Four design choices follow, each with its evidence: keep the coupling phase, estimate locally (0.25 s), use all lower bands, do not assume the source.
8. Couplet's core uses the coupling phase to align lower bands with no fusion parameters; two morphology operators are defined from the measurement, phase concordance (writes the pattern of preferred phases) and repetition (compares patterns across patches), with controls; their results are pending.
9. For foundation models: rotation raises tokenizer readout of PAC and of the other families; tokenizers trained on the task carry the statistic (0.393–0.458) while released pretrained LaBraM and CBraMod carry little (0.083, 0.151); the model depends on each window's own coupling tensor (same-class swap 0.685 → 0.245).
10. With 1.2M parameters and no pretraining the core reaches TUEV κ 0.7134 and ISRUC κ 0.7680; a sleep contrast and a probe of pretrained models are the next analyses.
