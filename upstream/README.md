# Reference repositories

This folder records the original-author code that the baselines and the PAC
probes depend on. The code itself is not committed: checkouts go to the ignored
`vendor/` directory, and released weights stay outside Git.

| File | Contents |
|---|---|
| [sources.json](sources.json) | Author repositories pinned to exact commits, with the entry files the native launchers require |
| [pac_probe_sources.json](pac_probe_sources.json) | Libraries, papers and code that the PAC probes import or adapt, with what each one is used for |

List the pinned sources, or restore one at its recorded commit:

```bash
python scripts/fetch_upstream.py
python scripts/fetch_upstream.py biot
```

The [fetcher](../scripts/fetch_upstream.py) clones into `vendor/<directory>`,
checks that the entry files exist, and refuses to touch an existing checkout at
a different commit or with local changes. Entry points, task adaptations and
commands are in the [baseline reproduction guide](../docs/UPSTREAM.md).

## Pinned author repositories

| Key | Repository at the pinned commit | Native entry under `scripts/rebuild/` |
|---|---|---|
| `biot` | [ycq091044/BIOT @ d138e32](https://github.com/ycq091044/BIOT/tree/d138e32634e52ae9fa6ec98ac9c4087b14ca869a) | `native_biot_entry.py` (BIOT and FFCL) |
| `cbramod` | [wjq-learning/CBraMod @ b9e9610](https://github.com/wjq-learning/CBraMod/tree/b9e961003214326972c567eff390e75b0287e32a) | `native_cbramod_entry.py`, `native_cbramod_clinical_entry.py` |
| `eegconformer` | [eeyhsong/EEG-Conformer @ 9ae149b](https://github.com/eeyhsong/EEG-Conformer/tree/9ae149ba62487ceae723277d13adac27837113d2) | `native_eegconformer_clinical_entry.py` |
| `eegpt` | [BINE022/EEGPT @ a0e0a8f](https://github.com/BINE022/EEGPT/tree/a0e0a8fad729e2ecf4eedb3a81548a6e6d48a705) | `run_eegpt_chb_official.py`, `run_eegpt_tuev_official.py` |
| `labram` | [935963004/LaBraM @ c431221](https://github.com/935963004/LaBraM/tree/c431221e6cfd23dbfa9950e0180682fb322b0548) | `run_labram_original.py` |
| `reve` | [elouayas/reve_eeg @ 06a7059](https://github.com/elouayas/reve_eeg/tree/06a7059a07c3dabd80aee60c3dbc1eca4bdbe1c7) | `run_reve_native.py` |
| `tfm` | [Jathurshan0330/TFM-Tokenizer @ 2d6da48](https://github.com/Jathurshan0330/TFM-Tokenizer/tree/2d6da482b16dabbb2ebec808fa9f505fc6f367c4) | `run_tfm_chain.py`, `run_tfm_stage.py` |

## Which code produced the baseline rows in the ledger

Baseline rows in [runs.csv](../experiments/runs.csv) come from two generations
of code. Use `source_ref` to tell them apart.

| Generation | Rows | Code |
|---|---|---|
| August–September 2026 campaign | `source_ref` under `145:/data2/zz5070/CFM4EEG-a128-r1-20260916/`. This covers most baseline rows, including every strongest-baseline mean in the [AAC comparison](../experiments/audits/cfft-aac-control-20261123.md) | The project trainer with one adapter per model, removed from `main` in `02740ee` (2026-10-22). The last version is at [`8f00224`](https://github.com/Joni-z/CFM4EEG/tree/8f0022413dfe548321289fbb02a4906f58087bca/paclock_bench/models) |
| October 2026 native rebuild | The `CFM4EEG-rebuild-20261021` workspace, including results later collected into Mac mini maintenance records. Run names usually carry a date tag such as `rebuild20261021`, `native20261025` or `official_20261022` | The author entry points above, launched through [`scripts/rebuild/`](../scripts/rebuild/) |

The campaign's foundation-model adapters imported author code from
`vendor/<name>` but did not record which commit was checked out, so the pinned
commits above apply to the native rebuild only. CSBrain is the exception: its
adapter names the commit it was written against. The BIOT-repository light
models were copied into the project, and EEGNet-v4 came from braindecode.

| Model | Author source | Campaign adapter at `8f00224` | Native entry |
|---|---|---|---|
| BIOT | ycq091044/BIOT | [`foundation/biot_adapter.py`](https://github.com/Joni-z/CFM4EEG/blob/8f0022413dfe548321289fbb02a4906f58087bca/paclock_bench/models/foundation/biot_adapter.py) | Yes |
| FFCL | BIOT repository, `model/ffcl.py` | [`baselines/light_supervised.py`](https://github.com/Joni-z/CFM4EEG/blob/8f0022413dfe548321289fbb02a4906f58087bca/paclock_bench/models/baselines/light_supervised.py) with the model files copied verbatim into [`baselines/biot_official/`](https://github.com/Joni-z/CFM4EEG/tree/8f0022413dfe548321289fbb02a4906f58087bca/paclock_bench/models/baselines/biot_official) | Yes |
| SPaRCNet, ContraWR, CNN-Transformer, ST-Transformer | BIOT repository, `model/` | Same as FFCL | No |
| CBraMod | wjq-learning/CBraMod | [`foundation/cbramod_adapter.py`](https://github.com/Joni-z/CFM4EEG/blob/8f0022413dfe548321289fbb02a4906f58087bca/paclock_bench/models/foundation/cbramod_adapter.py) | Yes |
| LaBraM | 935963004/LaBraM | [`foundation/labram_adapter.py`](https://github.com/Joni-z/CFM4EEG/blob/8f0022413dfe548321289fbb02a4906f58087bca/paclock_bench/models/foundation/labram_adapter.py) | Yes |
| EEGPT | BINE022/EEGPT | [`foundation/eegpt_adapter.py`](https://github.com/Joni-z/CFM4EEG/blob/8f0022413dfe548321289fbb02a4906f58087bca/paclock_bench/models/foundation/eegpt_adapter.py) and [`channel_adapt.py`](https://github.com/Joni-z/CFM4EEG/blob/8f0022413dfe548321289fbb02a4906f58087bca/paclock_bench/models/foundation/channel_adapt.py) | Yes |
| REVE | elouayas/reve_eeg; weights from Hugging Face `brain-bzh/reve-base` | [`foundation/reve_adapter.py`](https://github.com/Joni-z/CFM4EEG/blob/8f0022413dfe548321289fbb02a4906f58087bca/paclock_bench/models/foundation/reve_adapter.py) | Yes |
| TFM-Tokenizer | Jathurshan0330/TFM-Tokenizer | [`foundation/tfm_adapter.py`](https://github.com/Joni-z/CFM4EEG/blob/8f0022413dfe548321289fbb02a4906f58087bca/paclock_bench/models/foundation/tfm_adapter.py) | Yes |
| CSBrain | [yuchen2199/CSBrain](https://github.com/yuchen2199/CSBrain) @ `185aee5`; weights from the authors' Google Drive release | [`foundation/csbrain_adapter.py`](https://github.com/Joni-z/CFM4EEG/blob/8f0022413dfe548321289fbb02a4906f58087bca/paclock_bench/models/foundation/csbrain_adapter.py) | No |
| EEGNet-v4 | braindecode 0.8 `EEGNetv4` | [`baselines/braindecode_models.py`](https://github.com/Joni-z/CFM4EEG/blob/8f0022413dfe548321289fbb02a4906f58087bca/paclock_bench/models/baselines/braindecode_models.py) | No |
| EEG-Conformer | braindecode 0.8 `EEGConformer` in the campaign; eeyhsong/EEG-Conformer in the rebuild | Same as EEGNet-v4 | Yes |

Rows for a host model with the project frontend attached, such as
`cbramod_paclockfe宿主转接` or `quad_range前端 → biot`, are project
experiments rather than baselines. Their adapters sit in the same folder at
`8f00224`.

## Local copies on the Mac mini

`vendor/` is not kept on the Mac mini; restore a repository with the fetcher
when it is needed. `.local/workspace/official-eeg-conformer/` is an
EEG-Conformer checkout at the pinned commit `9ae149b`. Weights, `vendor/`
checkouts on the clusters and other local copies stay outside Git.
