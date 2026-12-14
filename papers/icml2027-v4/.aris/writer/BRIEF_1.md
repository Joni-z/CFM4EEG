# Writer brief 1: rewrite the main body of `main.tex` around "Morphology over Nesting"

You are the writer of an ICML 2027 preprint. Work only in `/Users/mr.z/Projects/CFM4EEG/cfm-operator/papers/icml2027-v4/`. Edit exactly one file, `main.tex`. Do not edit any other file in the repository, do not run git, do not create new files except `WRITER_NOTES.md` in this folder.

Read first, in this order:
1. `NARRATIVE_REPORT.md` (the story, every claim id, every number you may use);
2. `PAPER_PLAN.md` (section plan; its final section "Revision after plan review" has 14 binding corrections and overrides everything else, including the narrative);
3. `PAPER_ACCEPTANCE_CONTRACT.md` (what the finished paper is graded against);
4. `main.tex` (current state: the previous manuscript with the model already renamed to Couplet, the new title set, the illustration figure `fig:nesting-morphology` already inserted, and the old "extension" figure already moved to the appendix).

## What to do

Rewrite everything from `\begin{abstract}` to the end of `\section{Conclusion}` so the paper follows the story in `NARRATIVE_REPORT.md` §1 and the sections in `PAPER_PLAN.md`. The whole must read as ONE argument: problem → neuroscience view → the flip → measurement → what it means → does it matter → principles → Couplet → insights. Each section opens by taking up what the previous one established.

Section order and labels (keep these labels; the appendix refers to them):
1. `\section{Introduction}` `sec:intro`
2. `\section{Related Work}` `sec:related`
3. `\section{What Coupling Is in Clinical EEG}` `sec:what-coupling`; subsections: label information `sec:raw-pac`; source and mechanism on TUEV `new:sec:origins`; morphology, not nesting `sec:morphology` (holds Fig. `fig:nesting-morphology`)
4. `\section{Does Coupling Matter for Downstream Tasks?}` `sec:matter` (also give it `\label{sec:rotation-effect}`)
5. `\section{Design Principles}` `sec:consequences` (also `\label{sec:design-study}`); holds Table `tab:phase`
6. `\section{Couplet}` `sec:method`; subsections keep `sec:filterbank`, `sec:moment`, `sec:rotation`, `sec:encoder`; new subsection `sec:morph-ops` "Two Morphology Operators"
7. `\section{Insights for Foundation Models}` `sec:experiments`; subsections `sec:represent` (readout, cross-model readout), `sec:dependence`, `sec:clinical` (benchmarks), `sec:next` (pending analyses)
8. `\section{Conclusion}` `sec:conclusion`

The old sections "Three Design Consequences", "Experiments: Testing the Design", "Acting on the Third Consequence" and its two subsections (`sec:extension`, `sec:t2`, `sec:select`) disappear from the main body. Remove every main-body mention of T2, of the 5 s second window as an extension, and of the "+0.032" result. T1 and T3 are used once, as evidence for the fourth principle, with a pointer to `\cref{new:tab:select}`.

## Floats

Keep the LaTeX of every existing float exactly as it is (coordinates, numbers, table cells); you may move floats and rewrite captions. Main-body floats: `fig:nesting-morphology`, `new:fig:origins`, `fig:architecture`, `tab:phase`, `new:fig:profile`, `tab:published`, plus the new table below. Do not add data or new plots. No `\input`.

New table (put it in `sec:morph-ops`; you may adjust wording of the caption but keep every cell a placeholder):

```latex
\begin{table}[t]
\centering\TableStyle\setlength{\tabcolsep}{2.4pt}
\caption{\textbf{Verification of the two morphology operators (single runs).} Each operator is added alone to the Couplet core and compared with the core and with its phase control (\cref{sec:morph-ops}); $\Delta$ is operator minus control with a paired test-window 95\% interval.}
\label{tab:morph-ops}
\begin{tabular*}{\linewidth}{@{\extracolsep{\fill}}lccc@{}}
\toprule
 & TUEV $\kappa$ & IIIC $\kappa$ & TUSZ AUC-PR \\
\midrule
Couplet core & 0.7134 & 0.467 & 0.658 \\
+ concordance & \pending{run} & \pending{run} & \pending{run} \\
+ concordance, phases scrambled & \pending{run} & \pending{run} & \pending{run} \\
$\Delta$ concordance & \pending{run} & \pending{run} & \pending{run} \\
\midrule
+ repetition & \pending{run} & \pending{run} & \pending{run} \\
+ repetition, phase-free ($R_{\mathrm{mag}}$) & \pending{run} & \pending{run} & \pending{run} \\
$\Delta$ repetition & \pending{run} & \pending{run} & \pending{run} \\
\bottomrule
\end{tabular*}
\end{table}
```

