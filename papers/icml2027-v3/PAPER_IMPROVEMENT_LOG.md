# Paper Improvement Log

Paper: `papers/icml2027-v3/main.tex` (CfFT preprint, version 3). Venue ICML 2027. Two review rounds.

Reviewer route: user-selected. Every review is a fresh subagent started with the Agent tool and model override `fable` (reported model `claude-fable-5-2`); Codex was not used. The executor is also `claude-fable-5-2`, so every review is same-family and provisional. Round 2 was cold: the reviewer saw only the paper files, no round-1 review and no fix list. Raw responses: `.aris/traces/improvement-loop/`.

Writer route: Antigravity, `gemini-4-neon`, one Orca worker kept across rounds (dispatches `ctx_45eab6ece7af`, `ctx_a4c99213c8c6`, `ctx_38a7a7634418`, `ctx_091215c0eec1`, `ctx_e26f001db33c`). Briefs: `.aris/writer/WRITER_SPEC.md`, `REVISION_1.md`, `REVISION_2.md`, `REVISION_3.md`. The orchestrator verified numbers, edited floats and applied audit corrections.

## Score Progression

| Round | Score | Verdict | PDF |
|---|---|---|---|
| Round 0 (first complete draft at 8 pages) | not scored separately; it is the input of round 1 | | `main_round0_original.pdf` |
| Round 1 review | 4/10 | No ("Almost, once Critical 1–2 and Major 3–4 are restructured and the add-on results land") | reviewed `main_round0_original.pdf`; fixes in `main_round1.pdf` |
| Round 2 review (cold) | 4/10 | No ("5 if the fixes below are made and the add-on results arrive") | reviewed `main_round1.pdf`; fixes in `main_round2.pdf` |

The score did not move between rounds. The round-2 reviewer raised different points from round 1 (specificity of the readout claim, why compute coupling at all), not the same ones again. Both reviewers tie the ceiling to the pending add-on results and to single-run evidence, which no rewrite changes.

## Round 1 Review & Fixes

Review: `.aris/traces/improvement-loop/round1_review.md`.

