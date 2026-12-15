# Couplet · ICML 2027 draft

*Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization*

[Manuscript](main.tex) · [Bibliography](references.bib) · [Release record](../icml2027-v6/PAPER_WRITING_REPORT.md) · [Evidence by claim](../icml2027-v6/analysis-report.md) · [New figures](../icml2027-v6/figure-catalog.md)

This is an anonymous preprint. The model called CfFT in the code and earlier experiments is Couplet. The paper uses its original two-axis encoder, with no additional morphology operators or pretraining. The current main file follows D-079 and the [updated interpretation of the supplementary analyses](../../docs/4-decisions.md#d086).

## What changed in v6

- [Whole-window probes](../../experiments/audits/v6-atlas.md) compare the same 96 spectral and 18 PAC summaries on six tasks. The periodic-discharge enrichment recurs on IIIC. The appendix separates the earlier TUEV 30-feature power comparison from this study.
- [Paired TUEV analyses](../../experiments/audits/v6-bridge.md) compare the same annotations across two independently trained rotation and identity pairs. The [sensitivity analysis](../../experiments/audits/v6-readout-sensitivity.md) keeps duplicate waveforms together. Token PAC readout improves in both pairs. The intervals on both classification changes span zero.
- [ISRUC and synthetic controls](../../experiments/audits/v6-sleep.md) delimit what the detection rules can establish. [Label-blind profiles](../../experiments/audits/v6-cluster.md) characterize the unassigned TUEV units and quantify dependence on the carrier feature and gate.
- The manuscript reports the full comparison context, including seed choice, other TUEV seeds, encoder readout and control architectures. The current preprint is 35 pages. The conclusion is on page 8. The appendix starts on page 12.

## Verification

[Methods review](../icml2027-v6/REVIEW.md) · [Number audit](../icml2027-v6/PAPER_CLAIM_AUDIT.md) · [Citation audit](../icml2027-v6/CITATION_AUDIT.md) · [Statistical notes](../icml2027-v6/stats-appendix.md)

The source uses the unmodified conference style files. All tabular values are in `main.tex`. The four new PDF figures are generated from checked-in aggregates. The [figure catalog](../icml2027-v6/figure-catalog.md) provides exact plotting versions. From the repository root, use the following commands.

```sh
python3 papers/icml2027/evidence/check_v6.py --skip-plots
python3 papers/icml2027/evidence/check_v6.py
python3 -m pytest -q tests/test_v6_*.py
cd papers/icml2027
tectonic main.tex
```

The first command uses only the Python standard library and repository files. The second also renders plots and uses the plotting environment above. Unit tests require NumPy, SciPy, scikit-learn and pytest. Private inputs are required for the separate raw-data and checkpoint replays in the study reports. The compiled paper is ignored by Git.

## Before submission

The authors must confirm author names, affiliations, contact details and the account of AI use. The source currently uses `preprint` and placeholder author metadata. Build a separate conference submission in the required anonymous mode and check the [official call](https://icml.cc/Conferences/2027/CallForPapers) before uploading. No submission has been made.

## Historical records

The [v5 snapshot](../icml2027-v5/PAPER_WRITING_REPORT.md), [earlier outline](PLAN.md) and [older claim map](evidence/claims.csv) preserve earlier stages. For current results start with the v6 reports above.

## Evidence

[Author-reported baselines](evidence/published-baselines.md) · [host transfer audit](evidence/host-transfer-audit-20261204.md) · [injection audit](evidence/injection-ablation-audit-20261204.md) · [logic-chain audit](evidence/logic-chain-audit-20261202.md) · [review of the CVPR draft](evidence/paper-review-20261202.md) · [two-axis CHB-MIT readout](../../experiments/audits/pac-readout-chbmit-twoaxis-20261204.md) · [TUEV readout](../../experiments/audits/pac-token-readout-twoaxis-20261113.json) · [5 s window](../../experiments/audits/pac-window-5s-20261203.md) · [AAC control](../../experiments/audits/cfft-aac-control-20261123.md) · [Erase](../../experiments/audits/cfc-erase-20261122.md) · [Closure](../../experiments/audits/cfc-pac-closure-20261122.md).

The first draft of 2026-12-02, which followed the CVPR manuscript in [../pac](../pac/README.md), and the position of 2026-12-06 (compact and competitive, readable PAC, task-dependent clinical effect, injection design study; see [PLAN.md](PLAN.md)) are in the history.
