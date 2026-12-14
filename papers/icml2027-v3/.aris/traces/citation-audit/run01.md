# Reviewer trace: citation-audit (web lookup)

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used); web search and fetch enabled
- reported model: claude-fable-5-2
- agent id: a4f2309196e051023
- executor model: claude-fable-5-2 (same family: provisional)

## Responses (verbatim, in order)

**Citation audit: `/Users/mr.z/Projects/CFM4EEG/cfm-operator/papers/icml2027-v3/references.bib` (56 entries)**

All 56 works exist and none is fabricated. Counts: **KEEP 54 · FIX 1 · REPLACE 1 · REMOVE 0 · UNVERIFIED 0**. The one REPLACE is a version mismatch at a single citation site, not a bad entry.

`main.tex` changed while I was reading it (line 424 was reworded between two reads), so line numbers below are from the first pass.

## Entries that are not KEEP

| Key | Verdict | Problem | Exact fix | Source |
|---|---|---|---|---|
| `tang2026conference` | REPLACE (line 90 only) | Line 90 cites it jointly with `tang2026capture` for "63 descriptors", the spectral R² 0.70–0.85 and "six of 15 cells". Those are arXiv v2 numbers. The NeurIPS 2026 abstract reports 72 features, eight families and 1,080 combinations. I could not read the conference full text, so the R² range and the 6-of-15 count are unconfirmed for that version. | Cite only `\citep{tang2026capture}` for the numbers, then add e.g. "(the NeurIPS version extends the lexicon to 72 features in eight families \citep{tang2026conference})". Entry metadata is correct (nine authors, lowercase "do", NeurIPS 2026 poster). The OpenReview URL could not be checked (challenge page on forum and API); confirm it by hand or use `url = {https://neurips.cc/virtual/2026/poster/150770}`. | https://neurips.cc/virtual/2026/poster/150770 ; https://arxiv.org/abs/2605.11410v2 |
| `lee2026sleeppacnet` | FIX | Journal article has no volume or article number. | Add `volume = {16}`, `number = {1}`, `pages = {17317}`. | https://api.crossref.org/works/10.1038/s41598-026-48881-w |

## KEEP (54)

amiri2016phase, aru2015untangling, canolty2006high, canolty2010functional, dvorak2014proper, edakawa2016detection, elouahidi2025reve, hyafil2015neural, jiang2024labram, jing2023development, kemp2000analysis, khalighi2016isruc, kim2023caueeg, kovach2018bispectrum, lawhern2018eegnet, li2022motor, loshchilov2019decoupled, mallat2019phaseharmoniccorrelationsconvolutional, miltiadous2023dataset, obeid2016temple, peh2022transformer, perez2018film, pradeepkumar2026tfm, ravanelli2018sincnet, shah2018temple, shoeb2009application, sigl1994introduction, song2021transformer, song2023eeg, staresina2015hierarchical, su2024roformer, tang2026capture, tort2010measuring, vandriel2015phase, vaswani2017attention, voytek2013method, wang2024eegpt, wang2025cbramod, yang2023biot, yang2023self, zheng2025fapex, zhou2025csbrain, lisman2013theta, staresina2024coupled, daume2024control, sakakura2023developmental, dehemptinne2015therapeutic, wei2025coupled, giehl2021dissociating, cole2017brain, wang2026deeperbrain, vaz2017dual, dellavale2020two, siebenhuhner2020genuine.

