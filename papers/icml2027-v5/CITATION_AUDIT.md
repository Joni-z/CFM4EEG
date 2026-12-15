# Citation Audit (icml2027-v5)

- Verdict: **WARN** — no fabricated, misattributed or mis-dated reference; five citation sites need a wording fix, plus one table-caption note.
- Scope: `main.tex` against `references.bib`, 2026-12-15. Context checked for the main body (before `\section*{Impact Statement}`, line 706).
- Reviewer: claude-fable-5-2 subagent. Nothing in the manuscript or bibliography was edited.

## Counts

| | n |
|---|---:|
| Bib entries | 56 |
| Cited in `main.tex` | 55 |
| Uncited | 1 (`staresina2015hierarchical`) |
| KEEP | 50 |
| FIX (citation-site wording; no metadata change) | 5 |
| FIX (metadata) | 0 |
| REPLACE / REMOVE | 0 / 0 |
| Existence and metadata confirmed online | 55 of 55 |

## How each axis was checked

- **Existence / metadata.** Crossref API (by DOI where the bib has one, otherwise by title) for 44 journal and proceedings entries; arXiv API for `jiang2024labram`, `wang2025cbramod`, `pradeepkumar2026tfm`, `elouahidi2025reve`, `zhou2025csbrain`, `song2021transformer`, `tang2026capture`, `wang2026deeperbrain`, `loshchilov2019decoupled`; NeurIPS proceedings pages for `vaswani2017attention`, `yang2023biot`, `wang2024eegpt`; ICLR 2026 proceedings page for `pradeepkumar2026tfm`; MIT DSpace (handle 1721.1/54669) for `shoeb2009application`. Authors, title, venue, volume, pages and year agree with the bib for all 55.
- **Context.** Full text read for Tang et al. (arXiv HTML v2), DeeperBrain (v1 and v2), BIOT and EEGPT (NeurIPS PDFs), LaBraM, CBraMod, CSBrain, REVE, TFM-Tokenizer (arXiv HTML at the versions pinned in the bib), Kane 2017, Hirsch 2021, Jensen 2016 (PMC full text). Abstracts (PubMed / Europe PMC / arXiv) for Kovach, Cole, Kramer, Aru, Lozano-Soldevilla, Gerber, van Driel, Giehl, Vaz, Dellavale, Siebenhühner, Amiri, Edakawa, Daume, Staresina 2024, SleepPACNet, Mallat.
- **Not reached.** DBLP blocked automated access (not needed; arXiv and proceedings pages covered the same entries). Full texts of Kovach 2018, Cole 2017, Kramer 2008, Aru 2015 and van Driel 2015 are paywalled, so those claims were checked against abstracts only. Sigl & Chamoun 1994 was checked by title and Crossref record only.

## Items that need a fix

### 1–2. `sigl1994introduction`, `mallat2019phaseharmoniccorrelationsconvolutional` — FIX (context), line 110

> "... and PAC relates to the bispectrum \citep{kovach2018bispectrum,sigl1994introduction,mallat2019phaseharmoniccorrelationsconvolutional}."

Only Kovach et al. make this claim ("we demonstrate a close relationship between the bispectrum and popular measures of PAC ... making them fundamentally bispectral estimators"). Sigl & Chamoun introduce bispectral analysis of EEG and do not discuss PAC; Mallat et al. study phase harmonic correlations across frequencies in convolutional networks and discuss neither PAC nor EEG. The v4 audit recorded this sentence as reworded; the v5 text carries the three-key form again.

Minimal wording:

> "... and PAC relates to the bispectrum \citep{kovach2018bispectrum}, a higher-order spectrum long used for EEG \citep{sigl1994introduction} and close to phase harmonic correlations across frequencies \citep{mallat2019phaseharmoniccorrelationsconvolutional}."

### 3. `wang2024eegpt` — FIX (context), line 106

> "EEGPT uses masked dual-branch patches \citep{wang2024eegpt}"

EEGPT describes a "mask-based dual self-supervised learning method" (masked reconstruction plus spatio-temporal representation alignment). "Dual" refers to the two objectives, not to branches or patches.

> "EEGPT pairs masked patch reconstruction with spatio-temporal representation alignment \citep{wang2024eegpt}"

### 4. `wang2025cbramod` — FIX (context), line 106

> "CBraMod constructs criss-cross spatiotemporal tokens \citep{wang2025cbramod}"

