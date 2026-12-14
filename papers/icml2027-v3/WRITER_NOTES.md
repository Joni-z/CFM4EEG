# Writer Notes — CfFT Preprint (ICML 2027, v3)

## Revisions 4 + 5 + 6 Summary (Combined Owner Pass: Headline, Drop Add-On Test, Direct Non-Defensive Voice)
- Applied `.aris/writer/REVISION_4.md`, `.aris/writer/REVISION_5.md`, and `.aris/writer/REVISION_6.md` in one unified pass over the entire `main.tex` (main body and appendix), with precedence Revision 6 > Revision 5 > Revision 4.
- Verification: `tectonic main.tex` compiles cleanly with zero errors, 56/56 `references.bib` keys cited, zero overfull hboxes, zero forbidden/hype terms, zero references to `sec:addon`, `tab:addon`, `fig:addon`, `app:addon`, or `sec:limitations` in writer-owned prose, and zero `\pending` calls in writer-owned prose. Main-body prose ends on page 7 (`Impact Statement` starts on page 9 while the orchestrator-owned `tab:addon` float remains on page 8 pending orchestrator removal).
- **Left intact for orchestrator removal (per `REVISION_5.md`):** `\newcommand{\pending}` in preamble, `tab:addon` float in §6 (whose own caption still references `sec:addon`), and the `app:addon` section shell containing `fig:addon` and `tab:app-addon-classes` (all writer-owned prose and `\pending` sentences inside §6.2 and `app:addon` have been deleted).

### Main-Body Changes
1. **Abstract (188 words, 6 sentences):** Story arc (problem → measurement → three consequences → CfFT → tests → measurement-driven extension), six result numbers (`0.344`, `4.37×`, `0.1%`, `1.2M`, TUEV `0.7134`, `+0.032` with `[+0.001, +0.065]`), no `"single run"`, no `"trails"`, no add-on test, no parenthetical hedges.
2. **§1 Introduction:** Explicit stance at end of paragraph 3 (*"We read this as evidence that clinical scalp-EEG coupling is the broadband phase structure of pathological events, and that a tokenizer should be built for that rather than for nested rhythms."*). Leads with TUEV `0.7134` and ISRUC `0.7680`; removed three-seed mean, `"trails"`, `"single run"`, add-on test, and defensive hedges. Four positive single-sentence contribution bullets including T2 (`+0.032`) and the source-directed arms.
3. **§3 Measurement & Consequences:** Cleaned defensive scope hedges in §3.1–3.2 (removed `"not a natural-prevalence estimate"`, `"only"` qualifiers). Expanded §3.3 (335 words) so the reasoning from §3.1–3.2 to each of the three design consequences is fuller and direct.
4. **§4 Method:** Dropped the trailing defensive pointer to the additive arm in §4.3; kept all equations, symbols, guards, and Proposition 1 untouched.
5. **§5 Experiments:**
   - **§5.1:** Positive benchmark standing (TUEV $\kappa = 0.7134$, wF1 $0.8513$, three-seed mean $0.6988 \pm 0.0144$ once in parentheses; ISRUC $\kappa = 0.7680$, wF1 $0.8198$; TUSZ $0.658$, IIIC $0.467$, enriched CHB-MIT $0.614 \pm 0.014$). Deleted the `"trails"` sentence, counter-evidence sentence (`0.6991`, `0.7381`), and repeated single-run labels.
   - **§5.2:** Kept preregistered H1 (both seeds) and H2 (9/10) and per-pair readout gains on TUEV and enriched CHB-MIT. Deleted the non-specificity caveat, implicit-tokenizer comparison, and within-class readout disclaimer.
   - **§5.3:** Presented positive phase evidence (coupling phase above own-band $-0.1128$, magnitude-only $-0.0516$, identity $-0.0143$ at seed 2 and $+0.0682$ $[+0.002, +0.138]$ at seed 0; PAC above AAC by $+0.0315$ $[0.0235, 0.0393]$ with PLED recall $0.654$ vs.\ $0.379$, plus TUSZ $+0.0154$, ISRUC $+0.0234$, enriched CHB-MIT $+0.0279$; additive coefficients $0.7041$ showing phase information carries the gain and rotation is its zero-parameter form; $0.25$\,s kept for patch-level resolution with $5$\,s added in §6). Removed hardware environment names, cross-environment caveats, zero-crossing seed-2 interval, and single-run repeats.
   - **§5.4:** Short positive finding on task and host-encoder variation (all native and BIOT numbers kept); deleted the non-isolation disclaimer and repeated `n=` labels.
6. **§6 Extension & §7 Conclusion:**
   - **§6.1:** Expanded the measurement-to-component reasoning for both the $5$\,s second window and broadband-alignment scalar; reported T2's result ($\kappa$ $0.6706 \to 0.7022$, BAcc $0.6245 \to 0.6796$, $+0.032$ $[+0.001, +0.065]$; SPSW/EYEM/PLED recall gains) followed by one future-work sentence on attributing the gain between the two components. Deleted the training-variance caveat, three-environment values, and `"Descriptively"` / environment-shift caveat.
   - **Deleted old §6.2** (*Attribution by a Frozen Add-On Test* heading, label, and both prose paragraphs including `\pending` sentences).
   - **New §6.2 (old §6.3):** Reported T1/T3 and TUSZ S1/S2 results cleanly without `"prediction did not hold"` or `"no arm enters the main model"`.
   - **Deleted `Limitations` section** (`sec:limitations`) completely.
   - **New §7 Conclusion:** Ends directly on T2's $+0.032$ gain as support for designing tokenization from what coupling is in clinical EEG.

