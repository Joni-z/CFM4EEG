# Revision 4: owner corrections (headline and voice)

Re-read `main.tex` first (the orchestrator removed the mean row from Table 1). Edit in place. Hard rules as in `WRITER_SPEC.md`. Two corrections from the paper's owner; they override earlier briefs where they differ.

## 1. TUEV headline: the single best run

The owner's settled decision is to report the single best run: TUEV seed 2, κ 0.7134 (balanced accuracy 0.6404, weighted F1 0.8513), labelled "single run".
- Abstract and Introduction lead with 0.7134 (single run). Remove the three-seed mean from the abstract, the Introduction and the contribution bullets.
- §5.1: lead with 0.7134 (seed 2, single run) against the highest author-reported mean 0.6833 (CSBrain). The three-seed mean 0.6988 ± 0.0144 appears once, in parentheses, with a pointer to `tab:app-tuev-seeds`.
- Keep "compact and competitive", and keep the statements that CfFT trails on TUEV balanced accuracy and on TUAB.

## 2. Voice: a story with a stance, each caveat once

The paper must read as a clear argument, not as a list of hedges.

**Abstract.** Rewrite it as a story, one sentence per step: problem; measurement; three consequences; CfFT; tests; extension. At most six numbers: 0.344; 4.37×; 0.1%; 1.2M; TUEV 0.7134; +0.032 with its interval [+0.001, +0.065]. No parenthetical hedges, no "though ..." clauses, "single run" at most once per result. It must still say, in plain words and without numbers: that CfFT trails on TUEV balanced accuracy and TUAB; that the extension's gain comes from one run and its attribution to components is under a preregistered test. About 170 to 190 words. Suggested skeleton (rewrite in your own words, keep the facts):
1. EEG tokenizers embed waveforms or band power and leave relations between frequency bands, such as phase–amplitude coupling (PAC), implicit.
2. Measured PAC is a mixture of mechanisms and sources, so we first measure what it is in clinical scalp EEG: on TUEV, PAC alone predicts event class (κ 0.344), concentrates in periodic discharges (4.37× background), is near background in non-brain classes, and is almost never nested rhythm (0.1% of coupled δ–β units); most pathological coupling is the broadband phase alignment of discharge morphology.
3. Three design consequences: keep the coupling phase, estimate it locally over all lower bands, do not assume its source.
4. CfFT implements the first two: a complex local moment over 0.25 s patches from 16 learnable Sinc bands rotates envelope and waveform content, with no fusion parameters.
5. Tests: rotation makes PAC linearly readable from the tokens without loss to other descriptors; among rotation references only the coupling phase does not hurt; with a 1.2M-parameter encoder trained from scratch a single run reaches TUEV κ 0.7134, above every compared author-reported pretrained model, while trailing several on balanced accuracy and on TUAB.
6. Acting on the third consequence, an extension derived from the measurement scores +0.032 κ above its same-environment reference in one run (paired test-window 95% interval [+0.001, +0.065]); a preregistered frozen add-on test attributes the gain to its components.

**Body.** State each caveat once, where it matters (the table or figure caption, or Limitations), not in every sentence:
- "single run" / "n = 1" / seed labels: once per result at first report and in the caption; remove repeats in later sentences about the same number.
- "though other families rise too", "without lowering other families beyond the margin": say it once, in §5.2, as a finding ("the gain is not specific to PAC: frequency and time-domain readout rise as well"). In the Introduction and Conclusion say simply that rotation makes PAC readable from the tokens at no cost to the other descriptor families.
- "rather than the only route to accuracy": delete from the Introduction; the goal statement ("an explicit, parameter-free, testable handle on cross-band phase alignment") stands on its own.
- Prefer direct statements of what was found. Replace constructions such as "not isolating", "does not establish", "is not an estimator of" with what the quantity is or shows, unless the negative is itself the finding. Keep negatives that are findings (nesting is nearly absent; source gating did not help; the clean-AUC-PR prediction did not hold).
- Do not remove: the full three-sentence statement about T2 in §6.1 (interval and what it covers; the three environment values; two components changed together); the Limitations paragraph; the within-class readout finding in §5.2; the counter-evidence sentence in §5.1; the `\pending` sentences.
- Introduction: make the stance explicit in one sentence near the end of the third paragraph: measured coupling in clinical scalp EEG is the phase structure of pathological events, and a tokenizer should be built for that, not for nested rhythms. (This is an interpretation consistent with the measurement on TUEV; word it as the paper's reading, e.g. "We read this as ...".)
- Contribution bullets: four, one line each, each a positive statement of a result.

Numbers do not change. Do not add claims. The eight-page limit holds: after editing run `tectonic main.tex` and confirm that "Impact Statement" starts on page 9. Update `WRITER_NOTES.md` and report completion.