In CBraMod "criss-cross" names the transformer backbone ("model spatial and temporal dependencies separately through two parallel attention mechanisms"), not the tokens; its tokens are time- and frequency-domain patch embeddings.

> "CBraMod applies criss-cross spatial and temporal attention to patch tokens \citep{wang2025cbramod}"

### 5. `wang2026deeperbrain` — FIX (context), line 108

> "Probing studies show that frozen EEG foundation models under-expose cross-frequency features relative to spectral power. Both the 63-descriptor audit of \citet{tang2026capture} and the neuro-grounded alignment study of DeeperBrain \citep{wang2026deeperbrain} report strong encoding of spectral power alongside weaker encoding of cross-frequency coupling."

The numbers hold (Fig. 6 and its text: alpha power r = 0.82, CFC r ≈ 0.01, identical in v1 and v2), so the introduction sentence at line 87 is accurate. But the DeeperBrain result is the zero-shot output of its own pretraining prediction head on FACED, not a probe of a frozen model, and the authors attribute the low CFC value to sparsity of coupling in that task. Tang et al. is a probing study of frozen backbones.

> "Analyses of pretrained EEG foundation models find cross-frequency features less recoverable than spectral power. Both the 63-descriptor probing audit of \citet{tang2026capture} and the neurodynamics-prediction analysis of DeeperBrain \citep{wang2026deeperbrain} report strong recovery of spectral power alongside weaker recovery of cross-frequency coupling."

### Table note (no entry verdict changed): `tab:published` caption, line 674

> "Baselines are author-reported multi-seed means of pretrained models."

The BIOT and LaBraM-Base ISRUC values (0.7192 / 0.7790, 0.7231 / 0.7810) are from CBraMod Table 7, not from the BIOT or LaBraM authors. The appendix states this (line 823); the main-body caption does not.

> "Baselines are published multi-seed means of pretrained models (BIOT and LaBraM-Base on ISRUC as reported by CBraMod)."

## Specific claims that were checked and hold

| Claim in the manuscript | Source | Result |
|---|---|---|
| Three frozen foundation models, five clinical tasks, 63 descriptors (`tang2026capture`) | arXiv:2605.11410v2 abstract, §4.1, App. C | Holds: CSBrain, CBraMod, LaBraM; MDD, Stress, ISRUC-Sleep, TUSL, Siena; backbones frozen |
| Spectral median R² 0.70–0.85; cross-frequency "moderately encoded" | §4.2 | Holds verbatim ("between 0.7 and 0.85"; X and R "encoded at moderate strength on most cells") |
| Cross-frequency erasure gives the largest family-median drop in six of 15 cells | App. B Table 2 | Holds by count: CBraMod Siena (0.029), CBraMod TUSL (0.208), LaBraM MDD (0.264), Siena (0.030), TUSL (0.150), Stress (0.045). The paper does not state "six" itself; it is read off Table 2 |
| Family sizes 16 / 10 / 11 / 7 / 5 / 14 (line 2444, appendix) | App. A | Holds |
| PAC pairs δ–β, θ–γ, α–γ (line 118) | App. A, X001–X003 | Holds |
| DeeperBrain alpha power r = 0.82, low correlation on coupling | arXiv:2601.06134 Fig. 6 | Holds (CFC r ≈ 0.01) |
| Spikes 20–70 ms, sharp waves 70–200 ms (`kane2017glossary`) | PMC6123891 glossary | Holds ("20 to less than 70 ms"; "70–200 ms") |
| Periodic discharges: uniform morphology at nearly regular intervals (`hirsch2021acns`) | PMC8135051 | Holds verbatim |
| PAC is a bispectral quantity (`kovach2018bispectrum`, lines 89, 110, 338) | Abstract | Holds |
| Waveform shape is physiologically informative (`cole2017brain`) | Abstract | Holds |
| Sharp edges / non-sinusoidal waveforms produce PAC without nested oscillations (`kramer2008sharp`, `aru2015untangling`, `lozano2016neuronal`, `gerber2016nonsinusoidal`, `jensen2016discriminating`) | Abstracts; Jensen full text | Holds for all five |
| Debiasing for nonuniform phase (`vandriel2015phase`, line 376) | Abstract | Holds. dPAC subtracts the mean phase vector; the amplitude-centred form in Eq. (local-moment) is algebraically the same |
| Dissociation studies on intracranial EEG and MEG (`vaz2017dual`, `dellavale2020two`, `siebenhuhner2020genuine`, `giehl2021dissociating`) | Abstracts | Holds |
| Memory, sleep, epilepsy (`daume2024control`, `staresina2024coupled`, `amiri2016phase`, `edakawa2016detection`) | Abstracts | Holds |
| BIOT embeds STFT patches; LaBraM quantizes spectral codes; CSBrain multiscale; REVE 4D positional encoding; TFM-Tokenizer single-channel time–frequency motifs | Source papers | Hold (LaBraM and CSBrain descriptions are loose but accurate) |

