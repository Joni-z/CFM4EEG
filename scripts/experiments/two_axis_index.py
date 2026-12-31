"""Write experiments/two-axis.md: this repository's own runs grouped by role.

Reads experiments/runs.csv and experiments/ownership/. Values are copied from the ledger,
never recomputed. An own run that matches no family, or more than one, stops the script.
"""
from __future__ import annotations

import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORDS = ROOT / 'experiments'
csv.field_size_limit(10**9)

MAIN, ABLATION, OPERATOR, HISTORY, HOST, GRID = 'main', 'ablation', 'operator', 'history', 'host', 'grid'
COUPLET = 'couplet'
GROUPS = [
    (COUPLET, 'Couplet 训练与验证（L7–L10、L12–L13、L17–L20）'),
    (MAIN, '主模型：双轴 CfFT（measured 旋转）'),
    (ABLATION, '消融与对照（双轴）'),
    (OPERATOR, 'PAC 测量方式的变体（双轴）'),
    (HISTORY, '早期双轴变体（8 频带 Duplex / 原始频带波形，不是现在的 CfFT）'),
    (HOST, '前端迁移：接 BIOT、CBraMod、LaBraM、REVE 自己的编码器（不是双轴编码器）'),
    (GRID, '早期网格编码器（时间 / 逐带电极，没有跨带混合，不是双轴）'),
]
# family (run name without the dataset prefix) -> group, what differs from the main model
FAMILIES = [
    (r'couplet-wave-(tuev|iiic)-(off|real|perm)', COUPLET, '线性切块'),
    (r'couplet-recipe-(tuev|iiic)-e(3|5|10)-(off|real|perm)', COUPLET, '按末轮计分'),
    (r'couplet-separate-(tuev|iiic)-(off|real|perm)', COUPLET, '主干与耦合分开更新'),
    (r'couplet-split-tuev-(real|wrong|unsplit)', COUPLET, '分词器'),
    (r'couplet-ema-(tuev|iiic)-(full|fold[0-3])', COUPLET, '第 3 轮平均权重'),
    (r'heldout-(tuev|iiic)-fold[0-3]', COUPLET, '留一折训练患者'),
    (r'couplet-base-(iiic|tusz|isruc)', COUPLET, '五频带'),
    (r'couplet-window-(tuev|iiic)-(real|perm)', COUPLET, '整窗耦合'),
    (r'range_twoaxis_measured_20260917', MAIN, '2026-09 主实验'),
    (r'cfft_twoaxis_rebuild20261022', MAIN, '2026-10 重建，论文摘要的 TUEV 0.693'),
    (r'cfft_original_control_20261104', MAIN, 'CHB-MIT 原版对照'),
    (r'twoaxis_pac_torch_20261123', MAIN, 'Torch 重训，AAC 对照的 PAC 臂'),
    (r'select_reference_torch_20261214', MAIN, 'Torch L40S 重训，耦合选择实验的参照（seed 2）'),
    (r'range_twoaxis_identity_20260917', ABLATION, '不旋转'),
    (r'twoaxis_identity_torch_20261203', ABLATION, '不旋转（Torch H100）'),
    (r'twoaxis_inject_identity_torch_20261205', ABLATION, '不旋转（Torch A100，注入对照）'),
    (r'twoaxis_inject_add_torch_20261205', ABLATION, '不旋转，PAC 系数线性加到 token（Torch A100）'),
    (r'select_mechanism_torch_20261214', ABLATION, '耦合选择：0.25 s + 5 s 两个 PAC 窗口，加宽带对齐输入'),
    (r'select_pairgate_torch_20261214', ABLATION, '耦合选择：可学习的频带对增益'),
    (r'select_sourcegate_torch_20261214', ABLATION, '耦合选择：来源监督的门（TUSZ 上加载 TUEV 的门并冻结）'),
    (r'select_artifactmix_torch_20261214', ABLATION, '耦合选择：训练时以 0.3 概率叠加 TUEV 眼动/伪迹窗口'),
    (r'addon_long_torch_20261215', ABLATION, '冻结参照上只训练新增参数：5 s 第二窗口（A）'),
    (r'addon_long-shift_torch_20261215', ABLATION, '冻结参照上只训练新增参数：5 s 矩取自包络对相位循环移位后的信号（A 的对照）'),
    (r'addon_align_torch_20261215', ABLATION, '冻结参照上只训练新增参数：宽带对齐标量（B）'),
    (r'addon_align-power_torch_20261215', ABLATION, '冻结参照上只训练新增参数：宽带功率标量（B 的对照）'),
    (r'addon_both_torch_20261215', ABLATION, '冻结参照上只训练新增参数：5 s 第二窗口 + 宽带对齐标量（A+B）'),
    (r'addon-pilot_(long|align)_lr1e-[34]_torch_20261215', ABLATION, '冻结附加试验的预跑，只用验证集，没有测试分数'),
    (r'morph_rep_lr1e-[34]_torch_20261215', ABLATION, '冻结参照上只训练重复算子的写入（A9.2），只用验证集，没有测试分数'),
    (r'range_twoaxis_own_20260917', ABLATION, '用目标频带自己的相位旋转'),
    (r'range_twoaxis_weight_20260917', ABLATION, '只用耦合强度，不对齐相位'),
    (r'range_twoaxis_envelope_20260917', ABLATION, '只保留包络内容'),
    (r'range_twoaxis_measured_m200_20260917', ABLATION, 'PAC 窗口 200 点（主模型 50 点）'),
    (r'cfft_twoaxis_pac5s_20261203', ABLATION, 'PAC 窗口 1000 点（5 秒），其余同对照 48fea7d9'),
    (r'cfft_twoaxis_pac5s_20261202', ABLATION, 'PAC 窗口 1000 点（5 秒），其余同 2026-10 重建'),
    (r'range_twoaxis_measured_poolangle_20260917', ABLATION, '耦合角度按电极池化'),
    (r'cfft_twoaxis_noaug_rebuild20261022', ABLATION, '去掉输入增强'),
    (r'twoaxis_aac_torch_2026112[34]', ABLATION, 'PAC 换成 AAC'),
    (r'wave_patch_twoaxis_(noaug_)?rebuild20261022', ABLATION, '原始波形 patch，双轴编码器（时间 / 电极）'),
    (r'cbramod_tokenizer_twoaxis_20261021', ABLATION, 'CBraMod 前端接 CfFT 双轴编码器'),
    (r'cfft_cfc_(h2_twoaxis_20261029|reference_20261030|residual_twoaxis_20261030)', OPERATOR, 'CFC 算子接入'),
    (r'cfft_direct_20261104', OPERATOR, 'Candidate C 单路径'),
    (r'c-eval-legacy-20261104', OPERATOR, 'Candidate C 在 CHB-MIT 上的评估'),
    (r'cfft_copula_v1_lenovo_20261025', OPERATOR, 'copula 前端'),
    (r'cfft_explicit_pac_(identity|measured)(_notch)?_20261028', OPERATOR, '显式 PAC 测量前端'),
    (r'cfft_geo_transport_20261016', OPERATOR, '几何融合'),
    (r'cf2_v[123].*', HISTORY, 'CF2 系列'),
    (r'cf2_v0.*', GRID, 'CF2 v0 系列'),
    (r'(biot|cbramod|labram|reve)_(?!tokenizer_twoaxis).*', HOST, '前端迁移'),
]


