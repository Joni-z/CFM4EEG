"""Turn aggregate-only results.json into the fixed tables and two supporting interval plots."""
import json
from pathlib import Path

DEST = Path("analysis-output")
COHORTS = ["iiic", "tuev"]
REL = {"PAC":"PAC", "AAC":"AAC", "both":"合用"}
SCOPES = {"lateralized":"偏侧", "overall":"整体", "generalized":"全面"}
STAGES = {"W":"W", "WS":"W+S", "WSp":"W+Sπ"}
DATA = {}


def fmt(value, digits=1, mult=1):
    def num(x):
        rounded = round(x * mult, digits)
        if x and not rounded:
            return f"{x * mult:+.2g}"
        return f"{rounded:+.{digits}f}" if rounded else f"{0:.{digits}f}"
    return f"{num(value['point'])} [{num(value['lo'])}, {num(value['hi'])}]"


def textpct(item):
    if item is None:
        return "不算比例"
    return " / ".join(fmt(item[k], 0, 100) for k in ("W_to_WS", "WSp_to_WS"))


def rows(scopes):
    for s in scopes:
        for d in COHORTS:
            section = DATA[d][s]
            for rel, label in REL.items():
                yield s, d, rel, label, section, section["relations"][rel]


def main_table(scopes=("lateralized",)):
    table = ["| 队列 | 关系 | W | W+S | W+Sπ | W 减 W+S | W+Sπ 减 W+S | 两个减少量各占 W 的 % |",
             "|---|---|---:|---:|---:|---:|---:|---|"]
    for s, d, _, label, _, item in rows(scopes):
        head = d.upper() if len(scopes)==1 else d.upper() + " " + SCOPES[s]
        entries = [fmt(item["specific"][b]["mbit"]) for b in STAGES]
        entries += [fmt(item[k]["mbit"]) for k in ("drop_W", "drop_WSp")]
        entries.append(textpct(item["fraction_of_W_mbit"]))
        table.append("| " + " | ".join([head, label] + entries) + " |")
    return "\n".join(table)


def save(name, content):
    with (DEST / name).open("w") as f:
        f.write(content.strip() + "\n")


def tables():
    intro = """# 耦合还剩多少

真减乱，单位 mbit/窗，方括号是按患者配对的 95% 区间。偏侧是主问题。整体为六个真类的等权平均，两个放电类别各算本类窗口的真类对数损失减少量。

W 已含单频带和宽带形状。S 加入慢周期形状和谐波。Sπ 在拟合、校准、留出内分别打乱 S 整行。两列减少量与最后一列的两个比例依次以 W、W+Sπ 为起点，分母都用 W 的真减乱。W 区间下限不大于零时不算比例。

"""
    lines = [intro + main_table(tuple(SCOPES)), "", "## 已有真耦合时再加 S", "",
             "单位仍为 mbit/窗。末列用第一项减第二项，正值表示已有真耦合时 S 增益更少。两项均以不加 S 为参照。", "",
             "| 队列 | 类别 | 关系 | W 上加 S | W 加真耦合后再加 S | S 的增益减少量 |",
             "|---|---|---|---:|---:|---:|"]
    for s, d, _, label, section, item in rows(SCOPES):
        vals = [section["shape"]["on_W"], item["S_on_W_plus_real"], item["S_gain_reduction"]]
        lines.append("| " + " | ".join([d.upper(), SCOPES[s], label, *[fmt(v["mbit"]) for v in vals]]) + " |")
    lines += ["", "若同一格两向增益都保留，只能说两组读数各含预测信息。若区间跨零，方向仍不确定。尖波可同时产生形状与耦合，不能由增益推断独立振荡源。"]
    save("analysis-report.md", "\n".join(lines))

    details = ["# 统计核验", "", "只用训练集。每折留出整组患者，去除与留出波形重复的拟合及校准行。以下人数和窗数按拟合、校准、留出排列。", "",
               "| 库 | 外折 | 人数 | 窗数 | 外层及内层剔除窗 | 患者及波形重叠数 |", "|---|---:|---|---|---|---|"]
    for d in COHORTS:
        for f in DATA[d]["audit"]["folds"]:
            def counts(key):
                return " / ".join(str(f[s][key]) for s in ("fit", "calibrate", "held"))
            details.append(f"| {d.upper()} | {f['fold']} | {counts('patients')} | {counts('n')} | {f['removed_outer']} / {f['removed_inner']} | {f['patient_overlap']} / {f['waveform_overlap']} |")
    for d in COHORTS:
        a = DATA[d]["audit"]
        classes = "、".join(f"{name} {n} 人 {m} 窗" for name,n,m in zip(DATA[d]["class_names"],a["class_patients"],a["train_class_n"]))
        details += ["",f"- {d.upper()} 共 {a['patients']} 人 {a['train_windows']} 窗。{classes}。"]
    details += ["", "同一患者可进入多个类别。每人所有窗一起重抽 4,000 次，各臂共用，固定种子 0。95% 区间为逐项分位数，不含重新拟合的不确定性，不作多重检验推断。绝对损失、各臂宽度及每项有效重复数见 [results.json](../results.json)。", "",
                "## 加入形状后", "", "两列 Δκ 均按未校准六类最大分数计算。偏侧、全面各在全部窗口折成一对其余。后两列是同一真减乱，单位 mbit/窗。", "",
                "| 队列 | 类别 | 关系 | 真减不加 Δκ | 真减乱 Δκ | 真减乱，校准 | 真减乱，未校准 |", "|---|---|---|---:|---:|---:|---:|"]
    for s, d, _, label, _, item in rows(SCOPES):
        eff = item["specific"]["WS"]
        entries = [fmt(item["total"]["WS"]["kappa"], 4),fmt(eff["kappa"], 4),fmt(eff["mbit"]),fmt(eff["raw_mbit"])]
        details.append("| " + " | ".join([d.upper(), SCOPES[s], label, *entries]) + " |")
    details += ["", "## 对照读数", "", "M 只放频谱和单频带。真减乱与形状对照均用 mbit/窗。", "",
                "| 队列 | 类别 | M 上 PAC | M 上 AAC | M 上合用 | W+S 相对 W | W+S 相对 W+Sπ |",
                "|---|---|---:|---:|---:|---:|---:|"]
    for d in COHORTS:
        for s in SCOPES:
            q = DATA[d][s]
            nums = [fmt(q["relations"][r]["specific"]["M"]["mbit"]) for r in REL]
            nums += [fmt(q["shape"][r]["mbit"]) for r in ("on_W","vs_shuffled")]
            details.append("| " + " | ".join([d.upper(), SCOPES[s], *nums]) + " |")
    save("stats-appendix.md", "\n".join(details))


