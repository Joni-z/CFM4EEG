# Figure and table review, round 1

Paper: `papers/icml2027-v4/main.pdf` (main body pages 1-8), source `main.tex`.
Method: pages 1-8 rendered with `pdftoppm` at 110 dpi and each float re-cropped at 220-300 dpi; `figures/couplet_architecture.pdf` and `figures/couplet_operator_trace.pdf` rendered and text-extracted separately. Numbers in the pgfplots code were compared by hand with captions and body text. Red `[pending: ...]` cells were ignored as instructed.

**Score: 6.5 / 10.** The data plots are numerically consistent with the text and use a colour-blind-safe palette. The score is held down by an architecture figure whose formulas print at 2-3 pt, a main results table that sits alone on page 8 with ambiguous column grouping, and two figures whose headline statement (0.1% nested; b and c share a spectrum) cannot be seen in the figure itself.

## Checks that passed

- "CfFT" appears nowhere: not in `main.tex`, not in the text of pages 1-30 of `main.pdf`, not in the extracted text or the rendered image of either included PDF.
- Every main-body float is referenced in the text, and each is placed on the page of its first reference or the next one, except Table 3 (fix 2).
- Fig. 1 plot coordinates match caption and Section 3.2: 4.37 [3.25, 5.49], 1.89 [1.71, 2.08], 1.20 [1.10, 1.67], 1.15 [1.09, 1.22], 0.98 [0.89, 1.14]; stacked shares 0.2/6.5/9.9/83.5, 0/0/79.6/20.4, 0/0/32.6/67.4, 0.1/4.9/25.5/69.5.
- Fig. 2 code matches the caption: 12 harmonics of 2 Hz, amplitudes 1/sqrt(k), fast band = harmonics 8-12 (16-24 Hz), phases in (c) equal -pi k^2/5 mod 360 for all twelve k, slow band in (c) shifted by -36 degrees.
- Fig. 4 coordinates match the caption and Section 7.1: PAC +0.156 [0.053, 0.242] and +0.142 [0.083, 0.190]; Complexity seed 0 +0.043 [-0.024, 0.219]; H2 holds in 9 of 10 tests.
- Table 1 delta-kappa values agree with the kappa column (to the stated unrounded precision); Table 3 bold marks the column maximum everywhere; Table 2 core row (0.7134 / 0.467 / 0.658) matches Table 3 and Section 7.3.

## Problems and fixes

### Fig. 3 (architecture, `figures/couplet_architecture.pdf`)

1. **Formula text is illegible at print size.** The PDF is 766 pt wide and is included at `0.78\textwidth` (about 380 pt), a scale of 0.50. Box titles print at about 4 pt, sub-lines at about 3 pt and the formula lines at about 2 pt. Fix: include at `width=\textwidth` and regenerate the figure with either (a) the formula lines removed (they repeat Eqs. 1-6; keep title plus one short line per box), or (b) all text at 10 pt or more in native units so nothing prints below 6 pt.
2. The dotted arrow from "Full-Record FFT Hilbert" to "Paired Content Projections" is not explained. Fix: add to the caption "(dotted: envelope path; solid: waveform and phase paths)" or make it solid.

### Table 3 (`tab:published`)

3. **Placement.** The table floats alone to page 8, vertically centred on an otherwise empty page, while its first reference is in Section 7.3 on page 7 and the right column of page 7 is half empty. Fix: move the `table*` block up in the source to just before `\section{Insights for Foundation Models}` (or before Section 7.2) so it lands at the top of page 7.
4. **Column grouping is ambiguous.** The cited group headers are wider than their columns, so LaTeX pushes the surplus into the last column of each span: TUEV wF1 prints next to TUAB BAcc, TUAB AUROC next to ISRUC BAcc. Fix: remove the `\citep` from the three `\multicolumn` headers and cite the datasets in the caption ("TUEV and TUAB (Obeid & Picone, 2016), ISRUC (Khalighi et al., 2016)"); if gaps remain uneven, replace `@{\extracolsep{\fill}}` with a fixed `\tabcolsep` and add `\hspace{6pt}` between groups.
5. Caption does not define bold. Fix: add "Bold: best per column."

### Fig. 1 (`new:fig:origins`)

6. **The headline number is not visible.** Nested (0.1%, 0.2% pathological) is narrower than the bar outline, so the teal legend entry has no visible bar, and the two Waveform segments (6.5, 4.9) are unlabelled. Fix: in `after end axis/.code` add
   a callout: `\draw[oiTeal, line width=0.4pt] (axis cs:0.1,4.35) -- (axis cs:6,4.75) node[font=\tiny, anchor=west, text=oiTeal!70!black] {Nested 0.2};` and the same at row 1 with "0.1" (set `clip=false`, `ymax=4.9`). Add `\node[font=\tiny] at (axis cs:3.5,4) {6.5};` and `\node[font=\tiny] at (axis cs:2.6,1) {4.9};`.
