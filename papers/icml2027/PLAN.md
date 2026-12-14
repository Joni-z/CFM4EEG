# Paper Plan: CfFT (ICML 2027 v2 — Revised 2026-12-06)

> **已过时（2026-12-14）**：本计划是 2026-12-06 的定位。现在的故事见 [1 背景与目标](../../docs/1-motivation.md)，进度和改稿计划见 [5 进度](../../docs/5-progress.md)。

- **Title**: CfFT: Cross-Frequency Fusion for EEG Tokenization
- **Venue**: ICML 2027 (anonymous submission format, official `icml2027.sty` / `icml2027.bst`, compiled with `tectonic main.tex`)
- **Page count**: **8 pages main body** (Abstract through Limitations & Conclusion: pp. 1--8; Impact Statement, AI Disclosure Statement, References: pp. 9--11; Appendices A--E: pp. 12--18; **18 pages total**).
- **Positioning**: Compact and competitive without pretraining ($1.2\text{M}$ parameters); explicit rotation makes coupling readable (TUEV + CHB-MIT two seeds at tokenizer; highest TUEV encoder readout); clinical effect of rotation depends on task and encoder (neutral finding across native encoder and BIOT host); coupling-injection design study across nine mechanisms. No "state of the art", no "outperforms all baselines", no claim that rotation improves clinical prediction in general, no seed-count or hardware complaints in Limitations, and zero three-axis rows anywhere.

---

## Claims--Evidence Matrix

| # | Claim | Primary Evidence Source | Status | Section |
|---|-------|------------------------|--------|---------|
| C1 | Six feature families; models rely on cross-frequency coupling (largest family-median erase drop in 6/15 cells; 3/5 in top 15/63) yet encode it moderately vs. frequency power ($R^2$ 0.70--0.85); standard tokenizers do not compute coupling. | Tang et al. (2026), arXiv:2605.11410v2; `logic-chain-audit-20261202.md` §1 | Supported | §1 |
| C2 | Raw PAC carries standalone clinical signal: TUEV PAC-only $\kappa = 0.344$ vs. $-0.001$ Gaussian (Power $0.374 \to$ +PAC $0.476$ vs. +AAC $0.453$); CHB-MIT enriched PAC-only PR-AUC $0.187$ ($0.18675$) vs. $0.017$ ($0.01704$) Gaussian (Closure $28.0\%$--$28.9\%$ on measured two-axis CfFT). | `cfc-pac-closure-20261122.md`, `pac-power-increment-20261123.md`, `pac-readout-chbmit-twoaxis-20261204.md` | Supported | §1, §4.1, App. D |
| C3 | Rotation requires an angle (PAC has a preferred phase; AAC is a real correlation without one); dropping edge angles (magnitude only: $0.662$ vs. $0.713$ on TUEV s2) and replacing PAC with AAC (lower on 4 of 5 datasets) support injecting phase-bearing coupling by rotation. | `injection-ablation-audit-20261204.md`, `cfft-aac-control-20261123.md` | Supported | §1, §4.5 |
| C4 | Explicit rotation raises frozen tokenizer PAC readout on TUEV ($0.444/0.257/0.231$ vs. $0.154/0.059/0.113$) and on both seeds of two-axis CHB-MIT ($\delta\beta$ $0.087\to 0.220$ s0, $0.089\to 0.184$ s2; $\theta\gamma$ $0.060\to 0.150$, $0.058\to 0.184$); two-axis CfFT achieves the highest TUEV encoder-layer readout ($0.589/0.378/0.414$). | `pac-token-readout-twoaxis-20261113.json`, `pac-readout-chbmit-twoaxis-20261204.md`, `real-eeg-pac-tuev-20261110.json`, `real-eeg-pac-tfm-20261115.json`, `finetuned-cfc-readout-20261116.md` | Supported | §4.2, App. D |
| C5 | Compact ($1.2\text{M}$, no pretraining) single CfFT run achieves highest $\kappa$ on TUEV ($0.7134$; 3-seed mean $0.6988\pm 0.0144$) and ISRUC ($0.7680$) vs. author-reported BIOT, EEGPT, TFM-Tokenizer, LaBraM, CBraMod, REVE, CSBrain, while trailing several models on TUEV BAcc ($0.6404$) and TUAB ($0.8039/0.8843$). Same-pipeline TUSZ/IIIC/CHB-MIT + reproduced-vs.-reported calibration in App. B. | `published-baselines.md`, `op-published-baselines-20261205/*.md`, `main-table.csv`, `comparability.md` | Supported | §4.3, App. B |
| C6 | Clinical effect of rotation depends on task and encoder: native encoder positive on TUEV (s0 $+0.0682$, s2 $+0.0143$), TUSZ ($+0.0054$), ISRUC ($+0.0100$) and negative on IIIC ($-0.0266$), CHB-MIT (s0 $-0.0599$, s2 $-0.0266$); BIOT host large positive on TUEV ($+0.2012$) and IIIC ($+0.1175$), slightly positive on TUSZ ($+0.0044$, $n=1$), negative on CHB-MIT ($-0.1645$). | `identity-controls-20261203.md`, `host-transfer-audit-20261204.md` | Supported (hardware differences noted in Table 3) | §4.4 |
| C7 | Coupling-injection design study compares measured rotation, identity, magnitude only, own phase, AAC, physical CFC operators ($H_1$ ref, $H_1/H_2$, direct), aligned geometric transport, 1 s / 5 s windows (synthetic known-PAC vs. clinical), and pending Torch TUEV s2 plain additive PAC features ($c+Wz$). | `injection-ablation-audit-20261204.md`, `pac-window-5s-20261203.md`, `pac-measurement/analysis-report.md` | Partial (2 Torch s2 arms pending) | §4.5, App. C, App. E |
| C8 | Audited host transfer uses only verified completed records: BIOT TUEV/IIIC/TUSZ(single value)/CHB-MIT, CBraMod TUEV/IIIC/CHB-MIT s0 (no CBraMod TFM column); reverse CBraMod stem $\to$ CfFT two-axis reaches $\kappa=0.7381$ (single run, App. D). | `host-transfer-audit-20261204.md`, `host-transfer-table-20261204.csv` | Supported | §4.6, App. D, App. E |

