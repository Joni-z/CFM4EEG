# bci_iv_2a 实验记录

[返回总入口](../README.md)

共 110 条记录。[完整精度及来源 CSV](bci_iv_2a.csv)。
同一表中的数据协议、模型版本和训练配置可能不同，请先核对协议；本页不选择最佳 seed、不合并跨协议成绩。
空白表示原记录缺失；没有测试结果的训练记录保留空白。显示六位小数，CSV 保留原始精度。

## protocol_not_bound（110 条）

| 记录 ID | 模型 / run | 初始化 | seed | 状态 / 类型 | κ | PR-AUC | AP | AUROC | Bal. acc. | wF1 |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `37102dcc207bc1b8778b` | biot<br>bci_iv_2a-biot_prest16 | checkpoint_loaded | 0 | completed_record<br>clinical_run | 0.300412 |  |  |  | 0.475309 | 0.472440 |
| `5ab012b70a3f53a88513` | biot<br>bci_iv_2a-biot_prest16 | checkpoint_loaded | 1 | completed_record<br>clinical_run | 0.279835 |  |  |  | 0.459877 | 0.456269 |
| `45ba40a11a590b53db3d` | biot<br>bci_iv_2a-biot_prest16 | checkpoint_loaded | 2 | completed_record<br>clinical_run | 0.284465 |  |  |  | 0.463349 | 0.438429 |
| `f559da45ce832d08b845` | biot<br>bci_iv_2a-biot_scratch | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.102366 |  |  |  | 0.326775 | 0.326000 |
| `72a169b6030a66f0895f` | biot<br>bci_iv_2a-biot_scratch | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.106481 |  |  |  | 0.329861 | 0.313873 |
| `4b897d18e98afd7dec5f` | biot<br>bci_iv_2a-biot_scratch | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.103395 |  |  |  | 0.327546 | 0.325950 |
| `5d459c86d01e2a105ea6` | cbramod<br>bci_iv_2a-cbramod_pac | pretrained | 0 | completed_record<br>clinical_run | 0.371399 |  |  |  | 0.528549 | 0.529132 |
| `452c9b064a32f8058dc3` | cbramod<br>bci_iv_2a-cbramod_pac | pretrained | 1 | completed_record<br>clinical_run | 0.371914 |  |  |  | 0.528935 | 0.526813 |
| `eec587b7636b39d22a9d` | cbramod<br>bci_iv_2a-cbramod_pac | pretrained | 2 | completed_record<br>clinical_run | 0.359568 |  |  |  | 0.519676 | 0.520333 |
| `b6e52d988fb3e3b825ba` | cbramod<br>bci_iv_2a-cbramod_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.387346 |  |  |  | 0.540509 | 0.538156 |
| `e43e9dc7808559ab5192` | cbramod<br>bci_iv_2a-cbramod_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.370370 |  |  |  | 0.527778 | 0.528444 |
| `34c37a9d844403772e76` | cbramod<br>bci_iv_2a-cbramod_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.367798 |  |  |  | 0.525849 | 0.526592 |
| `5f55a849f0ec5c4d24dc` | cbramod<br>bci_iv_2a-cbramod_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.381173 |  |  |  | 0.535880 | 0.536043 |
| `23a8572d434e09a3c93a` | cbramod<br>bci_iv_2a-cbramod_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.379115 |  |  |  | 0.534336 | 0.535028 |
| `8514570d524d4b55f91e` | cbramod<br>bci_iv_2a-cbramod_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.383230 |  |  |  | 0.537423 | 0.537657 |
| `16a7a6888f7722f0b64b` | cbramod<br>bci_iv_2a-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.061728 |  |  |  | 0.296296 | 0.296759 |
| `5158061a26f525d965f0` | cbramod<br>bci_iv_2a-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.063272 |  |  |  | 0.297454 | 0.288411 |
| `5ddf28ab26fd48fd3695` | cbramod<br>bci_iv_2a-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.063272 |  |  |  | 0.297454 | 0.288411 |
| `c1b7cbcdf4c4cd7802fc` | cbramod<br>bci_iv_2a-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.063272 |  |  |  | 0.297454 | 0.288411 |
| `0f7f322346ea6541d3bc` | cbramod<br>bci_iv_2a-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.054012 |  |  |  | 0.290509 | 0.287791 |
| `76889bba68af8b928345` | cbramod<br>bci_iv_2a-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.076132 |  |  |  | 0.307099 | 0.305595 |
| `789aa83a572ee731721a` | cbramod<br>bci_iv_2a-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.087963 |  |  |  | 0.315972 | 0.316095 |
| `bd3a679b289f957075be` | cbramod<br>bci_iv_2a-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.087963 |  |  |  | 0.315972 | 0.316095 |
| `91aeb9566be5726d2bc3` | cbramod<br>bci_iv_2a-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.065844 |  |  |  | 0.299383 | 0.299319 |
| `cd9b8b68789a089e72dc` | cbramod<br>bci_iv_2a-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.067387 |  |  |  | 0.300540 | 0.299527 |
| `da0764ae170e7e687750` | cbramod<br>bci_iv_2a-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.065844 |  |  |  | 0.299383 | 0.299319 |
| `f9f1c75e3f8fe24ddf46` | cbramod<br>bci_iv_2a-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.040123 |  |  |  | 0.280093 | 0.258173 |
| `5b6ce1e882a0a3fda7ab` | cbramod_paclockfe宿主转接<br>bci_iv_2a-cbramod_pacfe_pac | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.018004 |  |  |  | 0.263503 | 0.261626 |
| `adf3e60192b30979cac0` | cbramod_paclockfe宿主转接<br>bci_iv_2a-cbramod_pacfe_raw | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.041152 |  |  |  | 0.280864 | 0.279886 |
| `3af7d33d8ed2273614b5` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.128601 |  |  |  | 0.346451 | 0.313306 |
| `513b4068ebf7ab270a2f` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.249486 |  |  |  | 0.437114 | 0.437906 |
| `5fb73114b607bf5bfff6` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.023148 |  |  |  | 0.267361 | 0.166991 |
| `86380e8dc42d74682c00` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.251029 |  |  |  | 0.438272 | 0.428962 |
| `6dda94526a33492d5875` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.022634 |  |  |  | 0.266975 | 0.162607 |
| `87b235f0afe05aa7fc82` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.201646 |  |  |  | 0.401235 | 0.350647 |
| `b90567ffca9f248580fb` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.237654 |  |  |  | 0.428241 | 0.422824 |
| `ee215edb715560c68b16` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.231996 |  |  |  | 0.423997 | 0.421158 |
| `03d7e51841574ab83fc9` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.281379 |  |  |  | 0.461034 | 0.449345 |
| `25d4e77b371c8c4601c0` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.265432 |  |  |  | 0.449074 | 0.447291 |
| `49642170d97803121e6c` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.250000 | 0.100000 |
| `a3ee5ffa02d5ac701cf7` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.213477 |  |  |  | 0.410108 | 0.409264 |
| `2dad48ea64a723f04ce4` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 3 | completed_record<br>clinical_run | 0.030864 |  |  |  | 0.273148 | 0.173180 |
| `ce1ee21eb6983590b8dd` | cnn_transformer<br>bci_iv_2a-cnn_transformer | not_explicitly_recorded | 4 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.250000 | 0.100000 |
| `cf82faceaab70c87e927` | cnn_transformer<br>bci_iv_2a-cnn_transformer_lr1e4 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.249486 |  |  |  | 0.437114 | 0.437906 |
| `9e863dda745152bab02c` | cnn_transformer<br>bci_iv_2a-cnn_transformer_lr1e4 | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.201646 |  |  |  | 0.401235 | 0.350647 |
| `337bc885d165f1f10577` | cnn_transformer<br>bci_iv_2a-cnn_transformer_lr1e4 | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.265432 |  |  |  | 0.449074 | 0.447291 |
| `977275f5a7868015c3e2` | contrawr<br>bci_iv_2a-contrawr | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.338992 |  |  |  | 0.504244 | 0.501258 |
| `becb5b9514d2084b5e39` | contrawr<br>bci_iv_2a-contrawr | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.329218 |  |  |  | 0.496914 | 0.491112 |
| `64c77baf7e3ae12358fa` | contrawr<br>bci_iv_2a-contrawr | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.302469 |  |  |  | 0.476852 | 0.465404 |
| `cf770e2d562dc6e90a72` | contrawr<br>bci_iv_2a-contrawr | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.272119 |  |  |  | 0.454090 | 0.433668 |
| `12c72996eec88b5ea7e4` | contrawr<br>bci_iv_2a-contrawr | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.336934 |  |  |  | 0.502701 | 0.501753 |
| `5b683fc924660215d87e` | contrawr<br>bci_iv_2a-contrawr | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.324588 |  |  |  | 0.493441 | 0.485133 |
| `edfc3ce2731e75a5a4d5` | contrawr<br>bci_iv_2a-contrawr | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.098251 |  |  |  | 0.323688 | 0.320247 |
| `ee0148aa3c23d838129f` | eegpt<br>bci_iv_2a-eegpt_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.191358 |  |  |  | 0.393519 | 0.365322 |
| `6446e807f1ae0a72a205` | eegpt<br>bci_iv_2a-eegpt_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.185185 |  |  |  | 0.388889 | 0.380767 |
| `eb41cd6f55801a21f8cf` | eegpt<br>bci_iv_2a-eegpt_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.132716 |  |  |  | 0.349537 | 0.345669 |
| `670662f8183584a6a942` | ffcl<br>bci_iv_2a-ffcl | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.327160 |  |  |  | 0.495370 | 0.496243 |
| `a08c45fd04a2b8b0c09e` | ffcl<br>bci_iv_2a-ffcl | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.297325 |  |  |  | 0.472994 | 0.452054 |
| `bf7c0cfe8241f6c298c4` | ffcl<br>bci_iv_2a-ffcl | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.334877 |  |  |  | 0.501157 | 0.499684 |
| `47dc1b66519dc90235fe` | ffcl<br>bci_iv_2a-ffcl | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.240226 |  |  |  | 0.430170 | 0.404938 |
| `4f7eb56d58d9229de3e1` | ffcl<br>bci_iv_2a-ffcl | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.318930 |  |  |  | 0.489198 | 0.478537 |
| `e94194402a9b3ec7d83f` | ffcl<br>bci_iv_2a-ffcl | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.300412 |  |  |  | 0.475309 | 0.473693 |
| `828ee8909ac236206202` | ffcl<br>bci_iv_2a-ffcl | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.328704 |  |  |  | 0.496528 | 0.487557 |
| `ab5f101da2180be8dfb4` | ffcl<br>bci_iv_2a-ffcl | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.306070 |  |  |  | 0.479552 | 0.472115 |
| `fdde1b0a9514a6b3c309` | ffcl<br>bci_iv_2a-ffcl | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.320988 |  |  |  | 0.490741 | 0.489838 |
| `072f732b7e6b261133c3` | labram<br>bci_iv_2a-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.142490 |  |  |  | 0.356867 | 0.321402 |
| `1d39c6fc5821a7f7434b` | labram<br>bci_iv_2a-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.250000 | 0.100000 |
| `3286016b5c2048a22bb6` | labram<br>bci_iv_2a-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.241255 |  |  |  | 0.430941 | 0.429700 |
| `896ed18bee1ef94cb87d` | labram<br>bci_iv_2a-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.226337 |  |  |  | 0.419753 | 0.420536 |
| `2dc22ab4aae67d6f36d4` | labram<br>bci_iv_2a-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.185700 |  |  |  | 0.389275 | 0.390037 |
| `3460805d0f684f1a8922` | labram<br>bci_iv_2a-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.199588 |  |  |  | 0.399691 | 0.382471 |
| `34c403ba2b7b1fea2029` | labram<br>bci_iv_2a-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.079733 |  |  |  | 0.309799 | 0.218413 |
| `a124d7e9d48aa5789a68` | labram<br>bci_iv_2a-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.250000 | 0.100000 |
| `13736b61f3753a82f6d3` | labram<br>bci_iv_2a-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.250000 | 0.100000 |
| `a2c680fbddcef5a737e0` | labram<br>bci_iv_2a-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.134259 |  |  |  | 0.350694 | 0.341637 |
| `aafb8452e28f9b21aac1` | labram<br>bci_iv_2a-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.149177 |  |  |  | 0.361883 | 0.331426 |
| `c1467dbedcb9f783ca6a` | labram<br>bci_iv_2a-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.263889 |  |  |  | 0.447917 | 0.447537 |
| `8d6c4a610c83afaff592` | labram<br>bci_iv_2a-labram_scratch | scratch | 0 | completed_record<br>clinical_run | 0.076132 |  |  |  | 0.307099 | 0.289662 |
| `ad2e3d626ceff53a8fc8` | labram<br>bci_iv_2a-labram_scratch | scratch | 0 | completed_record<br>clinical_run | 0.064815 |  |  |  | 0.298611 | 0.287065 |
| `f9dae832d2245f2a2917` | labram<br>bci_iv_2a-labram_scratch | scratch | 0 | completed_record<br>clinical_run | 0.075617 |  |  |  | 0.306713 | 0.305363 |
| `24f77e0a4a28d159bbc0` | labram<br>bci_iv_2a-labram_scratch | scratch | 1 | completed_record<br>clinical_run | 0.100309 |  |  |  | 0.325231 | 0.322719 |
| `48d034bea4a2fde9caf0` | labram<br>bci_iv_2a-labram_scratch | scratch | 1 | completed_record<br>clinical_run | 0.083848 |  |  |  | 0.312886 | 0.308913 |
| `e37af11aaa6797243933` | labram<br>bci_iv_2a-labram_scratch | scratch | 1 | completed_record<br>clinical_run | 0.104938 |  |  |  | 0.328704 | 0.288921 |
| `00bd4efe6a63ac5c1f50` | labram<br>bci_iv_2a-labram_scratch | scratch | 2 | completed_record<br>clinical_run | 0.075103 |  |  |  | 0.306327 | 0.290085 |
| `af3b107e7bceebfb1cb4` | labram<br>bci_iv_2a-labram_scratch | scratch | 2 | completed_record<br>clinical_run | 0.065329 |  |  |  | 0.298997 | 0.273403 |
| `f2b604b1dcf3c883ded1` | labram<br>bci_iv_2a-labram_scratch | scratch | 2 | completed_record<br>clinical_run | 0.088992 |  |  |  | 0.316744 | 0.315587 |
| `a7442c622c33cf9aed70` | sparcnet<br>bci_iv_2a-sparcnet | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.484053 |  |  |  | 0.613040 | 0.607580 |
| `b15f3e93b6b0993e3bf4` | sparcnet<br>bci_iv_2a-sparcnet | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.530350 |  |  |  | 0.647762 | 0.646807 |
| `e5254be33d4a52d13ffd` | sparcnet<br>bci_iv_2a-sparcnet | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.538580 |  |  |  | 0.653935 | 0.652393 |
| `021ab62737eeb7917fd5` | sparcnet<br>bci_iv_2a-sparcnet | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.475823 |  |  |  | 0.606867 | 0.604192 |
| `bb1474c4fa3c93f9df4e` | sparcnet<br>bci_iv_2a-sparcnet | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.519547 |  |  |  | 0.639660 | 0.639063 |
| `e7eb5eb49a00f40c5b33` | sparcnet<br>bci_iv_2a-sparcnet | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.172325 |  |  |  | 0.379244 | 0.279738 |
| `947850b4bad98ea4b944` | sparcnet<br>bci_iv_2a-sparcnet | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.244342 |  |  |  | 0.433256 | 0.382882 |
| `c4d486f2500459511bbe` | sparcnet<br>bci_iv_2a-sparcnet | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.518004 |  |  |  | 0.638503 | 0.636942 |
| `c957ebc9b159040c18da` | sparcnet<br>bci_iv_2a-sparcnet | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.454733 |  |  |  | 0.591049 | 0.580600 |
| `2a100fdda460bcb8f0e1` | st_transformer<br>bci_iv_2a-st_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.078704 |  |  |  | 0.309028 | 0.307011 |
| `4d45af2ca6975e8b6262` | st_transformer<br>bci_iv_2a-st_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.430556 |  |  |  | 0.572917 | 0.573671 |
| `7e5c14608c0db52ba833` | st_transformer<br>bci_iv_2a-st_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.360082 |  |  |  | 0.520062 | 0.513242 |
| `2a2b9dd6dc82dcfd7fd4` | st_transformer<br>bci_iv_2a-st_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.069444 |  |  |  | 0.302083 | 0.297102 |
| `57be590007e96625d4a7` | st_transformer<br>bci_iv_2a-st_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.358025 |  |  |  | 0.518519 | 0.517882 |
| `f21dc28078271eadc38f` | st_transformer<br>bci_iv_2a-st_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.223765 |  |  |  | 0.417824 | 0.406451 |
| `07d6167cfdc6d04d17d7` | st_transformer<br>bci_iv_2a-st_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.399691 |  |  |  | 0.549769 | 0.546856 |
| `b1a647966ac671332f4f` | st_transformer<br>bci_iv_2a-st_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.060185 |  |  |  | 0.295139 | 0.290839 |
| `c56d462064bea492fc16` | st_transformer<br>bci_iv_2a-st_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.340021 |  |  |  | 0.505015 | 0.504228 |
| `576abeb6a6de3ca33f89` | tfm<br>bci_iv_2a-tfm_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.113169 |  |  |  | 0.334877 | 0.335620 |
| `9c6d52bdfde44ade7e11` | tfm<br>bci_iv_2a-tfm_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.116770 |  |  |  | 0.337577 | 0.332230 |
| `0408d44f45d107f758ac` | tfm<br>bci_iv_2a-tfm_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.100309 |  |  |  | 0.325231 | 0.323101 |
| `29399f3d78d46145c169` | tfm<br>bci_iv_2a-tfm_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.087963 |  |  |  | 0.315972 | 0.316106 |
| `ad264f5d73d7f33ac539` | tfm<br>bci_iv_2a-tfm_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.124486 |  |  |  | 0.343364 | 0.336563 |
| `bf3a5e45afbba4b17023` | tfm<br>bci_iv_2a-tfm_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.157407 |  |  |  | 0.368056 | 0.360834 |
