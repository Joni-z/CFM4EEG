# ICML 2027 draft: CfFT

[Manuscript](main.tex) · [sections](sections/) · [references](references.bib) · [outline and open items](PLAN.md) · [claim-to-source table](evidence/claims.csv)

Working draft for ICML 2027: abstract 14 January 2027, full paper 22 January 2027 (both 11:59 PM AOE), 8 pages for the main body, double-blind, with a required AI Disclosure Statement and Impact Statement ([call for papers](https://icml.cc/Conferences/2027/CallForPapers), read on 2026-12-02; check again before submitting). Style files are the official `icml2027.zip`, unmodified. Compile here with `tectonic main.tex`; the PDF is not tracked.

## Position of the paper (2026-12-06)

1. Compact and competitive: 1.2M parameters, no pretraining. On TUEV, TUAB and ISRUC the model is set beside the numbers the baseline authors report ([sources and protocol differences](evidence/published-baselines.md)). The CfFT row is a single run; the three TUEV seeds are in the appendix.
2. The measured rotation makes PAC readable from frozen tokens on TUEV and on CHB-MIT.
3. The clinical effect of the rotation depends on task and encoder ([rotation against no rotation](../../experiments/audits/identity-controls-20261203.md)).
4. A design study of how coupling is injected ([inventory](evidence/injection-ablation-audit-20261204.md)).

The local moment over 0.25 s is described as a local phase-amplitude statistic, not as an accurate PAC estimator. TUSZ, IIIC and enriched CHB-MIT are compared only inside our shared pipeline ([main-table.csv](evidence/main-table.csv), [comparability notes](evidence/comparability.md)).

## Open items

- Two cells of the injection table wait for Torch runs (TUEV seed 2: no rotation, and PAC as additive features).
- The AI Disclosure Statement is a placeholder (`\openpoint`).
- The reference list has not had a citation audit; the appendix has not been checked line by line.

## Evidence

[Author-reported baselines](evidence/published-baselines.md) · [host transfer audit](evidence/host-transfer-audit-20261204.md) · [injection audit](evidence/injection-ablation-audit-20261204.md) · [logic-chain audit](evidence/logic-chain-audit-20261202.md) · [review of the CVPR draft](evidence/paper-review-20261202.md) · [two-axis CHB-MIT readout](../../experiments/audits/pac-readout-chbmit-twoaxis-20261204.md) · [TUEV readout](../../experiments/audits/pac-token-readout-twoaxis-20261113.json) · [5 s window](../../experiments/audits/pac-window-5s-20261203.md) · [AAC control](../../experiments/audits/cfft-aac-control-20261123.md) · [Erase](../../experiments/audits/cfc-erase-20261122.md) · [Closure](../../experiments/audits/cfc-pac-closure-20261122.md).

The first draft of 2026-12-02, which followed the CVPR manuscript in [../pac](../pac/README.md), is in the history before this commit.
