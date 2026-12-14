# Citation audit, run 01 (icml2027-v4)

- Date: 2026-12-15
- Files: `main.tex` (2,446 lines), `references.bib` (62 entries)
- Reviewer: claude-fable-5-2, fresh zero-context subagent
- Sources used: Crossref REST API, arXiv API and arXiv HTML, Europe PMC, NCBI E-utilities (PubMed and PMC), OpenAlex. Requests carried a generic client string only.
- No file other than this report was edited.

## Overall verdict: PASS (with one citation-site wording fix to apply)

- All 56 cited keys exist in `references.bib`; all 56 works exist; no metadata error was found.
- No wrong-context citation supports a central claim.
- One Related Work clause attributes a PAC-to-bispectrum link to two works that do not make it (`sigl1994introduction`, `mallat2019phaseharmoniccorrelationsconvolutional`). The entries are correct; the sentence needs rewording.

| Verdict | Count |
|---|---|
| KEEP | 54 |
| FIX (citation-site wording; entry metadata correct) | 2 |
| FIX (metadata) | 0 |
| REPLACE | 0 |
| REMOVE | 0 |
| Cited but missing from bib | 0 |
| In bib but never cited | 6 |

Verified online in this run: 40 of 56 cited entries (6 new, 34 others). The remaining 16 have bib text identical to v3 and rest on the v3 audit of 2026-12-14.

## Step 1. Key integrity

- 56 distinct keys are cited (`\citep`, `\citet`, `\citealt`); all 56 are in the bib. There is no `\nocite`.
- Six bib entries are never cited: `dehemptinne2015therapeutic`, `lisman2013theta`, `perez2018film`, `sakakura2023developmental`, `tang2026conference`, `wei2025coupled`. They were cited in v3 and lost their sites in the v4 rewrite. BibTeX will not print them, so this is hygiene only. The bib header still says "Contains only cited entries" and "CfFT ICML 2027 v2"; both are stale.
- Apart from the six added entries, `references.bib` is byte-identical to the v3 file.

## Step 2. Existence and metadata

### The six new entries (all KEEP; Crossref record matches every field)

| Key | Crossref result |
|---|---|
| `kramer2008sharp` | Kramer, Tort, Kopell. J Neurosci Methods 170(2):352-357, 2008. DOI resolves. Match. |
| `lozano2016neuronal` | Lozano-Soldevilla, ter Huurne, Oostenveld. Front Comput Neurosci 10:87, 2016. Match (Europe PMC gives article 87). |
| `gerber2016nonsinusoidal` | Gerber, Sadeh, Ward, Knight, Deouell. PLOS ONE 11(12):e0167351, 2016. Match. |
| `jensen2016discriminating` | Jensen, Spaak, Park. eNeuro 3(6):ENEURO.0334-16.2016, 2016. Match. |
| `hirsch2021acns` | 30 authors, order identical to Crossref. J Clin Neurophysiol 38(1):1-29, 2021. Match. |
| `kane2017glossary` | 9 authors, order identical. Clin Neurophysiol Pract 2:170-185, 2017. Match. Cited three times. |

### Other entries re-verified online (34; all KEEP)

- Crossref by DOI: `kovach2018bispectrum`, `giehl2021dissociating`, `cole2017brain`, `vaz2017dual`, `dellavale2020two`, `siebenhuhner2020genuine`, `daume2024control`, `staresina2024coupled`, `dvorak2014proper`, `lee2026sleeppacnet` (vol 16, issue 1, article 17317), `mallat2019phaseharmoniccorrelationsconvolutional` (print 2020, vol 9(3):721-747), `jing2023development` (48 authors, order identical), `peh2022transformer`, `yang2023self`.
- Crossref by bibliographic query: `aru2015untangling`, `amiri2016phase`, `edakawa2016detection`, `canolty2010functional`, `hyafil2015neural`, `tort2010measuring`, `staresina2015hierarchical`, `vandriel2015phase`, `voytek2013method`, `sigl1994introduction`. Authors, order, year, volume and pages match in every case.
- `canolty2006high`: the Crossref query did not return the article itself; OpenAlex confirms title, Science, 2006 for DOI 10.1126/science.1128115, and volume 313(5793):1626-1628 matches the reference list of an independent paper.
- arXiv API: `tang2026capture` (2605.11410v2, nine authors, order identical), `wang2026deeperbrain` (2601.06134, six authors; current version v2 of 2026-03-19), `elouahidi2025reve`, `jiang2024labram`, `wang2025cbramod` (v6, ICLR 2025 in comment), `zhou2025csbrain`, `pradeepkumar2026tfm` (v5, "Accepted to ICLR 2026"), `song2021transformer`, `zheng2025fapex` (2511.03263, seven authors, NeurIPS 2025 spotlight in comment).

