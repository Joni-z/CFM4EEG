# Revision 1: compress the main body to 8 pages, and fix six points

Re-read `main.tex` first: the orchestrator changed it after your draft (the operator-trace figure and the add-on schematic moved to the appendix; several captions changed). Edit the current file in place. Same hard rules as before.

## Why

The main body (abstract through Conclusion) now ends 60% down page 10. The limit is 8 pages. About 1,600 words must leave the main body. Cut by removing repetition and secondary detail, never by weakening the chain of reasoning: every step of the story must still say why it follows. Detail that is removed must already exist in the appendix or be moved there.

## New word targets (hard upper bounds)

| Slot | Now | Target |
|---|---:|---:|
| Abstract | 209 | 190 |
| §1 Introduction | 730 | 520 |
| §2 Related Work | 215 | 150 |
| §3 lead | 30 | one sentence |
| §3.1 | 197 | 140 |
| §3.2 | 315 | 240 |
| §3.3 | 313 | 250 |
| §4 Method prose (equations unchanged) | 957 | 620 |
| §5 lead | 45 | 25 |
| §5.1 | 270 | 180 |
| §5.2 | 303 | 200 |
| §5.3 | 313 | 220 |
| §5.4 | 211 | 130 |
| §6 lead | 94 | 60 |
| §6.1 | 313 | 240 |
| §6.2 | 436 | 300 |
| §6.3 | 173 | 130 |
| §7 Limitations | 174 | 130 |
| §8 Conclusion | 107 | 75 |

Where to find the words:
- §1: the Introduction repeats numbers that the abstract and §3 already give. Keep in §1 only: κ 0.344 and +0.102; 4.37×; 0.1%; 0.7134 with 0.6988 and 0.7680; the T2 result with its three facts in one sentence. Contribution bullets: one line each.
- §3.1: drop the split sizes and regression details (they are in `app:data` and `new:app:origins`); keep the result numbers.
- §3.2: give occupancy for all units and for pathological units; the normal and non-brain splits are in the figure.
- §4: shorten the filterbank paragraph to three sentences; delete the paragraph after the Proposition (it restates it); move the training recipe and augmentation list out of §4.4 into a new paragraph "Training recipe" at the end of the first appendix section (`app:impl`), leaving one sentence and a pointer in §4.4. You may edit `app:impl` for this purpose only.
- §5.1: one sentence for the shared-protocol results; do not list baseline names twice.
- §5.2: the per-pair numbers are in `tab:phase`; cite the table and give only δ–β (0.154 → 0.444) and the CHB-MIT δ–β values.
- §5.3: drop restated absolute κ values that are in `tab:phase`; keep differences and intervals.
- §5.4: signs with one number each; the detail is in `tab:rotation-effect`.
- §6.2: arm definitions are in `tab:addon` and `app:addon`; in the text give the logic (frozen reference, neutral start, matched twins, what each twin removes), the metric, P1–P5 in one sentence, the failure conditions in one sentence, the order of commitments and the pilot in one sentence, and the two `\pending` sentences. Point to `fig:addon` in the appendix.
- §7: plain prose, no "First... Second..." enumeration and no opening sentence that counts the limitations.

## Corrections

1. §3.2 and §6.1: the duration and broadband figures (10.4 / 33.7 / 55.9% brief / intermediate / sustained; 59.8% high broadband; 77.1% not carrier-locked; median nine slow cycles) describe **all coupled pathological δ–β units**, not only the unassigned ones. Say "coupled pathological units are mostly sustained or intermediate in duration, broadband-aligned and not carrier-locked", and that the 83.5% that fit none of the three rows are consistent with repeated broadband complexes of discharge morphology (a post hoc description; the synthetic validation set had no such class).
2. §1: do not write "83.5% of coupled pathological units are sustained or intermediate broadband complexes". Write that 83.5% of coupled pathological units fit none of the three known mechanism rows and are consistent with repeated broadband complexes of discharge morphology.
3. Abstract: replace "lifts TUEV κ by +0.032" with wording that does not assert a causal lift: T2 scores +0.032 κ above its same-environment reference in a single run (paired test-window 95% interval [+0.001, +0.065]).
4. §5.3: "confirming that cross-band phase alignment matters" is too strong for single runs. Write that the two ablations indicate it, in these single runs.
5. §6.2: the step-0 check was a separate job before the pilot; write "recorded 0.0 for arms A and B before the pilot".
6. Metric name: use "AUC-PR" everywhere in the prose (the appendix tables keep their own labels).

## Keep

- The three-fact statement about T2, complete, in §6.1.
- The counter-evidence sentence in §5.1 (identity 0.6991; CBraMod stem 0.7381).
- The within-class boundary in §5.2 (at most 0.068).
- The sentence in §4.3 on why the main model rotates although the additive arm scored higher.
- Every scope qualifier at its claim (single run, seed, same environment, TUEV, δ–β).

When done, update `WRITER_NOTES.md` with the new word counts and report completion.
