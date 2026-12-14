# Reviewer trace: citation-audit, verification of fixes on final text

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: a4f2309196e051023
- saved: 2026-12-14T19:31:24.039452Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

Re-check of `main.tex` and `references.bib` after the rewrite, with no new web lookups: all five points pass.

**Counts: KEEP 56 · FIX 0 · REPLACE 0 · REMOVE 0 · UNVERIFIED 0**

1. **Tang keys:** every use is now supported. The Introduction numbers sentence cites only `tang2026capture`, and all of it matches arXiv v2. The clause "the conference version extends the lexicon to 72 features \citep{tang2026conference}" matches the NeurIPS 2026 abstract. The other five `tang2026capture` sites (the modulation-index summaries, the profile caption, the probing sentences, and the appendix "arXiv v2 analysis") all refer to v2 content.
2. **`lee2026sleeppacnet`:** volume 16, number 1, pages 17317 are present and match Crossref.
3. **Weak contexts:**
   - Kovach now sits on the PAC–bispectrum clause at both sites, with the AAC claim outside the citation.
   - "Task-specific EEG decoders" removes the ContraWR mismatch.
   - "Six Transformer blocks \citep{vaswani2017attention} with pre-layer normalization" is correctly scoped.
   - "Task-specific phase--amplitude decoders" fits both SleepPACNet and FAPEX.
4. **Key integrity:** 56 keys are cited and 56 are in the bib. None is missing and none is uncited (comment lines excluded).
5. **Abstract-to-conclusion sites:** I found no citation whose claim the cited work does not support.

Two non-blocking items remain:

- **BIOT "≈3.3M":** I have no direct evidence that it is wrong. The BIOT paper text I searched contains no parameter count, and the LaBraM and CBraMod tables list BIOT as 3.2M. The only tension is the column header "params; as reported". If you want it airtight, either write "3.2M" or leave "≈3.3M" and footnote it as counted from the released model.
- **`tang2026conference` URL:** the OpenReview forum id is still unchecked because the site returned a challenge page on both the forum and the API. The paper's existence, authors, title and venue are confirmed from the NeurIPS poster page. Open the link once by hand, or switch to `url = {https://neurips.cc/virtual/2026/poster/150770}`.

Overall verdict: PASS
