# Couplet · ICML 2027 draft

*Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization*

[Manuscript](main.tex) · [Bibliography](references.bib) · [IIIC analysis](../../experiments/audits/iiic-shape/analysis-report.md) · [Numerical appendix](../../experiments/audits/iiic-shape/stats-appendix.md) · [Earlier evidence by claim](../icml2027-v6/analysis-report.md)

The anonymous v8.3 preprint asks what local phase alignment makes accessible to a linear probe and whether a six-class classifier uses the same distinction. Couplet is the two-axis model called CfFT in the code. It trains from scratch. This revision uses existing evidence under [D-086](../../docs/4-decisions.md#d086) and [D-087](../../docs/4-decisions.md#d087). The network, data, weights and training records are unchanged.

## Reading guide

The preprint has 38 pages. The main text ends on page 8. Start with Figure 1 on page 2, Equation 7 on page 5 and Section 6 on pages 7–8. Appendix C on pages 13–16 documents the exploratory IIIC validation comparisons.

| Question | Paper and data | Scope |
|---|---|---|
| What does a single patch contribute? | [Figure 1](figures/v8_couplet.pdf) links a real EEG excerpt to one rotated coordinate and compares PAC readout across models. [Figure 4](figures/v8_bands.pdf) shows the source bands and weights. [Figure 5](figures/v8_encoding.pdf) shows the coordinates and attention axes. | The high-MI spike/sharp wave and the median-ranked background window illustrate the calculation. Appendix B specifies the selection. |
| Which events have stronger coupling? | [Figure 3](figures/v8_classes.pdf) combines [classwise contrasts](../../experiments/audits/tuev-source-attribution-20261213.md) with [persistence](../../experiments/audits/tuev-mechanism-grid-20261214.md). | Rows in the first two panels count annotations. Persistence is conditional on the gate and counts channel–windows. |
| Where can a probe recover coupling? | [Figure 6](figures/v8_readout.pdf) combines [feature families](../../experiments/audits/feature-profile-tuev-20261213.md), [model stages](../../experiments/audits/cfc-stage-comparison-20261116.md) and [signal groups](../../experiments/audits/tuev-mechanism-grid-20261214.md). | The stage comparison uses one band pair and different training histories. The PAC family and signal groups use all 18 summaries. |
| How can phase affect linear access? | Equation 7 expands the score of a linear probe in the original waveform and envelope coordinates. [Figure 7](figures/v7_overview.pdf) compares signal, tokens and decisions on the [same IIIC labels](../../experiments/audits/iiic-shape/report.json). | Two independently trained seed-0 models used different hardware. The pre/post comparison holds the rotated network fixed. |
| Does the probe fitting sample matter? | [Figure 9](figures/v7_robustness.pdf) compares the original estimates with [2,000 paired refits](../../experiments/audits/iiic-shape/refit.json). | Fixed networks throughout. The reported refit points are medians across draws. |
| How do pairwise scores relate to six-class decisions? | [Figure 10](figures/v7_confusion.pdf) shows the full validation matrices. [Figure 11](figures/v7_decisions.pdf) uses [paired counts](../../experiments/audits/iiic-shape/switches.json). | The four focal labels cover 9,785 windows. The six-class decision covers 15,778. The per-window comparison is post hoc. |

Five redrawn figures anchor the main text. The paper contains 22 figures and 36 tables including the appendix. The authors can build the paper from one TeX file, the bibliography, the style files and the PDFs in `figures/`. No data processing runs during compilation.

The [Figure 1 layout](evidence/v8/lead.py) uses a 486 × 129 pt canvas with 7–9 pt STIX text. The functions `signal()`, `rotation()` and `readout()` draw independent parts of the figure. The first two share the archived example. The last compares the selected TUEV model and its matched no-rotation control from the [TUEV feature audit](../../experiments/audits/feature-profile-tuev-20261213.json). Across the paper, captions identify plots by their content or position.

## Which runs are shown

The paper shows one training run per comparison under [D-088](../../docs/4-decisions.md#d088). We chose this reporting rule after the experiments. We use the highest recorded validation score in each eligible pool. A paired intervention uses the seed of the measured reference. Fixed-checkpoint studies keep their original models. Resampling intervals condition on fitted models. Published baselines keep the authors' summary statistics.

- The [selection index](evidence/single-runs.csv) lists 87 local benchmark and control records with their selection metrics, recipes, seeds and candidate IDs. The [checker](evidence/single_runs.py) reads the ledger, the [split counts](evidence/main-table.csv) and the [host-transfer audit](evidence/host-transfer-table-20261204.csv). The separate 23-channel TUSZ cohort is ineligible. For EEGPT on TUAB the original three runs used two validation schedules.
- TUEV seed 2 has the highest validation κ (0.6387) of three. Mean clipped token PAC R² rises from 0.097 to 0.239. The middle of Figure 6 uses a separate fixed checkpoint and a single frequency pair. The complexity margin did not hold in every run in the original [feature profile](../../experiments/audits/feature-profile-tuev-20261213.md).
- The selected enriched CHB-MIT reference uses seed 0. The local REVE reproduction reaches κ 0.7188 on TUEV, above Couplet's 0.7134. The published REVE comparison uses the authors' reported mean.

## Earlier evidence retained from v6

- [Whole-window probes](../../experiments/audits/v6-atlas.md) compare the same 96 spectral and 18 PAC summaries on six tasks. The periodic-discharge enrichment recurs on IIIC. The appendix separates the earlier TUEV 30-feature power comparison from this study.
- [Paired TUEV analyses](../../experiments/audits/v6-bridge.md) compare the same annotations across two independently trained rotation and identity pairs. The [sensitivity analysis](../../experiments/audits/v6-readout-sensitivity.md) keeps duplicate waveforms together. Token PAC readout improves in both pairs. The intervals on both classification changes span zero.
- [ISRUC and synthetic controls](../../experiments/audits/v6-sleep.md) delimit what the detection rules can establish. [Label-blind profiles](../../experiments/audits/v6-cluster.md) characterize the unassigned TUEV units and quantify dependence on the carrier feature and gate.

## Verification

The [v8 plotting code](evidence/v8/) reads saved outputs. The [trace extractor](../../presentations/20261211-group-meeting/operator_trace.py) originally recorded the preprocessed signal, learned filters, local moments and content before and after rotation. The private NPZ and JSON remain outside the repository. The print artwork contains no embedded input files. The highest-magnitude input coordinate rotates by 47° in this example. Its angle comes from a weighted combination of projected phases across twelve bands. The −85° angle reported in Appendix B describes only the band pair shown at the left of Figure 1.

The current source retains all 55 bibliography keys from the [v6 citation review](../icml2027-v6/CITATION_AUDIT.md). For the earlier analyses see the [v6 audit](../icml2027-v6/PAPER_CLAIM_AUDIT.md) and [v6 plot environment](../icml2027-v6/figure-catalog.md). The [v7 checker](evidence/v7/check.py) verifies published aggregate receipts, the two new tables, selected text values, the paired decision counts and the five rendered figures. From the repository root run

```sh
python3 papers/icml2027/evidence/single_runs.py
python3 papers/icml2027/evidence/check_v6.py --skip-plots
python3 papers/icml2027/evidence/v7/check.py --skip-plots
python3 papers/icml2027/evidence/check_v6.py
python3 papers/icml2027/evidence/v7/check.py
python3 papers/icml2027/evidence/v8/check.py
cd papers/icml2027
tectonic main.tex
```

The first two commands use the Python standard library. The full v7 and v8 checks use Matplotlib 3.11.2 and NumPy 2.5.1. The full v6 check also needs pubfig 0.3.0. The v8 command rebuilds the public cohort plots and checks the class and feature tables. With local access to the archived trace, add `--trace /path/to/operator_trace.npz` and keep its JSON alongside it. This verifies both file digests, all 5,120 saved moments on the selected lead and the 64 displayed coordinate magnitudes. It also regenerates the three signal-dependent PDFs and compares all five PDFs byte for byte. Checks use stored aggregates and do not train models or refit probes. Git ignores the compiled paper.

## Before submission

The authors must confirm author names, affiliations, contact details and the account of AI use. The source currently uses `preprint` and placeholder author metadata. Build a separate conference submission in the required anonymous mode and check the [official call](https://icml.cc/Conferences/2027/CallForPapers) before uploading. No submission has been made.

## Historical records

The [v5 snapshot](../icml2027-v5/PAPER_WRITING_REPORT.md), [earlier outline](PLAN.md) and [older claim map](evidence/claims.csv) preserve earlier stages. See the [v6 release record](../icml2027-v6/PAPER_WRITING_REPORT.md) for the preceding manuscript.

## Evidence

[Author-reported baselines](evidence/published-baselines.md) · [host transfer audit](evidence/host-transfer-audit-20261204.md) · [injection audit](evidence/injection-ablation-audit-20261204.md) · [logic-chain audit](evidence/logic-chain-audit-20261202.md) · [review of the CVPR draft](evidence/paper-review-20261202.md) · [two-axis CHB-MIT readout](../../experiments/audits/pac-readout-chbmit-twoaxis-20261204.md) · [TUEV readout](../../experiments/audits/pac-token-readout-twoaxis-20261113.json) · [5 s window](../../experiments/audits/pac-window-5s-20261203.md) · [AAC control](../../experiments/audits/cfft-aac-control-20261123.md) · [Erase](../../experiments/audits/cfc-erase-20261122.md) · [Closure](../../experiments/audits/cfc-pac-closure-20261122.md).

The first draft of 2026-12-02, which followed the CVPR manuscript in [../pac](../pac/README.md), and the position of 2026-12-06 (compact and competitive, readable PAC, task-dependent clinical effect, injection design study; see [PLAN.md](PLAN.md)) are in the history.