Notes on KEEP entries:
- **The 13 new entries:** DOI, authors, order, volume, issue and pages all match Crossref exactly.
- **`wang2024eegpt`:** "Guagnyu" matches the official NeurIPS record and the PDF byline (the author's email spells it "guangyu"). Either spelling is defensible.
- **`wang2026deeperbrain`:** the cited numbers are in arXiv v2 (2026-03-19). Optionally pin `arXiv:2601.06134v2`.
- **`shoeb2009application` and `vaswani2017attention`:** checked only indirectly — the thesis handle resolves and the arXiv record matches, but I did not open the venue pages.

## Focus claims that check out

- **Tang arXiv v2:**
  - Three models (CSBrain, CBraMod, LaBraM), five tasks, 63 features in six families, 945 units.
  - Frequency family "median probe R² between 0.7 and 0.85"; cross-frequency "encoded at moderate strength".
  - Recounting its Table 2, the cross-frequency family has the largest family-median erasure drop in exactly six of 15 cells (CBraMod Siena and TUSL; LaBraM MDD, Siena, TUSL and Stress).
  - The 16/10/11/7/5/14 split sums to 63, and X001–X003 are the δ–β, θ–γ and α–γ modulation indices used at line 122.
- **DeeperBrain:** pretrained to predict neurodynamic statistics, with coupling computed "per patch"; alpha power r = 0.82; coupling r ≈ 0.01.
- **`tab:published`:** all 55 baseline numbers match their sources.
  - BIOT, EEGPT, TFM-Tokenizer (multi-corpus row), LaBraM-Base/Huge, CBraMod, REVE-Base and CSBrain match their own tables.
  - BIOT and LaBraM-Base ISRUC come from CBraMod Table 7, as the appendix states.
  - Parameter counts confirmed: EEGPT 25M, TFM 1.9M, LaBraM 5.8M/369M, CBraMod 4.0M, REVE-Base 69M, CSBrain 4.9M.
  - REVE's Table 13 chin-electrode note and 20-epoch ISRUC sequences are confirmed.
- **Mechanism papers:**
  - `vaz2017dual`: intracranial, nested oscillations versus sharp waveforms.
  - `giehl2021dissociating`: MEG, harmonic versus non-harmonic, combining phase–phase and amplitude–amplitude measures.
  - `dellavale2020two`: introduces the time locked index.
  - `siebenhuhner2020genuine`, `cole2017brain`, `aru2015untangling`: support the mixture-of-mechanisms sentence.
- **Clinical background:**
  - `sakakura2023developmental`: modulation index is higher at seizure-onset sites than at non-epileptic sites.
  - `wei2025coupled`: slow-oscillation–spindle and theta-burst coupling disruption in Alzheimer's.
  - `dehemptinne2015therapeutic` and `staresina2024coupled`: the titles state the claims and the metadata matches.
  - `daume2024control` and `lisman2013theta`: metadata verified; the working-memory context was judged from titles and my own knowledge, because the abstract fetch timed out.
- **`vandriel2015phase`:** subtracting the mean amplitude is algebraically the same as their phase-clustering correction.
- **`kovach2018bispectrum`:** the abstract says PAC measures are "fundamentally bispectral estimators".

## Weak context (entry is fine, wording is not)

1. **Lines 94 and 297, `kovach2018bispectrum`:** it supports "PAC indexes bispectral structure". It does not show that AAC discards that structure; that is the authors' inference, and envelope correlation is not a second-order statistic. Limit the citation to the PAC–bispectrum clause.
2. **Line 410 and figure labels, BIOT "≈3.3M (as reported)":** the BIOT paper gives no parameter count. LaBraM and CBraMod list BIOT as 3.2M. Use 3.2M with that attribution, or drop "as reported".
3. **Line 402 caption, "author-reported":** the BIOT and LaBraM-Base ISRUC columns are CBraMod's re-runs. This is disclosed only in the appendix.
4. **Line 111, `yang2023self`:** ContraWR is self-supervised contrastive, but it sits in the "Supervised EEG decoders" list. The previous audit asked for this fix; it was not applied.
5. **Line 390, `vaswani2017attention`:** "pre-LayerNorm Transformer blocks" is cited to a paper that uses post-LN. The previous audit raised this; it is only partly addressed.
6. **Line 114, `zheng2025fapex`:** the abstract describes instantaneous phase and amplitude representations, not a coupling statistic. "Phase–amplitude decoders" is safer than "coupling decoders".
7. **Line 90, Tang:** the models are released fine-tuned checkpoints with frozen backbones. "Frozen" is acceptable but slightly compressed.
8. **Line 90, DeeperBrain:** the r values are zero-shot on FACED from 50%-masked inputs, and the authors attribute the low coupling value partly to task sparsity. The sentence reads more generally than that.

## Previous audit (2026-12-10)

- **Applied:** the Jing 48-author field, the CSBrain 10-author field, the Mallat journal version, the Song 2021 `@misc` record, the ContraWR title and DOI, moving `canolty2006high` and `staresina2015hierarchical`, the REVE seed wording, the CBraMod Table 7 attribution, and the split Tang entries.
- **Not fully applied:** pinning Tang's numbers to v2 at line 90, plus items 4 and 5 above.

Overall verdict: FAIL

---

The late abstract fetch finished and closes the one gap I had flagged: nothing in the audit changes.

- **`daume2024control`:** the abstract confirms hippocampal theta–gamma PAC tracks working-memory load and quality, so the line 88 working-memory claim is supported from the source, not only from the title.
- **`dehemptinne2015therapeutic`:** confirmed that therapeutic DBS reversibly reduces exaggerated beta-phase/broadband-amplitude coupling in Parkinson's.
- **`vandriel2015phase`:** confirmed that non-uniform phase distributions bias PAC and that the fix is a linear subtraction (dPAC), matching the use at line 340.
- **`amiri2016phase`:** confirmed that PAC is stronger in the seizure onset zone than in normal regions and highest in N3 sleep.
- **`lee2026sleeppacnet`:** confirmed as a PAC-specific sleep-staging CNN, so "task-specific coupling decoder" fits it; the FIX for missing volume and article number still stands.

`lisman2013theta` remains the only focus entry whose context I judged from the title and my own knowledge; its metadata matches Crossref exactly.

Counts and verdict are unchanged: KEEP 54 · FIX 1 · REPLACE 1 · REMOVE 0 · UNVERIFIED 0.

Overall verdict: FAIL