def num(v):
    return f'{float(v):.4f}' if v not in ('', None) else '—'


def main():
    owner = {r['record_id']: r['owner'] for r in csv.DictReader((RECORDS / 'ownership/ownership-runs.csv').open())}
    rows = [r for r in csv.DictReader((RECORDS / 'runs.csv').open(encoding='utf-8-sig'))
            if owner.get(r['record_id'], 'operator') == 'operator']
    groups, notes = defaultdict(list), {}
    for r in rows:
        family = re.sub('^' + re.escape(r['dataset']) + '-', '', r['run_name'])
        hits = [(g, n) for p, g, n in FAMILIES if re.fullmatch(p, family)]
        if len(hits) != 1:
            raise SystemExit(f'{r["record_id"]} {r["run_name"]}: {len(hits)} matching families; edit FAMILIES')
        two_axis = r['encoder_axes'].startswith('双轴')
        if (hits[0][0] in (MAIN, ABLATION, HISTORY, COUPLET)) != two_axis and hits[0][0] != OPERATOR:
            raise SystemExit(f'{r["record_id"]} {r["run_name"]}: group and encoder_axes disagree')
        r['family'], notes[r['record_id']] = family, hits[0][1]
        groups[hits[0][0]].append(r)

    def lines(selected):
        out = ['| 数据集 | 运行 | 说明 | 协议 | seed | 主指标 | 分数 | balanced acc | 状态 | record_id |',
               '|---|---|---|---|---:|---|---:|---:|---|---|']
        for r in sorted(selected, key=lambda r: (r['dataset'], r['family'], r['seed'], r['record_id'])):
            out.append(f"| {r['dataset']} | {r['family']} | {notes[r['record_id']]} | {r['protocol']} | {r['seed']} | "
                       f"{r['primary_metric']} | {num(r['primary_value'])} | {num(r['balanced_acc'])} | {r['status']} | `{r['record_id']}` |")
        return out

    text = ['# CFM operator 线的实验', '',
            '这条线的模型都接双轴编码器（时间 / 电极×频带）。三轴编码器的实验在 demodulation 仓库。'
            '本页由 `scripts/experiments/two_axis_index.py` 从 [runs.csv](runs.csv) 生成，分数照抄台账，没有重算。', '',
            f'共 **{len(rows)}** 条本仓库专属记录，其中双轴 **{sum(r["encoder_axes"].startswith("双轴") for r in rows)}** 条。基线在各[数据集页面](README.md)。', '',
            '| 类别 | 记录数 | 数据集 |', '|---|---:|---|']
    for g, title in GROUPS:
        text.append(f'| [{title}](#{g}) | {len(groups[g])} | {", ".join(sorted({r["dataset"] for r in groups[g]}))} |')

    text += ['', '## 旋转与不旋转', '',
             '按数据集和 seed 匹配 20260917 的旋转与两批不旋转运行。差 = 旋转 − 不旋转。'
             '“其他配置差异”列出除 `pac_token_mode` 和运行名以外的不同字段。', '',
             '| 数据集 | 协议 | seed | 主指标 | 旋转 | 不旋转 | 差 | 硬件（旋转 / 不旋转） | 其他配置差异 |', '|---|---|---:|---|---:|---:|---:|---|---|']

    def flat(o, p=''):
        if isinstance(o, dict):
            return {k2: v2 for k, v in o.items() for k2, v2 in flat(v, f'{p}{k}.').items()}
        return {p[:-1]: json.dumps(o, sort_keys=True)}

    by = {(r['dataset'], r['family'], r['seed']): r for r in rows}
    for (d, f, s), b in sorted(by.items()):
        if f not in ('range_twoaxis_identity_20260917', 'twoaxis_identity_torch_20261203'):
            continue
        a = by[(d, 'range_twoaxis_measured_20260917', s)]
        assert (a['protocol'], a['test_windows'], a['primary_metric']) == (b['protocol'], b['test_windows'], b['primary_metric'])
        # Historical source_ref identifies the training host. The imported
        # December results have local paths; their three Slurm logs identify H100.
        hosts = {'amd': 'AMD MI210', '145': '145'}
        measured_host = hosts[a['source_ref'].split(':', 1)[0]]
        identity_host = 'Torch H100' if f == 'twoaxis_identity_torch_20261203' else hosts[b['source_ref'].split(':', 1)[0]]
        ca, cb = flat(json.loads(a['config_json'])), flat(json.loads(b['config_json']))
        other = sorted(k for k in set(ca) | set(cb) if ca.get(k) != cb.get(k) and k not in ('name', 'model_kwargs.pac_token_mode'))
        text.append(f"| {d} | {a['protocol']} | {s} | {a['primary_metric']} | {num(a['primary_value'])} | {num(b['primary_value'])} | "
                    f"{float(a['primary_value']) - float(b['primary_value']):+.4f} | {measured_host} / {identity_host} | {', '.join(other) or '无'} |")
    def validation_lines(selected):
        out = ['验证分按每组原规则列出。L9、L10 取末轮。L17 取第 3 轮平均权重，括号中为同一步原权重，折模型在训练患者留出折计分。'
               'L18 先在原验证集选轮，再单列相应训练患者留出折的 κ。折号从 0 开始。只有 L12 的 13 行有已公布的 L13 测试结果。'
               'TUSZ 为固定验证子集的梯形 PR-AUC，其余为 κ。', '',
               '| 卡片 | 库 | 运行 | seed | 计分范围 | 验证分 | L18 留出折 κ | 测试 κ | 状态 | record_id |',
               '|---|---|---|---:|---|---:|---:|---:|---|---|']
        for r in sorted(selected, key=lambda r: (r['dataset'], r['run_name'], int(r['seed']))):
            v = json.loads(r['diagnostic'])
            value = num(v['value'])
            if 'raw_epoch3' in v:
                value += ' (' + num(v['raw_epoch3']) + ')'
            scope = r['protocol'] if v['card'] != 'L12' else v['scope']
            out.append(f"| {v['card']} | {r['dataset']} | {r['run_name']} | {r['seed']} | {scope} | {value} | "
                       f"{num(v.get('outer_holdout_kappa'))} | {num(r['primary_value'])} | {r['status']} | `{r['record_id']}` |")
        return out

    for g, title in GROUPS:
        render = validation_lines if g == COUPLET else lines
        text += ['', f'<a id="{g}"></a>', '', f'## {title}', '', *render(groups[g])]
    (RECORDS / 'two-axis.md').write_text('\n'.join(text) + '\n')
    print(json.dumps({'own_records': len(rows), **Counter({g: len(v) for g, v in groups.items()})}))


if __name__ == '__main__':
    main()
