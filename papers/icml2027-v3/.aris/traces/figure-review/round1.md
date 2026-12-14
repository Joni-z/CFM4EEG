# Reviewer trace: figure review

- route: Agent tool, fresh subagent, model override `fable` (user-selected; Codex not used)
- reported model: claude-fable-5-2
- agent id: ad9f8edc7ef809ce2
- saved: 2026-12-14T18:34:54.803909Z
- executor model: claude-fable-5-2 (same family: provisional)

## Response (verbatim)

FLOAT REVIEW (CfFT skeleton, 9 main-body floats)

**Correctness**

Every number I checked matches its source; I found no mismatch.

- **Figure 5:** all 22 typed coordinates, labels and caption numbers match `coupling-selection-20261214.md`, and the four ledger records match (0.6706, 0.7022, 0.6736, 0.7134).
- **Table 3 and Figure 6:** parameter counts (32,896; 2,048; 34,944), T0 κ 0.6706 and BAcc 0.6245, and P1–P5 match `frozen-addon-plan-20261215.md`. The 34,944 also equals T2 minus T0 in the ledger.
- **Table 2:** all eight κ and Δκ values equal `tab:design-study`. The CfFT readout row equals `tab:app-tokenizer-readout`. That table does not contain the other three readout rows; I found them in `docs/3-experiments.md` card C1 (0.1539/0.0586/0.1126, 0.3323/0.2199/0.1920, 0.0576/0.0000/0.1493), and they match.
- **Figures 1 and 4** (spot-checked): every coordinate matches the source-attribution, mechanism-grid and feature-profile audits.

**CRITICAL**

None.

**MAJOR**

1. **Table 1 against Figure 5a.** Table 1 bolds κ 0.7134 as best on TUEV. Figure 5a shows the same recipe and seed giving 0.6706 and 0.6736 in two other environments, both below CSBrain, REVE and CBraMod. A reviewer will connect the two. Fix: state the three-environment range (0.671–0.713) in the Table 1 caption, and reconsider the bold.

2. **Table 2 has no uncertainty.** Figure 5 shows ±0.06 test-window intervals and a 0.043 same-recipe spread. Three of the six Δκ values (−0.0143, −0.0128, +0.0305) are smaller than that, under a "Phase Matters" heading. The bolded additive arm also beats the CfFT reference. Fix: add paired intervals if they exist; otherwise say in the caption which differences exceed the 0.043 spread (only magnitude-only and own-band do).

3. **Figure 5 does not explain the 5a/5b discrepancy.** The absolute intervals in 5a overlap heavily, while the paired T2 interval in 5b only just excludes zero (+0.001). Fix: add one caption sentence saying that paired resampling removes shared window variance, so 5b is the test and 5a is context, and that +0.032 is below the 0.043 environment spread in the top row.

4. **Figure 5b mixes metrics and directions on one axis.** It carries κ and PR-AUC together, and negative is good for "injection drop" but bad for "clean PR-AUC". The reference S0 and arm S2 are not defined in the caption. Fix: add "lower is better / higher is better" tags per row group, define S0 and S2, and state S2's result.

5. **Figure 2 is illegible inside the boxes.** The equations render at roughly 4 pt at 0.84 text width. Fix: remove the in-box equations (they are Eqs. 3–6) or enlarge to at least 6 pt.

**MINOR**

- **Table 3 caption:** "Log-odds columns" do not exist (there is one Scores column). "No test number of any arm" contradicts the T0 row; write "any add-on arm".
- **Table 3 predictions:** name the metric for P1–P5 (class-balanced paired log-odds) and the held / not-resolved rule.
- **Table 3 A-ctrl:** "coupling destroyed" overstates. The plan notes that a shift only rotates the moment for periodic rhythms. Use "envelopes time-shifted against phases", as Figure 6 already does.
- **Figure 6:** the caption says "Red arrows", but they are vermilion, and red means "pending" in Table 3 on the same page. Call them orange. Figure 6 and Table 3 are largely redundant; consider merging if space is tight.
- **Figure 5a:** the L40S and A100 circles (0.6706, 0.6736) are indistinguishable. The "0.6706" label sits against the separator and could be read as belonging to the top row. Fix: jitter the circles vertically or label them separately.
- **Figure 4:** seven rows with two seeds in 3.25 cm leave the y-labels touching and the seed pairs hard to attribute to rows. Raise the height to about 4.2 cm. The caption should also point to the encoder-peak reversal (appendix, around line 1898), where PAC ΔR² is negative.
- **Figure 1:** panel (a) row labels are cramped at 3 cm height. The Nested segment (0.1–0.2%) is invisible; a "<0.3%" annotation would help.
- **Figure 3:** the rainbow phase map is not colour-blind safe (a cyclic map such as twilight would be). The arrows in (d) are very small.
- **Table 2:** say that R² is clipped at 0 (it explains the 0.000). Blank A100 cells should be "–".

**What is fine**

- **Pending cells:** they are unambiguous. They are red, bracketed, say "pending", and the caption says no arm result exists. Nothing in Table 3 or Figure 6 implies results; Figure 6 is clearly a design schematic.
- **Figure 5 headline:** it already states one run per arm and that the intervals exclude training variance.
- **Palette and markers:** Okabe–Ito with distinct marker shapes in Figures 1, 4 and 5 is colour-blind safe.
- **Captions:** Figures 1, 3, 4 and 6 are self-contained and say what to notice.
- **Table 1 caption:** it discloses single-run versus multi-seed baselines.
- **Clipping:** I saw none on the rendered pages.

**Score: 7/10.** The numbers are clean and the pending state is handled honestly. The deductions are for the Table 1 / Figure 5a tension, the missing uncertainty in Table 2, the under-explained paired-versus-absolute intervals and mixed axis in Figure 5, and the unreadable text in Figure 2.