def figures():
    import matplotlib as mpl
    mpl.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.font_manager import FontProperties
    font = FontProperties(fname="/System/Library/Fonts/STHeiti Medium.ttc")
    colors = ("#345778", "#007C63", "#C25B23")
    for reverse in (False, True):
        fig, axes = plt.subplots(1, 2, figsize=(10, 4.9), layout="constrained")
        for ax, d in zip(axes, COHORTS):
            block = DATA[d]["lateralized"]
            if reverse:
                labels = ["只加形状", "已有 PAC", "已有 AAC", "已有两者"]
                groups = [[block["shape"]["on_W"]["mbit"], *[block["relations"][k]["S_on_W_plus_real"]["mbit"] for k in REL]]]
                legend = ["再加 S 的增益"]
            else:
                labels = list(REL.values())
                groups = [[block["relations"][k]["specific"][b]["mbit"] for k in REL] for b in STAGES]
                legend = list(STAGES.values())
            for i, group in enumerate(groups):
                for j, stat in enumerate(group):
                    y = len(labels)-j-1 + ((1-i)*.22 if not reverse else 0)
                    ax.plot([stat["lo"],stat["hi"]], [y,y], color=colors[i], lw=2, solid_capstyle="round")
                    ax.plot(stat["point"], y, "o", color=colors[i], ms=6, label=legend[i] if not j else None)
            ax.axvline(0, ls="--", color="#64748B", lw=1, zorder=0)
            ax.set_axisbelow(True)
            ax.grid(axis="x", color="#E1E7EB", lw=.8)
            ax.set_yticks(range(len(labels)), labels[::-1], fontproperties=font, fontsize=11)
            ax.set_ylim(-.55, len(labels)-.1)
            ax.set_title(d.upper() + (" · LPD" if d=="iiic" else " · PLED"), size=14, weight="bold")
            ax.set_xlabel("mbit / 窗", fontproperties=font, fontsize=11)
            ax.spines[["left","top","right"]].set_visible(False)
            ax.tick_params(axis="y", length=0, pad=8)
            ax.legend(loc="upper center", ncol=len(legend), frameon=False, prop=font)
        title = "已有真耦合时，慢周期形状和谐波还增加多少信息" if reverse else "偏侧放电上的耦合增益，真值减时间打乱"
        fig.suptitle(title + "（患者配对 95% 区间）", fontproperties=font, fontsize=15)
        fig.savefig(DEST / ("reverse.png" if reverse else "specific.png"), dpi=160, bbox_inches="tight")
        plt.close(fig)


if __name__ == "__main__":
    DATA = json.loads(Path("results.json").read_text())
    DEST.mkdir(exist_ok=True)
    tables()
    figures()
    print(main_table())
