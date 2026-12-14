# Revision 1: fit 8 pages and fix six small points

The draft compiles (33 pages, no undefined references). The Conclusion starts near the bottom of page 9: the main body must lose about one full page (roughly 900 words or the equivalent in floats). Edit only `main.tex`. Do not change any number, equation, float coordinate or label. Do not add content.

## Cuts (all of them)
1. **Introduction.** Paragraph 4 (measurement): keep κ 0.344 / +0.102 (AAC +0.078), 4.37× in GPED, near background in non-brain classes, 0.1% of 52,202, 83.5% outside the three rows, and the closing sentence; drop PLED 1.89×, the 55.9 / 59.8 / 77.1 clause and the "validated on synthetic" clause (they stay in §3). Merge paragraphs 5 and 6 into one paragraph of at most 110 words. Contributions: three bullets of one line each (measurement and reinterpretation; principles and Couplet with two morphology operators; evidence for foundation models). First paragraph: drop the disease list after "phenomena linked to" down to one clause with at most three citations.
2. **Related Work.** At most 150 words in total, one paragraph per topic. Drop the list of task-specific decoders and the sentence that repeats Tang et al. and DeeperBrain.
3. **§3.1.** Delete the last sentence (the validation check over the 16-descriptor baseline). 
4. **§3.3.** Delete the paragraph's sentence-by-sentence restatement of the caption: keep the "In plain words" paragraph, then at most four sentences on the figure: (a) and (b) give the same signature; (b) is the idealized limit and real discharges vary cycle to cycle (77.1%, hence 4.9% in the waveform row); (b) and (c) have identical power spectra and differ only in component phases, so time-averaged band power cannot tell them apart and the complex coupling coefficient can.
5. **§4.** Opening paragraph: two sentences. Delete the BIOT-host sentence. In the within-class paragraph give the five event-class values only as "at most 0.068" with the pointer to the appendix.
6. **§5.** Principle 1: delete the sentence listing PAC − AAC on TUSZ, ISRUC and CHB-MIT. Principle 4: do not repeat T1's numbers (already under principle 3); give T3 only.
7. **§6.** Filterbank subsection: three sentences (drop padding, cutoff formulas and `float32`/`atan2` remarks, which are in the appendix). Moment subsection: drop the AAC-control sentence. Keep every equation and the Proposition. Encoder: two sentences.
8. **§6.5.** In the verification paragraph, drop the formula of R_mag from the main text (it is in the appendix; say "its phase-free counterpart, which keeps recurrence of coupling strength"). In `tab:morph-ops` shorten row labels to: "Couplet core", "+ concordance", "\quad phases scrambled", "\quad $\Delta$", "+ repetition", "\quad phase-free", "\quad $\Delta$" (the table is currently 31 pt too wide).
9. **§7.1.** Drop the CHB-MIT θ–γ values; keep δ–β. Cross-model paragraph: at most 110 words; keep the two setups named and separate, with LaBraM 0.415, TFM-Tokenizer 0.458, CBraMod 0.393, Couplet 0.444 in the first and LaBraM 0.083, CBraMod 0.151 (after fine-tuning 0.087, 0.007) in the second; drop the released TFM-Tokenizer and seed-0 Couplet values (they are in the appendix table).
10. **§7.3.** At most 110 words; drop BAcc and TUAB from the prose (they are in the table).
11. **§7.4.** Rename the subsection "Next Analyses". Each paragraph: two sentences plus the placeholder. Delete "leaving open how" and "it does not separate" phrasing; state the question positively.
12. **Conclusion.** At most 90 words.

## Fixes
a. §3.1: "five matched Gaussian controls" → "five Gaussian controls".
b. Replace every "---" em-dash pair in the main body with commas, parentheses or a new sentence.
c. Abstract: delete "however,". Replace "extended with two morphology operators---multi-band phase concordance and lag repetition (verification pending)" by "and two morphology operators, multi-band phase concordance and repetition, are derived from the measurement". The abstract must stay under 180 words.
d. Appendix `app:morph-ops`, last paragraph: "The mean modulus ... equals $c_Z$ times the broadband-alignment scalar of arm T2".
e. §5 principle 1: "is the operative signal" → "is what matters".
f. Use "repetition operator" (not "lag repetition") everywhere.

Update `WRITER_NOTES.md` with a short "Revision 1" section and report completion.