7. Panel (b) parentheses are unit counts, but the caption only explains parentheses for (a) as window counts. Fix: in the (b) sentence add "(coupled-unit counts in parentheses)".
8. Caption wording "above the 90th-percentile gate (53.6% of MI lies below)" reads as a contradiction. Fix: "above the training-set 90th-percentile gate (53.6% of test-set MI values lie below it)", if that is the meaning.
9. Panel (a) legend box overlaps the dotted pathological/non-brain separator, which shows through the 0.92 opacity. Fix: `fill opacity=1, text opacity=1`, or drop the legend and colour the y tick labels instead.

### Fig. 2 (`fig:nesting-morphology`, the illustration)

Panel titles are readable and do not collide. The three lower-row curves are distinguishable (blue slow band, thinner vermilion fast band, grey dashed envelope) in colour and in greyscale because their frequencies differ. "a and b share a coupling signature" is visible at a glance: in both, the dashed envelope peaks on the blue crest. "b and c share a power spectrum" is not visible; it is stated only in the caption.

10. **Make the two pairings visible.** Fix (small): add two brackets under the titles using the group anchors, for example
    `\draw[decorate, decoration={brace, amplitude=3pt}] (group c1r1.north west) ++(0,14pt) -- node[above=3pt, font=\scriptsize] {same PAC signature} ($(group c2r1.north east)+(0,14pt)$);` and a second brace below the lower row from `group c2r2.south west` to `group c3r2.south east` labelled "same power spectrum" (move `xlabel` to the middle panel only to make room). Alternative: add a third row of amplitude-spectrum stems (`ycomb`, 12 stems at 2-24 Hz, identical in b and c; two stems in a).
11. The top rows of (b) and (c) use different y ranges (`ymax=5.9` vs `4.25`), so (c) looks as large as the spike train and "the spike disappears" is understated. Fix: give (c) the same `ymin=-2.6, ymax=5.9` as (b).
12. Spikes at t = 0 and 1.5 s sit on the axis lines and are cut in half; only two whole spikes are seen. Fix: shift time by a quarter period in all six panels (replace `x` by `(x-0.25)` inside every expression, or plot `domain=-0.25:1.25` with relabelled ticks), giving three whole spikes at 0.25, 0.75, 1.25 s.
13. No legend; the reader must map "vermilion" from the caption. Fix: direct labels in the lower panel (a): `\node[font=\tiny, text=oiBlue] at (axis cs:0.25,-0.95) {slow};`, `\node[font=\tiny, text=oiVermilion] ... {fast};`, `\node[font=\tiny, text=oiGray] ... {envelope};`.
14. Caption says "Analytic signals (top)", but the top row is the real signal. Fix: "Signals (top) with their slow band (blue), fast band (vermilion) and fast-band envelope (grey dashed) below."

### Fig. 4 (`new:fig:profile`)

15. Seven rows with two bars each in `height=3.25cm`: y tick labels touch one another. Fix: `height=3.9cm` (or `yticklabel style={font=\tiny}`).
16. The shaded H2 zone and dashed -0.02 line span the PAC and AAC rows, so the exploratory AAC seed-0 interval (lower bound -0.036) looks like an H2 failure. Fix: end both at the separator: `\fill ... (axis cs:-0.055,0.4) rectangle (axis cs:-0.02,5.5);` and `\draw ... (axis cs:-0.02,0.4) -- (axis cs:-0.02,5.5);`.
17. Caption "Complexity CI -0.024" is unclear. Fix: "(Complexity lower bound -0.024)". Also add "Shaded: below the H2 margin."

### Table 1 (`tab:phase`)

18. Section 5, item 1, gives the PAC-vs-AAC difference as "delta-kappa = -0.0315; paired 95% interval [0.0235, 0.0393]": the sign of the interval contradicts the table entry. Fix: state it as PAC minus AAC "+0.0315 [0.0235, 0.0393]", or write the interval as [-0.0393, -0.0235].
19. Bold is used for the block maximum (Additive coefficients 0.7041 in the A100 block) without definition. Fix: add "Bold: best per block." to the caption.

### Table 2 (`tab:morph-ops`)

20. The verification paragraph says the operators are compared "with GPED/PLED recall ... (Table 2 and Appendix C)", but Table 2 has no recall column. Fix: either add GPED and PLED recall columns for TUEV, or change the sentence to "(Table 2; GPED/PLED recall in Appendix C)".

## Priority

Fixes 1, 3, 4, 6, 10 change what a reader can see; do these first. Fixes 11, 12, 16, 18, 20 remove misleading or inconsistent details. The rest are wording.
