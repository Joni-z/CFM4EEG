# ICML 2027 preprint corrections

The working tree is based on `cfm-operator` commit `51b8e3d`. The paper, figure and evidence edits are local and uncommitted. The four reproduced means were recomputed using seeds 0, 1 and 2 from one canonical recipe per cell. The full-precision ledger also confirms the ISRUC weighted F1 and the own-phase difference.

Tectonic produced 19 pages. The Conclusion and its final sentence appear on page 8. Impact and AI Disclosure begin on page 9. All 44 bibliography entries are cited, all 50 explicit labels are unique, and the final log has no errors, undefined references/citations or overfull boxes. The first page and PDF author metadata identify Anonymous Authors. The layout retains standard underfull-box and float-placement notices.

## Audit disposition

There are 58 actionable findings across the reports, including overlaps. 57 findings are fully applied. Proof item 5 is partially applied. At the coordinator’s direction, the proposed AI disclosure remains visibly marked open for the owner to confirm before posting. The additional 27 citation and 221 claim rows were scored OK by the original auditors and required no correction of their own.

Manuscript locations below are relative to `cfm-operator/papers/icml2027/`. Report line numbers refer to the three audit reports in this folder.

| Report | Finding | Disposition | Change or reason | Revised location |
|---|---|---|---|---|
| Proof/appendix | 1 | Applied | Recomputed four means from three canonical seeds each. Corrected the paper and both evidence tables, identified the two native exceptions and scoped the ISRUC comparison to its three paired rows. | `sections/A_appendix.tex:93`, `sections/A_appendix.tex:125`, `sections/A_appendix.tex:132`, `sections/A_appendix.tex:134`, `sections/A_appendix.tex:135`, `sections/A_appendix.tex:137`, `evidence/published-baselines.md:53`, `evidence/claims.csv:24` |
| Proof/appendix | 2 | Applied | Restored the factor of 100, both numerical guards, the constant-envelope case, the magnitude bound and its equality conditions. Described AAC sign and continuous PAC phase separately. | `sections/3_method.tex:39`, `sections/0_abstract.tex:1`, `sections/1_introduction.tex:13` |
| Proof/appendix | 3 | Applied | Defined response-region localization, normalized recording score, phase MAE, frozen-filter reference, controls and the clean AUC range including boundary pairs. | `sections/A_appendix.tex:146`, `sections/A_appendix.tex:150`, `sections/A_appendix.tex:173`, `evidence/claims.csv:34` |
| Proof/appendix | 4 | Applied | Qualified coordinate norm preservation and intermediate-feature rephasing. Figure 1 now shows the guarded denominator and labels the nonfallback nonroot sum in both regenerated assets. Proposition 1 retains its original hypotheses and proof. | `sections/1_introduction.tex:13`, `sections/3_method.tex:4`, `sections/3_method.tex:10`, `sections/3_method.tex:55`, `sections/3_method.tex:70`, `sections/3_method.tex:85`, `sections/A_appendix.tex:36`, `figures/make_figures.py:117` |
| Proof/appendix | 5 | Partially applied, pending author confirmation | Enabled the official preprint footer and retained anonymous author metadata. Kept the proposed factual sentence inside the original `\openpoint` box as directed by the coordinator. The owner will decide the final wording before posting. | `main.tex:19`, `main.tex:47`, `main.tex:78` |
| Proof/appendix | 6 | Applied | Specified the train/validation/test use, feature adaptations and combined PAC/AAC increment. Distinguished the separate PAC-only test experiment and the validation-only family analysis. | `sections/4_experiments.tex:19`, `sections/A_appendix.tex:383`, `sections/A_appendix.tex:403` |
| Proof/appendix | 7 | Applied | Specified LayerNorm and affine classifier, the reference TUEV recipe, precise masking rules, dataset-specific losses, the ISRUC embedding and the extended ADFD epoch limit. | `sections/3_method.tex:90`, `sections/3_method.tex:92`, `sections/A_appendix.tex:11`, `sections/A_appendix.tex:13`, `evidence/claims.csv:9` |
| Proof/appendix | 8 | Applied | Specified the additive coefficients on measured, weak and root rows, interleaving, map dimensions and zero initialization. Reported the four matched A100 scores and the separate rotation readout. Removed winner emphasis from the A100 measured reference. | `sections/4_experiments.tex:159`, `sections/4_experiments.tex:162`, `sections/4_experiments.tex:216`, `sections/5_conclusion.tex:8` |
| Proof/appendix | 9 | Applied | Restricted the encoder readout ranking to seven checkpoints. Distinguished host and native encoders, supplied the 5 s test endpoints and documented the grid, embedding and parameter changes in the reverse swap. | `sections/1_introduction.tex:18`, `sections/4_experiments.tex:4`, `sections/4_experiments.tex:28`, `sections/4_experiments.tex:71`, `sections/4_experiments.tex:255`, `sections/A_appendix.tex:179`, `sections/A_appendix.tex:203`, `sections/A_appendix.tex:288`, `sections/5_conclusion.tex:8` |
| Proof/appendix | 10 | Applied | Qualified the shared-protocol comparison by count, class support, preprocessing, selection and missing historical hashes. Reported FFCL/CfFT validation sizes, the BIOT TUEV split and common-seed IIIC comparison. Marked cross-environment differences as descriptive. | `sections/4_experiments.tex:104`, `sections/4_experiments.tex:111`, `sections/4_experiments.tex:135`, `sections/4_experiments.tex:142`, `sections/4_experiments.tex:215`, `sections/4_experiments.tex:255`, `sections/A_appendix.tex:43`, `sections/A_appendix.tex:93`, `sections/A_appendix.tex:97` |
| Proof/appendix | 11 | Applied | Gave the cutoff equations, Nyquist clamp, lack of joint ordering and conditional sideband coverage. Stated the divisibility conditions and the subcycle threshold below 4 Hz. | `sections/3_method.tex:17`, `sections/3_method.tex:29`, `sections/3_method.tex:36`, `sections/A_appendix.tex:5`, `sections/5_conclusion.tex:5` |
| Proof/appendix | 12 | Applied | Distinguished frozen-filter rewindowing from trained-model comparisons. Defined Closure against a Gaussian reference, interpreted the erasure intervals within the two test patients, and attributed prior erasure evidence to its studied cells. | `sections/0_abstract.tex:1`, `sections/1_introduction.tex:7`, `sections/4_experiments.tex:142`, `sections/4_experiments.tex:218`, `sections/A_appendix.tex:150`, `sections/A_appendix.tex:173`, `sections/A_appendix.tex:183`, `sections/A_appendix.tex:236` |
| Proof/appendix | 13 | Applied | Replaced both local machine names throughout the public text. Preserved GPU models, matched and cross-environment comparisons, and the 11 h stopping difference. | `sections/4_experiments.tex:111`, `sections/4_experiments.tex:142`, `sections/4_experiments.tex:158`, `sections/4_experiments.tex:164`, `sections/4_experiments.tex:215`, `sections/A_appendix.tex:338` |
| Proof/appendix | 14 | Applied | Redirected readers to the appropriate readout/host tables and gave the recall/Closure text a numbered subsection. Checked final auxiliary anchors. | `sections/4_experiments.tex:19`, `sections/4_experiments.tex:28`, `sections/4_experiments.tex:224`, `sections/4_experiments.tex:228`, `sections/A_appendix.tex:181`, `sections/A_appendix.tex:336`, `sections/A_appendix.tex:347` |
| Proof/appendix | 15 | Applied | Corrected the fixed-window onset and wraparound description, and converted BIOT peak epochs to one-based values for the measured and identity runs. | `sections/A_appendix.tex:66`, `sections/A_appendix.tex:342`, `evidence/claims.csv:33` |
| Proof/appendix | 16 | Applied | Removed dated run names, local record IDs, checkpoint hash prefix and cache path from manuscript text and table cells. Preserved source mappings in evidence. | `sections/A_appendix.tex:11`, `sections/A_appendix.tex:73`, `sections/A_appendix.tex:77`, `sections/A_appendix.tex:83`, `sections/A_appendix.tex:146`, `sections/A_appendix.tex:338`, `sections/A_appendix.tex:342` |
| Citation | `canolty2006high` (L15) | Applied | Moved Canolty 2006 to intracranial PAC evidence. | `sections/2_related_work.tex:8` |
| Citation | `elouahidi2025reve` (L16) | Applied | Documented the ten TUEV models and other unstated counts. Added the possible chin-electrode difference on ISRUC. | `sections/4_experiments.tex:78`, `sections/A_appendix.tex:68` |
| Citation | `jiang2024labram` (L17) | Applied | Described codes learned from raw channel patches by predicting Fourier spectra. Credited CBraMod Table 7 for reported ISRUC. | `sections/1_introduction.tex:10`, `sections/A_appendix.tex:125` |
| Citation | `jing2023development` (L18) | Applied | Copied the full 48-author Neurology byline in publication order, added its DOI. | `references.bib:100` |
| Citation | `mallat2019phaseharmoniccorrelationsconvolutional` (L19) | Applied | Replaced the preprint with the 2020 Information and Inference journal record, including issue, pagination and DOI. | `references.bib:230` |
| Citation | `obeid2016temple` (L20) | Applied | Linked the Temple release entries for TUAB, TUEV, TUAR and TUEP and retained the original corpus citation. | `sections/A_appendix.tex:54`, `sections/A_appendix.tex:314` |
| Citation | `peh2022transformer` (L21) | Applied | Described the per-channel CNN–Transformer and segment aggregation, added EMBC pages and DOI. | `sections/2_related_work.tex:5`, `references.bib:260` |
| Citation | `pradeepkumar2026tfm` (L22) | Applied | Specified the learned cross-frequency dependencies in the frequency Transformer and the absence of an explicit PAC/AAC statistic. | `sections/1_introduction.tex:4`, `sections/2_related_work.tex:5` |
| Citation | `song2021transformer` (L23) | Applied | Described attention over spatial features and time slices, changed the bibliographic record to the 2021 arXiv preprint. | `sections/2_related_work.tex:5`, `references.bib:319` |
| Citation | `staresina2015hierarchical` (L24) | Applied | Moved the sleep-physiology evidence away from the standalone classifier results. | `sections/1_introduction.tex:10`, `sections/2_related_work.tex:8` |
| Citation | `tang2026capture` (L25) | Applied | Pinned the numerical inventory, targets, readout and descriptor adaptations to arXiv v2. Added the distinct NeurIPS record and cited the expanded inventory separately. | `sections/1_introduction.tex:7`, `sections/4_experiments.tex:9`, `sections/4_experiments.tex:24`, `sections/A_appendix.tex:383`, `references.bib:355`, `references.bib:363` |
| Citation | `vaswani2017attention` (L26) | Applied | Attributed the Transformer blocks to Vaswani et al. and specified pre-LayerNorm as an implementation choice. | `sections/3_method.tex:90` |
| Citation | `wang2024eegpt` (L27) | Applied | Used the verbatim NeurIPS byline Guagnyu Wang and supplied the DOI. DBLP normalizes this name to Guangyu Wang. | `references.bib:406` |
| Citation | `yang2023biot` (L28) | Applied | Separated BIOT's table-specific seed reporting, linked its CHB-MIT script, and attributed the ISRUC comparator to CBraMod Table 7. | `sections/4_experiments.tex:78`, `sections/4_experiments.tex:86`, `sections/4_experiments.tex:104`, `sections/A_appendix.tex:69`, `sections/A_appendix.tex:125` |
| Citation | `yang2023self` (L29) | Applied | Gave the full journal title and DOI and described ContraWR's self-supervised contrastive objective. | `sections/2_related_work.tex:5`, `references.bib:432` |
| Citation | `zhou2025csbrain` (L30) | Applied | Copied all ten authors in order. Attributed the two CBraMod AUROCs to the publishing tables without inferring an independent rerun. | `sections/A_appendix.tex:93`, `references.bib:449` |
| Citation | `amiri2016phase` (L31) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:5` |
| Citation | `aru2015untangling` (L32) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:15` |
| Citation | `canolty2010functional` (L33) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:38` |
| Citation | `dvorak2014proper` (L34) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:48` |
| Citation | `edakawa2016detection` (L35) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:58` |
| Citation | `hyafil2015neural` (L36) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:80` |
| Citation | `kemp2000analysis` (L37) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:158` |
| Citation | `khalighi2016isruc` (L38) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:168` |
| Citation | `kim2023caueeg` (L39) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:177` |
| Citation | `kovach2018bispectrum` (L40) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:186` |
| Citation | `lawhern2018eegnet` (L41) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:196` |
| Citation | `lee2026sleeppacnet` (L42) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:206` |
| Citation | `li2022motor` (L43) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:214` |
| Citation | `loshchilov2019decoupled` (L44) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:223` |
| Citation | `miltiadous2023dataset` (L45) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:241` |
| Citation | `perez2018film` (L46) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:269` |
| Citation | `ravanelli2018sincnet` (L47) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:285` |
| Citation | `shah2018temple` (L48) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:293` |
| Citation | `shoeb2009application` (L49) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:302` |
| Citation | `sigl1994introduction` (L50) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:309` |
| Citation | `song2023eeg` (L51) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:327` |
| Citation | `su2024roformer` (L52) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:346` |
| Citation | `tort2010measuring` (L53) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:371` |
| Citation | `vandriel2015phase` (L54) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:381` |
| Citation | `voytek2013method` (L55) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:397` |
| Citation | `wang2025cbramod` (L56) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:415` |
| Citation | `zheng2025fapex` (L57) | Verified in audit | The citation audit verified this entry and its use. No field correction was requested. | `references.bib:442` |
| Claim | L19 (UNSUPPORTED) | Applied | Restricted the encoder rank to the seven checkpoints in the right panel. Kept rotation-versus-identity readability at the tokenizer and included the separate 5 s encoder results. | `sections/1_introduction.tex:18`, `sections/4_experiments.tex:28`, `sections/4_experiments.tex:71`, `sections/A_appendix.tex:288` |
| Claim | L20 (UNSUPPORTED) | Applied | Reported the coarse held-out PAC-only increment and the mixed-family placebo-adjusted validation increment with their respective baselines and splits. | `sections/4_experiments.tex:19`, `sections/A_appendix.tex:383`, `sections/A_appendix.tex:403` |
| Claim | L21 (FIX) | Applied | Corrected CBraMod TUAB AUROC to 0.864 and ISRUC κ to 0.754. | `sections/A_appendix.tex:135`, `evidence/published-baselines.md:54`, `evidence/claims.csv:24` |
| Claim | L22 (FIX) | Applied | Corrected LaBraM-Base ISRUC κ to 0.737. | `sections/A_appendix.tex:134`, `evidence/published-baselines.md:53`, `evidence/claims.csv:24` |
| Claim | L23 (FIX) | Applied | Distinguished test-signal extraction/QC from training, validation selection and reported comparisons. | `sections/A_appendix.tex:383` |
| Claim | L24 (UNSUPPORTED) | Applied | Replaced an isolated encoder interaction with observed differences, quantified the hardware/time-cap and historical-reference limits and clarified rounding. | `sections/0_abstract.tex:1`, `sections/1_introduction.tex:19`, `sections/4_experiments.tex:106`, `sections/4_experiments.tex:111`, `sections/4_experiments.tex:135`, `sections/4_experiments.tex:142`, `sections/4_experiments.tex:217`, `sections/4_experiments.tex:255`, `sections/5_conclusion.tex:5` |
| Claim | L25 (UNVERIFIABLE) | Applied | Limited the comparison to matching recorded split counts/class supports and documented incomplete cache binding and varying model protocols. | `sections/4_experiments.tex:104`, `sections/A_appendix.tex:93`, `sections/A_appendix.tex:97` |
| Claim | L26 (UNSUPPORTED) | Applied | Scoped additive performance to the four matched seed-2 A100 arms, removed reference bolding and separated readability from the prediction result. | `sections/0_abstract.tex:1`, `sections/4_experiments.tex:159`, `sections/4_experiments.tex:162`, `sections/4_experiments.tex:216`, `sections/5_conclusion.tex:8` |
| Claim | L27 (FIX) | Applied | Restored AAC scaling, guards, sign and undefined correlation for constant envelopes. Reported the observed differences and IIIC reversal with the hardware condition. | `sections/0_abstract.tex:1`, `sections/1_introduction.tex:13`, `sections/3_method.tex:39`, `sections/4_experiments.tex:215` |
| Claim | L28 (FIX) | Applied | Identified the TUEV recipe and documented binary losses, focal gamma, validation cap, channel-index embedding and masking rules. | `sections/3_method.tex:90`, `sections/3_method.tex:92`, `sections/A_appendix.tex:13`, `evidence/claims.csv:10` |
| Claim | L29 (FIX) | Applied | Named the 63-descriptor adaptation, six summaries and two pairwise eigenspectrum substitutions. | `sections/A_appendix.tex:383` |
| Claim | L30 (FIX) | Applied | Attributed erasure and readout to Tang v2's three encoders and five tasks, and named the spectral power-and-shape family. | `sections/0_abstract.tex:1`, `sections/1_introduction.tex:7` |
| Claim | L31 (FIX) | Applied | Qualified guarded norm preservation and attenuation in prose and Figure 1. | `sections/1_introduction.tex:13`, `sections/3_method.tex:4`, `sections/3_method.tex:10`, `sections/3_method.tex:70`, `sections/3_method.tex:85`, `figures/make_figures.py:117` |
| Claim | L32 (FIX) | Applied | Separated the seed-0 trained systems and their own filters from seed-2 offline rewindowing. | `sections/4_experiments.tex:142`, `sections/4_experiments.tex:218`, `sections/A_appendix.tex:150`, `sections/A_appendix.tex:173` |
| Claim | L33 (FIX) | Applied | Defined localization by the predeclared half-maximum response region. | `sections/A_appendix.tex:150` |
| Claim | L34 (FIX) | Applied | Reported recording-bootstrap intervals and the two-patient scope without claiming equivalence. | `sections/A_appendix.tex:236`, `sections/5_conclusion.tex:5` |
| Claim | L35 (FIX) | Applied | Corrected the single-run ISRUC weighted F1 to 0.8198 in both manuscript locations and evidence. | `sections/4_experiments.tex:95`, `sections/4_experiments.tex:101`, `evidence/published-baselines.md:28`, `evidence/claims.csv:20` |
| Claim | L36 (FIX) | Applied | Corrected REVE-Base TUAB AUROC to 0.894. | `sections/A_appendix.tex:137`, `evidence/published-baselines.md:56`, `evidence/claims.csv:24` |
| Claim | L37 (FIX) | Applied | Computed own-phase minus measured from the unrounded ledger scores, giving −0.1128. | `sections/4_experiments.tex:154`, `sections/4_experiments.tex:215`, `evidence/claims.csv:27` |
| Claim | L38 (FIX) | Applied | Scoped sideband coverage to an initialization property and subcycle claims to frequencies below 4 Hz. | `sections/3_method.tex:17`, `sections/3_method.tex:36`, `sections/A_appendix.tex:5`, `sections/5_conclusion.tex:5` |
| Claim | L39 (FIX) | Applied | Named the host encoder exception for frontend transplants. | `sections/4_experiments.tex:4`, `sections/A_appendix.tex:179` |
| Claim | L40 (FIX) | Applied | Identified overlapping checkpoints and supplied the distinct 5 s test encoder readout. | `sections/A_appendix.tex:288`, `evidence/claims.csv:40` |
| Claim | L41 (FIX) | Applied | Scoped the ISRUC comparison to the three paired rows. | `sections/A_appendix.tex:93`, `evidence/published-baselines.md:58` |
| Claim | L42 (FIX) | Applied | Removed the ambiguous count of nine methods and identified the historical reference in block 4. | `sections/1_introduction.tex:20`, `sections/4_experiments.tex:142`, `sections/4_experiments.tex:213`, `sections/4_experiments.tex:217` |
| Claim | L43 (FIX) | Applied | Used the original BIOT paper's approximate 3.3 million parameter count. | `sections/4_experiments.tex:86`, `evidence/published-baselines.md:20`, `evidence/claims.csv:19` |
| Claim | L44 (FIX) | Applied | Scoped the published AUC-PR range to the selected pretrained rows in the BIOT-style CHB-MIT evaluation. | `sections/A_appendix.tex:69`, `evidence/claims.csv:44` |
| Claim | L52 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:86` |
| Claim | L53 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:87` |
| Claim | L54 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:88` |
| Claim | L55 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:89` |
| Claim | L56 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:90` |
| Claim | L57 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:91` |
| Claim | L58 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:92` |
| Claim | L59 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:93` |
| Claim | L60 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:83` |
| Claim | L61 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:84` |
| Claim | L62 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:85` |
| Claim | L63 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:87` |
| Claim | L64 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:103` |
| Claim | L65 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:104` |
| Claim | L66 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:105` |
| Claim | L67 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:106` |
| Claim | L68 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:107` |
| Claim | L69 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:108` |
| Claim | L70 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:109` |
| Claim | L71 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:110` |
| Claim | L72 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:111` |
| Claim | L73 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:112` |
| Claim | L74 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:113` |
| Claim | L75 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:114` |
| Claim | L76 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:115` |
| Claim | L77 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:116` |
| Claim | L78 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:118` |
| Claim | L79 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:131` |
| Claim | L80 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:132` |
| Claim | L81 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:133` |
| Claim | L82 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:136` |
| Claim | L83 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:118` |
| Claim | L84 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:119` |
| Claim | L85 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:120` |
| Claim | L86 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:121` |
| Claim | L87 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:122` |
| Claim | L88 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:123` |
| Claim | L89 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:124` |
| Claim | L90 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:352` |
| Claim | L91 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:353` |
| Claim | L92 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:354` |
| Claim | L93 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:355` |
| Claim | L94 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:235` |
| Claim | L95 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:127` |
| Claim | L96 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:357` |
| Claim | L97 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:358` |
| Claim | L98 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:359` |
| Claim | L99 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:360` |
| Claim | L100 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:236` |
| Claim | L101 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:128` |
| Claim | L102 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:362` |
| Claim | L103 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:363` |
| Claim | L104 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:237` |
| Claim | L105 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:129` |
| Claim | L106 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:365` |
| Claim | L107 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:366` |
| Claim | L108 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:238` |
| Claim | L109 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:130` |
| Claim | L110 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:368` |
| Claim | L111 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:369` |
| Claim | L112 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:248` |
| Claim | L113 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:371` |
| Claim | L114 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:372` |
| Claim | L115 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:249` |
| Claim | L116 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:374` |
| Claim | L117 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:375` |
| Claim | L118 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:250` |
| Claim | L119 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:151` |
| Claim | L120 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:152` |
| Claim | L121 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:153` |
| Claim | L122 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:155` |
| Claim | L123 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:156` |
| Claim | L124 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:159` |
| Claim | L125 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:160` |
| Claim | L126 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:161` |
| Claim | L127 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:162` |
| Claim | L128 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:165` |
| Claim | L129 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:166` |
| Claim | L130 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:167` |
| Claim | L131 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:168` |
| Claim | L132 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:169` |
| Claim | L133 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:172` |
| Claim | L134 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:173` |
| Claim | L135 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:174` |
| Claim | L136 (OK) | Verified in audit | The audit verified the point estimates. The anonymity edits replace environment aliases where applicable. | `sections/4_experiments.tex:184` |
| Claim | L137 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:185` |
| Claim | L138 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:186` |
| Claim | L139 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:187` |
| Claim | L140 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:188` |
| Claim | L141 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:197` |
| Claim | L142 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:198` |
| Claim | L143 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:199` |
| Claim | L144 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:200` |
| Claim | L145 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:201` |
| Claim | L146 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:202` |
| Claim | L147 (OK) | Verified in audit | The audit verified the point estimates. The anonymity edits replace environment aliases where applicable. | `sections/4_experiments.tex:204` |
| Claim | L148 (OK) | Verified in audit | The audit verified the point estimates. The anonymity edits replace environment aliases where applicable. | `sections/4_experiments.tex:205` |
| Claim | L149 (OK) | Verified in audit | The audit verified the point estimates. The anonymity edits replace environment aliases where applicable. | `sections/4_experiments.tex:206` |
| Claim | L150 (OK) | Verified in audit | The audit verified the point estimates. The anonymity edits replace environment aliases where applicable. | `sections/4_experiments.tex:207` |
| Claim | L151 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:325` |
| Claim | L152 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:326` |
| Claim | L153 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:327` |
| Claim | L154 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:328` |
| Claim | L155 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:329` |
| Claim | L156 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:330` |
| Claim | L157 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:331` |
| Claim | L158 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:213` |
| Claim | L159 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:214` |
| Claim | L160 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:215` |
| Claim | L161 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:216` |
| Claim | L162 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:217` |
| Claim | L163 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:219` |
| Claim | L164 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:220` |
| Claim | L165 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:221` |
| Claim | L166 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:222` |
| Claim | L167 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:223` |
| Claim | L168 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:225` |
| Claim | L169 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:226` |
| Claim | L170 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:227` |
| Claim | L171 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:228` |
| Claim | L172 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:229` |
| Claim | L173 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:230` |
| Claim | L174 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:37` |
| Claim | L175 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:294` |
| Claim | L176 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:38` |
| Claim | L177 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:295` |
| Claim | L178 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:39` |
| Claim | L179 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:296` |
| Claim | L180 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:40` |
| Claim | L181 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:297` |
| Claim | L182 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:60` |
| Claim | L183 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:274` |
| Claim | L184 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:299` |
| Claim | L185 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:57` |
| Claim | L186 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:275` |
| Claim | L187 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:301` |
| Claim | L188 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:58` |
| Claim | L189 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:276` |
| Claim | L190 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:302` |
| Claim | L191 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:59` |
| Claim | L192 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:277` |
| Claim | L193 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:303` |
| Claim | L194 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:65` |
| Claim | L195 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:279` |
| Claim | L196 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:304` |
| Claim | L197 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:64` |
| Claim | L198 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:280` |
| Claim | L199 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:63` |
| Claim | L200 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:281` |
| Claim | L201 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:300` |
| Claim | L202 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:273` |
| Claim | L203 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:193` |
| Claim | L204 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:43` |
| Claim | L205 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:194` |
| Claim | L206 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:44` |
| Claim | L207 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:195` |
| Claim | L208 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:196` |
| Claim | L209 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:45` |
| Claim | L210 (OK) | Verified in audit | The audit verified the point estimates. The anonymity edits replace environment aliases where applicable. | `sections/A_appendix.tex:197` |
| Claim | L211 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:46` |
| Claim | L212 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:156` |
| Claim | L213 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:157` |
| Claim | L214 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:158` |
| Claim | L215 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:159` |
| Claim | L216 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:160` |
| Claim | L217 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:162` |
| Claim | L218 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:163` |
| Claim | L219 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:164` |
| Claim | L220 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:166` |
| Claim | L221 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:167` |
| Claim | L222 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:168` |
| Claim | L223 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:246` |
| Claim | L224 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:247` |
| Claim | L225 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:248` |
| Claim | L226 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:249` |
| Claim | L227 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:251` |
| Claim | L228 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:252` |
| Claim | L229 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:253` |
| Claim | L230 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:254` |
| Claim | L231 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:256` |
| Claim | L232 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:257` |
| Claim | L233 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:395` |
| Claim | L234 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:396` |
| Claim | L235 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:397` |
| Claim | L236 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:398` |
| Claim | L237 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/0_abstract.tex:1` |
| Claim | L238 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/0_abstract.tex:1` |
| Claim | L239 (OK) | Verified in audit | The external performance cells were verified. Citation findings on BIOT and REVE refine the stated seed counts. | `sections/4_experiments.tex:78` |
| Claim | L240 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/1_introduction.tex:7` |
| Claim | L241 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/1_introduction.tex:4` |
| Claim | L242 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/0_abstract.tex:1` |
| Claim | L243 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/3_method.tex:44` |
| Claim | L244 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/3_method.tex:10` |
| Claim | L245 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/1_introduction.tex:10` |
| Claim | L246 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:53` |
| Claim | L247 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:54` |
| Claim | L248 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:55` |
| Claim | L249 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:56` |
| Claim | L250 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:57` |
| Claim | L251 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:58` |
| Claim | L252 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:9` |
| Claim | L253 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/1_introduction.tex:10` |
| Claim | L254 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:15` |
| Claim | L255 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:104` |
| Claim | L256 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:73` |
| Claim | L257 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:73` |
| Claim | L258 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:73` |
| Claim | L259 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:73` |
| Claim | L260 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/0_abstract.tex:1` |
| Claim | L261 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/0_abstract.tex:1` |
| Claim | L262 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:224` |
| Claim | L263 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:197` |
| Claim | L264 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/4_experiments.tex:19` |
| Claim | L265 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:236` |
| Claim | L266 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:288` |
| Claim | L267 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:313` |
| Claim | L268 (OK) | Verified in audit | The audit verified the point estimates. The anonymity edits replace environment aliases where applicable. | `sections/4_experiments.tex:215` |
| Claim | L269 (OK) | Verified in audit | The audit verified the underlying peak indices. Proof item 15 converts these to one-based epoch numbers. | `sections/A_appendix.tex:342` |
| Claim | L270 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:383` |
| Claim | L271 (OK) | Verified in audit | Section inclusion and absence of numeric efficacy claims were verified. The release presentation is covered by proof item 5. | `main.tex:62` |
| Claim | L272 (OK) | Verified in audit | The audit verified the reported evidence. No independent correction was requested for this group. | `sections/A_appendix.tex:93` |