---

## Proposition 1 Audit and Revision

We re-audited Proposition 1 (`sections/3_method.tex`) and its proof (`sections/A_appendix.tex`) against `paclock_bench/models/paclock/frontend/triaxial.py` and found four precision gaps in the prior version, all tightened rather than removing the proposition:
1. **Attenuation regularity below $\epsilon$**: The prior proof stated the coordinate pair is "smoothly attenuated toward zero" for $|u_{jk}| < \epsilon$. Because $\max(|u_{jk}|, \epsilon)$ has a non-differentiable corner at $|u_{jk}| = \epsilon$, we replaced this with an explicit norm bound $|h_{jk}|^2 \le a_{jk}^2 + w_{jk}^2$ (equality for $|u_{jk}| \ge \epsilon$) and stated that for $|u_{jk}| < \epsilon$ the pair is *continuously* attenuated by $|u_{jk}|/\epsilon < 1$ (explicitly noting the non-differentiable corner at $|u_{jk}|=\epsilon$).
2. **Domain of constant phase shift**: When $L_{\mathrm{pac}} > L$ (e.g., 1 s or 5 s), invariance requires $\delta_i \in \R$ to be constant across the entire estimation window $\cW_p$ containing content patch $p$, not merely over patch $p$. Added explicitly to both the statement and proof.
3. **Target waveform vs. fixed content**: A signal-level phase shift applied to target band $j$ itself alters $x_j = \RePart z_j$ and thus $\vw_j = L_w(x_j)$ even though $\va_j$ and $\vu_j$ are unchanged. We narrowed part (ii) to state invariance of $\vu_j$ under source-band shifts $i < j$ with target envelope $A_j$ fixed (hence invariance of $\vh_j$ for fixed target content $\vq_j$) and explicitly noted the root ($j=0$), fallback ($D_j \le \epsilon_z$), and target-waveform scope limits in both §3.3 and the proof.
4. **Explicit algebraic checks**: Expanded the real/imaginary linearity proof of $L_p(e^{i\delta_i} p_i) = e^{i\delta_i} L_p(p_i)$ and explicitly verified that $\eta_{ij}' = e^{-i\delta_i}\eta_{ij}$ still holds when $0 \le |Z_{ij}| \le \epsilon_z$ inside a non-fallback row $D_j > \epsilon_z$.

---

## Remaining Placeholders

### Pending Experimental Placeholders (`\pendingresult{Pending}`)
1. **Torch A100 TUEV seed 2 — No rotation (identity)** (`sections/4_experiments.tex`, Table~\ref{tab:design-study} Block 2): `\pendingresult{Pending}` (for both $\kappa$ and $\Delta\kappa$).
2. **Torch A100 TUEV seed 2 — PAC as plain additive features ($c + Wz$)** (`sections/4_experiments.tex`, Table~\ref{tab:design-study} Block 2): `\pendingresult{Pending}` (for both $\kappa$ and $\Delta\kappa$).

*(All three previously pending TUSZ, IIIC, and ISRUC no-rotation cells have been filled from `experiments/audits/identity-controls-20261203.md`.)*

