# Couplet v6 independent methods review

**Verdict — Weak accept for the token-level representation result.** In two matched TUEV training pairs, linear probes recovered phase–amplitude coupling (PAC) more accurately from tokens with rotation. Whether rotation improves classification remains unresolved. The revised manuscript addresses the substantive concerns within this scope.

This internal AI review examined the methods, saved predictions and analysis code independently of the analysis authors. Line numbers refer to `main.tex` at SHA-256 `492b0a4c12c2f7b01a4aedce40faece6fee2717a2deacd73d87da99667a3ca53`. The six-dataset probe survey is outside this review’s scope.

## Major revisions verified

- **Repeated waveforms (lines 547–554, 2510–2555).** The 29,421 TUEV annotations represent 3,243 distinct signals. An independent replay grouped identical signals into the same resampling block and reproduced all 24 estimates and interval pairs from 10,000 paired draws over 77 blocks. Giving each waveform equal total weight reduced the two gains in mean clipped PAC R² from 0.156 and 0.142 to 0.114 and 0.098. The first lower endpoint was 0.0001. All four classifier κ difference intervals included zero. [Sensitivity analysis](../../experiments/audits/v6-readout-sensitivity.md)
- **Persistence and recall (lines 81, 697, 731).** On gated GPED annotations, probe error fell in both pairs while recall changed by +22.28 and −11.10 percentage points. Adjusted GPED slopes switched signs across seeds under annotation weighting and were both positive under equal waveform weighting. All adjusted intervals for both discharge classes included zero. The discussion now distinguishes mean recall changes from the uncertain association with persistence. [Within-class analysis](../../experiments/audits/v6-bridge.md)
- **Detector support (lines 1654–1657, 1816).** The sustained nesting rule recovered 133 of 201 synthetic δ–β nesting examples overall and 133 of 148 passing the gate. The 72 qualifying TUEV annotation–channel pairs represent seven distinct waveform–channel pairs. Another 10,858 gated pairs lacked four complete cycles. These counts describe detector output. [Support checks](../../experiments/audits/v6-support.md)
- **Benchmark selection (lines 704–728, 871–881, 1112–1118).** TUEV seed 2 had the highest validation κ and scored 0.7134 on test. The appendix reports all three seeds (0.6988 ± 0.0144) and a stronger single CBraMod-stem run (0.7381) with a different grid and embedding.

## Residual uncertainty

The intervals condition on fitted models. The blocks approximate dependence and cannot quantify variation across patients or training runs. Exploratory encoder readout differences were negative in both pairs. Waveform profiles depend on the gate and carrier measurement. Evidence for physiological generators, transfer after pretraining and general frontend superiority remains insufficient.
