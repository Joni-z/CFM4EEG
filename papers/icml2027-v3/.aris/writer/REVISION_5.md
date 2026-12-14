# Revision 5: owner decision — drop the frozen add-on test; single seeds are not a problem

This supplements Revision 4 and overrides it and all earlier briefs where they differ. If you are in the middle of Revision 4, finish both in one pass.

## 1. Remove the frozen add-on test from the paper

- Delete §6.2 "Attribution by a Frozen Add-On Test" completely (heading, text, both `\pending` sentences). The orchestrator will delete its table, its figure, the appendix section and the `\pending` macro; you delete every sentence in the prose that mentions the add-on test, its arms (A, A-ctrl, B, B-ctrl, A+B), its twins, its pilot, its predictions P1–P5, its step-0 check, or "preregistered frozen add-on".
- Places that currently mention it: the abstract (last sentence), the Introduction (extension paragraph and the fourth contribution bullet), §3.3 (iii) if it points to it, §6 lead, §6.1 (last sentence of the result paragraph points to `sec:addon`), §6.3, Limitations (the sentence "The add-on test evaluates T2's components as built ..."), the Conclusion (last sentence), and the appendix paragraph "Environments and attribution" (its last sentence).
- Section 6 becomes: lead; §6.1 "From the Measurement to Two Components" (T2 as the measurement-driven extension, with its result: κ 0.7022 against 0.6706 for the reference trained in the same environment and seed, +0.032, paired test-window 95% interval [+0.001, +0.065]); §6.2 "Source-Directed Arms and the TUSZ Trade-Off" (the present §6.3).
- At most ONE sentence in the whole paper may say that attributing the gain to the 5 s window or to the alignment scalar is future work. Put it at the end of §6.1. Do not describe a plan, a design, arms or preregistration for it.
- In §6.1 keep, as plain statements of fact: the interval is over test windows of one training run per arm; the unchanged recipe at seed 2 gives 0.7134, 0.6736 and 0.6706 in three hardware and software environments, T2 and its reference sharing one; T2 adds two components together. Then the one future-work sentence.
- Abstract, last sentence: "Acting on the third consequence, an extension derived from the measurement (a second 5 s window and a broadband-alignment scalar) scores +0.032 κ above its same-environment reference (paired test-window 95% interval [+0.001, +0.065])." No mention of an attribution test.
- Fourth contribution bullet: the measurement-driven extension and its result, plus the source-directed arms (source gating does not help on TUEV; artifact augmentation on TUSZ costs more clean AUC-PR than the robustness it buys).
- Conclusion: end on the extension's result as support for designing from the measurement.
- "preregistered" stays for the feature profile, the source and mechanism analyses and the coupling-selection study (T0–T3, S0–S2).

## 2. Single seeds

- Label single runs once, in the table and figure captions (they already are). In the prose, remove "single run", "single runs", "n = 1", "one run" and "(seed k, single run)" wherever it only repeats the caption; keep seed labels where they identify which result is meant (for example "seed 0" against "seed 2" for the two rotation-minus-identity intervals).
- Limitations: one clause may say that most results are single training runs. Do not lower or qualify any claim because of n = 1.
- No mean rows. The three-seed mean appears once, in parentheses, in §5.1 (as Revision 4 says).

## 3. Unchanged from Revision 4

The TUEV headline (0.7134) and the abstract-as-a-story with at most six numbers still apply, with the last abstract sentence as given above.

After editing: no `\pending` may remain in the prose you own; do not leave `\cref{sec:addon}`, `\cref{tab:addon}`, `\cref{fig:addon}` or `\cref{app:addon}` anywhere. Run `tectonic main.tex` only after the orchestrator has removed the floats, or ignore undefined-reference warnings for those four labels. Update `WRITER_NOTES.md` and report completion.
