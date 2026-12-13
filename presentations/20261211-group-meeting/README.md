# 2026-12-11 group meeting figures

`make_figures.py` draws the deck figures from `slide_tables.json`, which holds
the audited numbers from the slide tables (sources are in the deck's speaker
notes). `01_pac_concept.png` uses a synthetic signal. `05_architecture.png` is
rendered from `papers/icml2027/figures/cfft_architecture.pdf`.

`13_feature_profile.png` reads `feature_profile_tables.json`, a copy of the group
tables in `experiments/audits/feature-profile-tuev-20261213.json`.
`14_source_map.png` reads `experiments/audits/tuev-source-attribution-20261213.json`
directly. `operator_trace.py` and `make_operator_figure.py` draw one real TUEV
window; their outputs contain raw EEG and stay under `.local`.
