# TUSZ 实验记录

[返回总入口](../README.md)

共 131 条记录。[完整精度及来源 CSV](tusz.csv)。
同一表中的数据协议、模型版本和训练配置可能不同，请先核对协议；本页不选择最佳 seed、不合并跨协议成绩。
空白表示原记录缺失；没有测试结果的训练记录保留空白。显示六位小数，CSV 保留原始精度。

## protocol_not_bound（128 条）

| 记录 ID | 模型 / run | 初始化 | seed | 状态 / 类型 | κ | PR-AUC | AP | AUROC | Bal. acc. | wF1 |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `947eb4fdaa7feb6734b0` | Duplex<br>tusz-cf2_v0 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.643820 |  | 0.919996 | 0.581407 |  |
| `05a62c1de050dd303adc` | Duplex<br>tusz-cf2_v0d192 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.611500 |  | 0.919182 | 0.615204 |  |
| `315242425c0bc2721c95` | Duplex<br>tusz-cf2_v0d192cs | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.642908 |  | 0.925903 | 0.587537 |  |
| `268851613a07dfb3726a` | Duplex<br>tusz-cf2_v1 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.612043 |  | 0.914643 | 0.594871 |  |
| `be79ef994a3ae5d42ff3` | Duplex<br>tusz-cf2_v1d256 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.631090 |  | 0.929922 | 0.599129 |  |
| `5e2df7ccdfe9eb353c49` | Duplex<br>tusz-cf2_v1d256 | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.598312 |  | 0.917407 | 0.684380 |  |
| `bb596bdf87b05db8ed39` | Duplex<br>tusz-cf2_v1d256 | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.594036 |  | 0.913053 | 0.610453 |  |
| `460f0038a1acb660b35f` | Duplex<br>tusz-cf2_v2 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.590699 |  | 0.911335 | 0.541357 |  |
| `e7bbf6a0696b4806d767` | Duplex-F192<br>tusz-cf2_v1d192_ptR | checkpoint_loaded | 0 | completed_record<br>clinical_run |  | 0.561019 |  | 0.910892 | 0.579170 |  |
| `99f4d9f70f1b53f990c0` | Duplex-F192<br>tusz-cf2_v1d192 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.697947 |  | 0.928480 | 0.690105 |  |
| `e7c7685e3bce4fa0abc6` | Duplex-F192<br>tusz-cf2_v1d192 | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.626045 |  | 0.922128 | 0.610267 |  |
| `1246153c8837fc5e1c96` | Duplex-F192<br>tusz-cf2_v1d192 | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.715944 |  | 0.932776 | 0.716665 |  |
| `3b1a4df77c4823fd80ac` | Duplex-F192<br>tusz-cf2_v3 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.671077 |  | 0.920752 | 0.557011 |  |
| `80eb2cc8e8cc09bd4267` | Duplex-F192 / own<br>tusz-cf2_v1d192own | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.578417 |  | 0.912892 | 0.569486 |  |
| `27d439378acbb56d76c9` | Duplex-F192 / own<br>tusz-cf2_v1d192own | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.611450 |  | 0.927156 | 0.610460 |  |
| `d9c97eec142739ca2e05` | Duplex-F192 / own<br>tusz-cf2_v1d192own | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.641871 |  | 0.921841 | 0.686212 |  |
| `3a0d527cd2686f53f7ea` | Quad-Range<br>tusz-range_twoaxis_measured_20260917 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.658069 |  | 0.924474 | 0.667596 |  |
| `d82efb2ce207b7185258` | Quad-Range<br>tusz-range_twoaxis_measured_m200_20260917 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.646058 |  | 0.920029 | 0.694407 |  |
| `d59adeb33e75a22ff2e6` | Quad-Range<br>tusz-select_artifactmix_torch_20261214 | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.588502 | 0.588570 | 0.918034 | 0.661328 |  |
| `1fd0b967f42817492afb` | Quad-Range<br>tusz-select_reference_torch_20261214 | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.678728 | 0.678772 | 0.930936 | 0.657597 |  |
| `411b0fb102efe3081644` | Quad-Range<br>tusz-select_sourcegate_torch_20261214 | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.655638 | 0.655685 | 0.926559 | 0.631871 |  |
| `ca8c8b2ed0c1a0124e1b` | Quad-Range<br>tusz-twoaxis_aac_torch_20261124 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.642676 | 0.642726 | 0.923600 | 0.583791 |  |
| `fb38f043c08151b8fe79` | Quad-Range / identity<br>tusz-twoaxis_identity_torch_20261203 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.652641 | 0.652711 | 0.935897 | 0.634389 |  |
| `da427aada98cfcc82cb3` | biot<br>tusz-biot_prest16 | checkpoint_loaded | 0 | completed_record<br>clinical_run |  | 0.367314 |  | 0.844381 | 0.576281 |  |
| `6faf471a208b7cc0ec17` | biot<br>tusz-biot_prest16 | checkpoint_loaded | 1 | completed_record<br>clinical_run |  | 0.351312 |  | 0.847579 | 0.587745 |  |
| `1950811011d4bc12bf6b` | biot<br>tusz-biot_prest16 | checkpoint_loaded | 2 | completed_record<br>clinical_run |  | 0.295092 |  | 0.822753 | 0.526164 |  |
| `d4a7655d9022056572da` | biot<br>tusz-biot_scratch | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.318617 |  | 0.822373 | 0.689111 |  |
| `4b9f237e0a9605dda43f` | biot<br>tusz-biot_scratch | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.368232 |  | 0.843648 | 0.589462 |  |
| `87bbe46db0238701a101` | biot<br>tusz-biot_scratch | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.355556 |  | 0.810832 | 0.568310 |  |
| `afd2c2a57738600ff051` | biot_tfm_host宿主转接<br>tusz-biot_tfm_host_20260918 | not_explicitly_recorded | 0 | incomplete_status_unknown<br>training_progress |  |  |  |  |  |  |
| `5e8e3c3280714a9f5d11` | cbramod<br>tusz-cbramod_pac | pretrained | 0 | completed_record<br>clinical_run |  | 0.468680 |  | 0.853471 | 0.565439 |  |
| `365f473ce7fdb59c75e4` | cbramod<br>tusz-cbramod_pac | pretrained | 1 | completed_record<br>clinical_run |  | 0.395539 |  | 0.850739 | 0.592523 |  |
| `f8973308d7f340fc5f41` | cbramod<br>tusz-cbramod_pac | pretrained | 2 | completed_record<br>clinical_run |  | 0.529362 |  | 0.894789 | 0.514107 |  |
| `610dc22849c2331ab975` | cbramod<br>tusz-cbramod_pretrained | pretrained | 0 | completed_record<br>clinical_run |  | 0.353415 |  | 0.812053 | 0.516212 |  |
| `8553ad47357c2a4beb49` | cbramod<br>tusz-cbramod_pretrained | pretrained | 0 | completed_record<br>clinical_run |  | 0.413876 |  | 0.846413 | 0.646755 |  |
| `60e088cc17eeef87cba2` | cbramod<br>tusz-cbramod_pretrained | pretrained | 1 | completed_record<br>clinical_run |  | 0.406074 |  | 0.856053 | 0.596034 |  |
| `83e62f3b0861a91a8c70` | cbramod<br>tusz-cbramod_pretrained | pretrained | 1 | completed_record<br>clinical_run |  | 0.393325 |  | 0.814874 | 0.574050 |  |
| `3927ddadf76e089ec797` | cbramod<br>tusz-cbramod_pretrained | pretrained | 2 | completed_record<br>clinical_run |  | 0.483106 |  | 0.853524 | 0.661164 |  |
| `c79d9de5d0b1bc160ef5` | cbramod<br>tusz-cbramod_pretrained | pretrained | 2 | completed_record<br>clinical_run |  | 0.401656 |  | 0.815049 | 0.603162 |  |
| `479356dbcb7dce4dbe47` | cbramod<br>tusz-cbramod_ptn_ds4 | scratch | 0 | completed_record<br>clinical_run |  | 0.302287 |  | 0.863991 | 0.562545 |  |
| `0d59a1cfbe6bb3589dd9` | cbramod<br>tusz-cbramod_ptn_tuegc | scratch | 0 | completed_record<br>clinical_run |  | 0.491356 |  | 0.862744 | 0.623537 |  |
| `6ee7287dea35c4012be6` | cbramod<br>tusz-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run |  | 0.518430 |  | 0.903617 | 0.611919 |  |
| `9a9a2636f85d456878de` | cbramod<br>tusz-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run |  | 0.466215 |  | 0.844170 | 0.622856 |  |
| `b4001c67b79bb0fd8e07` | cbramod<br>tusz-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run |  | 0.474964 |  | 0.864855 | 0.601557 |  |
| `c57954a435f9219f9d06` | cbramod<br>tusz-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run |  | 0.460054 |  | 0.846562 | 0.629430 |  |
| `888738b3e7327cdafd13` | cbramod<br>tusz-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run |  | 0.508936 |  | 0.894374 | 0.556466 |  |
| `96f21fc9341e7c1ad4c9` | cbramod<br>tusz-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run |  | 0.515624 |  | 0.874281 | 0.615032 |  |
| `99c39400362199156de0` | cbramod<br>tusz-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run |  | 0.540054 |  | 0.910634 | 0.580987 |  |
| `c32623c6d92d22c172a3` | cbramod<br>tusz-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run |  | 0.540054 |  | 0.910634 | 0.580987 |  |
| `4412f225d2e19aaa2b0f` | cbramod<br>tusz-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run |  | 0.480447 |  | 0.864457 | 0.646711 |  |
| `877c2e6214315e7e6987` | cbramod<br>tusz-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run |  | 0.514138 |  | 0.869422 | 0.557707 |  |
| `94860d3b90b0ea9f0add` | cbramod<br>tusz-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run |  | 0.453859 |  | 0.894231 | 0.564300 |  |
| `bff48d48b1185487a87d` | cbramod<br>tusz-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run |  | 0.439191 |  | 0.871187 | 0.524405 |  |
| `c66909241a891980d3fe` | cbramod_paclockfe宿主转接<br>tusz-cbramod_add_cpl | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.383862 |  | 0.833952 | 0.533505 |  |
| `b337da24bfd3b77d68de` | cbramod_paclockfe宿主转接<br>tusz-cbramod_add_cpl | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.410590 |  | 0.858527 | 0.543949 |  |
| `dcc1cd7956f2044afcec` | cbramod_paclockfe宿主转接<br>tusz-cbramod_add_cpl | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.442292 |  | 0.837339 | 0.561659 |  |
| `8ad9543792cc9b1c3758` | cbramod_paclockfe宿主转接<br>tusz-cbramod_add_cplmean | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.379300 |  | 0.862924 | 0.565774 |  |
| `48ee248b87b0acfe5246` | cbramod_paclockfe宿主转接<br>tusz-cbramod_add_raw | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.476237 |  | 0.871435 | 0.552743 |  |
| `3f965c73409dc9879b90` | cbramod_paclockfe宿主转接<br>tusz-cbramod_add_raw | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.419597 |  | 0.834959 | 0.563147 |  |
| `dfa198f2435bdb93819b` | cbramod_paclockfe宿主转接<br>tusz-cbramod_add_raw | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.474399 |  | 0.839351 | 0.607172 |  |
| `bc5f4bde5caf5fe20a4d` | cbramod_paclockfe宿主转接<br>tusz-cbramod_crofremo_bands | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.474738 |  | 0.857418 | 0.656381 |  |
| `a105973e0f5fb9aaa099` | cbramod_paclockfe宿主转接<br>tusz-cbramod_crofremo_bands | not_explicitly_recorded | 1 | budget_truncated<br>clinical_run |  | 0.395023 |  | 0.835700 | 0.567581 |  |
| `21c309262cc2d7ce42f6` | cbramod_paclockfe宿主转接<br>tusz-cbramod_crofremo_bands | not_explicitly_recorded | 2 | budget_truncated<br>clinical_run |  | 0.393067 |  | 0.846075 | 0.579334 |  |
| `bbc54fae575b8aa250c4` | cbramod_paclockfe宿主转接<br>tusz-cbramod_rawfe_bands | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.422339 |  | 0.856564 | 0.528968 |  |
| `6e7de790fdd8ad7afe8f` | cnn_transformer<br>tusz-cnn_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.149330 |  | 0.796981 | 0.500000 |  |
| `645bfb306859e3a39940` | cnn_transformer<br>tusz-cnn_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.455409 |  | 0.870243 | 0.601540 |  |
| `b1f4ef06e2939843d092` | cnn_transformer<br>tusz-cnn_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.507275 |  | 0.869372 | 0.515149 |  |
| `0cdee5680ba77651d791` | contrawr<br>tusz-contrawr | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.518820 |  | 0.890833 | 0.564926 |  |
| `3d83e1f3be030d43e103` | contrawr<br>tusz-contrawr | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.484941 |  | 0.883935 | 0.540563 |  |
| `5b8e5f781a33b963ac91` | contrawr<br>tusz-contrawr | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.509209 |  | 0.886490 | 0.574836 |  |
| `8dec2150ae7443119796` | csbrain<br>tusz-csbrain_pretrained | pretrained | 0 | completed_record<br>clinical_run |  | 0.620660 |  | 0.918005 | 0.644389 |  |
| `ac4d55d16f6e554d6763` | csbrain<br>tusz-csbrain_pretrained | pretrained | 1 | completed_record<br>clinical_run |  | 0.388905 |  | 0.878709 | 0.556137 |  |
| `96ba508d299a845fb4c2` | csbrain<br>tusz-csbrain_pretrained | pretrained | 2 | completed_record<br>clinical_run |  | 0.541377 |  | 0.866217 | 0.661713 |  |
| `38532ca15234a2b20dc1` | eegconformer<br>tusz-eegconformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.362378 |  | 0.833553 | 0.500000 |  |
| `abacc808243190ecbea0` | eegconformer<br>tusz-eegconformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.298536 |  | 0.836223 | 0.500000 |  |
| `c996e954db33a20e9296` | eegconformer<br>tusz-eegconformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.296101 |  | 0.785888 | 0.564773 |  |
| `69ac186649fa3528cd88` | eegconformer<br>tusz-eegconformer_t1 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.362378 |  | 0.833553 | 0.500000 |  |
| `b975c2adce336dee30bb` | eegconformer<br>tusz-eegconformer_t2 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.209419 |  | 0.738658 | 0.500000 |  |
| `586e417aede9a830fa40` | eegconformer<br>tusz-eegconformer_t3 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.271688 |  | 0.762474 | 0.500000 |  |
| `54e66e3a483548238bc3` | eegconformer<br>tusz-eegconformer_t4 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.306017 |  | 0.827944 | 0.500000 |  |
| `eb6d12c1ed2f751e64b7` | eegnet<br>tusz-eegnet | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.459820 |  | 0.868291 | 0.533879 |  |
| `3ae33d96583c0325461f` | eegnet<br>tusz-eegnet | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.496961 |  | 0.874230 | 0.518056 |  |
| `79fd85058e58173caec6` | eegnet<br>tusz-eegnet | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.519619 |  | 0.875624 | 0.512523 |  |
| `f6107d90d6a68c5776ee` | eegnet<br>tusz-eegnet_t1 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.459820 |  | 0.868291 | 0.533879 |  |
| `a4551de3186ba0396054` | eegnet<br>tusz-eegnet_t2 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.390320 |  | 0.868122 | 0.527539 |  |
| `2fea64bf13378134a6be` | eegnet<br>tusz-eegnet_t3 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.389328 |  | 0.869968 | 0.508193 |  |
| `dcaf117031996776d581` | eegnet<br>tusz-eegnet_t4 | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.294291 |  | 0.861318 | 0.502576 |  |
| `721494c8317e1a7f8084` | eegpt<br>tusz-eegpt_pretrained | pretrained | 0 | completed_record<br>clinical_run |  | 0.526850 |  | 0.853680 | 0.519401 |  |
| `e0902cf70d20dbe381da` | eegpt<br>tusz-eegpt_pretrained | pretrained | 0 | completed_record<br>clinical_run |  | 0.625661 |  | 0.895408 | 0.679572 |  |
| `8de9de33971324f5ff76` | eegpt<br>tusz-eegpt_pretrained | pretrained | 1 | completed_record<br>clinical_run |  | 0.510166 |  | 0.879188 | 0.707395 |  |
| `f5f697b81615e1a9bf32` | eegpt<br>tusz-eegpt_pretrained | pretrained | 1 | completed_record<br>clinical_run |  | 0.510166 |  | 0.879188 | 0.707395 |  |
| `196eaa1f186e5c56a7a1` | eegpt<br>tusz-eegpt_pretrained | pretrained | 2 | completed_record<br>clinical_run |  | 0.513344 |  | 0.876179 | 0.526505 |  |
| `d0bd2f242585b5e3b183` | eegpt<br>tusz-eegpt_pretrained | pretrained | 2 | completed_record<br>clinical_run |  | 0.498040 |  | 0.871593 | 0.589079 |  |
| `b3aaa8600027056505a4` | feat_best<br>tusz-feat_best | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.238384 |  | 0.803511 | 0.741219 |  |
| `ee50e8bad007f24fc6fb` | feat_best<br>tusz-feat_best | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.238384 |  | 0.803511 | 0.741219 |  |
| `604adaad655d147a4c85` | feat_best<br>tusz-feat_best | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.238384 |  | 0.803511 | 0.741219 |  |
| `d456fc83a27c8c9ca162` | ffcl<br>tusz-ffcl | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.551146 |  | 0.901960 | 0.556802 |  |
| `e314b76e4456a7cb59b1` | ffcl<br>tusz-ffcl | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.512603 |  | 0.880105 | 0.616292 |  |
| `e38da982742161ac1267` | ffcl<br>tusz-ffcl | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.570867 |  | 0.895071 | 0.612798 |  |
| `093c841e57d8fe63b439` | labram<br>tusz-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run |  | 0.482750 |  | 0.887013 | 0.650642 |  |
| `feaf86d21ce2fabc74a9` | labram<br>tusz-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run |  | 0.518577 |  | 0.879086 | 0.616040 |  |
| `2703acde2a19859f9ef1` | labram<br>tusz-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run |  | 0.424925 |  | 0.839869 | 0.575060 |  |
| `264f9d92d24e16e64898` | labram<br>tusz-labram_scratch | scratch | 0 | completed_record<br>clinical_run |  | 0.420129 |  | 0.844366 | 0.553654 |  |
| `f03bf4b69503f9a371ac` | labram<br>tusz-labram_scratch | scratch | 1 | completed_record<br>clinical_run |  | 0.503633 |  | 0.879407 | 0.569208 |  |
| `80c0731f3e69966ed81d` | labram<br>tusz-labram_scratch | scratch | 2 | completed_record<br>clinical_run |  | 0.501964 |  | 0.848863 | 0.621485 |  |
| `4aa12c685b849f03a399` | quad_range前端 → biot<br>tusz-biot_range_identity_sean | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.391380 |  | 0.828635 | 0.550302 |  |
| `42cee98bb3a2f133ab23` | quad_range前端 → biot<br>tusz-biot_range_measured_sean | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.395825 |  | 0.845083 | 0.516547 |  |
| `1a41fa1a998a0dedff35` | quad_range前端 → cbramod<br>tusz-cbramod_range_measured_sean | scratch | 0 | incomplete_status_unknown<br>training_progress |  |  |  |  |  |  |
| `cb66e133c663728dcf11` | reve<br>tusz-reve_pretrained | pretrained | 0 | completed_record<br>clinical_run |  | 0.436975 |  | 0.878240 | 0.534980 |  |
| `0962c89be21b22271c84` | reve<br>tusz-reve_pretrained | pretrained | 1 | completed_record<br>clinical_run |  | 0.583780 |  | 0.906785 | 0.526895 |  |
| `762f64455aea1a4b49ac` | reve<br>tusz-reve_pretrained | pretrained | 2 | completed_record<br>clinical_run |  | 0.486937 |  | 0.880579 | 0.595029 |  |
| `5d8b2c41c1683c9147af` | reve<br>tusz-reve_scratch_rebuild20261021 | scratch | 0 | completed_record<br>clinical_run |  | 0.395777 | 0.395808 | 0.830452 | 0.507494 |  |
| `efbc283383bc175b95ef` | sparcnet<br>tusz-sparcnet | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.479510 |  | 0.887447 | 0.592784 |  |
| `52d5bfd48977bb24964c` | sparcnet<br>tusz-sparcnet | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.504635 |  | 0.890850 | 0.518861 |  |
| `348896e692b493b857c6` | sparcnet<br>tusz-sparcnet | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.521845 |  | 0.888092 | 0.570918 |  |
| `e512da2c503904af828c` | st_transformer<br>tusz-st_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.331822 |  | 0.799530 | 0.520123 |  |
| `d1684e486e2b99f9df95` | st_transformer<br>tusz-st_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.351538 |  | 0.807475 | 0.534354 |  |
| `417b561ac73c65257cea` | st_transformer<br>tusz-st_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.393299 |  | 0.837254 | 0.599609 |  |
| `7a6e627096f10367f2a7` | tfm<br>tusz-tfm_pretrained | pretrained | 0 | completed_record<br>clinical_run |  | 0.334841 |  | 0.833996 | 0.560261 |  |
| `53aaf8820ac8a3e9adae` | tfm<br>tusz-tfm_pretrained | pretrained | 1 | completed_record<br>clinical_run |  | 0.368636 |  | 0.829512 | 0.593797 |  |
| `b9f573dd1c41dcce3017` | tfm<br>tusz-tfm_pretrained | pretrained | 2 | completed_record<br>clinical_run |  | 0.338872 |  | 0.822371 | 0.539378 |  |
| `330130d6bff8e030200c` | 频带波形原始版<br>tusz-cf2_v1d192raw | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.634726 |  | 0.923762 | 0.639479 |  |
| `eb2b5eab632a7588d67b` | 频带波形原始版<br>tusz-cf2_v1d192raw | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.643848 |  | 0.921320 | 0.618534 |  |
| `ff634518a55bcdd9a111` | 频带波形原始版<br>tusz-cf2_v1d192raw | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.625253 |  | 0.918468 | 0.657389 |  |
| `417f050669652cd6206a` | 频带波形原始版<br>tusz-cf2_v1d256raw | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.540458 |  | 0.914394 | 0.572770 |  |
| `ecb2943cc54790944f08` | 频带波形原始版<br>tusz-cf2_v1d256raw | not_explicitly_recorded | 1 | completed_record<br>clinical_run |  | 0.678060 |  | 0.924821 | 0.560872 |  |
| `1710f0b829666ae607bd` | 频带波形原始版<br>tusz-cf2_v1d256raw | not_explicitly_recorded | 2 | completed_record<br>clinical_run |  | 0.643031 |  | 0.919285 | 0.581247 |  |
| `17db88fd8d6967e194e8` | 频带波形原始版<br>tusz-cf2_v1raw | not_explicitly_recorded | 0 | completed_record<br>clinical_run |  | 0.533991 |  | 0.919079 | 0.633269 |  |

## validation_subsample_20000of156395w_validation_best（3 条）

| 记录 ID | 模型 / run | 初始化 | seed | 状态 / 类型 | κ | PR-AUC | AP | AUROC | Bal. acc. | wF1 |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `28da0787fee0e79b8ba1` | Couplet 五频带 / unsplit<br>couplet-base-tusz | scratch | 0 | completed_validation_only<br>validation_receipt<br>L19 验证 pr_auc (validation_best) 0.374965 |  |  |  |  |  |  |
| `466846f6372ab62e9f44` | Couplet 五频带 / unsplit<br>couplet-base-tusz | scratch | 1 | completed_validation_only<br>validation_receipt<br>L19 验证 pr_auc (validation_best) 0.295144 |  |  |  |  |  |  |
| `d5f51a2e4ef18bc0a130` | Couplet 五频带 / unsplit<br>couplet-base-tusz | scratch | 2 | completed_validation_only<br>validation_receipt<br>L19 验证 pr_auc (validation_best) 0.356282 |  |  |  |  |  |  |