## `tab:published` against the source tables

Every value in the main-body table equals `papers/icml2027/evidence/published-baselines.md` and was re-read in the source.

| Row | Params | TUEV κ / wF1 | ISRUC κ / wF1 | Source read |
|---|---|---|---|---|
| BIOT | ≈3.3M ("∼3.3 million parameters") | 0.5273 / 0.7492 | 0.7192 / 0.7790 | BIOT Table 6; CBraMod Table 7 |
| EEGPT | 25M | 0.6351 / 0.8187 | — | EEGPT Table 3 |
| TFM-Tokenizer | 1.9M | 0.6189 / 0.8010 | — | TFM Table 1 (multi-dataset row) |
| LaBraM-Base | 5.8M | 0.6637 / 0.8312 | 0.7231 / 0.7810 | LaBraM Table 2; CBraMod Table 7 |
| LaBraM-Huge | 369M | 0.6745 / 0.8329 | — | LaBraM Table 2 |
| CBraMod | 4.0M | 0.6772 / 0.8342 | 0.7442 / 0.8011 | CBraMod Tables 13, 7 |
| REVE-Base | 69M (Table 6) | 0.6783 / 0.8451 | 0.7500 / 0.8005 | REVE Tables 15, 13 |
| CSBrain | 4.9M (12 layers) | 0.6833 / 0.8333 | 0.7406 / 0.7990 | CSBrain Tables 18, 12 |

CBraMod and LaBraM list BIOT as 3.2M; the manuscript's ≈3.3M follows BIOT's own text. EEGPT's row is its linear-probing protocol, as in the evidence file.

## Notes that need no change

- `wang2024eegpt`: first author is spelled "Guagnyu" in the NeurIPS proceedings and Crossref record, which the bib follows.
- `wang2026deeperbrain`: arXiv is at v2 (2026-03-19); the cited figure is the same in v1 and v2. The entry is unversioned.
- `tang2026capture`: v2 is the current version and is the one pinned.
- `pradeepkumar2026tfm`: ICLR 2026 confirmed on the proceedings site.
- `mallat2019...`: key says 2019 (online), entry year 2020 (print issue); the entry is right.
- `vaswani2017attention` is cited for "pre-LN Transformer blocks"; the original paper is post-LN. It reads as a citation for the Transformer itself.
- `staresina2015hierarchical` is uncited, while the bib header says the file contains only cited entries. BibTeX drops it from the output; delete the entry or the header sentence at leisure.

## All cited entries

KEEP (50): amiri2016phase, aru2015untangling, canolty2006high, canolty2010functional, cole2017brain, daume2024control, dellavale2020two, dvorak2014proper, edakawa2016detection, elouahidi2025reve, gerber2016nonsinusoidal, giehl2021dissociating, hirsch2021acns, hyafil2015neural, jensen2016discriminating, jiang2024labram, jing2023development, kane2017glossary, kemp2000analysis, khalighi2016isruc, kim2023caueeg, kovach2018bispectrum, kramer2008sharp, lawhern2018eegnet, lee2026sleeppacnet, li2022motor, loshchilov2019decoupled, lozano2016neuronal, miltiadous2023dataset, obeid2016temple, peh2022transformer, pradeepkumar2026tfm, ravanelli2018sincnet, shah2018temple, shoeb2009application, siebenhuhner2020genuine, song2021transformer, song2023eeg, staresina2024coupled, su2024roformer, tang2026capture, tort2010measuring, vandriel2015phase, vaswani2017attention, vaz2017dual, voytek2013method, yang2023biot, yang2023self, zheng2025fapex, zhou2025csbrain.

FIX, citation-site wording only (5): sigl1994introduction, mallat2019phaseharmoniccorrelationsconvolutional, wang2024eegpt, wang2025cbramod, wang2026deeperbrain.

Uncited (1): staresina2015hierarchical.