## The two morphology operators: use these definitions

Write them into `sec:morph-ops` in the paper's notation. The mathematics is fixed; the prose is yours.

```latex
% normalized coupling coefficient
c_{ij}^{(p)} = \frac{c_Z\, Z_{ij}^{(p)}}{\max\bigl(\sigma_j^{(p)}, \epsilon_a\bigr)}, \qquad i<j,
```
where $\sigma_j^{(p)}$ is the standard deviation of $A_j$ over the patch. Because $|p_i(t)|\le 1$, the Cauchy--Schwarz inequality gives $|c_{ij}^{(p)}|\le 1$: the modulus is a patch-level locking value of band $j$'s envelope to band $i$'s phase and the argument is the preferred phase.

Shape-code statement (the reason the operators follow from the measurement; use exactly this content, see plan revision item 5): $\arg c_{ij}^{(p)}$ is the phase of slow band $i$ at which fast band $j$'s envelope concentrates within the patch. At a sharp event the fast envelopes of all bands peak together, so the arguments over all pairs record the phases of the slower components at the event, the cross-band phase pattern that defines its shape. Do not claim invariance to the event's position or to amplitudes.

```latex
% (1) multi-band phase concordance
\mathbf{c}^{(p)} = \bigl(c_{ij}^{(p)}\bigr)_{i<j} \in \C^{120}, \qquad
\vh_j \leftarrow \vh_j + \boldsymbol{\gamma}_j \odot \bigl(M\,\mathbf{c}^{(p)}\bigr),
```
with a complex-linear map $M:\C^{120}\to\C^{K}$ shared across bands and a real gain $\boldsymbol{\gamma}_j\in\R^{K}$ initialized to zero, so training starts from the core. It is the joint pattern of all pairwise cross-band phase relations at the patch, kept complex, written into the token as a shape code. It is not a magnitude-only scalar.

```latex
% (2) repetition operator
R^{(p)}(\tau) = \frac{1}{120}\sum_{i<j} c_{ij}^{(p)}\,\overline{c_{ij}^{(p+\tau)}}, \qquad \tau = 1,\dots,\tau_{\max},
```
with $\tau_{\max}=10$ patches ($2.5$\,s) and terms beyond the window set to zero. $|R^{(p)}(\tau)|\le 1$; it is large only when both patches carry strong coupling and their phase patterns agree, and its argument is the weighted mean phase difference between the two patterns. A discharge repeating with period $T$ raises $|R|$ at the lags nearest $kT/0.25\,\mathrm{s}$. The vector $\mathbf{r}^{(p)}=(R^{(p)}(\tau))_{\tau}\in\C^{\tau_{\max}}$ enters the tokens of patch $p$ through a second zero-initialized map. It targets periodic discharges (GPED, PLED), where coupling concentrates. Say why it is a separate operator and not a longer window: the local moment sees one complex; repetition is a relation between patches.

Verification plan: one operator at a time on the core, each control trained as its own model. Concordance control: phase-scrambled, each $\arg c_{ij}^{(p)}$ replaced by an independent uniform phase with moduli and parameter count kept. Repetition control: the phase-free counterpart $R_{\mathrm{mag}}^{(p)}(\tau)=\frac{1}{120}\sum_{i<j}|c_{ij}^{(p)}|\,|c_{ij}^{(p+\tau)}|$, which keeps recurrence of coupling strength and removes recurrence of the phase pattern. Morphology-defined tasks TUEV, IIIC, TUSZ. Interpreting sentences are placeholders, for example `\pending{reading of the concordance rows}`.

## Pending analyses (`sec:next`)

