# Kill argument: rejection memo

Paper: "Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting for Foundation Model Tokenization" (`main.tex` / `main.pdf`, 32 pages). Table and figure numbers are those of the compiled PDF.

## Memo

Recommendation: reject.

1. **The headline mechanism fails the paper's own test.** Waveform-driven PAC is the Waveform and Transient rows; they hold 16.4% of coupled pathological units (Fig. 1b). "Morphology" is the 83.5% residual, which is also 67.4% of non-brain units. Appendix J: "the split between W and T is unresolved for most TUEV coupling."
2. **"0.1% nested" measures a threshold.** Thresholds are synthetic-only; the Nested row needs low broadband alignment, which 0.3% of all coupled units have. The row fails validation on the other two pairs, and a 75th-percentile gate gives 1.1%.
3. **"Diagnostic signal band power discards" is unsupported.** For SPSW, the shape-defined class, PAC adds +0.001 [−0.007, +0.007] (Table 21); the cross-frequency family adds −0.0069 on TUEV (Table 31).
4. **The core discards what Principle 1 keeps.** Its reference "is invariant to the preferred phases", which Sec. 5.5 calls "the cross-band phase pattern defining its shape". Additive coefficients beat rotation by +0.0305 (Table 1).
5. **Principle 2 contradicts its evidence.** The 0.25 s moment detects δ–β at chance (AUC 0.526, Table 8), and pathological coupling persists nine slow cycles. Principles 3–4 rest on unresolved nulls.
6. **The model does not use PAC specifically.** Erasing PAC equals erasing shuffled targets (0.4629 vs 0.4711, Table 11); encoder PAC readout falls with rotation (−0.087 [−0.108, −0.058]).
7. **Benchmarks are not attributable to coupling.** A CBraMod stem on the same encoder scores 0.7381 against 0.7134 (Table 10); rotation lowers IIIC and CHB-MIT.

## Evidence per point

Line numbers refer to `main.tex`.

### 1. Headline mechanism

- Abstract (l. 82): "The PAC-methods literature treats waveform-driven PAC, from sharp edges and non-sinusoidal waves without nesting, as a confound to remove." and "$83.5\%$ of coupled pathological units fit none of the three known mechanisms (nested rhythm, non-sinusoidal waveform, sharp transient), consistent with morphology."
- Sec. 3.2 Mechanism (l. 288): "Of $39{,}489$ coupled pathological units, $83.5\%$ are unassigned, $9.9\%$ transient, $6.5\%$ waveform, and $0.2\%$ nested"; "normal units are $79.6\%$ transient and $20.4\%$ unassigned, and non-brain $32.6\%$ transient and $67.4\%$ unassigned."
- Table 23 (row occupancy), Pathological row: N 0.2, W 6.5, T 9.9, Unassigned 83.5. Normal row: T 79.6. Non-brain row: Unassigned 67.4. PLED row: W 1.1, Unassigned 92.9. 6.5 + 9.9 = 16.4.
- Appendix J, mechanism indicators (l. 1610): "Periodic sharp waves are sustained and locked and therefore count as W."
- Appendix J, unassigned units (l. 1823): "The synthetic set had no such class (its W repeats one waveform exactly and its T has one or two events), so the split between W and T is unresolved for most TUEV coupling."
- Sec. 3.3 (l. 338): "real discharges vary across cycles ($77.1\%$ of coupled pathological $\delta$--$\beta$ units on TUEV are not carrier-locked), hence only $6.5\%$ of them ($4.9\%$ of all coupled units) enter the waveform row."
- Table 25 (post hoc), Pathological row, locking: 77.1 not locked / 11.5 ambiguous / 7.3 locked / 4.1 too few cycles.
- Table 26, PLED row, T column: 0.581 [0.427, 0.725] (PAC does not separate PLED from background inside transient windows).
- Upgrade from "consistent with" to fact: Sec. 3.3 (l. 336) "Measured PAC in clinical scalp EEG is therefore consistent with cross-band phase alignment"; Sec. 4 (l. 344) "Given that clinical scalp-EEG PAC reflects discharge morphology".

### 2. "0.1% nested"

- Appendix J, thresholds (l. 1613): "Raw TUEV training and validation signals were not available for this analysis, so the indicator thresholds come from synthetic signals only and the gate from training-split features."
- Nested rule (l. 1610): "\emph{nested} (N) when persistence $\ge 10$, Rayleigh $\le 3.0$ and broadband alignment $\le 0.6$".
- Sec. 3.2 (l. 288): "only $0.3\%$ of all coupled units have low alignment". Table 25, Broadband low: Pathological 0.2, Normal 0.8, Non-brain 0.2, All 0.3.
- Appendix J (l. 1613): "For $\theta$--$\gamma$ and $\alpha$--$\gamma$ the harmonicity indicator fails: most coupled W units are not detected as locked and fall into N (N precision $0.65$ and $0.55$)." Table 22: θ–γ W true class, N column 97; α–γ W true class, N column 61.
- Table 27, N column: θ–γ Normal 14.5, Non-brain 20.6; α–γ Normal 22.5, Non-brain 25.8.
- Gate sensitivity (l. 1772): "With the 75th-percentile gate, $22.5\%$ of units are coupled and the rows hold $1.1\%$ (N), $3.0\%$ (W), $19.0\%$ (T) and $76.9\%$ (unassigned)." Also "$53.6\%$ of $\delta$--$\beta$ MI lies below the gate."
- Generalisation: title "Cross-Frequency Coupling in Clinical EEG: Morphology over Nesting"; Sec. 3.2 (l. 282) "so mechanism rows report $\delta$--$\beta$"; all mechanism numbers are from the TUEV test set.

