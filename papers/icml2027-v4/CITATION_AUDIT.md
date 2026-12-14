# Citation Audit

- Verdict: **PASS** (`all_keep_after_fix`)
- Reviewer: claude-fable-5-2 (fresh Fable subagent; same family as the executor, so provisional)
- Traces: `.aris/traces/citation-audit/`
- Generated: 2026-12-14T23:04:15Z

56 cited entries: 54 KEEP and 2 FIX at one citation site (the Related Work sentence attributed the PAC-bispectrum link to Sigl & Chamoun 1994 and Mallat et al. 2019; reworded so only Kovach et al. 2018 carries it). 40 of 56 entries verified online, including the six new ones (Kramer 2008, Lozano-Soldevilla 2016, Gerber 2016, Jensen 2016, Hirsch 2021, Kane 2017); no metadata error. Context checks passed for the waveform-as-confound literature, Cole & Voytek 2017, Kane 2017 durations, Hirsch 2021, Tang et al. and DeeperBrain. Six uncited entries were removed from the bib.

## Details

```json
{
 "note": "Reviewer is a fresh Fable subagent (Agent tool, model 'fable'), same family as the executor, so the result is provisional. By the paper owner's decision, seed counts, absent caveats and pending results were out of scope.",
 "counts": {
  "KEEP": 54,
  "FIX": 2,
  "REPLACE": 0,
  "REMOVE": 0,
  "verified_online": 40,
  "cited": 56
 },
 "fixes_applied": [
  "Related Work bispectrum sentence reworded",
  "'nearly regular intervals' (Hirsch 2021)",
  "'phase--amplitude decoders'",
  "abstract: 'a confound to control for'",
  "removed uncited entries: dehemptinne2015therapeutic, lisman2013theta, perez2018film, sakakura2023developmental, tang2026conference, wei2025coupled"
 ],
 "non_blocking": [
  "the memory/sleep/epilepsy citations support PAC, not AAC",
  "wang2026deeperbrain is not pinned to v2"
 ]
}
```
