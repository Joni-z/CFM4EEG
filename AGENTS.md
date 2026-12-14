# Repository working rules

- Use `Zhizhe` as both Git author and committer. Do not add co-author trailers.
- On a day with changes, review the diff, run the relevant checks, and commit
  completed work before ending the session. Do not create empty daily commits.
- `origin` is Joni-z/CFM4EEG, which holds this line since 2026-12-02. Push
  completed, reviewed commits to `origin/main` before ending the session so
  GitHub reflects the current code and documentation. Never force-push: links
  in both repositories point at the pre-split commit `1f1cc1d`. The
  demodulation line uses Joni-z/Demodulation.
- Keep `main` as the active development branch. Remove completed or superseded
  branches after checking their contents and preserving any unique history in
  an external Git bundle. Keep raw EEG, checkpoint files, runtimes and old
  workspaces under ignored `.local/`; publish result metadata and indexes in
  `experiments/`.
- Keep changes small and traceable to original implementations. Never rewrite
  a frozen execution release or replace recorded experiment results during
  repository maintenance.
- On 145, do not terminate any job. Do not submit or modify jobs on GPUs 0–3;
  use only GPUs 4–7 with sufficient free memory, preserving existing workloads.

## Scope

- This repository holds the CFM operator line: PAC/AAC/CFC operators, Couplet
  (the model; named CfFT in code, configurations, run names and earlier
  records, which keep that name), readout, Erase, Closure, `papers/icml2027`,
  `papers/pac` and `presentations/pac.pptx`. New writing goes to `papers/icml2027`; `papers/pac` is
  the earlier CVPR draft.
- Every model of this line uses the two-axis encoder. Three-axis runs belong to
  the `demodulation` repository. Do not use three-axis numbers as results here;
  `papers/pac/evidence/` lists the ones removed from the manuscript.

## Canonical project location

- On the Mac mini this checkout is `/Users/mr.z/Projects/CFM4EEG/cfm-operator`,
  next to `/Users/mr.z/Projects/CFM4EEG/demodulation`. Do not create other
  CFM4EEG/PACLock workspaces. The parent folder is itself the pre-split checkout,
  frozen at `1f1cc1d`: do not commit, pull or push there.
- `.local` links to `/Users/mr.z/Projects/CFM4EEG/.local`, shared by both
  repositories. Put new results in `.local/workspace/maintenance/op-*`; the other
  line uses `dm-*`. Preserve recorded source paths in frozen documents; consult
  `.local/workspace/maintenance/project-consolidation-20261108/move-map.json`
  when locating moved local files.
- The ledger is `experiments/runs.csv`; its workbook, dataset pages and
  `two-axis.md` are derived views. It publishes this line's records and the
  shared baselines, as assigned in `experiments/ownership/`. Before comparing
  results, check protocol, initialization, recipe and metric definitions.
- After importing completed results, rebuild with the four scripts documented
  in `experiments/README.md`, verify record preservation, and commit the result
  metadata. Never upload raw EEG, checkpoint binaries, environments or
  credentials to Git.
- The 1,384 shared baseline rows are frozen at `1f1cc1d`. Before adding or
  correcting a baseline, or changing code both repositories carry (such as
  `paclock_bench`), tell the Demodulation coordinator.

## Documentation

- Five core documents in `docs/` are the entry points: `1-motivation.md`,
  `2-method-data.md`, `3-experiments.md`, `4-decisions.md`, `5-progress.md`.
  Keep them current instead of creating new top-level pages.
- A new result gets its raw report in `experiments/audits/`, a card in
  `3-experiments.md` (data, config, seed, hardware, checkpoint or record_id,
  metric definition, numbers copied from the source) and an update in
  `5-progress.md`. A new decision or dropped idea goes into `4-decisions.md`
  with its evidence and a reopen condition.
- Other pages in `docs/` are reference or archived pages kept for existing
  links; see `docs/README.md`.
