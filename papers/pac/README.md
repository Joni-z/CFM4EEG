# CfFT and cross-frequency relationships

[Manuscript source](main.tex) · [references](references.bib) · [figure scripts](figures/src/) · [editable figure sources](figures/editable/)

This is the CVPR working draft of the PAC project. It describes the original CfFT tokenizer and the later standalone CFC measurement operator. Figures and tables reproduce the manuscript snapshot, including historical summaries whose uncertainty estimates have not all been verified against individual training runs. For reporting experimental measurements, use the [run records](../../experiments/README.md) and [matched studies](../../experiments/audits/README.md).

The figures directory contains the vector assets used by the draft and their sources. The three PowerPoint files cover the PAC illustration, the symbolic diagram and the architecture (slide 4 of the architecture deck). Compile the manuscript from this directory with `tectonic main.tex`.

[Earlier manuscript versions](../../docs/PROJECT_LAYOUT.md#historical-sources) remain available in Git history.

## Three-axis numbers still in the manuscript

This line uses the two-axis encoder, but the draft still cites 12 runs with the three-axis (band-mixer) encoder, including the CHB-MIT 0.727 in the abstract. [three-axis-numbers.csv](evidence/three-axis-numbers.csv) lists each run and where it appears. The records belong to the demodulation repository; the file is a citation snapshot from `1f1cc1d`, kept until the manuscript is revised. The TUEV 0.693 in the abstract is a two-axis run.