### 3. "Diagnostic signal that band power discards"

- Abstract (l. 82): "epileptiform discharges are defined by their shape, and periodic discharges by a repeated shape, so coupling produced by shape is diagnostic signal that band power discards."
- Intro (l. 92): "Spikes last $20$--$70$\,ms, sharp waves $70$--$200$\,ms".
- Table 21, SPSW row: PAC 0.767 [0.648, 0.848]; Frequency 0.965 [0.891, 0.994]; Both − frequency +0.001 [−0.007, +0.007]. Pathological row: Frequency 0.951, increment +0.018 [+0.008, +0.030].
- Table 20, SPSW δ–β: 1.20 [1.10, 1.67]. Table 23, SPSW: 165 coupled units, 1.8% of units, W 0.0.
- Sec. 3.1 (l. 120): "Added to 30 band-power features (six summaries across five bands), PAC lifts $\kappa$ from $0.374$ to $0.476$"; "In a validation check over a 16-descriptor spectral baseline, PAC+AAC shifts score by $-0.0069$ (TUEV)".
- Table 31, TUEV row: Cross-freq. −0.0069 (Time–freq. +0.0614, Complexity +0.0265, Cross-chan. +0.0055). Appendix M (l. 2444): "The separate held-out TUEV experiment in \cref{sec:raw-pac} used PAC alone with a coarser power baseline."
- Table 26, Pathological row: No coupled channel 0.857 [0.815, 0.896]; Unassigned 0.852; T 0.763 (label information is present where no channel is coupled).
- Model level, SPSW recall: Appendix G (l. 1324) "SPSW $0.042 / \mathbf{0.145}$" (PAC / AAC); Table 29 seed 0, Recall SPSW: Real 0.042, Identity 0.143.

### 4. Principle 1 versus the core

- Sec. 5 (l. 391): "\paragraph{1.\ Keep the coupling phase.} Morphology resides in cross-band phase alignment".
- Sec. 5.3 (l. 468): "By \cref{prop:invariance}(ii) the reference does not depend on the preferred phases themselves."
- Sec. 5.5 (l. 484): "The core's reference is invariant to the preferred phases $\arg Z_{ij}$".
- Sec. 5.5 (l. 492): "the arguments record the lower-index phases at the event, the cross-band phase pattern defining its shape."
- Sec. 5 (l. 406): "every Couplet result in the main text uses this core."
- Table 1, Block B: PAC rotation (Couplet) 0.6736; AAC rotation 0.6421 (−0.0315); No rotation (identity) 0.6608 (−0.0128); Additive coefficients 0.7041 (+0.0305).
- Sec. 5 (l. 392): "PAC minus AAC $+0.0315$, paired 95\% interval $[0.0235, 0.0393]$" (a difference of this size is treated as resolved when it favours rotation).
- Appendix G (l. 1289): "With identity rotation, a zero-initialized bias-free map adds the same complex coefficients ... Additive led the matched A100 seed-2 block".

### 5. Principles 2–4

- Sec. 5 (l. 364): "we test four principles inside Couplet because the measurement uses whole-window Tort MI on fixed bands whereas Couplet computes a $0.25$\,s moment over 120 learned pairs."
- Table 8, Clean δ–β row: Loc. acc. 56.9%, Strength ρ 0.791, Phase MAE 27.37°, AUC (0.25 s) 0.526, 5 s ref. AUC 0.913. 0 dB δ–β: AUC 0.485.
- Appendix E (l. 1047): "while discriminating coupled signals from independent-envelope fluctuations only weakly"; oracle recovery "over $0.25$\,s / $1$\,s / $5$\,s is $0.050/0.595/0.984$ at $0.5$\,Hz, $0.189/1.000/1.000$ at $1$\,Hz, $0.595/1.000/1.000$ at $2$\,Hz".
- Every Sec. 3.2 mechanism number is δ–β over the whole 5 s window (l. 1565: "Coupling strength is the whole-window Tort modulation index").
- Sec. 5, Principle 2 (l. 395): "leaves $\kappa$ unchanged ($0.6964$ vs.\ $0.6932$), so a $0.25$\,s moment suffices on TUEV. Coupled pathological units persist over a median of nine slow cycles". Table 25, Pathological persistence: 10.4 brief / 33.7 intermediate / 55.9 sustained.
- Table 15, window panel: TUEV κ 0.6932 (0.25 s) vs 0.6964 (5 s). Table 16: "Three primary scores increase and four decrease."
- Principle 3 (l. 398): "a learned re-weighting of the 120 pairs (arm T1) adds nothing resolvable ($-0.004$ $[-0.033, 0.028]$)." Table 30, T1.
- Principle 4 (l. 401): "The source-supervised gate (arm T3, \cref{new:tab:select}) changes TUEV $\kappa$ by $+0.013$ $[-0.017, 0.047]$ against T0". Table 30, T3. The same paragraph cites "non-brain $\delta$--$\beta$ coupling sits near background", yet Table 23 gives non-brain 67.4% unassigned, the row read as morphology for pathological units.
- Abstract (l. 82): "Four principles follow".