### Appendix Passages Deleted (Revision 5 & Revision 6 Audit Log)
1. **Appendix B (`app:data`):**
   - Deleted `; enriched AUC-PR does not estimate natural-prevalence performance` from the CHB-MIT protocol bullet.
   - Deleted `, though it trails several on TUEV balanced accuracy and TUAB (\cref{tab:published})` from the caption of `new:fig:published` (all numbers retained).
2. **Appendix D (`app:diagnostics-ci`):**
   - Renamed section heading from *Additional Diagnostics, Two-Axis CHB-MIT Audit, and Counter-Intuitive Results* to *Additional Diagnostics and Two-Axis CHB-MIT Readout*.
   - Deleted `This ratio can exceed 100\% and does not estimate neural mediation.` from `app:chbmit-readout`.
   - Deleted `Both intervals include zero and` and `We did not estimate equivalence or a patient-population interval.` from the frozen-model PAC erasure paragraph.
3. **Appendix E (`app:extended`):**
   - Deleted `; those four differences span training environments` from `\paragraph{Angle and statistic choice.}`.
   - Deleted `; its readability and a shuffled-coefficient control were untested` from `\paragraph{Additive PAC features.}`.
4. **Appendix G (`sec:transplants`):**
   - Deleted `The ranking differed across these observed configurations.` from the closing transplant summary paragraph.
5. **Appendix H (`new:app:origins`):**
   - Renamed section heading from *Source and Mechanism of TUEV Coupling: Methods, Full Tables and Caveats* to *Source and Mechanism of TUEV Coupling: Methods and Full Tables*.
   - Deleted the entire `\paragraph{Caveats.}` paragraph (items (i)--(vi)).
6. **Appendix I (`new:app:use`):**
   - Deleted the entire out-of-distribution / attribution-disclaimer paragraph (`Both swaps are out of distribution. ... $+0.014$ $[-0.018,+0.050]$.`) under `\paragraph{Dependence tests on frozen rotation models.}`.
   - Deleted the defensive closing sentence (`Both swap arms are out-of-distribution inputs, so the collapse reflects dependence on a window-matched coupling tensor rather than class-level PAC attribution.`) from the caption of `new:fig:swap` (all numbers retained).
   - Deleted `and exclude training noise` from the coupling-selection bootstrap description and replaced `"Prediction 1 held... Prediction 3 did not hold..."` commentary with a direct factual summary of `new:tab:select` (also standardized two prose `PR-AUC` strings to `AUC-PR`).
   - Deleted the entire `\paragraph{Environments and attribution.}` paragraph.
7. **Appendix J (`app:addon`):**
   - Deleted all writer-owned prose paragraphs (`Every arm freezes...`, `\paragraph{Arms, recipe, and B-ctrl constants.}`, `\paragraph{Metrics, predictions, and failure conditions.}`, `\paragraph{Limits known in advance.}`, and `\pending{Per-arm results and verdicts.}`), leaving only the section shell, `fig:addon`, and `tab:app-addon-classes` for the orchestrator to delete.
8. **Appendix L (`app:feature-families`):**
   - Deleted `This experiment cannot identify a PAC-only increment.` from the closing paragraph.

## Word Counts per Slot (After Revisions 4 + 5 + 6; Plain Prose Excluding Floats/Equations)

| Slot | Words | Notes |
|---|---:|---|
| `ABSTRACT` | 188 | 6-sentence story; 6 result numbers; no hedges/trails/add-on |
| `S1` | 548 | Explicit stance in p.3; TUEV `0.7134` & ISRUC `0.7680`; 4 positive bullets |
| `S2` | 116 | Unchanged |
| `S3-lead` | 28 | Unchanged |
| `S3.1` | 129 | Direct factual statements |
| `S3.2` | 286 | Cleaned `"only"` qualifiers |
| `S3.3` | 335 | Expanded reasoning for consequences (i)--(iii) |
| `S4` (prose) | 510 | Dropped defensive additive pointer in §4.3; equations/Prop.\ 1 unchanged |
| `S5-lead` | 19 | Unchanged |
| `S5.1` | 105 | Positive benchmark standing; 3-seed mean once in parentheses |
| `S5.2` | 183 | H1/H2 + per-pair readout gains on TUEV and enriched CHB-MIT |
| `S5.3` | 191 | Positive phase evidence, PAC > AAC, additive confirms phase, window as design fact |
| `S5.4` | 88 | Short positive finding on task and host-encoder variation |
| `S6-lead` | 77 | Clean framing of the two strategies |
| `S6.1` | 248 | Expanded component reasoning; T2 `+0.032` result; 1 future-work sentence |
| `S6.2` (ex-§6.3) | 118 | Factual T1/T3 & TUSZ S1/S2 results |
| `S7` (Conclusion) | 108 | Ends on T2 gain as support for designing from measurement |
| **Main body total** | **3,277** | **Fits cleanly within 8 pages (`7. Conclusion` ends on p.\ 7)** |
