# Revision 3: what the paper claims, stated exactly (review round 2)

Re-read `main.tex` first (the orchestrator edited several sentences after your last pass). Edit in place. Hard rules as in `WRITER_SPEC.md` ("Hard rules"), numbers only from `NARRATIVE_REPORT.md`, `main_v2_source.tex` or the list at the end of this file. A cold review again scored 4/10. Its two main points change how two claims are worded; the rest is calibration and de-duplication. The main body has about 0.4 page free on page 8; the limit stays 8 pages.

## 1. Why compute coupling at all (Introduction, §3.3, §5.1, §5.2)

The measurement says TUEV coupling is the phase structure of discharge morphology. A reader will ask why a coupling moment is needed when a waveform stem sees the transient directly. Answer it, positively:
- Abstract and Introduction: tokenizers "leave coupling implicit" (not "omit"). State CfFT's goal: an explicit, parameter-free and testable handle on cross-band phase alignment at events, in a compact model; not the only route to accuracy.
- §5.2: add the comparison that makes this concrete: at the tokenizer output, implicit tokenizers also carry PAC information (scratch LaBraM δ–β readout 0.415, reproduced TFM-Tokenizer 0.458, against 0.444 for CfFT; `tab:app-tokenizer-readout`). What rotation changes is measured within one model, against its own no-rotation control.
- §5.1 already has the CBraMod-stem number; keep it.

## 2. The readout gain is not specific to PAC (abstract, contributions, §5.2)

In the preregistered profile, other families rise as well: in seed 2 frequency +0.170 and time domain +0.171 exceed PAC's +0.142; cross-channel rises +0.104 in both seeds (`new:tab:profile`). Say so. The supported claim: rotation raises the linear readout of PAC from the tokens (H1, both seeds) and lowers no other family beyond the margin (H2, 9 of 10); several other families rise too, so the gain is not specific to PAC. Keep "written into the tokens" as the section title; word the abstract and contribution bullet to this claim.

## 3. Consequence (ii) and what Z is at 0.25 s (§3.3 ii, §4.2, §5.3)

- §3.3 (ii) and §4.2: say what the 0.25 s moment is. At this length Z is not an estimator of slow-phase coupling (0.25 s is under one δ cycle); it registers whether fast-band envelopes rise at a consistent phase of the slower bands inside the patch, i.e. the alignment of an event across bands.
- §5.3: report the window comparison as no difference in κ (0.6964 vs 0.6932) with lower balanced accuracy for 5 s (0.5885 vs 0.6124), so the local window is kept for its temporal resolution; the long window returns in §6 as an addition.

## 4. "Phase matters", calibrated (§5.3)

- Among the rotation references tested, only the cross-band coupling phase matches or exceeds no rotation: rotating by own-band phase (−0.1128) or with the edge angles dropped (−0.0516) scores below identity (identity −0.0143 against rotation). So a rotation by the wrong phase hurts, and the coupling phase is the reference that does not. Say exactly that.
- Treat the additive arm symmetrically with AAC: both are single-run differences of about 0.03 in the A100 block (AAC −0.0315 with interval [0.0235, 0.0393] for PAC minus AAC from resampling individual test windows; additive +0.0305, no interval). Additive scored higher with 4,096 added weights; its readout was not measured. Rotation is kept as the zero-parameter form.
- §5.4: keep the title. First sentence: the sign varies with task and with the host encoder (IIIC: −0.0266 native, +0.1175 in BIOT). Then: the BIOT pairs also change adapter and optimization, so we read this as dependence on task and encoder configuration, not as an isolated interaction. Delete the swap/erasure sentence from §5.4 (it stays in Limitations and the appendix).

## 5. Section 6 and repeated caveats

- Abstract: describe T2 instead of naming it: "an extension that adds a second 5 s window and a broadband-alignment scalar scores +0.032 κ above ..." Keep the interval and "single run" once.
- The single-run / no-training-variance / two-components statement appears once in full in §6.1 and once in Limitations. In the abstract and Introduction give only the result, "single run", and that component attribution is under a preregistered test. Do not shorten the §6.1 version.
- §6.3: compress TUSZ to two sentences (reference drop 0.0256; S1 −0.016 on the drop for −0.090 clean AUC-PR, below S0 even on injected data; S2 −0.023 and −0.003; the clean-AUC-PR prediction did not hold). Avoid a widow line at the end of the section.
- §3.1: move the explanation of the −0.0069 validation-only result here (one clause: larger spectral baseline, combined PAC+AAC family) and delete it from §3.3 (i).
- §3.2 last sentence: end positively ("TUEV δ–β coupling is thus broadband and event-carried, the phase structure of discharge morphology rather than interacting rhythms").
- Conclusion: three sentences: what the measurement established; what the tokenizer does (explicit handle, readout, competitive, compact); the extension and that the frozen add-on test attributes its components. Do not end on "or neither".

## 6. Small items

- Abstract: attach "consistent with discharge morphology" to the right statistic: 83.5% of coupled pathological units fit none of the three known mechanisms (nested, waveform, transient). Do not use the word "rows" before §3.2 defines the grid.
- Define the environment names once at first use in §5.3 ("MI210, A100 and L40S denote three hardware and software training environments").
- §4.3: say "zero fusion parameters" once. Refer to design consequences as "consequence (i)", never bare "(i)", near the Proposition.
- §3.1: remove the pointer to `fig:motivation-readout` from the first sentence of results (an appendix figure should not be the first figure cited); point to `app:glance` at the end of the paragraph instead. State in one clause that the §3.1 intervals come from resampling test windows.
- Limitations: add that validation-split tokenizer readout of δ–β and θ–γ is zero in every arm (`tab:app-val-readout`), so the per-pair readout rests on the test split.

## Numbers you may use that are not yet in the main body

- Tokenizer readout on TUEV (test R², δ–β / θ–γ / α–γ): CfFT seed 2 0.444 / 0.257 / 0.231; scratch LaBraM 0.415 / 0.259 / 0.291; reproduced TFM-Tokenizer 0.458 / 0.397 / 0.309 (`tab:app-tokenizer-readout`).
- Profile ΔR² (rotation − identity), seed 0 / seed 2: PAC +0.156 / +0.142; frequency +0.072 / +0.170; time domain +0.109 / +0.171; time–frequency +0.031 / +0.034; complexity +0.043 / +0.087; cross-channel +0.104 / +0.104 (`new:tab:profile`).
- Additive arm: 4,096 added weights.

After editing run `tectonic main.tex`; "Impact Statement" must start on page 9. Update `WRITER_NOTES.md` and report completion.
