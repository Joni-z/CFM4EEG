# New figures in Couplet v6

| Manuscript | PDF and question | Read the marks | Scope and evidence |
|---|---|---|---|
| Figure 1, p. 3 | [What does whole-window PAC add?](../icml2027/figures/v6_atlas.pdf) | Left, test difference over spectral features. Right, ratio of label-specific median MI to the named reference. Lines are 95% block intervals. | Read each metric within its task. The asterisk identifies the two-subject enriched CHB-MIT split. [Atlas](../../experiments/audits/v6-atlas.md) |
| Figure 7, p. 7 | [Which discharges benefit from rotation?](../icml2027/figures/v6_bridge.pdf) | Panel a shows persistence median and IQR. Panels b–c show normalized error reduction and recall difference with 95% intervals. Panel d gives slopes with 98.75% intervals. | Same gated annotations, two model pairs. Each adjusted interval spans zero. [Paired analysis](../../experiments/audits/v6-bridge.md) |
| Figure 16, p. 33 | [Where do unassigned measurements fall?](../icml2027/figures/v6_profiles.pdf) | Means in original feature units and share in B or C. Circles give duplicate-weighted shares with 95% waveform intervals. Squares give annotation shares. | The profiles summarize the selected features. Gate and feature choices affect the partition. [Clustering](../../experiments/audits/v6-cluster.md) |
| Figure 17, p. 34 | [How does detection depend on modulation density?](../icml2027/figures/v6_sleep.pdf) | Left, unconditional synthetic detection and Wilson intervals. Right, subject-averaged stage rates and subject-bootstrap intervals. Counts pool subjects. | The 30 s rule often misses sparse examples. Rates measure candidates. [Sleep](../../experiments/audits/v6-sleep.md) |

The [figure generator](../icml2027/evidence/make_v6_figures.py) reads only aggregate JSON. The [audit program](../icml2027/evidence/check_v6.py) checks plotted positions, intervals, source receipts and table fields. Run from the repository root with Matplotlib 3.11.2, NumPy 2.5.1 and pubfig 0.3.0. For the font-subset fallback the checker uses Poppler tools pdftoppm and pdftotext.

```sh
out=$(mktemp -d)
python3 papers/icml2027/evidence/make_v6_figures.py --out "$out"
python3 papers/icml2027/evidence/check_v6.py
```
