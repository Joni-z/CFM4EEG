# CfFT and cross-frequency relationships

[Manuscript source](main.tex) · [references](references.bib) · [figure scripts](figures/src/) · [editable figure sources](figures/editable/)

This is the CVPR working draft of the PAC project. It describes the original CfFT tokenizer and the later standalone CFC measurement operator. Figures and tables reproduce the manuscript snapshot, including historical summaries whose uncertainty estimates have not all been verified against individual training runs. For reporting experimental measurements, use the [run records](../../experiments/README.md) and [matched studies](../../experiments/audits/README.md).

The figures directory contains the vector assets used by the draft and their sources. The three PowerPoint files cover the PAC illustration, the symbolic diagram and the architecture (slide 4 of the architecture deck). Compile the manuscript from this directory with `tectonic main.tex`.

[Earlier manuscript versions](../../docs/PROJECT_LAYOUT.md#historical-sources) remain available in Git history.

## Where the component and context numbers come from

Since 2026-12-02 the manuscript reports only two-axis runs in the component, measured–identity and relation-window results. [two-axis-numbers.csv](evidence/two-axis-numbers.csv) links each value to its ledger record.

[three-axis-numbers.csv](evidence/three-axis-numbers.csv) lists the 12 three-axis (band-mixer) runs the draft cited before, including the CHB-MIT 0.727 in the abstract. They were replaced, or removed where no two-axis run exists (the 5 s window and all CHB-MIT window results). Those records belong to the demodulation repository. `figures/cfft_window_sensitivity.pdf` and its data show the three-axis runs and are no longer used in the manuscript.

The TUEV benchmark table still uses the October 2026 rebuild (seed 0, κ 0.6932), not the main checkpoint (κ 0.7134) used in the talk.