Two short paragraphs, each stating the question and the design, with the result as a placeholder:
- Sleep contrast: the mechanism grid of `new:sec:origins` on a sleep dataset (ISRUC), where slow-oscillation–spindle nesting is expected; `\pending{nested-row occupancy on ISRUC by sleep stage}`.
- Probe of pretrained foundation models: probe LaBraM and CBraMod representations for morphology versus nesting and for each source; `\pending{probe results for LaBraM and CBraMod}`.

## Appendix (small, bounded edits)

- Move the operator-trace figure `fig:operator-trace` into a new short appendix section `\section{One Window Through the Operator}` `\label{app:trace}` placed right after `app:impl`, and refer to it once from §6.

- In the appendix paragraph "Coupling-selection study" keep all content (T0–T3, S0–S2, the moved figure `fig:extension`, the table); fix any `\cref` to a main-body label that no longer exists. T2 stays described there as one of the arms, with no added interpretation.
- Add one short appendix section `\section{Morphology Operators: Definitions and Controls}` `\label{app:morph-ops}` giving the bound $|c_{ij}|\le1$ in two lines, the lag handling at window edges, the scrambled control, the two controls, and the sentence that the mean modulus of $\mathbf{c}^{(p)}$ is the broadband-alignment scalar of arm T2 in `\cref{new:tab:select}`.
- Fix any other `\cref` in the appendix that points to a removed label. Do not otherwise change the appendix.

## Owner's writing rules (all binding)

- **No defensive writing.** No concessions, disclaimers, "we do not claim", "however, we note", sentences about where the model trails, or prose about comparability, hardware or seeds. Protocol facts needed to read a table go in its caption. There is no Limitations section.
- **Stay truthful.** Never replace a deleted hedge with a stronger claim. Do not state that the tokenizer separates mechanisms or sources; that the model uses coupling as diagnostic information beyond what the dependence tests show (they show dependence on each window's own coupling tensor); that rotation improves clinical prediction in general; that measured PAC is physiological nesting. The identification of the unassigned class with discharge morphology is "consistent with". Mechanism statements are for δ–β on TUEV.
- **Section 4 is an insight, not a caveat.** "Class-level, not within-class", "depends on the task" and "a strong encoder learns part of it" are findings about when cross-band relations matter. Write them as such.
- **Three corrections from the record check (binding).** (1) Cross-model tokenizer readout has two setups, described in `NARRATIVE_REPORT.md` I2; name the setup with each number and never compare across setups. (2) Fourth principle: write that source gating gives no resolvable gain (T1, T3 do not differ resolvably from T0); do not write that it discards label information. (3) `tab:phase`: add to its caption that $\Delta\kappa$ is computed from unrounded scores.
- **Numbers.** Use only numbers that appear in `NARRATIVE_REPORT.md` or in the current `main.tex`, at the printed precision. Hard-code them. Invent none. No result for the operators or the pending analyses.
- **Single runs** are labelled once, in table captions.
- **Citations.** Use only keys present in `references.bib`. New keys available: `kramer2008sharp`, `lozano2016neuronal`, `gerber2016nonsinusoidal`, `jensen2016discriminating`, `kane2017glossary`, `hirsch2021acns`.
- **Style.** Plain, confident, precise academic English. No hype words (novel, remarkable, crucial, pivotal, groundbreaking, delve, landscape, leverage). Define each acronym at first use. Short declarative sentences where the claim is strong.
- **Length.** The main body through the Conclusion must fit 8 pages in the two-column ICML style. Budget in `NARRATIVE_REPORT.md` §7. The method subsections 6.1–6.3 can be compressed from the current text; keep all equations and the Proposition.
- **Abstract.** About 170 words: problem; neuroscience view; flip; four measured numbers (κ 0.344 with +0.102; 4.37×; 0.1%; 83.5%); the four principles in one clause; Couplet and its two operators; readout and benchmarks (0.7134, 0.7680, 1.2M parameters, no pretraining).
- Keep the Impact Statement and AI Use Statement text unchanged. Authors stay anonymous. Keep the preamble unchanged.

## When done

Write `WRITER_NOTES.md` (what you changed, any place where you were unsure a statement is supported, any number you could not find). Do not compile; the orchestrator compiles. Then report completion through the orchestration command given in your task preamble.