### Entries not re-verified online (16; KEEP on the v3 audit, bib text unchanged)

`kemp2000analysis`, `khalighi2016isruc`, `kim2023caueeg`, `lawhern2018eegnet`, `li2022motor`, `loshchilov2019decoupled`, `miltiadous2023dataset`, `obeid2016temple`, `ravanelli2018sincnet`, `shah2018temple`, `shoeb2009application`, `song2023eeg`, `su2024roformer`, `vaswani2017attention`, `wang2024eegpt`, `yang2023biot`.

### Optional metadata refinements (not required)

- `wang2026deeperbrain`: the cited r = 0.82 is in v2. Pinning `arXiv:2601.06134v2` would match how the Tang entry is pinned.
- REVE and CSBrain NeurIPS 2025 venues were not re-checked on the proceedings site this run (arXiv records do not state them); the v3 audit confirmed them.

## Step 3. Context, main body (abstract through Conclusion)

Line numbers refer to the current `main.tex`.

### Sites the task singled out

| Site | Claim | Evidence found | Judgment |
|---|---|---|---|
| L90, L112: `kramer2008sharp` | Sharp edges produce PAC treated as a confound | Abstract: "abrupt increases or decreases in voltage data may produce spurious coupling in these measures", with techniques to detect it. Full text not accessible; abstract only. | Supported |
| L90, L112: `aru2015untangling` | Same | Abstract: "apparent CFC can appear because of spectral correlations due to common non-stationarities ... in the total absence of interactions". Abstract only. | Supported |
| L90, L112: `lozano2016neuronal` | Non-sinusoidal waves produce PAC without nesting | Abstract: alpha-to-gamma coupling "could be explained by two-three harmonics aligned in zero phase-lag" from alpha asymmetry; "recommend caution". Open access. | Supported |
| L90, L112: `gerber2016nonsinusoidal` | Same | Abstract: CFC "driven by the shape of a periodic waveform rather than by a functional interaction between distinct sources"; names "waveform-dependent CFC" from sharp waveforms occurring rhythmically. Open access. | Supported. This paper is the closest precedent for the paper's own mechanism and is cited correctly. |
| L90, L112: `jensen2016discriminating` | Same | Abstract: measures "criticized for being sensitive to nonsinusoidal properties ... and thus spuriously indicate the presence of coupling"; gives controls for when PAC can be trusted. Open access. | Supported. Its emphasis is on when PAC is valid, which still fits "confound when targeting nested oscillations". |
| L90, L112: `cole2017brain` | Waveform shape is physiologically informative | Abstract: "Instead of being a nuisance ... these nonsinusoidal features may provide crucial and so far overlooked physiological information". Abstract only. | Supported |
| L92, L395: `kane2017glossary` | Spikes 20-70 ms, sharp waves 70-200 ms | Full text: Spike, "duration from 20 to less than 70 ms"; Sharp wave, "duration of 70-200 ms". | Supported, exact |
| L92: `hirsch2021acns` | Periodic discharges repeat uniform morphology at regular intervals | Full text (PMC): "Repetition of a waveform with relatively uniform morphology and duration with a clearly discernible interdischarge interval ... and recurrence of the waveform at nearly regular intervals". | Supported. The source says "relatively uniform" and "nearly regular". |
| L88: `tang2026capture` | Three frozen models, five tasks, 63 descriptors; cross-frequency moderately encoded; spectral median R2 0.70-0.85; largest family-median drop in 6 of 15 cells | arXiv v2 abstract: three models (CSBrain, CBraMod, LaBraM), five tasks, "6-family 63-feature lexicon". Section 4.2: frequency family "median probe R2 between 0.7 and 0.85"; cross-frequency coupling "encoded at moderate strength on most cells". Appendix D: backbones frozen. I recounted Table 2: family X has the largest median erasure drop in CBraMod Siena and TUSL and LaBraM MDD, Siena, TUSL and Stress, which is 6 of 15. Agrees with `logic-chain-audit-20261202.md` section 1. | Supported, every number |
| L88: `wang2026deeperbrain` | Alpha power r = 0.82, low correlation for coupling statistics | arXiv v2, Fig. 6 caption and Section IV-G: "Alpha Power (r=0.82)"; "The low correlation for CFC reflects the sparsity of this feature in the target task". Agrees with `cfc-reading-list-20261210.md` item 2. Setting is zero-shot on FACED from 50% masked inputs. | Supported |
| L92, L338, L392: `kovach2018bispectrum` | PAC measures index the bispectrum, which band power does not | Abstract: popular PAC measures are "smoothings of the signal bispectrum, making them fundamentally bispectral estimators"; polyspectra "describe forms of cross-frequency dependence that do not arise in time-invariant Gaussian signals". Abstract only. | Supported. At L92 the citation sits on the whole clause "time-averaged band power discards the cross-band phase alignment"; the abstract supports this through the second-order versus third-order distinction. |
| L112, L282: `giehl2021dissociating` | MEG study dissociating PAC mechanisms; basis for a mechanism grid | Open-access full text: "Comprehensive investigation of local PAC in human resting state MEG"; harmonic versus non-harmonic PAC. | Supported |
| L88: `daume2024control`, `staresina2024coupled`, `amiri2016phase`, `edakawa2016detection` | Coupling "linked to memory, sleep, and epilepsy" | Daume: PAC of human hippocampal neurons controls working memory (title; v3 audit read the abstract). Staresina 2024 abstract: SO-spindle-ripple coupling for memory consolidation during sleep. Amiri: PAC elevated in deep sleep and in the seizure onset zone (title). Edakawa abstract: PAC distinguishes ictal from interictal iEEG. | Supported for PAC. See note 2 below on AAC. |