## Source checks

| Quantity | Source and result |
|---|---|
| CBraMod TUAB AUROC | Ledger lines 1152, 1162, 1169 give 0.8638201974. |
| LaBraM-Base ISRUC κ | Ledger lines 814, 820, 824 give 0.7365531775. |
| CBraMod ISRUC κ | Ledger lines 779, 786, 794 give 0.7540164515. |
| REVE-Base TUAB AUROC | Ledger lines 1220, 1222, 1223 give 0.8944877060. |
| CfFT ISRUC weighted F1 | Ledger record `bb3b9758768984586dd5` gives 0.8197528827. |
| TUEV own-phase Δκ | `abd035fcc31537b9e622` minus `55ab79f81fa6a6377b3e` gives −0.1128425330. |
| BIOT IIIC shared seeds | `evidence/host-transfer-table-20261204.csv`, seeds 0 and 1 give 0.3830456730 measured and 0.3538050373 TFM. |
| TUEV seed-0 longer-window encoder | `experiments/audits/pac-window-5s-20261203.md`, rows 31–33 give 0.665/0.281/0.378. |
| Validation-only feature increments | `experiments/audits/feature-priors-step1-20261209.md`, rows 7–10 give −0.0069 on TUEV and +0.0567 on IIIC for the combined family. |
