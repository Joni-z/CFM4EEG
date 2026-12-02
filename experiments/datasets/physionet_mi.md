# physionet_mi 实验记录

[返回总入口](../README.md)

共 97 条记录。[完整精度及来源 CSV](physionet_mi.csv)。
同一表中的数据协议、模型版本和训练配置可能不同，请先核对协议；本页不选择最佳 seed、不合并跨协议成绩。
空白表示原记录缺失；没有测试结果的训练记录保留空白。显示六位小数，CSV 保留原始精度。

## protocol_not_bound（97 条）

| 记录 ID | 模型 / run | 初始化 | seed | 状态 / 类型 | κ | PR-AUC | AP | AUROC | Bal. acc. | wF1 |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `c36268cf9a8179db99c6` | biot<br>physionet_mi-biot_prest16 | checkpoint_loaded | 0 | completed_record<br>clinical_run | 0.326408 |  |  |  | 0.494958 | 0.499679 |
| `4cd726d770f208c1df44` | biot<br>physionet_mi-biot_prest16 | checkpoint_loaded | 1 | completed_record<br>clinical_run | 0.337549 |  |  |  | 0.503368 | 0.502936 |
| `38171c580ff9273a562b` | biot<br>physionet_mi-biot_prest16 | checkpoint_loaded | 2 | completed_record<br>clinical_run | 0.350016 |  |  |  | 0.512648 | 0.511207 |
| `654c66769009a0cfac0c` | biot<br>physionet_mi-biot_scratch | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.111781 |  |  |  | 0.333739 | 0.332730 |
| `7e3763524e024892940e` | biot<br>physionet_mi-biot_scratch | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.103136 |  |  |  | 0.327324 | 0.324220 |
| `218a56e95a0926c30966` | biot<br>physionet_mi-biot_scratch | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.025020 |  |  |  | 0.268738 | 0.213414 |
| `d14c056d252bc80c547d` | cbramod<br>physionet_mi-cbramod_pac | pretrained | 0 | completed_record<br>clinical_run | 0.440233 |  |  |  | 0.580276 | 0.579559 |
| `d03c8bcc4429254b5163` | cbramod<br>physionet_mi-cbramod_pac | pretrained | 1 | completed_record<br>clinical_run | 0.381975 |  |  |  | 0.536754 | 0.531685 |
| `0d3bed4b0775a01182f5` | cbramod<br>physionet_mi-cbramod_pac | pretrained | 2 | completed_record<br>clinical_run | 0.443911 |  |  |  | 0.582954 | 0.581319 |
| `38a12c9f946db30006b2` | cbramod<br>physionet_mi-cbramod_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.467579 |  |  |  | 0.600714 | 0.599819 |
| `afc5cfb4e9ec0d4db1f4` | cbramod<br>physionet_mi-cbramod_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.471277 |  |  |  | 0.603498 | 0.602434 |
| `7d8b5f07954fe9f3f567` | cbramod<br>physionet_mi-cbramod_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.498622 |  |  |  | 0.624001 | 0.624009 |
| `f9220d31cac832531e75` | cbramod<br>physionet_mi-cbramod_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.500850 |  |  |  | 0.625671 | 0.624950 |
| `3e6fd5adbd13e2ac8d3b` | cbramod<br>physionet_mi-cbramod_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.479396 |  |  |  | 0.609569 | 0.609257 |
| `af759b5788397eea35f0` | cbramod<br>physionet_mi-cbramod_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.456491 |  |  |  | 0.592424 | 0.592850 |
| `62e0e5aeab3ea41beed4` | cbramod<br>physionet_mi-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.339585 |  |  |  | 0.504732 | 0.506329 |
| `913b5476a3b324149691` | cbramod<br>physionet_mi-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.398754 |  |  |  | 0.549063 | 0.549616 |
| `c673663ef9666e557629` | cbramod<br>physionet_mi-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.398754 |  |  |  | 0.549063 | 0.549616 |
| `dfc99b9872d88328761a` | cbramod<br>physionet_mi-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.398754 |  |  |  | 0.549063 | 0.549616 |
| `3edc9838939b5873b9ac` | cbramod<br>physionet_mi-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.408328 |  |  |  | 0.556228 | 0.560220 |
| `53931e7009f0ed0a8f87` | cbramod<br>physionet_mi-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.389905 |  |  |  | 0.542464 | 0.543539 |
| `620e9e0152cd856651bd` | cbramod<br>physionet_mi-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.408328 |  |  |  | 0.556228 | 0.560220 |
| `a759d46a41193a2719f6` | cbramod<br>physionet_mi-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.408328 |  |  |  | 0.556228 | 0.560220 |
| `93e3c0f5322ee95e2ad0` | cbramod<br>physionet_mi-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.407638 |  |  |  | 0.555773 | 0.554012 |
| `ba8776dcb91e98a2edb9` | cbramod<br>physionet_mi-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.407638 |  |  |  | 0.555773 | 0.554012 |
| `c00a7bce01b76278b875` | cbramod<br>physionet_mi-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.407638 |  |  |  | 0.555773 | 0.554012 |
| `dd94b3826629f24927b6` | cbramod<br>physionet_mi-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.355123 |  |  |  | 0.516376 | 0.517688 |
| `18bc85f877fe4caff939` | cnn_transformer<br>physionet_mi-cnn_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.007186 |  |  |  | 0.255383 | 0.190105 |
| `b69ee8bf1bbbe21c5b79` | cnn_transformer<br>physionet_mi-cnn_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.266910 |  |  |  | 0.450084 | 0.438027 |
| `bcd30118aa1efd99d769` | cnn_transformer<br>physionet_mi-cnn_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.020075 |  |  |  | 0.265082 | 0.211592 |
| `0fd5f93f8cf4bb3dd0d5` | cnn_transformer<br>physionet_mi-cnn_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.001459 |  |  |  | 0.251062 | 0.197110 |
| `9d0ccd1775a924340d3a` | cnn_transformer<br>physionet_mi-cnn_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.295831 |  |  |  | 0.471820 | 0.462308 |
| `d1c1d8e63110a05f96fb` | cnn_transformer<br>physionet_mi-cnn_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.250000 | 0.099302 |
| `6b747ae83f492867e90b` | cnn_transformer<br>physionet_mi-cnn_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.281654 |  |  |  | 0.461156 | 0.451057 |
| `7ebe1ae4983e1db1b2e1` | cnn_transformer<br>physionet_mi-cnn_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | -0.000632 |  |  |  | 0.249525 | 0.141796 |
| `e47cfda014dff792daab` | cnn_transformer<br>physionet_mi-cnn_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.232363 |  |  |  | 0.424204 | 0.414855 |
| `571e7e24b181901ac44a` | cnn_transformer<br>physionet_mi-cnn_transformer_lr1e4 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.266910 |  |  |  | 0.450084 | 0.438027 |
| `465742139a3594a5edf6` | cnn_transformer<br>physionet_mi-cnn_transformer_lr1e4 | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.295831 |  |  |  | 0.471820 | 0.462308 |
| `fe069f11b40ba8ac5f63` | cnn_transformer<br>physionet_mi-cnn_transformer_lr1e4 | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.281654 |  |  |  | 0.461156 | 0.451057 |
| `258cce0f445e2db118f6` | cnn_transformer<br>physionet_mi-cnn_transformer_lr3e4 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.182824 |  |  |  | 0.387016 | 0.382371 |
| `d563ccd157068568a12b` | cnn_transformer<br>physionet_mi-cnn_transformer_lr3e4 | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.292975 |  |  |  | 0.469721 | 0.465354 |
| `fac268c1dcd7a0f2b241` | cnn_transformer<br>physionet_mi-cnn_transformer_lr3e4 | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.292372 |  |  |  | 0.469380 | 0.466946 |
| `a4feb84d68d3c8021ac7` | contrawr<br>physionet_mi-contrawr | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.319671 |  |  |  | 0.489810 | 0.484447 |
| `ba585e45ef7dc6e1dbfb` | contrawr<br>physionet_mi-contrawr | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.313613 |  |  |  | 0.485148 | 0.478345 |
| `1eede0802d0526eea8f7` | contrawr<br>physionet_mi-contrawr | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.328633 |  |  |  | 0.496550 | 0.488195 |
| `be014e3c1d22a1126929` | contrawr<br>physionet_mi-contrawr | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.286368 |  |  |  | 0.464789 | 0.465175 |
| `aaadbe85c261b5c15146` | contrawr<br>physionet_mi-contrawr | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.307952 |  |  |  | 0.481043 | 0.481809 |
| `ea08d7a1aa979e15dceb` | contrawr<br>physionet_mi-contrawr | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.347706 |  |  |  | 0.510721 | 0.510716 |
| `4da9107041ec849d4bb3` | eegpt<br>physionet_mi-eegpt_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.230962 |  |  |  | 0.423299 | 0.422154 |
| `b6a71f0425c73877a4a1` | eegpt<br>physionet_mi-eegpt_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.254587 |  |  |  | 0.441067 | 0.443420 |
| `0c3befab7435bbae1e43` | eegpt<br>physionet_mi-eegpt_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.132557 |  |  |  | 0.349424 | 0.348030 |
| `49e2c399300985488159` | ffcl<br>physionet_mi-ffcl | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.301272 |  |  |  | 0.476026 | 0.468408 |
| `9c8be286f8b0566d19fd` | ffcl<br>physionet_mi-ffcl | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.250121 |  |  |  | 0.437555 | 0.437811 |
| `52a959e73ab6021e9768` | ffcl<br>physionet_mi-ffcl | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.333739 |  |  |  | 0.500397 | 0.498205 |
| `57b6052788e4d1d56e29` | ffcl<br>physionet_mi-ffcl | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.248829 |  |  |  | 0.436713 | 0.434499 |
| `8628846677695f7a2a1f` | ffcl<br>physionet_mi-ffcl | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.319598 |  |  |  | 0.489656 | 0.482803 |
| `e5516bb9b58abaaad2e5` | ffcl<br>physionet_mi-ffcl | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.338826 |  |  |  | 0.504107 | 0.504430 |
| `3d2d7b8c8132492f0e63` | labram<br>physionet_mi-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.250000 | 0.099701 |
| `51c68e928112c25d3c21` | labram<br>physionet_mi-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.057367 |  |  |  | 0.292936 | 0.195794 |
| `a1c729ad4e93c7bd5987` | labram<br>physionet_mi-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.380273 |  |  |  | 0.535214 | 0.537331 |
| `cf6e7978047eaab4a088` | labram<br>physionet_mi-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.250000 | 0.100900 |
| `6bb5a30d827bfc06983b` | labram<br>physionet_mi-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | -0.000739 |  |  |  | 0.249446 | 0.099922 |
| `dc74f883052747d26c53` | labram<br>physionet_mi-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.419494 |  |  |  | 0.564665 | 0.568120 |
| `ed73fff8e5398de2e850` | labram<br>physionet_mi-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.250000 | 0.100100 |
| `fb163f34046b66c2126f` | labram<br>physionet_mi-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.250000 | 0.100100 |
| `0bbab83522142b1133d1` | labram<br>physionet_mi-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.435649 |  |  |  | 0.576690 | 0.576187 |
| `b2252d06f10b4144ff8c` | labram<br>physionet_mi-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.250000 | 0.100900 |
| `cbd294f5444c25f76ec8` | labram<br>physionet_mi-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.429172 |  |  |  | 0.571995 | 0.572787 |
| `d7df13772ff69e12e180` | labram<br>physionet_mi-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.009483 |  |  |  | 0.257093 | 0.196400 |
| `57c06f3d0747dc87c973` | labram<br>physionet_mi-labram_scratch | scratch | 0 | completed_record<br>clinical_run | 0.058710 |  |  |  | 0.293990 | 0.268771 |
| `87ce8ef10ea85c9a28eb` | labram<br>physionet_mi-labram_scratch | scratch | 0 | completed_record<br>clinical_run | 0.058673 |  |  |  | 0.293951 | 0.275315 |
| `d9503085db8b83df3187` | labram<br>physionet_mi-labram_scratch | scratch | 0 | completed_record<br>clinical_run | 0.180587 |  |  |  | 0.385449 | 0.386521 |
| `1f23c93ea49993989bd9` | labram<br>physionet_mi-labram_scratch | scratch | 1 | completed_record<br>clinical_run | 0.036480 |  |  |  | 0.277303 | 0.272516 |
| `2dcb4596c663faa2e64b` | labram<br>physionet_mi-labram_scratch | scratch | 1 | completed_record<br>clinical_run | 0.021768 |  |  |  | 0.266307 | 0.263507 |
| `4c0119c19dd390d372a7` | labram<br>physionet_mi-labram_scratch | scratch | 1 | completed_record<br>clinical_run | 0.151218 |  |  |  | 0.363491 | 0.358760 |
| `0e07073e33ee86d404bf` | labram<br>physionet_mi-labram_scratch | scratch | 2 | completed_record<br>clinical_run | 0.058282 |  |  |  | 0.293637 | 0.272735 |
| `70135b677bdc0df5740f` | labram<br>physionet_mi-labram_scratch | scratch | 2 | completed_record<br>clinical_run | 0.062048 |  |  |  | 0.296466 | 0.278659 |
| `c492ec97d8eac89db3fa` | labram<br>physionet_mi-labram_scratch | scratch | 2 | completed_record<br>clinical_run | 0.134713 |  |  |  | 0.351019 | 0.347804 |
| `41a66d463a65bce5b9bf` | sparcnet<br>physionet_mi-sparcnet | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.411333 |  |  |  | 0.558568 | 0.559463 |
| `ead4542f0dfb72e800cc` | sparcnet<br>physionet_mi-sparcnet | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.460105 |  |  |  | 0.595107 | 0.599262 |
| `f21c53b2c54f2de04832` | sparcnet<br>physionet_mi-sparcnet | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.466737 |  |  |  | 0.600011 | 0.603682 |
| `050addc063c8768e0841` | sparcnet<br>physionet_mi-sparcnet | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.395827 |  |  |  | 0.546899 | 0.542439 |
| `1d5008f0cc2a6fb26ef2` | sparcnet<br>physionet_mi-sparcnet | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.448377 |  |  |  | 0.586339 | 0.585437 |
| `470e1fa26df5ab118656` | sparcnet<br>physionet_mi-sparcnet | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.414297 |  |  |  | 0.560756 | 0.559143 |
| `a9533b86597c2c9c2a7e` | sparcnet<br>physionet_mi-sparcnet | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.453484 |  |  |  | 0.590143 | 0.590136 |
| `1df838126bd12bae774f` | st_transformer<br>physionet_mi-st_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.452052 |  |  |  | 0.589071 | 0.585564 |
| `7d070cf81dfa03d8f932` | st_transformer<br>physionet_mi-st_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.434285 |  |  |  | 0.575720 | 0.578102 |
| `62a5b7df19def89ea210` | st_transformer<br>physionet_mi-st_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.447622 |  |  |  | 0.585776 | 0.587290 |
| `70ae6c19d1c7bb6f3e77` | st_transformer<br>physionet_mi-st_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.463052 |  |  |  | 0.597280 | 0.594437 |
| `62ed438c8bc25dad5cd4` | st_transformer<br>physionet_mi-st_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.477907 |  |  |  | 0.608465 | 0.609444 |
| `63c3527d494e1b2b7218` | st_transformer<br>physionet_mi-st_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.457173 |  |  |  | 0.592885 | 0.592934 |
| `6b04cd960689ad0684f1` | tfm<br>physionet_mi-tfm_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.269927 |  |  |  | 0.452443 | 0.453054 |
| `724cdb9eb8e855158ed9` | tfm<br>physionet_mi-tfm_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.275273 |  |  |  | 0.456502 | 0.455539 |
| `0cc30f353cf87f130748` | tfm<br>physionet_mi-tfm_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.228783 |  |  |  | 0.421696 | 0.420530 |
| `9376a1bf1db4b1003a80` | tfm<br>physionet_mi-tfm_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.220423 |  |  |  | 0.415342 | 0.410959 |
| `135f28fa552683c31a89` | tfm<br>physionet_mi-tfm_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.230105 |  |  |  | 0.422591 | 0.423582 |
| `6bda51e4754483494d74` | tfm<br>physionet_mi-tfm_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.204963 |  |  |  | 0.403718 | 0.396611 |
