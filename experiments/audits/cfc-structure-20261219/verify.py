"""Package aggregate Torch receipts, verify the published contrasts and rebuild tables."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parents[2] / "scripts" / "experiments"
DATASETS = dict(tuev="TUEV", iiic="IIIC", tusz="TUSZ", isruc="ISRUC", tuab="TUAB", chbmit="CHB-MIT")
SPLITS = ("val", "test")
METRICS = dict(cohen_kappa="κ", pr_auc="PR-AUC", auroc="AUROC")
FILES = ("input", "summary", "feature_check", "results", "sensitivity")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source(name):
    if name == "v6-atlas.json":
        return HERE.parent / name
    if name.endswith(".md"):
        return HERE / name
    return SCRIPTS / name


def package(folder):
    release = {}
    for d in DATASETS:
        items = {key: folder / d / f"{key}.json" for key in FILES}
        if d in ("tuev", "tusz", "tuab"):
            items["patient_replay"] = folder / d / "patient_replay.json"
        release[d] = {key: json.loads(path.read_text()) for key, path in items.items()}
        release[d]["sha"] = {key: sha(path) for key, path in items.items()}
    return release


def verify(release):
    ref = json.loads(source("v6-atlas.json").read_text())["datasets"]
    cal = json.loads((HERE / "calibration.json").read_text())
    assert cal["plan_sha256"] == sha(HERE / "calibration-plan.md")
    for name, h in cal["sha256"].items():
        assert sha(source(name)) == h, name
    fits = set()
    replay = []
    rows = draws = shards = checked = 0
    for d in DATASETS:
        item = release[d]
        inp, summary, audit, res = (item[key] for key in FILES[:4])
        assert inp["dataset"] == summary["dataset"] == audit["dataset"] == res["dataset"] == d
        assert inp["code"] == summary["code"] == audit["code"] == res["code"]
        assert res["nboot"] == 1000 and res["seed"] == 20261219
        assert audit["passed"]
        for k in ("input", "summary"):
            assert audit[k+"_sha256"] == item["sha"][k] == res["checked"][k+"s" if k == "input" else k]
        for sources in (inp["code"], audit["verification"], res["checked"]["source"]):
            for name, h in sources.items():
                assert sha(source(name)) == h, (d, name)
        for s, v in audit["splits"].items():
            old = ref[d]["inputs"]["splits"][s]
            assert v["passed"] and v["rows"] == inp["counts"][s]["n"] == old["n"]
            for key in (s+"_labels.npy", s+"_signals.npy"):
                assert inp["files"][key] == old["source_sha256"][key]
            assert inp["files"][s+"_summaries.npy"] == old["summary_sha256"]
            assert len(summary[s]) == 64
            assert v["shards"] == len(summary["shards"][s])
            rows += v["rows"]
            shards += v["shards"]
            checked += v["sampled"]
        assert len(res["tasks"]) == dict(tuev=6, iiic=4).get(d, 2)
        for task, r in res["tasks"].items():
            assert len(r["arms"]) == (28 if task == "full" else 16 if d in ("tuev", "iiic") else 11)
            assert r["C"] == ref[d]["validation"]["F"]["C"]
            for a, v in r["arms"].items():
                assert int(v["index"]) not in fits and v["iterations"] <= 5000
                fits.add(int(v["index"]))
                if a in ("all", "fine", "env", "Rshuffle", "Renv", "Rphase"):
                    assert v["width"] == 138
                for s in SPLITS:
                    assert sum(r["counts"][s]) == v[s]["n"]
                    if task == "full" and a in ("F", "MI"):
                        k = "F" if a == "F" else "F+P"
                        old = ref[d]["validation"][k]["score"] if s == "val" else ref[d]["test"]["scores"][k]["value"]
                        err = v[s]["score"] - old
                        assert err == v[s]["replay_error"] and abs(err) < 1e-8, (d, s, a, err)
                        replay.append(err)
            for name, values in r["contrasts"].items():
                a, b = name.split("-")
                for s, val in values.items():
                    for k, field in (("value", "score"), ("equal", "equal"), ("held", "held")):
                        x, y = [r["arms"][arm][s][field] for arm in (a, b)]
                        if x is None or y is None:
                            assert val[k] is None
                        else:
                            assert abs(val[k]-(x-y)) < 1e-12
                    ci = val["ci"]
                    if ci is not None:
                        assert ci[0] <= ci[1] and val["discarded"] <= 100
                    draws += 1
    assert fits == set(range(340)) and len(replay) == 24 and shards == 410
    print(f"{rows:,} windows, {shards} shards, {checked} samples, {len(fits)} fits, "
          f"{draws} contrasts across splits, max error in 24 S1 replays {max(map(abs, replay)):.3g}")


def select(release):
    # No labels or scores from a test set enter this comparison.
    rows = {}
    for d in DATASETS:
        b = release[d]["results"]["tasks"]["target"]
        row = {"ratio": b["median"]["ratio"], "wave_ratio": b["weighted_median"]["ratio"],
               "delta": b["contrasts"]["pair-F"]["val"]["value"],
               "wave_delta": b["contrasts"]["pair-F"]["val"]["equal"],
               "held_delta": b["contrasts"]["pair-F"]["val"]["held"],
               "subband_delta": b["contrasts"]["pair-subband"]["val"]["value"]}
        rows[d] = row
    def rank(x, y, skip=None):
        group = [v for d, v in rows.items() if d != skip]
        return float(spearmanr([abs(np.log(v[x])) for v in group], [v[y] for v in group]).statistic)
    stats = {}
    for x, y in (("ratio", "delta"), ("wave_ratio", "wave_delta"),
                 ("ratio", "held_delta"), ("ratio", "subband_delta")):
        stats[y] = {"rho": rank(x, y), "drop": {d: rank(x, y, d) for d in DATASETS}}
    for d in DATASETS:
        rows[d]["independent_delta"] = patient(release, d, "target", "pair-F")["value"]
    stats["independent_delta"] = {"rho": rank("ratio", "independent_delta"),
                                  "drop": {d: rank("ratio", "independent_delta", d) for d in DATASETS}}
    return {"rows": rows, "stats": stats}


def delta(x):
    if x is None:
        return "—"
    return f"{x:+.6f}" if 0 < abs(x) < .00005 else f"{x:+.4f}"


def interval(x):
    v = delta(x["value"])
    if x["ci"] is None:
        return v + " [—]"
    low, high = x["ci"]
    return f"{v} [{delta(low)}, {delta(high)}]"


def table(head, rows):
    return "\n".join("| " + " | ".join(row) + " |" for row in
                     [head, ["---"] + ["---:"]*(len(head)-1), *rows])



def patient(release, d, task, key, s="val"):
    item = release[d]
    extra = item.get("patient_replay", {}).get("tasks", {}).get(task, {}).get(s)
    if extra and key in extra["contrasts"]:
        return extra["contrasts"][key]
    return item["results"]["tasks"][task]["contrasts"][key][s]


def coverage(release):
    lines = []
    for d, label in DATASETS.items():
        item = release[d]
        for s, split in zip(SPLITS, ("验证", "测试")):
            extra = item.get("patient_replay", {}).get("tasks", {}).get("full", {}).get(s)
            a = item["results"]["tasks"]["full"]["arms"]["F"][s]
            groups = str(extra["patients"] if extra else a["groups"]) + (" 块" if d == "iiic" else " 人")
            row = [label, split, groups, str(extra["n"] if extra else a["n"])]
            for k in ("all-MI", "all-fine", "all-env", "all-noR", "lags-randomlags"):
                row.append(interval(patient(release, d, "full", k, s)))
            lines.append(row)
    return table(["库", "划分", "重采样", "窗口", "PBHR 对 MI 基线", "对细分功率", "对包络",
                  "R 对删 R", "滞后曲线对乱序"], lines)


def matched(release):
    lines = []
    for d, label in DATASETS.items():
        for task, r in release[d]["sensitivity"]["stratified"].items():
            out = [label, task, str(r["mixed"]), f'{r["windows"]["fraction"]:.1%}', f'{r["pairs"]["fraction"]:.2%}']
            for k in ("all-MI", "all-fine", "all-env", "all-noR", "all-Rshuffle", "all-Renv", "AACsync-MI"):
                out.append(delta(r["contrasts"][k]))
            lines.append(out)
    return table(["库", "任务", "混合层", "窗口", "正负对", "PBHR", "对细功率", "对包络", "R", "对乱序",
                  "对包络峰", "同步 AAC"], lines)


def patient_check(release):
    checked = 0
    cohorts = json.loads((HERE/"cohort.json").read_text())
    for name, h in cohorts["source_sha256"].items():
        assert sha(source(name)) == h, name
    for d, item in release.items():
        if d == "tuab":
            assert item["patient_replay"]["mask"] == cohorts["val_noleak"]["sha256"]
        if d != "iiic":
            for s in SPLITS:
                bound = item["results"]["checked"].get(s+"_patient.npy")
                if not bound:
                    bound = item["patient_replay"]["masks"][s]
                assert bound == cohorts["verify"]["groups"][d][s]["sha"], (d, s)
        sens = item["sensitivity"]
        assert sens["results"] == item["sha"]["results"] and sens["passed"] and sens["dataset"] == d
        assert sens["code"] == sha(source("cfc_structure_sensitivity.py"))
        assert sens["plan"] == sha(HERE / "sensitivity-plan.md")
        assert sens["max_abs"] <= 1e-9
        checked += sens["checked"]
        if d in ("tuev", "tusz", "tuab"):
            r = item["patient_replay"]
            assert r["code"] == sha(source("cfc_structure_patient.py")) and r["seed"] == 20261219
            assert r["dataset"] == d
            for task, values in r["tasks"].items():
                expected = {"tuev": [58, 80], "tusz": [53, 43], "tuab": [421]}[d]
                assert set(values) == set(SPLITS[:len(expected)])
                for s, n in zip(SPLITS, expected):
                    if task == "full":
                        assert values[s]["patients"] == n
                    if d == "tuab":
                        assert values[s]["n"] == 74712
                        assert item["results"]["checked"]["val_patient.npy"] == r["masks"][s]
                    for k, contrast in values[s]["contrasts"].items():
                        a, b = k.split("-")
                        assert abs(contrast["value"]-(values[s]["scores"][a]-values[s]["scores"][b])) < 1e-12
                        if d != "tuab":
                            orig = item["results"]["tasks"][task]["contrasts"][k][s]["value"]
                            assert abs(orig-contrast["value"]) < 1e-12
        for s in SPLITS:
            base = item["results"]["tasks"]["full"]["arms"]["MI"][s]
            if d in ("isruc", "chbmit", "tuab"):
                assert base["unit"] == "patient"
                assert base["groups"] == {"isruc": 10, "chbmit": 2, "tuab": 424 if s == "val" else 253}[d]
    print(f"{checked} independent point and contrast checks")


def tables(release):
    content = ["# 六库全部对照", "窗口为计分单位。验证和测试各自计分。主对照为 all 减 MI。"
               "命名与对照见[分析报告](analysis-report.md)，分数及区间的原始精度见[汇总](probe-results.json)。"
               "区间为 1,000 次配对自助重采样的 2.5% 和 97.5% 分位数。按 368 行分块时，重复波形并入首次出现的块。"
               "无区间表示有效抽样不足 90% 或仅有两名患者。波形等权只改计分权重。跨集去重剔除早先划分出现过的完整波形。"
               "不同任务的绝对数值不可直接排序。"]
    selected = select(release)
    content += ["## 患者与重复波形复核",
                "本表优先按患者配对重采样。TUEV 和 TUSZ 在原始分块分析后恢复逐窗患者归属，点估计不变。"
                "TUAB 验证只保留与训练不重叠的 421 名患者，原版 424 人结果在下文完整表。"
                "IIIC 使用合并副本后的块，CHB-MIT 只有两名验证及两名测试患者。", coverage(release),
                "## 相近功率、MI 和慢波周期数内的验证 AUROC 差",
                "按[补充方案](sensitivity-plan.md)将四个变量的训练三分位数交叉。在同时含有正负样本的层内比较，按层内正负对数加权。"
                "表内占比相对于每个二分类任务的全部窗和全部正负对。PBHR 和同步 AAC 相对 MI 基线，R 相对去掉 R，"
                "其余为 all 相对列名中的替代输入。只检查分层后方向，不能排除层内混杂。", matched(release)]
    content.append("## 训练集富集与验证集 AUROC")
    lines = []
    for d, name in DATASETS.items():
        task = release[d]["results"]["tasks"]["target"]
        m, row = task["median"], selected["rows"][d]
        lines.append([name, "/".join(map(str, task["counts"]["train"])), "/".join(map(str, task["counts"]["val"])),
                      f'{m["ref"]:.6f}', f'{m["target"]:.6f}', f'{m["ratio"]:.3f}',
                      interval(task["contrasts"]["pair-F"]["val"]), delta(row["subband_delta"])])
    content += [table(["库", "训练负/正", "验证负/正", "参照 MI", "目标 MI", "比值",
                       "加 δ→β", "相对 13–17 Hz"], lines),
                "此表保留初次评估的分组，TUEV、IIIC 和 TUSZ 使用块。TUEV 和 TUSZ 的患者复核区间另在下表。MI 取通道均值的组内下中位数。最后一列用 6 维 δ→β 与同维 13–17 Hz 对数功率作比较，两者都加在 F 上。"
                "下表为 |log 比值| 与验证增量的 Spearman 秩相关。留一列指剔除该库后重算，非模型外推。"]
    content.append(table(["口径", "全部", *["去 "+name for name in DATASETS.values()]],
                         [[label, f'{selected["stats"][k]["rho"]:+.3f}',
                           *[f'{selected["stats"][k]["drop"][d]:+.3f}' for d in DATASETS]]
                          for k, label in (("delta", "原计分"), ("wave_delta", "两端波形等权"),
                                           ("held_delta", "验证剔除重叠"), ("independent_delta", "去除 TUAB 重合患者"), ("subband_delta", "相对单个细分频带"))]))
    lines = []
    for d, name in DATASETS.items():
        val = patient(release, d, "target", "pair-F")
        lines.append([name, interval(val), str(val["discarded"]),
                      interval(patient(release, d, "target", "pair-subband"))])
    content += ["### 优先用患者分组复核选库二分类",
                "TUAB 去掉 3 名重合患者。IIIC 仍用分块。CHB-MIT 两人不列区间。",
                table(["库", "相对 F", "无效抽样", "相对单个细分频带"], lines)]
    for d, name in DATASETS.items():
        data = release[d]
        content.append("## " + name)
        lines = []
        for s, label in (("train", "训练"), ("val", "验证"), ("test", "测试")):
            cnt = data["input"]["counts"][s]
            v = data["feature_check"]["splits"][s]
            lines.append([label, str(cnt["n"]), str(cnt["distinct"]),
                          str(data["input"]["overlap"][s]["rows"]) if s != "train" else "—",
                          str(v["sampled"]), str(v["cycles_missing"]), str(v["short_cycles"]),
                          str(v["raw_missing"]["H"]), str(v["rows"]*v["leads"]),
                          "/".join(str(n) for n in v["unmasked_partner"].values())])
        content.append(table(["划分", "窗", "不同波形", "跨集重复窗", "抽查窗", "无效导联窗", "周期不足", "H 缺失",
                              "导联窗", "AAC 三臂未共同屏蔽"], lines))
        for task, r in data["results"]["tasks"].items():
            arms = r["arms"]
            units = "、".join(f'{arms["F"][s]["groups"]} ' +
                             ("名患者" if arms["F"][s]["unit"] == "patient" else "个块") for s in SPLITS)
            content.append(f'### {name} · {task} · {METRICS[r["metric"]]}')
            content.append(f'训练 C = {r["C"]}。验证、测试分别使用 {units}。')
            content.append(table(["输入", "维数", "验证", "测试", "验证等权", "测试等权", "验证去重", "测试去重"],
                                 [[a, str(x["width"]), *[f"{x[s][k]:.4f}" if x[s][k] is not None else "—"
                                                       for k in ("score", "equal", "held") for s in SPLITS]]
                                  for a, x in arms.items()]))
            content.append(table(["对照", "验证差 [95% 区间]", "测试差 [95% 区间]", "无效抽样 验证/测试"],
                                 [[key, interval(x["val"]), interval(x["test"]),
                                   f'{x["val"]["discarded"]}/{x["test"]["discarded"]}']
                                  for key, x in r["contrasts"].items()]))
    return "\n\n".join(content) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pack", type=Path, help="Directory of the six aggregate receipt sets")
    args = parser.parse_args()
    dest = HERE / "probe-results.json"
    release = package(args.pack) if args.pack else json.loads(dest.read_text())
    verify(release)
    patient_check(release)
    outputs = {dest: json.dumps(release, ensure_ascii=False, allow_nan=False, separators=(",", ":"))+"\n",
               HERE / "selection.json": json.dumps(select(release), indent=2, allow_nan=False)+"\n",
               HERE / "stats-appendix.md": tables(release)}
    for path, content in outputs.items():
        if args.pack:
            path.write_text(content)
        else:
            assert content == path.read_text(), path
