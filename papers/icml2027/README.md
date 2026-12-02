# ICML 2027 draft: CfFT

[Manuscript source](main.tex) · [references](references.bib)

This is the working draft for ICML 2027: abstract 14 January 2027, full paper 22 January 2027 (both 11:59 PM AOE), 8 pages for the main body, double-blind, with a required AI Disclosure Statement and Impact Statement ([call for papers](https://icml.cc/Conferences/2027/CallForPapers), read on 2026-12-02; check again before submitting). Style files are the official `icml2027.zip`, unmodified.

It starts from the [CVPR draft](../pac/README.md), which is kept as it was, and follows the argument measure, represent, use. Figures are read from `../pac/figures/`. Compile here with `tectonic main.tex`.

Yellow boxes (`\openpoint`) mark open decisions. The first one matters most: the method section describes the CFC-operator tokenizer, while the results come from the original local-moment tokenizer. Remove every box before submission.

The clinical table is generated: [main-table.csv](evidence/main-table.csv) (87 cells with record IDs, all recomputed from the ledger), [comparability notes](evidence/comparability.md), `evidence/build_main_table.py` and `evidence/make_tex_table.py`. [Logic-chain audit](evidence/logic-chain-audit-20261202.md) by an independent reviewer, 2026-12-02. [Review of the earlier CVPR draft](evidence/paper-review-20261202.md): 239 of 241 table cells match, and the corrections are applied here, not in `../pac`.

Number sources: [two-axis runs](../pac/evidence/two-axis-numbers.csv), [token readout](../../experiments/audits/pac-token-readout-twoaxis-20261113.json), [local moment](../../experiments/audits/pac-measurement/analysis-report.md), [power, PAC and AAC](../../experiments/audits/pac-power-increment-20261123.md), [AAC control and strongest baselines](../../experiments/audits/cfft-aac-control-20261123.md), [Erase](../../experiments/audits/cfc-erase-20261122.md), [Closure](../../experiments/audits/cfc-pac-closure-20261122.md).
