# Contract negotiation, round 1

Reviewed: `PAPER_PLAN.md`, `PAPER_ACCEPTANCE_CONTRACT.md` (A1–A19), `NARRATIVE_REPORT.md`, `main_v3_source.tex`, `experiments/audits/tuev-mechanism-grid-20261214.md`. Owner decisions (no defensive writing, no Limitations, seeds and pending results are not weaknesses, no frozen add-on, T2 appendix-only) are taken as fixed; nothing below asks for a hedge.

## What I checked against the evidence

- Both figure PDFs exist and their extracted text has no "CfFT". All nine citation keys named in A4 and the plan are in `references.bib`. `tectonic` and `pdftotext` are installed. v3 has no "add-on", "A-ctrl" or "B-ctrl".
- v3 defines Z_ij with a 1/(c_Z L) factor and c_Z = 100, so the narrative's c_ij = c_Z Z_ij / max(σ_j, ε_a) does satisfy |c_ij| ≤ 1 when σ_j is the population standard deviation within the patch. The bound in A11's operator definitions is sound.
- v3 Table `tab:published` and `tab:phase` captions already label single runs, so A14 is satisfiable.
- The persistence / alignment / locking figures in M4 (55.9% sustained, 59.8% high alignment, 77.1% not carrier-locked) are computed over all 39,489 coupled pathological units (grid audit line 180), not over the 83.5% unassigned subset.

## Correct as written (no change)

A1, A3, A7, A10, A17. A2 is correct in substance; say "the only `\includegraphics` targets" instead of "the two included figures", since the paper also has inline pgfplots figures. A3: an external `references.bib` is compatible with "one self-contained file"; grade the page limit as "the Conclusion ends on page 8 or earlier of `main.pdf`".

## (c) Assertions the evidence or the other assertions cannot satisfy

1. **A6 against plan claim 5 and the narrative's "So the 83.5% are sustained, repeated broadband complexes".** The records support "83.5% of coupled pathological units fall outside the three rows" and, separately, "55.9% of coupled pathological units are sustained, 59.8% have high broadband alignment". They do not support "83.5% are sustained". A6's own wording is right; it needs a clause that stops the abstract and §3.3 from fusing the two.
2. **A16 against the narrative's concordance definition**, which describes the operator's mean modulus as "the broadband-alignment scalar of arm T2". If that sentence is in §6.4, A16 fails. Also, P2's evidence is a separately trained 5 s model (0.6964 vs 0.6932), which is not T2 but would trip a careless reading of "the 5 s second window".
3. **A19 against A8 and A9.** A8 prints two values per dataset that are two seeds (+0.0682 / +0.0143), and A9's phase block is seed 2. If any mention of a seed in the body is "seed prose", A8 and A9 cannot both pass with A19.
4. **A18 against A5.** A5 requires "the coupling is the diagnostic signal"; A18 forbids "the model uses coupling as diagnostic information". Both can hold only if A18 is explicitly about statements whose subject is the model.

No assertion is impossible on evidence alone. The 8-page limit is tight (the plan budgets 2.0 pages for §6 and adds a figure, a section and a table) but that is a writing problem, not a contract problem.

## (a) Untestable or vague

- A9: "each with its evidence" names numbers only for P1 and P4. P2 and P3 have none, so a grader cannot fail them.
- A14: "Single runs are labelled in table captions" does not say which tables.
- A19: "defensive sentence" has no test beyond one phrase.
- A13: allowing any number that occurs anywhere in the 2,306-line v3 source makes the check nearly empty for prose; v3 contains the T2 numbers and many appendix values.

## (b) Missing

- Plan claim 12 ("pretrained ones carry little") has no number in A12; the narrative has 0.007 and 0.087.
- Plan claim 14's comparison ("above every compared author-reported pretrained κ") is not in A12, and nothing bounds it to the compared set.
- Plan risk "nothing about operators beyond definitions and plan" is not an assertion. A15 forbids numbers but not a sentence in ordinary text saying an operator captures or improves something. The fourth contribution bullet is where this will happen.
- Plan risk "§4 D2 and §7.2 must not contradict" is not an assertion.
- Plan claim 1 says "predicting it fails"; the narrative restricts DeeperBrain to "reports a low correlation for its coupling statistics" with no per-statistic value. Not covered.
- The three illustration check values (0.104, 0.118, 0.014) are "not printed in the paper" per the narrative; not covered.

