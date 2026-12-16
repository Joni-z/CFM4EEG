# Couplet · ICML 2027 draft

*Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization*

[Manuscript](main.tex) · [Bibliography](references.bib) · [IIIC analysis](../../experiments/audits/iiic-shape/analysis-report.md) · [Numerical appendix](../../experiments/audits/iiic-shape/stats-appendix.md) · [Earlier evidence by claim](../icml2027-v6/analysis-report.md)

The anonymous v7 preprint asks what local phase alignment makes accessible to a linear probe and whether a six-class classifier uses the same distinction. Couplet is the two-axis model called CfFT in the code. It trains from scratch. This revision uses existing evidence under [D-086](../../docs/4-decisions.md#d086) and [D-087](../../docs/4-decisions.md#d087). The network, data, weights and training records are unchanged.

## Reading guide

The preprint has 38 pages. The main text ends on page 8. Start with Figure 1 on page 2, Equation 7 on page 5 and Section 6 on pages 7–8. Appendix C on pages 13–16 documents the exploratory IIIC validation comparisons.

| Question | Paper and data | Scope |
|---|---|---|
| Which events have stronger coupling? | [Figure 3](figures/v7_sources.pdf) combines [classwise contrasts](../../experiments/audits/tuev-source-attribution-20261213.md) with [persistence](../../experiments/audits/tuev-mechanism-grid-20261214.md). | Rows in the first two panels count annotations. Persistence is conditional on the gate and counts channel–windows. |
| How can phase affect linear access? | Equation 7 expands the score of a linear probe in the original waveform and envelope coordinates. [Figure 1](figures/v7_overview.pdf) compares signal, tokens and decisions on the [same IIIC labels](../../experiments/audits/iiic-shape/report.json). | Two independently trained seed-0 models used different hardware. The pre/post comparison holds the rotated network fixed. |
| Does the probe fitting sample matter? | [Figure 10](figures/v7_robustness.pdf) compares the original estimates with [2,000 paired refits](../../experiments/audits/iiic-shape/refit.json). | Fixed networks throughout. The reported refit points are medians across draws. |
| How do pairwise scores relate to six-class decisions? | [Figure 11](figures/v7_confusion.pdf) shows the full validation matrices. [Figure 12](figures/v7_decisions.pdf) uses [paired counts](../../experiments/audits/iiic-shape/switches.json). | The four focal labels cover 9,785 windows. The six-class decision covers 15,778. The per-window comparison is post hoc. |

Five new vector plots replace one earlier chart and add four figures. The paper contains 21 figures and 38 tables including the appendix. The authors can build the paper from one TeX file, the bibliography, the style files and the PDFs in `figures/`. No data processing runs during compilation.

## Earlier evidence retained from v6

- [Whole-window probes](../../experiments/audits/v6-atlas.md) compare the same 96 spectral and 18 PAC summaries on six tasks. The periodic-discharge enrichment recurs on IIIC. The appendix separates the earlier TUEV 30-feature power comparison from this study.
- [Paired TUEV analyses](../../experiments/audits/v6-bridge.md) compare the same annotations across two independently trained rotation and identity pairs. The [sensitivity analysis](../../experiments/audits/v6-readout-sensitivity.md) keeps duplicate waveforms together. Token PAC readout improves in both pairs. The intervals on both classification changes span zero.
- [ISRUC and synthetic controls](../../experiments/audits/v6-sleep.md) delimit what the detection rules can establish. [Label-blind profiles](../../experiments/audits/v6-cluster.md) characterize the unassigned TUEV units and quantify dependence on the carrier feature and gate.

## Verification

The current source retains all 55 bibliography keys from the [v6 citation review](../icml2027-v6/CITATION_AUDIT.md). For the earlier analyses see the [v6 audit](../icml2027-v6/PAPER_CLAIM_AUDIT.md) and [v6 plot environment](../icml2027-v6/figure-catalog.md). The [v7 checker](evidence/v7/check.py) verifies published aggregate receipts, the two new tables, selected text values, the paired decision counts and the five rendered figures. From the repository root run

```sh
python3 papers/icml2027/evidence/check_v6.py --skip-plots
python3 papers/icml2027/evidence/v7/check.py --skip-plots
python3 papers/icml2027/evidence/check_v6.py
python3 papers/icml2027/evidence/v7/check.py
cd papers/icml2027
tectonic main.tex
```

The first two commands use the Python standard library. The full v7 check uses Matplotlib 3.11.2 and NumPy 2.5.1. The full v6 check also needs pubfig 0.3.0. Each plot has its own [script](evidence/v7/), for example `python3 papers/icml2027/evidence/v7/overview.py --out /tmp/couplet-plots` from the repository root. Checks use stored aggregates and do not train models or refit probes. Git ignores the compiled paper.

## Before submission

The authors must confirm author names, affiliations, contact details and the account of AI use. The source currently uses `preprint` and placeholder author metadata. Build a separate conference submission in the required anonymous mode and check the [official call](https://icml.cc/Conferences/2027/CallForPapers) before uploading. No submission has been made.

## Historical records

The [v5 snapshot](../icml2027-v5/PAPER_WRITING_REPORT.md), [earlier outline](PLAN.md) and [older claim map](evidence/claims.csv) preserve earlier stages. See the [v6 release record](../icml2027-v6/PAPER_WRITING_REPORT.md) for the preceding manuscript.

## Evidence

[Author-reported baselines](evidence/published-baselines.md) · [host transfer audit](evidence/host-transfer-audit-20261204.md) · [injection audit](evidence/injection-ablation-audit-20261204.md) · [logic-chain audit](evidence/logic-chain-audit-20261202.md) · [review of the CVPR draft](evidence/paper-review-20261202.md) · [two-axis CHB-MIT readout](../../experiments/audits/pac-readout-chbmit-twoaxis-20261204.md) · [TUEV readout](../../experiments/audits/pac-token-readout-twoaxis-20261113.json) · [5 s window](../../experiments/audits/pac-window-5s-20261203.md) · [AAC control](../../experiments/audits/cfft-aac-control-20261123.md) · [Erase](../../experiments/audits/cfc-erase-20261122.md) · [Closure](../../experiments/audits/cfc-pac-closure-20261122.md).

The first draft of 2026-12-02, which followed the CVPR manuscript in [../pac](../pac/README.md), and the position of 2026-12-06 (compact and competitive, readable PAC, task-dependent clinical effect, injection design study; see [PLAN.md](PLAN.md)) are in the history.