- CRITICAL 1, headline built on a result the paper disowns. Fixed: benchmark standing demoted to "compact and competitive", three-seed mean before the best run in the abstract, Introduction and §5.1; three-seed-mean row added to Table 1 and its caption shortened; "cannot be credited to" replaced by "the encoder and recipe set this level".
- CRITICAL 2, measurement-to-consequence step partly a non sequitur. Fixed: each consequence in §3.3 now carries its evidence chain; (ii) is a two-scale reading (local broadband events; repetition is an epoch-scale property); (iii) states the two ways of acting on it and what the measurement predicts for source gating.
- MAJOR 3, §6 framing. Partly adopted: §6 lead maps arms to the two ways of acting on (iii). The order T2 → add-on test → source-directed arms was kept (coordinator's story).
- MAJOR 4, self-defence outside Limitations. Fixed: removed "not a chronological account", "Three facts govern this result", "Advance limits are", "However, re-scoring"; conclusion no longer ends on a concession. The three facts about T2 remain, as plain sentences (required content).
- MAJOR 5, "Phase Matters" stronger than its evidence. Fixed in text: three controls agree in direction; rotation against identity excludes zero at seed 0 and includes it at seed 2.
- MAJOR 6, §5.4 without duty. Shortened to a task-dependence statement. The reviewer's suggested reading (positive where targets are discharges) was not adopted: IIIC also has discharge targets and is negative in the native encoder.
- MAJOR 7, self-containedness. Fixed: definitions of unit, coupled, identity, H1, H2, enriched CHB-MIT; DeeperBrain sentence given content.
- Not adopted: new references (none could be verified inside this task; listed in the final report).

Also applied in this round, from the pre-loop claim audit (`.aris/traces/paper-claim-audit/preloop_phase4.7.md`, verdict FAIL on two labels, no wrong number): the +0.018 and +0.002 increments are of frequency plus PAC over frequency (direction fixed, frequency-alone AUCs added); PAC minus AAC has a paired interval [0.0235, 0.0393] (added; "no interval" removed); the fifth failure condition of the add-on plan added to the appendix; the 5 s comparison and the erasure numbers labelled with their checkpoints.

## Round 2 Review & Fixes

Review: `.aris/traces/improvement-loop/round2_review.md`.

- CRITICAL 1, why compute coupling when a waveform stem sees the transient. Fixed by stating the goal (an explicit, parameter-free, testable handle on cross-band phase alignment), "leave implicit" instead of "omit", and bringing the cross-model tokenizer readout (LaBraM 0.415, TFM-Tokenizer 0.458, CfFT 0.444) into §5.2.
- CRITICAL 2, readout gain not specific to PAC. Fixed: abstract, contribution bullet and §5.2 now say that other families rise too (frequency +0.072 / +0.170, time domain +0.109 / +0.171, cross-channel +0.104 / +0.104). Validation-split readout of zero added to Limitations.
- MAJOR 3, consequence (ii) and the 0.25 s moment. Fixed: §3.3 and §4.2 say what Z is at 0.25 s; the window comparison is reported as no difference in κ.
- MAJOR 4, T2 and consequence (iii). Kept the coordinator's framing; the abstract now describes T2 instead of naming it.
- MAJOR 5, ablation deltas against the environment spread. Partly adopted: "only the coupling phase matches or exceeds no rotation"; additive and AAC treated symmetrically; §5.4 first sentence names the encoder dependence it has evidence for (IIIC sign change). Not adopted: stating the cross-environment range as the noise scale for same-environment differences. That is the comparison the coordinator asked to correct; the paper states the three environment values and the paired interval separately.
- MAJOR 6, bold the three-seed mean. Not adopted (project decision D-062 reports the best single run; the mean row is in Table 1).
- MAJOR 7, repeated caveats. Fixed: the full T2 statement appears once in §6.1 and once in Limitations; swap/erasure sentence removed from §5.4; TUSZ paragraph compressed.
- Minor and visual: abstract inference attached to the 83.5% statistic; environment names defined; first cited figure is no longer an appendix figure; Figure 1 enlarged; T2 label moved.
- Not fixable here: Figure 2's in-box equations are part of the committed PDF figure.

## PDFs

- `main_round0_original.pdf`: first complete draft at 8 pages.
- `main_round1.pdf`: after round-1 fixes.
- `main_round2.pdf`: after round-2 fixes.
- `main.pdf`: final, after the owner's three instructions and the audit corrections below.

## After round 2: owner instructions and audit corrections (2026-12-15)

Three instructions from the paper's owner arrived through the coordinator while the final audits were running. They override parts of the original brief and of the acceptance contract (waivers W1 to W3 in `PAPER_ACCEPTANCE_CONTRACT.md`).

1. Headline: the abstract, the Introduction and Table 1 lead with the single best TUEV run (seed 2, κ 0.7134); the three-seed mean appears once, in §5.1; the mean row added to Table 1 in round 1 was removed.
2. The frozen add-on test was removed from the paper: §6.2 of the earlier draft, its table and schematic, the appendix section and every `\pending` placeholder. One sentence in §6.1 says that attributing the gain to the 5 s window or the alignment scalar is future work.
3. All defensive writing was removed: the Limitations section, sentences that point out where CfFT trails, hardware-environment and single-run caveats in prose, the three-fact statement about T2, the out-of-distribution commentary on the dependence tests, and caveat paragraphs in the appendix. Every number stays in its table. The writer's list of deleted appendix passages is in `WRITER_NOTES.md`.

Because the text changed, the audits were repeated on it: the claim auditor re-read the whole main body (`final_run02.md`), the citation and proof reviewers confirmed their findings on the new text, and a new attack memo and adjudication were run with the owner's scope (seed counts, absent caveats and the absent attribution experiment are out of scope). Corrections that came out of these passes:

- "coupling phase outperforms every alternative rotation reference" was false as worded (a harmonic H1 reference and the additive arm score higher in the appendix table); it now names the three references it beats.
- "at no cost to the other descriptors" became "at little cost" (the preregistered non-inferiority test held in 9 of 10 family–seed tests).
- "leads across 14 baseline families" became "above every baseline family evaluated" (13 have a TUSZ score, 12 an IIIC score).
- "makes PAC linearly readable" became "raises the linear readout of PAC"; "encoders struggle to recover it" became "two published studies of pretrained models report that it is weakly encoded"; "fit none of the three known mechanisms" became "are left unassigned by the three-mechanism rule"; contribution 2 credits "CfFT with a two-axis encoder"; §4.2 cites the synthetic strength tracking (ρ 0.791–0.968) for the 0.25 s moment.
- Citation fixes: Tang numbers cited to the arXiv version only; `lee2026sleeppacnet` volume, number and pages; four context rewordings.

No review round was run on the final text, so it has no score. The two scored rounds (4/10 and 4/10) were on earlier texts that still contained the pending add-on section, and both reviewers counted single-run evidence and the pending results against the paper, which the owner has since ruled out of scope.