### 6. PAC-specific use by the model

- Appendix F (l. 1110): "linear PAC erasure lowers test $\kappa$ to $0.4629$, whereas an eraser fitted to shuffled PAC targets produces a nearly identical drop to $0.4711$ (excess drop $+0.0081$ on test, $-0.0078$ on validation ...), and tokenizer erasure changes test $\kappa$ minimally ($0.6924$ vs.\ $0.6921$ shuffled)."
- Table 11, Couplet rows: Encoder layer_04 Original 0.6932, Erase PAC 0.4629, Shuffled 0.4711; Tokenizer 0.6932, 0.6924, 0.6921.
- Sec. 4 (l. 356): "at the validation-selected encoder layer, rotation minus identity PAC $\Delta R^2$ is $-0.029$ $[-0.107, +0.056]$ (seed 0) and $-0.087$ $[-0.108, -0.058]$ (seed 2". Appendix K (l. 1902): "identity reads every family at least as well."
- Appendix K (l. 1902): within-class tokenizer PAC $R^2$ "$0.018/0.004$ within GPED, $0.007/0.004$ within PLED"; "The pooled values ($0.224$ and $0.239$) therefore come mostly from background windows and from differences between classes".
- Table 14: Couplet Measured (seed 2), Tokenizer: δ–β 0.000, θ–γ 0.000, α–γ 0.031 on validation, against test 0.444 / 0.257 / 0.231 in Table 1.
- Table 12: LaBraM scratch 0.415, TFM-Tokenizer reproduced 0.458, CBraMod scratch 0.393, Couplet seed 2 0.444 (δ–β). Appendix F (l. 1137): these "attain higher test PAC $R^2$ on several or all pairs than two-axis Couplet".
- Abstract (l. 82): "Its $1.2\text{M}$-parameter core raises token PAC readout".
- Swap test reads as rotation sensitivity: Table 10, fixed-checkpoint intervention (seed 0): Unchanged 0.685, Identity 0.000, Shuffled moments 0.174. Table 29: Same-class swap κ 0.245 / 0.253; caption "both are out-of-distribution inputs". Sec. 6.2 (l. 681) concludes "the model's dependence is on the patch-level tensor of the individual window."

### 7. Benchmarks and attribution

- Sec. 6.3 (l. 686): "On TUEV, Couplet reaches $\kappa = 0.7134$ ... above every compared pretrained $\kappa$".
- Appendix F (l. 1077): "Attaching the scratch CBraMod temporal--spectral patch stem ($80$ tokens, $1.29\text{M}$ total parameters, single run, seed 0) to the Couplet two-axis encoder yields TUEV test $\kappa = 0.7381$ (balanced accuracy $0.6887$, weighted F1 $0.8622$), exceeding the displayed Couplet frontend runs."
- Table 10: CBraMod stem → Couplet two-axis: 0.689 / 0.738 / 0.862; Full (Measured rotation): 0.640 / 0.713 / 0.851.
- Table 18, native encoder: IIIC 0.4665 vs 0.4931 (−0.0266); CHB-MIT enriched s0 0.6047 vs 0.6645 (−0.0599), s2 0.6238 vs 0.6504 (−0.0266). BIOT host: CHB-MIT enriched 0.464 vs 0.629 (−0.1645).
- Table 15, PAC vs AAC: IIIC 0.4665 vs 0.4852 (−0.0187).
- Table 19, CBraMod host: IIIC Native 0.393 vs Couplet-Meas 0.382; CHB-MIT enriched 0.415 vs 0.274.
- Table 3: Couplet TUEV BAcc 0.6404 against CSBrain 0.6903, REVE-Base 0.6759, CBraMod 0.6671; TUAB AUROC 0.8843 against REVE-Base 0.9245.
- Sec. 4 (l. 358): "writing it into tokens explicitly helps on some tasks and not others, and a strong encoder recovers the whole-epoch summary on its own."
- Outside the paper (check against Jing et al., 2023): IIIC's classes include lateralized and generalized periodic discharges, the event type the thesis says shape coupling serves. The paper describes IIIC only as "6-class patterns" (Table 4).
