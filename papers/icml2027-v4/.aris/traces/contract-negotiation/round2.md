# Contract negotiation, round 2

Re-read `PAPER_ACCEPTANCE_CONTRACT.md` (round 2, A1–A19) and `NARRATIVE_REPORT.md`.

## Round-1 demands

All twelve are adopted with wording I accept: A2 (`\includegraphics` targets), A4 (DeeperBrain wording), A6 (83.5% scope), A8 (readout property, no contradiction with dependence), A9 (P2 and P3 numbers), A11 (normalized coefficient defined first), A12 (pretrained values, bounded comparison, shared-protocol values), A13 (prose numbers from narrative §2), A14 (named tables), A16 (T2 including cross-references; the single-window 5 s model allowed), A18 (model-level scope, TUEV naming, operator sentences), A19 (checkable list, seed identifiers allowed).

The narrative now matches: M4 states the three figures are over all 39,489 coupled pathological units and forbids "83.5% are sustained"; the concordance definition marks the T2 remark as appendix only.

## The three coordinator additions, checked against the records

- **A9, "no resolvable gain from source gating".** Correct. T1 −0.004 [−0.033, 0.028] and T3 +0.013 [−0.017, 0.047] both include zero, so "no resolvable gain" is what the intervals support, and "discards label information" would not be.
- **A12, two setups not mixed.** Correct, and the values are in the records: `cfc-tokenizer-pac-20261116.csv` gives released LaBraM 0.0834 and CBraMod 0.1511 (and Couplet seed 0 at 0.391); `finetuned-cfc-readout-20261116.md` gives 0.087 and 0.007; the single-dataset values 0.415, 0.458, 0.444 are the upper block of v3 Table `tab:app-tokenizer-readout`. The 0.083 and 0.151 values are in narrative §2, so A13 is satisfied for prose.
- **A14, Δκ from unrounded scores.** Correct and needed: the printed scores give 0.7134 − 0.6005 = 0.1129 while the table prints −0.1128.

## Remark, not a demand

The released TFM-Tokenizer row (0.421) is task-specific released weights (`author_released_task` in the record), so it is not a pretrained counterexample to "the released pretrained LaBraM and CBraMod tokenizers carry little". The paper should keep those two model names in that sentence, as the narrative's reading already does.

Nothing else to change. The contract has 19 assertions, each checkable by a reader or a grep, and none is beyond the evidence inventory.

CONTRACT_ACCEPTED: yes