The count stays at 19: every addition below is folded into an existing assertion.

## Revision demands (replacement wording)

1. **A6**, append: "The 83.5% is described as coupled pathological units outside the three preregistered rows. 'Sustained', 'broadband' and 'not carrier-locked' are attached to their own figures over all coupled pathological units (55.9%, 59.8%, 77.1%); no sentence, including the abstract, says that 83.5% of units are sustained or repeated."

2. **A16**, replace with: "The label T2, the second 5 s moment stream, the broadband-alignment scalar and +0.032 do not appear in the abstract or the main body, including as a cross-reference from the operator definitions; they appear in the appendix with the other coupling-selection arms. The separately trained single-window 5 s model (κ 0.6964 vs 0.6932) is not T2 and may appear under P2."

3. **A19**, replace with: "The main body contains none of: 'we do not claim', 'limitation', 'caveat', 'should be interpreted', 'not directly comparable', 'future work', 'single seed'. No sentence has as its main statement that Couplet scores below another model. Hardware names occur only in captions and the appendix. A seed identifier attached to a reported number, such as '(seed 2)', is allowed; no sentence discusses the number of seeds."

4. **A18**, replace the second item with: "that the model (tokenizer or encoder) uses coupling as diagnostic information, beyond the statement that it depends on each window's own coupling tensor (statements about the signal, as in A5, are not covered by this item)"; and append: "Label-information and source statements name TUEV. Outside `\pending`, no sentence says that either morphology operator improves, detects or captures anything; operator text is limited to definitions, properties that follow from the equations, and the verification plan, and the contribution bullet describes them as defined with verification specified."

5. **A9**, replace the P2 and P3 items with: "local 0.25 s estimation (spike and sharp-wave durations of 20–200 ms; the single-window 5 s model at κ 0.6964 vs 0.6932 on TUEV); all lower bands (0.3% of coupled δ–β units have low broadband alignment; 59.8% of pathological units high)".

6. **A12**, replace the cross-model and benchmark items with: "cross-model tokenizer readout (scratch LaBraM 0.415, TFM-Tokenizer 0.458, Couplet 0.444; pretrained and fine-tuned CBraMod 0.007 and LaBraM 0.087), stated as a readout R² of the pooled δ–β statistic; … TUEV κ 0.7134 and ISRUC κ 0.7680 at 1.2M parameters without pretraining, compared only with the author-reported pretrained κ values in the table (CSBrain 0.6833, REVE-Base 0.7500) and with no 'state of the art' wording; TUSZ AUC-PR 0.658, IIIC κ 0.467, enriched CHB-MIT 0.614."

7. **A8**, replace the second statement with: "class-level and not within-class: the within-class tokenizer readout is at most 0.068 in the five event classes against 0.224 / 0.239 pooled, stated as a property of the linear readout of the whole-epoch summary. No sentence in this section says the model does not use within-class coupling, so it does not contradict the dependence result in A12."

8. **A13**, replace with: "Every number in the abstract and in main-body prose appears in `NARRATIVE_REPORT.md` §2 at the same precision or a correct rounding. Numbers in tables, figures, captions and the appendix appear there or in `main_v3_source.tex` unchanged. The illustration check values 0.104, 0.118 and 0.014 are not printed. The final report lists any main-body number that is in v3 but not in the narrative."

9. **A14**, replace with: "The captions of the phase-ablation table and the published-benchmark table state that the Couplet rows are single runs and give the seed (TUEV seed 2, ISRUC seed 0); the appendix coupling-selection table caption does the same."

10. **A4**, append: "DeeperBrain is described as reporting a low correlation for its coupling statistics; the only DeeperBrain value printed is alpha power r = 0.82."

11. **A11**, prepend: "The normalized coefficient c_ij = c_Z Z_ij / max(σ_j, ε_a) is defined first, with σ_j the within-patch standard deviation of A_j."

12. **A2**, replace "the two included figures are" with "the only `\includegraphics` targets are".

CONTRACT_ACCEPTED: no