### All other main-body sites

| Site | Keys | Judgment |
|---|---|---|
| L88 "interact across frequencies via PAC and AAC" | `canolty2010functional`, `hyafil2015neural` | Supported (both are reviews of cross-frequency coupling types). |
| L88, L109, table L544-551 tokenizer and foundation-model lists | `yang2023biot`, `jiang2024labram`, `wang2024eegpt`, `wang2025cbramod`, `zhou2025csbrain`, `elouahidi2025reve`, `pradeepkumar2026tfm` | Supported; descriptions and table values unchanged from v3, where all 55 baseline numbers were matched to sources. |
| L112 "PAC, AAC, and phase-phase coupling" | `canolty2006high`, `canolty2010functional`, `hyafil2015neural` | Supported. |
| L112 "appear in epilepsy and sleep" | `amiri2016phase`, `edakawa2016detection`, `staresina2015hierarchical` | Supported. |
| L112 "depend on window length, phase bias, and nonstationarity" | `tort2010measuring`, `voytek2013method`, `dvorak2014proper`, `vandriel2015phase` | Supported (v3 audit; van Driel is the phase-clustering bias paper). |
| L112 "treat shape as signal, linking PAC to the bispectrum" | `sigl1994introduction`, `kovach2018bispectrum`, `mallat2019phaseharmoniccorrelationsconvolutional` | **FIX wording.** See item 1 below. |
| L112 "Prior dissociation studies examine intracranial EEG and MEG" | `vaz2017dual`, `dellavale2020two`, `siebenhuhner2020genuine`, `giehl2021dissociating` | Supported (iEEG, intracerebral EEG, SEEG with MEG, MEG). |
| L112 "we map scalp EEG" | `kane2017glossary`, `hirsch2021acns` | Acceptable: both are scalp-EEG terminology standards that define the event classes mapped. |
| L112 "task-specific PAC decoders" | `lee2026sleeppacnet`, `zheng2025fapex` | Acceptable. See note 3 below. |
| L120 Tort MI; "six channel summaries per pair" | `tort2010measuring`, `tang2026capture` | Supported. Tang v2 Appendix C.3: per-channel features are aggregated to "six summary statistics", and family X uses the Tort modulation index. |
| L282 source-by-mechanism grid | `vaz2017dual`, `giehl2021dissociating` | Supported. |
| L419 Hamming-windowed Sinc filters | `ravanelli2018sincnet` | Supported. |
| L434 debiasing nonuniform phase | `vandriel2015phase` | Supported. |
| L479 Transformer blocks, RoPE, AdamW | `vaswani2017attention`, `su2024roformer`, `loshchilov2019decoupled` | Supported; "pre-LN" modifies the blocks and is not attributed to Vaswani. |
| L536 TUEV and TUAB, ISRUC | `obeid2016temple`, `khalighi2016isruc` | Supported. |
| L668, L673 63 descriptors; ridge probing onto whole-epoch targets | `tang2026capture` | Supported. |

