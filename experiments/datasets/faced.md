# faced 实验记录

[返回总入口](../README.md)

共 107 条记录。[完整精度及来源 CSV](faced.csv)。
同一表中的数据协议、模型版本和训练配置可能不同，请先核对协议；本页不选择最佳 seed、不合并跨协议成绩。
空白表示原记录缺失；没有测试结果的训练记录保留空白。显示六位小数，CSV 保留原始精度。

## protocol_not_bound（107 条）

| 记录 ID | 模型 / run | 初始化 | seed | 状态 / 类型 | κ | PR-AUC | AP | AUROC | Bal. acc. | wF1 |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|
| `7fa3fdf6297708b111ef` | biot<br>faced-biot_prest16 | checkpoint_loaded | 0 | completed_record<br>clinical_run | 0.128457 |  |  |  | 0.226651 | 0.220540 |
| `0baf70cbf9a742257f7e` | biot<br>faced-biot_prest16 | checkpoint_loaded | 1 | completed_record<br>clinical_run | 0.138157 |  |  |  | 0.236447 | 0.230183 |
| `37f4d209a27591aad17e` | biot<br>faced-biot_prest16 | checkpoint_loaded | 2 | completed_record<br>clinical_run | 0.095664 |  |  |  | 0.195384 | 0.175604 |
| `4bb3224b0461db60499f` | biot<br>faced-biot_scratch | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.094333 |  |  |  | 0.195921 | 0.188650 |
| `93a5a01cc1d9b954ee74` | biot<br>faced-biot_scratch | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.075365 |  |  |  | 0.179549 | 0.166453 |
| `ce866b5123b3ddae59ce` | biot<br>faced-biot_scratch | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.078744 |  |  |  | 0.180757 | 0.169391 |
| `41d6b7221754b84b78ca` | cbramod<br>faced-cbramod_pac | pretrained | 0 | completed_record<br>clinical_run | 0.480638 |  |  |  | 0.540123 | 0.542704 |
| `444c4fa2b14d4897cf5f` | cbramod<br>faced-cbramod_pac | pretrained | 1 | completed_record<br>clinical_run | 0.471026 |  |  |  | 0.533011 | 0.532931 |
| `d8bb6b6720e98617b6f7` | cbramod<br>faced-cbramod_pac | pretrained | 2 | completed_record<br>clinical_run | 0.470343 |  |  |  | 0.531804 | 0.533962 |
| `55256dc409492ddbffe0` | cbramod<br>faced-cbramod_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.487794 |  |  |  | 0.546430 | 0.552533 |
| `7abf964c0b6335af892a` | cbramod<br>faced-cbramod_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.480638 |  |  |  | 0.540123 | 0.542704 |
| `48fcbdd19bbc9263740f` | cbramod<br>faced-cbramod_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.493363 |  |  |  | 0.551530 | 0.555333 |
| `bcbe30c41ce7cdf2bb44` | cbramod<br>faced-cbramod_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.471026 |  |  |  | 0.533011 | 0.532931 |
| `020aaa993a02e4ac06dd` | cbramod<br>faced-cbramod_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.470343 |  |  |  | 0.531804 | 0.533962 |
| `b1cf567718a939e0fee8` | cbramod<br>faced-cbramod_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.495890 |  |  |  | 0.554750 | 0.559186 |
| `174920ce534bab42fe48` | cbramod<br>faced-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.446204 |  |  |  | 0.509796 | 0.509962 |
| `2f4253ac8640b9248400` | cbramod<br>faced-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.419765 |  |  |  | 0.489265 | 0.485480 |
| `39b92e34f1598ee9587c` | cbramod<br>faced-cbramod_scratch | scratch | 0 | completed_record<br>clinical_run | 0.446204 |  |  |  | 0.509796 | 0.509962 |
| `03d6c68c14d79f71273d` | cbramod<br>faced-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.398583 |  |  |  | 0.468465 | 0.465467 |
| `0e2be05599ae377a6f41` | cbramod<br>faced-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.001315 |  |  |  | 0.112185 | 0.037817 |
| `96e37d97e755515b5832` | cbramod<br>faced-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.001315 |  |  |  | 0.112185 | 0.037817 |
| `9c21626f70f553b8ca74` | cbramod<br>faced-cbramod_scratch | scratch | 1 | completed_record<br>clinical_run | 0.001315 |  |  |  | 0.112185 | 0.037817 |
| `317e04009bbc200f9411` | cbramod<br>faced-cbramod_scratch | scratch | 10 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.020737 |
| `00d2b4813100bda767bc` | cbramod<br>faced-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `2134bedc45d5b9b6a1a2` | cbramod<br>faced-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `3fde395223710dbf8a23` | cbramod<br>faced-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `4c02f6dde1a072249797` | cbramod<br>faced-cbramod_scratch | scratch | 2 | completed_record<br>clinical_run | 0.390327 |  |  |  | 0.459742 | 0.460698 |
| `f9e8412f545fba90c16c` | cbramod<br>faced-cbramod_scratch | scratch | 3 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.020737 |
| `99c9a3ccf1dd768e1b8b` | cbramod<br>faced-cbramod_scratch | scratch | 4 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.020737 |
| `712635f69c1a6d650415` | cbramod<br>faced-cbramod_scratch | scratch | 5 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `0ba4fdd4ad5a67c4739a` | cbramod<br>faced-cbramod_scratch | scratch | 6 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `9c70add9d66ea4a801be` | cbramod<br>faced-cbramod_scratch | scratch | 7 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `22eeacf8bb20e4cacf66` | cbramod<br>faced-cbramod_scratch | scratch | 8 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.020737 |
| `3bfd7fa604af1ba7e5ba` | cbramod<br>faced-cbramod_scratch | scratch | 9 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `210eb45601b06e663741` | cbramod<br>faced-cbramod_scratch_lr3e5 | scratch | 0 | completed_record<br>clinical_run | 0.436649 |  |  |  | 0.502281 | 0.503639 |
| `05f013439809b0a1f832` | cbramod<br>faced-cbramod_scratch_lr3e5 | scratch | 1 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `237d9eb218119466e1f4` | cbramod<br>faced-cbramod_scratch_lr3e5 | scratch | 2 | completed_record<br>clinical_run | 0.021944 |  |  |  | 0.127348 | 0.072982 |
| `61a1a744ffe80d6276bf` | cbramod<br>faced-cbramod_scratch_lr5e5 | scratch | 0 | completed_record<br>clinical_run | 0.427486 |  |  |  | 0.493559 | 0.498873 |
| `5d453bf9d183ef735f84` | cbramod<br>faced-cbramod_scratch_lr5e5 | scratch | 1 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.020737 |
| `8c0eb7e32479e4b88f3c` | cbramod<br>faced-cbramod_scratch_lr5e5 | scratch | 2 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.020737 |
| `28b7646eecaecf6907e6` | cnn_transformer<br>faced-cnn_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.067288 |  |  |  | 0.171095 | 0.153291 |
| `32091c8419dcd2787967` | cnn_transformer<br>faced-cnn_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.020737 |
| `8008fa34d2d50b90e18e` | cnn_transformer<br>faced-cnn_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.020737 |
| `07058075d48f72caa379` | cnn_transformer<br>faced-cnn_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `2b2bac3a1e6a8143c699` | cnn_transformer<br>faced-cnn_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.000538 |  |  |  | 0.111514 | 0.021784 |
| `e3bb0c520e2d1c02f86c` | cnn_transformer<br>faced-cnn_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.090743 |  |  |  | 0.193505 | 0.157712 |
| `2cf1e45f0e7d224940e4` | cnn_transformer<br>faced-cnn_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.020737 |
| `af94be622da4bfe3466c` | cnn_transformer<br>faced-cnn_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.177173 |  |  |  | 0.270263 | 0.259811 |
| `f2c2f643c91c80047599` | cnn_transformer<br>faced-cnn_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.020737 |
| `37940e18daa1f6faafca` | cnn_transformer<br>faced-cnn_transformer_lr1e4 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.067288 |  |  |  | 0.171095 | 0.153291 |
| `9157a092224eff6fc673` | cnn_transformer<br>faced-cnn_transformer_lr1e4 | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.090743 |  |  |  | 0.193505 | 0.157712 |
| `4788c784aa7c4aafce0e` | cnn_transformer<br>faced-cnn_transformer_lr1e4 | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.177173 |  |  |  | 0.270263 | 0.259811 |
| `bccf2c0bea0c3c5cd011` | cnn_transformer<br>faced-cnn_transformer_lr3e4 | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.027117 |  |  |  | 0.135266 | 0.088234 |
| `39e4197da22de02333b8` | cnn_transformer<br>faced-cnn_transformer_lr3e4 | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.113059 |  |  |  | 0.212963 | 0.197855 |
| `f15e8290381f01939a9b` | cnn_transformer<br>faced-cnn_transformer_lr3e4 | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.134797 |  |  |  | 0.230274 | 0.225780 |
| `258d246cba9e0280a7de` | contrawr<br>faced-contrawr | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `438045c81f50590be165` | contrawr<br>faced-contrawr | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.069972 |  |  |  | 0.175792 | 0.113965 |
| `535b8e298a219aeed0bf` | contrawr<br>faced-contrawr | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.069972 |  |  |  | 0.175792 | 0.113965 |
| `8dd1b0d4b6126cef8db9` | contrawr<br>faced-contrawr | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.101702 |  |  |  | 0.201154 | 0.186978 |
| `e26959086130cdfd53b8` | contrawr<br>faced-contrawr | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `87b4b574900d145e2d7b` | contrawr<br>faced-contrawr | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.020737 |
| `d26f37a404f320742d02` | contrawr<br>faced-contrawr | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.126668 |  |  |  | 0.227187 | 0.190376 |
| `e47255fcc892fa0bb626` | eegpt<br>faced-eegpt_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.073907 |  |  |  | 0.175523 | 0.150917 |
| `068f335831760e3ed4c4` | eegpt<br>faced-eegpt_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.079771 |  |  |  | 0.180623 | 0.171439 |
| `5169b721d698bcaa80ea` | eegpt<br>faced-eegpt_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.057342 |  |  |  | 0.159286 | 0.154707 |
| `043a3f9f1e1c516c0caf` | ffcl<br>faced-ffcl | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.119995 |  |  |  | 0.220478 | 0.212888 |
| `c1e0245c397d8a2f6d7d` | ffcl<br>faced-ffcl | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.092557 |  |  |  | 0.193908 | 0.192919 |
| `ddbbb6b1f77b424d66ea` | ffcl<br>faced-ffcl | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.089578 |  |  |  | 0.191224 | 0.184391 |
| `ecb63b150114d643f354` | ffcl<br>faced-ffcl | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.157218 |  |  |  | 0.254697 | 0.229242 |
| `326114f2a00919fda0d3` | ffcl<br>faced-ffcl | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.102175 |  |  |  | 0.203301 | 0.201597 |
| `76c7d87dd1cd00841b7e` | ffcl<br>faced-ffcl | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.144456 |  |  |  | 0.242351 | 0.237666 |
| `7f51c2c5a81bb8501c78` | labram<br>faced-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `9e5c36043330331433cb` | labram<br>faced-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.237238 |  |  |  | 0.323001 | 0.322035 |
| `dc3093e17cfe49d6f8bd` | labram<br>faced-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.132803 |  |  |  | 0.231884 | 0.222662 |
| `e76f078caeca8612de65` | labram<br>faced-labram_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.241087 |  |  |  | 0.327295 | 0.323972 |
| `0ee495832bcaadcfb6e7` | labram<br>faced-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.084229 |  |  |  | 0.186393 | 0.184265 |
| `74321b46507b1ad5ba38` | labram<br>faced-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.239618 |  |  |  | 0.325282 | 0.324355 |
| `911734cbbe55058332d7` | labram<br>faced-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `e346cc37d4d99027117d` | labram<br>faced-labram_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.239115 |  |  |  | 0.325416 | 0.323459 |
| `4d9f5b251d67fe1f1728` | labram<br>faced-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.216364 |  |  |  | 0.304348 | 0.303933 |
| `94332ac571d8d0d2e6fd` | labram<br>faced-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.000000 |  |  |  | 0.111111 | 0.035714 |
| `a94ca69f15de63e787fd` | labram<br>faced-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.089730 |  |  |  | 0.193237 | 0.192771 |
| `e27444973740f619e26b` | labram<br>faced-labram_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.241875 |  |  |  | 0.329039 | 0.323713 |
| `0695d4ddecf0258b10b5` | labram<br>faced-labram_scratch | scratch | 0 | completed_record<br>clinical_run | 0.037630 |  |  |  | 0.144659 | 0.141660 |
| `318662d5e1e6a1368376` | labram<br>faced-labram_scratch | scratch | 0 | completed_record<br>clinical_run | 0.040397 |  |  |  | 0.146806 | 0.147173 |
| `a79072d25e7588d5ebdf` | labram<br>faced-labram_scratch | scratch | 0 | completed_record<br>clinical_run | 0.038217 |  |  |  | 0.145464 | 0.141785 |
| `2f94bc3903b385bd6aea` | labram<br>faced-labram_scratch | scratch | 1 | completed_record<br>clinical_run | 0.057790 |  |  |  | 0.161836 | 0.155498 |
| `6c1bee475aa02d449316` | labram<br>faced-labram_scratch | scratch | 1 | completed_record<br>clinical_run | 0.051636 |  |  |  | 0.154187 | 0.139376 |
| `f8c76350082dc07a9755` | labram<br>faced-labram_scratch | scratch | 1 | completed_record<br>clinical_run | 0.038992 |  |  |  | 0.145464 | 0.134913 |
| `09a1117123997463c68a` | labram<br>faced-labram_scratch | scratch | 2 | completed_record<br>clinical_run | 0.035933 |  |  |  | 0.141573 | 0.139618 |
| `1eb0cfa87f5f39b8652b` | labram<br>faced-labram_scratch | scratch | 2 | completed_record<br>clinical_run | 0.064660 |  |  |  | 0.167606 | 0.167070 |
| `a404753063a130817e3a` | labram<br>faced-labram_scratch | scratch | 2 | completed_record<br>clinical_run | 0.028236 |  |  |  | 0.136205 | 0.133766 |
| `84f0c615bc28dcdfe562` | sparcnet<br>faced-sparcnet | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.418544 |  |  |  | 0.489936 | 0.475408 |
| `94be62ce077ae05670d9` | sparcnet<br>faced-sparcnet | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.147851 |  |  |  | 0.245840 | 0.226643 |
| `3ac74ad23c9d58021f1f` | sparcnet<br>faced-sparcnet | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.426098 |  |  |  | 0.492754 | 0.490051 |
| `cacef4b0bf600aa5fb10` | sparcnet<br>faced-sparcnet | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.173587 |  |  |  | 0.266237 | 0.256132 |
| `388357a80787cbf99030` | sparcnet<br>faced-sparcnet | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.415938 |  |  |  | 0.485641 | 0.477415 |
| `728feb276ac3cdbe9117` | sparcnet<br>faced-sparcnet | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.184173 |  |  |  | 0.278986 | 0.252531 |
| `9f5dc3aa56bd05274afc` | st_transformer<br>faced-st_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.257790 |  |  |  | 0.340311 | 0.341143 |
| `fcbfd7ecd836cc24e10a` | st_transformer<br>faced-st_transformer | not_explicitly_recorded | 0 | completed_record<br>clinical_run | 0.251577 |  |  |  | 0.337091 | 0.337731 |
| `9c377b10da4ab8f46be3` | st_transformer<br>faced-st_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.206909 |  |  |  | 0.295357 | 0.292375 |
| `e47b8ad700dd3cf57869` | st_transformer<br>faced-st_transformer | not_explicitly_recorded | 1 | completed_record<br>clinical_run | 0.251509 |  |  |  | 0.334809 | 0.334707 |
| `18700221b7b2053f14b7` | st_transformer<br>faced-st_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.234066 |  |  |  | 0.322464 | 0.318727 |
| `9b8fd3b9ef630e791888` | st_transformer<br>faced-st_transformer | not_explicitly_recorded | 2 | completed_record<br>clinical_run | 0.240532 |  |  |  | 0.326758 | 0.328358 |
| `2ffe0bb7a1c4bd923317` | tfm<br>faced-tfm_pretrained | pretrained | 0 | completed_record<br>clinical_run | 0.154292 |  |  |  | 0.249195 | 0.244456 |
| `ee2dcf98414d3557d349` | tfm<br>faced-tfm_pretrained | pretrained | 1 | completed_record<br>clinical_run | 0.123998 |  |  |  | 0.222625 | 0.219707 |
| `9a083e7320dea83c15f5` | tfm<br>faced-tfm_pretrained | pretrained | 2 | completed_record<br>clinical_run | 0.138981 |  |  |  | 0.235776 | 0.229361 |
