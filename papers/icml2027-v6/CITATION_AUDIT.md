# V6 citation audit

**All 55 cited works resolve.** The five wording issues in the [v5 citation review](../icml2027-v5/CITATION_AUDIT.md) and the ISRUC source attribution have been addressed. The published SPaRCNet analysis code supports the IIIC label order. The final wording at line 1654 clearly credits prior work for the rationale and identifies the broadband alignment measure as a definition introduced in this study.

## Scope and inputs

| File | SHA-256 |
|---|---|
| [V6 manuscript](../icml2027/main.tex) | `492b0a4c12c2f7b01a4aedce40faece6fee2717a2deacd73d87da99667a3ca53` |
| [V6 bibliography](../icml2027/references.bib) | `898f488613f1a3d9d611b9e6ef5bad6f6344db30f58fcfc2bcde52e634238310` |
| [V5 manuscript](../icml2027-v5/main.tex) | `d9e4dcd8cf00d9edea5d1d629fb5b67548f193de70b0b69bc2dd7cf661713326` |

After TeX comments were excluded, 85 citation commands on 61 source lines contained 113 key occurrences. All 55 distinct keys matched unique bibliography entries. There were no missing, duplicate or unused entries. The bibliography is byte-identical to the [released v5 file](../icml2027-v5/references.bib). The earlier v5 review counted 56 entries before an unused record was removed.

All 55 titles matched public records. Crossref supplied 43 titles and publication years, and arXiv supplied eight titles. Four further titles were checked against [Vaswani et al.](https://arxiv.org/abs/1706.03762), [BIOT](https://proceedings.neurips.cc/paper_files/paper/2023/file/f6b30f3e2dd9cb53bbf2024402d02295-Paper-Conference.pdf), [Shoeb’s thesis](https://dspace.mit.edu/handle/1721.1/54669) and [AdamW](https://arxiv.org/abs/1711.05101). The [journal record for Aru et al.](https://pubmed.ncbi.nlm.nih.gov/25212583/) confirms 2015 despite an earlier preprint.

## Citation support

The context review covered all 16 citing lines added or reworded relative to v5. The line numbers refer to the v6 manuscript above. Additional lines identify related sources and protocol detail.

| Lines | Finding |
|---|---|
| 87–89 | [Kane et al.](https://doi.org/10.1016/j.cnp.2017.07.002) and [ACNS](https://doi.org/10.1097/WNP.0000000000000806) support the terminology. [Gerber et al.](https://doi.org/10.1371/journal.pone.0167351) show how waveform shape can produce coupling. Its predictive value for TUEV is a question for the present study. |
| 91, 108 | [Tang et al.](https://arxiv.org/html/2605.11410v2) probe three frozen backbones on five tasks. [DeeperBrain, Figure 6](https://arxiv.org/html/2601.06134v2) evaluates zero-shot predictions from 50% masked FACED inputs. The reported alpha correlation of 0.82 and weaker coupling correlation belong to that prediction task. The text distinguishes the methods. |
| 106 | [EEGPT](https://proceedings.neurips.cc/paper_files/paper/2024/file/4540d267eeec4e5dbd9dae9448f0b739-Paper-Conference.pdf) uses two training objectives. [CBraMod](https://arxiv.org/html/2412.07236v6) applies criss-cross attention to patch tokens. [SleepPACNet](https://doi.org/10.1038/s41598-026-48881-w) and [FAPEX](https://proceedings.neurips.cc/paper_files/paper/2025/hash/b7de1556bc4be01966c6bc56fb2da6e0-Abstract-Conference.html) support the sleep and seizure examples. |
| 110, 392 | The separate claims about smoothed bispectra, EEG bispectral analysis and phase harmonics match [Kovach et al.](https://arxiv.org/abs/1705.10435), [Sigl and Chamoun](https://pubmed.ncbi.nlm.nih.gov/7836975/) and [Mallat et al.](https://academic.oup.com/imaiai/article-abstract/9/3/721/5612732), respectively. [Van Driel et al.](https://pubmed.ncbi.nlm.nih.gov/26231622/) motivate subtractive correction for phase clustering. |
| 118, 1607 | [Tort et al.](https://doi.org/10.1152/jn.00106.2010) define the modulation index. [Tang et al., Eq. 35](https://arxiv.org/html/2605.11410v2) supply the three selected band pairs. |
| 437 | [Vaswani et al., §3.1](https://arxiv.org/html/1706.03762v7) support the Transformer architecture. Pre-layer normalization is an implementation choice in this study. |
| 547, 552, 2482 | The study adapts 63 descriptors from [Tang et al.](https://arxiv.org/html/2605.11410v2). The six summaries per descriptor, 18 PAC targets and clipping each summary’s test R² at zero before averaging agree with the [readout preregistration](../../experiments/audits/feature-profile-preregistration-20261213.md). |
| 704, 832, 855 | [CBraMod, Table 7](https://arxiv.org/html/2412.07236v6) supplies ISRUC κ and weighted F1 for BIOT (0.7192, 0.7790) and LaBraM-Base (0.7231, 0.7810). Both captions credit CBraMod and identify the single Couplet runs displayed. |
| 1654 | [Canolty et al.](https://doi.org/10.1126/science.1128115) motivate mean-vector coupling. [Kovach et al.](https://arxiv.org/abs/1705.10435) and [Aru et al.](https://doi.org/10.1016/j.conb.2014.08.002) motivate examining transient and nonstationary sources of coupling. The study defines the seven-band weighted phase sum, persistence measure and cutoffs in its [study protocol](../../experiments/audits/mechanism-grid-plan-20261214.md#L17-L27). Harmonicity is explicitly described as an adaptation of ideas from [Dellavale et al.](https://doi.org/10.1016/j.clinph.2020.04.160) and [Giehl et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC7896041/). |
| 2655 | The [SPaRCNet human-label code](https://github.com/bdsp-core/IIIC-SPaRCNet/blob/d374d5137fe30e595d686ecc1b584a2e551f1aa0/code_for_figures/Figure3_UMAPs.m#L10-L31) and [consensus counts](https://github.com/bdsp-core/IIIC-SPaRCNet/blob/d374d5137fe30e595d686ecc1b584a2e551f1aa0/code_for_figures/Table1_Splits.m#L13-L25) support the zero-based order Other, SZ, LPD, GPD, LRDA, GRDA. The [public release](https://www.bdsp.io/content/bdsp-sparcnet/1.1/) gives no column dictionary. An [independent NumPy loader](https://github.com/sunlabuiuc/PyHealth/blob/edb3ceb209326d3e02336f1af30ce7b5ba46d6f6/pyhealth/datasets/iiic.py#L50-L65) corroborates that order. The [IIIC audit](../../experiments/audits/v6-iiic.md) traces deduplication, tie removal and grouping columns 2 and 3 against column 0. |

## AI disclosure and limits

[Lines 741–744](../icml2027/main.tex#L741-L744) place the AI Disclosure Statement immediately before the references. It describes substantive research and writing tasks, verification methods, the role of recorded EEG inputs and labels, and author responsibility. Its placement and coverage are consistent with the [ICML 2027 author policy](https://icml.cc/Conferences/2027/UseOfGenerativeAIByAuthors) and [call for papers](https://icml.cc/Conferences/2027/CallForPapers). Authors remain responsible for verifying the work and confirming that the disclosure accurately describes their use of AI.

This audit checked references and attribution. Some source checks relied on abstracts or publication records. It did not independently repeat the experiments, certify author review, or verify every bibliographic field and every numerical result in unchanged text.