Appendix sites (dataset tables, baseline tables, L1611 indicator definitions, L2425 descriptor split 16/10/11/7/5/14) were read and raise no issue; they are unchanged in substance from v3.

## Non-KEEP items and exact fixes

1. **`sigl1994introduction` and `mallat2019phaseharmoniccorrelationsconvolutional`, L112 (FIX wording; entries correct).** The clause "while \citet{cole2017brain} treat shape as signal, linking PAC to the bispectrum \citep{sigl1994introduction,kovach2018bispectrum,mallat2019phaseharmoniccorrelationsconvolutional}" has two problems. Only Kovach et al. link PAC to the bispectrum: Sigl and Chamoun (1994) introduce bispectral analysis of EEG and predate the PAC literature, and the Mallat et al. abstract concerns phase harmonic correlations in convolutional networks and mentions neither PAC nor the bispectrum. The participle also reads as if Cole and Voytek make the link. Suggested text: "..., while \citet{cole2017brain} treat shape as signal. PAC measures are bispectral estimators \citep{kovach2018bispectrum}, and bispectral and phase-harmonic tools capture cross-frequency phase dependence \citep{sigl1994introduction,mallat2019phaseharmoniccorrelationsconvolutional}." The v3 wording ("Bispectral tools link cross-scale phase") fitted all three; the v4 rewrite introduced the mismatch.

## Non-blocking notes

2. **L88, "PAC and AAC ... linked to memory, sleep, and epilepsy".** The four citations concern phase-based coupling (PAC, SO-spindle-ripple nesting). None is specific to AAC. Moving the citation group after "PAC" or writing "coupling linked to" would make the attribution exact.
3. **L112, `zheng2025fapex` under "PAC decoders".** FAPEX extracts instantaneous amplitude and phase representations and cross-encodes them; its text says the design lets it "capture phase-amplitude coupling", but it computes no PAC statistic. The v3 audit moved this to "phase-amplitude decoders"; v4 reverted to "PAC decoders". The v3 wording is safer.
4. **Abstract, "as a confound to remove".** The cited methods papers detect, control for or caution against waveform-driven PAC; "a confound to control for" is closer to what they say. The Introduction wording ("a confound when targeting nested oscillations") is accurate.
5. **L92, Hirsch.** The source qualifies both terms ("relatively uniform morphology", "nearly regular intervals"). Adding "nearly" costs one word.
6. **L88, DeeperBrain.** The r values are zero-shot on FACED from 50% masked inputs, and the authors attribute the low coupling value partly to feature sparsity in that task. The sentence is accurate but reads more generally than the experiment. Carried over from the v3 audit.
7. **Table L544, BIOT "approx. 3.3M (as reported)".** Carried over from the v3 audit, not re-checked: the BIOT paper gives no count, and LaBraM and CBraMod list BIOT as 3.2M.
8. **Uncited bib entries.** Remove the six listed in Step 1, or leave them; update the header comment either way.

## Access limits

- Full text read: Kane 2017, Hirsch 2021 (PMC author manuscript), Giehl 2021, Tang v2, DeeperBrain v2, FAPEX v1 (arXiv HTML).
- Open access but judged from the abstract: Lozano-Soldevilla 2016, Gerber 2016, Jensen 2016.
- Paywalled, judged from the abstract: Kramer 2008, Aru 2015, Cole and Voytek 2017, Kovach 2018, Staresina 2024, Vaz 2017, Dellavale 2020.
- Open access, judged from the abstract (Europe PMC): Edakawa 2016, Daume 2024, Amiri 2016, Siebenhühner 2020. Each abstract supports its site: Daume, hippocampal theta-gamma PAC tracks working-memory load and quality; Amiri, PAC highest in N3 sleep and stronger in the seizure onset zone; Vaz, intracranial, nested oscillations versus sharp waveforms; Dellavale, intracerebral EEG, harmonic versus non-harmonic PAC with the time locked index; Siebenhühner, SEEG and MEG, genuine versus spurious CFC from non-sinusoidal signals.
- Amiri et al. state that "Sharp activities were excluded to avoid their effect on the PAC". This does not affect the L88 or L112 sites, and it is one more example of the methods stance the Introduction describes.
- `tang2026conference` is no longer cited, so its unverified OpenReview URL no longer matters.