### Open Author Item (`\openpoint{...}`)
1. **AI Disclosure Statement** (`main.tex`, after Impact Statement): Author confirmation required on exact scope of generative AI assistance per ICML 2027 policy.

---

## References Audit List

All BibTeX entries in `references.bib` were sourced exclusively from existing repository BibTeX files (`papers/icml2027/references.bib` and `.local/legacy/paper/current/iclr2027_conference.bib`) and enriched for Table A with the exact arXiv identifiers and proceedings URLs from `.local/workspace/maintenance/op-published-baselines-20261205/{a-biot-labram-eegpt.md,b-cbramod-csbrain.md,c-reve-tfm.md}`:
- **References whose metadata was NOT taken from a repo file or the lookup files**: **None** (0 entries).
- **Items flagged for optional pre-submission bibliographic polish** (present in repo `.bib` files, worth double-checking before camera-ready):
  1. `zhou2025csbrain`: author list in the legacy repo `.bib` is truncated to `Zhou, Yuchen and others`; expand full co-author list from NeurIPS 2025 / `arXiv:2506.23075v1`.
  2. `jing2023development`: author list in repo `.bib` ends with `and others` (truncated consortium list).
  3. Eight entries taken from `.local/legacy/paper/current/iclr2027_conference.bib` (not in `papers/icml2027/references.bib`): `lee2026sleeppacnet`, `li2022motor`, `peh2022transformer`, `song2021transformer`, `song2023eeg`, `yang2023self`, `zheng2025fapex`, `zhou2025csbrain`.
  4. `TUAB` cites `obeid2016temple` (TUH EEG Corpus, already in `papers/icml2027/references.bib`); if a TUAB-specific citation (e.g., Lopez et al. 2015) is preferred, verify and add its exact metadata.

---

## Table & Figure Map

| ID | Placement | Content |
|----|-----------|---------|
| Fig. 1 | §3 (main, p. 3) | CfFT architecture (`figures/cfft_architecture.pdf`) |
| Fig. 2 | §4.1--4.2 (main, p. 6) | TUEV raw PAC/AAC/Power $\kappa$ & frozen tokenizer PAC readout (`figures/pac_motivation_readout.pdf`) |
| Table 1 | §4.2 (main, p. 6) | Frozen PAC readout: Tokenizer (TUEV s2 + CHB-MIT s0/s2) & Encoder (TUEV) |
| Table 2 (Table A) | §4.3 (main, p. 7) | Published-protocol benchmarks (TUEV, TUAB, ISRUC): author-reported baselines vs. CfFT single run |
| Table 3 | §4.4 (main, p. 7) | Unified clinical effect of rotation (Measured vs. Identity): Native encoder (5 datasets) + BIOT host (4 datasets) |
| Table 4 | §4.5 (main, p. 8) | Coupling-injection design study (4 TUEV blocks incl. pending Torch identity/add) + PAC vs. AAC (5 datasets) + 0.25 s vs. 5 s |
| Table 5 | §4.6 (main, p. 8) | Audited frontend transplants into BIOT and CBraMod (only found cells; BIOT TUSZ single value; no CBraMod TFM column) |
| Table 6 | App. B (p. 13) | Dataset and split specifications (all 6 clinical benchmarks incl. TUAB) |
| Table 7 | App. B (p. 13) | All three TUEV CfFT seeds + 3-seed mean ± SD |
| Table 8 (Table B) | App. B (p. 14) | Controlled same-pipeline comparison on TUSZ, IIIC, CHB-MIT$_{\text{enr}}$ |
| Table 9 | App. B (p. 14) | Reproduced vs. author-reported baselines on TUEV, TUAB, ISRUC |
| Table 10 | App. C (p. 15) | Synthetic 0.25 s known-PAC assay (clean, 10 dB, 0 dB, boundaries) |
| Table 11 | App. D (p. 15) | Two-axis CHB-MIT$_{\text{enr}}$ frozen PAC readout (test/val $R^2$, layers) & PAC-only Closure |
| Table 12 | App. D (p. 16) | Additional TUEV controls (WavePatch, CBraMod stem $\to$ CfFT two-axis $\kappa=0.7381$, 5-arm components, fixed-ckpt interventions) |
| Table 13 | App. D (p. 16) | Frozen PAC erasure vs. shuffled targets on TUEV and two-axis CHB-MIT$_{\text{enr}}$ |
| Table 14 | App. D (p. 17) | Cross-model TUEV tokenizer-level PAC readout (TFM / LaBraM higher on several pairs) |
| Table 15 | App. D (p. 17) | TUEV validation-split clipped PAC readout $R^2$ |
| Table 16 | App. E (p. 17) | Seven-dataset 50 vs. 200 sample moment window sweep |
| Table 17 | App. E (p. 18) | Audited per-seed BIOT and CBraMod host transplant table |
