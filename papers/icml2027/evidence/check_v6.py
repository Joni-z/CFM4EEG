"""Run from cfm-operator with the plots Python. Does not fit, resample, or edit any evidence."""

import argparse
import csv
import hashlib
import json
import math
import os
import re
import runpy
import statistics
import sys
from pathlib import Path

if not __debug__:
    raise RuntimeError("Verification requires Python assertions. Remove -O or PYTHONOPTIMIZE.")
A = Path("experiments/audits")
S = Path("scripts/experiments")
parser = argparse.ArgumentParser()
parser.add_argument("tex", type=Path, nargs="?", default=Path("papers/icml2027/main.tex"))
parser.add_argument("--skip-plots", action="store_true")
parser.add_argument(
    "--private-readouts",
    type=Path,
    help="Optional directory containing the four original readout receipts",
)
args = parser.parse_args()
T = args.tex.read_text()
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
load = lambda n: json.loads((A / (n + ".json")).read_text())
atlas, co, bridge, cluster, sleep, support = [
    load("v6-" + x) for x in ("atlas", "atlas-coblock", "bridge", "cluster", "sleep", "support")
]
profile = load("feature-profile-tuev-20261213")
grid = load("tuev-mechanism-grid-20261214")
D = atlas["datasets"]
print("Manuscript", args.tex, sha(args.tex))
print("Frozen source files")
for p in sorted(A.glob("v6-*.json")):
    print(p.name, sha(p))


def same(a, b):
    assert abs(a - b) < 1e-11, (a, b)


def tab(label):
    return T.split(r"\label{" + label + "}", 1)[1].split(r"\end{tabular", 1)[0].splitlines()


def numbers(s):
    s = re.sub(r"(?<=\d),(?=\d{3}\b)(?!\d*\.)", "", s.replace("{,}", ","))
    return [float(t) for t in re.findall(r"[-+]?(?:\d+\.\d+|\.\d+|\d+)", s)]


def check(row, expected):
    values = numbers(row)
    assert values == expected, (row, values, expected)


def rnd(x, n):
    return float(f"{x:.{n}f}")


def ci(x, n=4):
    assert x.get("discarded", 0) == 0
    return [rnd(a, n) for a in [x["value"], *x["ci"]]]


def matchcols(line, expected):
    check("&".join(line.split("&")[1:]), expected)


for k, h in atlas["code"].items():
    assert sha(S / k) == h, k
assert sha(S / "v6_atlas_coblock/compute.py") == co["code_sha256"]
assert atlas["plan"] == sha(A / "v6-atlas-plan.md")
assert co["primary_report_sha256"] == atlas["verification"]["tuev"]["report_sha256"]
assert co["prediction_sha256"] == D["tuev"]["prediction_sha256"]
keys = ("tuev", "iiic", "isruc", "tusz", "chbmit", "tuab")
names = ("TUEV", "IIIC", "ISRUC", "TUSZ", "CHB-MIT (enriched)", "TUAB (legacy)")
groups = ("periodic", "periodic", "N2", "Seizure", "Seizure", "Abnormal")
metrics = {"cohen_kappa": r"$\kappa$", "pr_auc": "PR-AUC", "auroc": "AUROC"}
assert set(D) == set(keys)
lines = tab("tab:atlas")
for i, (key, name, group) in enumerate(zip(keys, names, groups)):
    row = D[key]
    assert row["analysis_sha256"] == atlas["code"]["v6_atlas.py"] and row["plan"] == atlas["plan"]
    v = atlas["verification"][key]
    assert (
        v["status"] == "passed"
        and v["point_scores"] == 8
        and v["resampled_scores"] == 80
        and v["max_score_or_ratio_error"] < 1e-12
    )
    t = row["test"]
    sc = [t["scores"][q]["value"] for q in ["F", "P", "F+P"]]
    assert sorted(t["permuted"]) == ["shuffle_" + str(j) for j in range(4311, 4316)]
    same(t["mean_permuted"], statistics.mean(t["permuted"].values()))
    same(t["increment"]["value"], sc[-1] - sc[0])
    same(t["over_permuted"]["value"], sc[-1] - t["mean_permuted"])
    val = row["validation"]
    c = val["F"]["C"]
    assert {a["C"] for a in val.values()} == {c}
    assert len(val) == 8
    assert max(val["F"]["grid"], key=lambda a: (a["score"], -a["C"]))["C"] == c
    assert all(p["iterations"] < p["max_iter"] == 1200 for a in val.values() for p in a["grid"])
    f = val["F"]["score"]
    dv = val["F+P"]["score"] - f
    same(dv, row["validation_contrast"]["increment"])
    splits = row["inputs"]["splits"]
    for d in splits.values():
        assert sum(d["counts"].values()) == d["n"]
    counts = [splits[s]["n"] for s in ["train", "val", "test"]]
    b = row["bootstrap"]
    assert (b["seed"], b["block"], b["n"], b["groups"]) == (
        20261215,
        368,
        2000,
        math.ceil(counts[-1] / 368),
    )
    top, bottom = [l for l in lines if l.startswith(name + " &")]
    assert top.split("&")[1].strip() == metrics[row["metric"]]
    matchcols(top, [rnd(a, 4) for a in sc] + ci(t["increment"]) + ci(t["over_permuted"]))
    matchcols(bottom, [c] + counts + [rnd(f, 4), rnd(dv, 4)])
    mi = row["mi"]["delta-beta"]
    h = dict(zip(row["classes"], [splits["test"]["counts"][str(j)] for j in range(len(row["classes"]))]))
    assert mi["reference_n"] == h[mi["reference"]]
    for g, p in mi["classes"].items():
        same(p["median"] / mi["reference_median"], p["ratio"]["value"])
        assert p["ratio"]["discarded"] == 0
        if g in h:
            assert p["n"] == h[g]
    if group == "periodic":
        assert mi["classes"]["periodic"]["n"] == sum(
            h[g] for g in (("GPED", "PLED") if key == "tuev" else ("LPD", "GPD"))
        )
    st = row["sensitivity"]["block_736"]
    same(st["value"], t["increment"]["value"])
    assert (
        (t["increment"]["ci"][0] > 0)
        == (t["over_permuted"]["ci"][0] > 0)
        == (st["ci"][0] > 0)
        == (key in ("tuev", "iiic", "tusz", "chbmit"))
    )
    assert not st["discarded"]
    g = mi["classes"][group]
    print(
        f"A{i + 1} {name}: test+val 15 fields; controls-F={t['mean_permuted'] - sc[0]:+.7f}; {group} / {mi['reference']} n={g['n']}/{mi['reference_n']}",
        ci(g["ratio"], 3),
    )
assert sum(D[k]["test"]["increment"]["value"] > 0 for k in D) == 5
assert sum(D[k]["test"]["increment"]["ci"][0] > 0 for k in D) == 4
for split, val in [("val", 89.2), ("test", 66.8)]:
    sp = D["tuev"]["inputs"]["splits"][split]
    assert rnd(100 * sp["counts"]["5"] / sp["n"], 1) == val
assert D["chbmit"]["inputs"]["splits"]["test"]["subjects"] == 2
for k, v in [("tuev", [3.117, 2.163, 4.234]), ("iiic", [1.682, 1.400, 1.950])]:
    assert ci(D[k]["mi"]["delta-beta"]["classes"]["periodic"]["ratio"], 3) == v
for k, v in [("LPD", [1.676, 1.408, 1.956]), ("GPD", [1.690, 1.184, 2.370])]:
    assert ci(D["iiic"]["mi"]["delta-beta"]["classes"][k]["ratio"], 3) == v
ii = D["iiic"]["sensitivity"]["exploratory_complete_test"]
assert ii["n_test"] - ii["n_complete"] == 540 and ci(ii["increment"]) == [0.0530, 0.0333, 0.0720]
assert ci(D["isruc"]["sensitivity"]["exploratory_subject"]) == [-0.0048, -0.0142, 0.0035]
same(D["tuev"]["sensitivity"]["equal_waveform"]["increment"], co["waveform"]["increment"]["value"])
assert ci(co["waveform"]["increment"]) == [0.0803, 0.0458, 0.1187]
assert ci(co["waveform"]["periodic_over_background"], 3) == [1.999, 1.722, 2.389]
print("A7-9 Atlas sensitivity checks, pooled ratios and additional grouped-block analysis OK")
pro = bridge["provenance"]
assert pro["plan_sha256"] == sha(A / "v6-bridge-plan.md")
for k, v in pro["code"].items():
    assert sha(S / k) == v, k
for field, f in [
    ("source", S / "v6_cluster.py"),
    ("indicators_source", S / "mechanism_indicators.py"),
    ("plan", A / "v6-cluster-plan.md"),
    ("archive", A / "tuev-mechanism-grid-20261214.json"),
]:
    assert sha(f) == cluster["sha256"][field], f
for k, v in support["sha256"].items():
    if k.endswith(".json"):
        assert sha(A / k) == v
    if k.endswith(".py"):
        assert sha(S / k) == v
for k, v in [("signals", "test_signals.npy"), ("labels", "test_labels.npy")]:
    assert (
        pro["data"][v]
        == cluster["sha256"][k]
        == support["sha256"][v]
        == D["tuev"]["inputs"]["splits"]["test"]["source_sha256"][v]
    )
assert bridge["overall_pattern"] == "unresolved"
assert bridge["bootstrap"]["draws"] == 10000 and bridge["bootstrap"]["blocks"] == 77
for f in ("distinct", "rows", "reassigned_rows", "conflicting", "conflicting_rows", "blocks"):
    assert (
        pro["waveforms"][f]
        == co[
            {
                "conflicting": "conflicts",
                "conflicting_rows": "rows_with_conflicts",
                "reassigned_rows": "reassigned",
                "blocks": "occupied",
            }.get(f, f)
        ]
    )
rows = [r for r in tab("tab:bridge") if re.search(r"&\s+[02]\s+&", r)]
assert len(rows) == 2
# Replay both archived pairs, then check the printed pair against the same results.
for j, (label, seed) in enumerate([("GPED", 0), ("GPED", 2), ("PLED", 0), ("PLED", 2)]):
    rr = bridge["classes"][label]
    a = rr["annotation"]
    w = rr["waveform"]
    assert rr["decision"] == "unresolved"
    expected = [seed]
    for weighting, arm, coverage in [
        (a, "unadjusted", "ci95"),
        (a, "adjusted", "ci98_75"),
        (w, "adjusted", "ci95"),
    ]:
        use = "s" + str(seed)
        m = weighting["slope"][use][arm]
        assert m["valid"] == 10000 and m[coverage][0] < 0 < m[coverage][1]
        assert not weighting["slope"][use]["support_failures"]
        expected.extend([rnd(x, 2) for x in [m["estimate"], *m[coverage]]])
        g = weighting["coupled"][use]
        same(g["delta_pp"]["estimate"], 100 * (g["rotation_correct"] - g["identity_correct"]))
    if seed == 2:
        r = rows[j // 2]
        assert r.split("&")[0].strip() == label
        check(r, expected)
    assert (expected[4] > 0) == (seed == 2)
    print(
        f"B{j + 1}",
        label,
        seed,
        "slopes",
        expected[1:],
        "recall, readout",
        [
            (
                rnd(x["coupled"][use]["delta_pp"]["estimate"], 2),
                rnd(x["coupled"][use]["pac_error_reduction"]["estimate"], 3),
            )
            for x in (a, w)
        ],
    )
for lab, count, nwave, others, nblocks, quart, sd in [
    ("GPED", 3954, 519, 723, 27, [8.86, 10.88, 12.29], 2.09),
    ("PLED", 1475, 517, 523, 22, [8.99, 10.69, 11.91], 2.16),
]:
    x = bridge["classes"][lab]["annotation"]
    s = support["blocks_368"][lab]
    assert x["coupled"]["rows"] == s["rows"] == count and x["uncoupled"]["rows"] == others
    assert (
        x["coupled"]["waveforms"] == s["waveforms"] == nwave
        and x["coupled"]["blocks"] == s["occupied_blocks"] == nblocks
    )
    assert [rnd(t, 2) for t in x["slope"]["persistence_q10_25_50_75_90"][1:4]] == quart
    assert rnd(x["slope"]["residual_persistence_sd"], 2) == sd
assert sum(support["blocks_368"]["GPED"]["two_largest_block_counts"]) == 1763
for k in ["s0", "s2"]:
    pooled = (
        sum(
            cl["annotation"]["all"][k]["pac_error_reduction"]["estimate"]
            * cl["annotation"]["all"]["rows"]
            for cl in bridge["classes"].values()
        )
        / 29421
    )
    same(pooled, pro["probe_replay"][k]["unclipped_delta_r2"])
    same(
        pro["probe_replay"][k]["clipped_delta_r2"],
        profile["compare"][k]["scopes"]["tokenizer"]["groups"]["PAC (X001-X003)"]["delta"],
    )
    print("B5", k, "unclipped / clipped", pooled, pro["probe_replay"][k]["clipped_delta_r2"])
assert [
    support["blocks_368"]["legacy"][k] for k in ("spanning_waveforms", "rows_of_spanning_waveforms")
] == [1336, 19972]
assert [
    support["contiguous_fifths"]["pathological_vs_BCKG"]["all-windows"][k]
    for k in ("spanning_waveforms", "rows_of_spanning_waveforms")
] == [75, 1456]
for key, n in [("shuffled", 13), ("same_class", 68)]:
    assert all(support["swaps"][key][s]["identical_waveform"] == n for s in ["s0", "s2"])
assert support["q90"]["rows"]["N"]["by_label"]["GPED"] == 72
assert support["q90"]["under_4_cycles"] == dict(annotation_units=10858, distinct_pairs=649)
for gate, expected in [("q90", [0.1, 4.9, 25.5, 69.5]), ("q75", [1.1, 3.0, 19.0, 76.9])]:
    g = support[gate]
    assert [
        rnd(100 * g["rows"][n]["annotation_units"] / g["annotation_units"], 1)
        for n in ["N", "W", "T", "unassigned"]
    ] == expected
    assert sum(v["distinct_pairs"] for v in g["rows"].values()) == g["distinct_pairs"]
    print(
        "D1",
        gate,
        "N annotations / total",
        g["rows"]["N"]["annotation_units"],
        g["annotation_units"],
        "distinct N / total pairs",
        g["rows"]["N"]["distinct_pairs"],
        g["distinct_pairs"],
    )
assert sum(x["rows"] for x in support["q90_window_rows"].values()) == 29421
assert [x["rows"] for x in support["q90_window_rows"].values()] == [0, 91, 2142, 6090, 0, 21098]
ev = grid["synthetic"]["evaluation"]
assert ev["by_kind"]["W/sharp"]["delta-beta"]["rows"] == {"N": 2, "W": 19, "T": 1, "unassigned": 8}
for key, k in [
    ("delta-beta", [[133, 1, 0, 14, 53], [5, 44, 1, 20, 530], [0, 0, 111, 5, 484], [4, 0, 0, 1, 189]]),
    ("theta-gamma", None),
    ("alpha-gamma", None),
]:
    x = ev["by_pair"][key]["confusion"]
    if k:
        assert x == k
    else:
        assert (x[1][0], sum(x[1][:-1])) == ({"theta-gamma": (97, 184), "alpha-gamma": (61, 190)})[key]
    print(
        "D2",
        key,
        "true N / called N precision",
        x[0][0],
        sum(row[0] for row in x),
        rnd(x[0][0] / sum(row[0] for row in x), 2),
    )
c = cluster["partitions"]
assert c["3"]["counts"] == [1382, 2472, 1392] and sum(c["3"]["counts"]) == 5246
assert [z["missing_carrier"] for z in c["3"]["profiles"]] == [519, 130, 0] and rnd(
    c["3"]["impute_carrier"], 4
) == 0.3603
assert [rnd(c[k]["ari_median"], 3) for k in "234"] == [0.972, 0.954, 0.909]
assert [rnd(c[k]["silhouette"], 3) for k in "234"] == [0.393, 0.311, 0.283]
assert [
    rnd(x, 3) for x in [*c["3"]["ari_range"], cluster["ari_without_carrier"], cluster["ari_refit_q75"]]
] == [0.899, 0.984, 0.270, 0.380]
for label, pct in [("BCKG", 8.8), ("GPED", 78.8), ("PLED", 90.7), ("pathological_unassigned", 89.1)]:
    x = cluster["composition"][label]
    z = x["weighted_counts"]
    raw = x["annotation_counts"]
    same(sum(z[1:]) / sum(z), 1 - x["weighted_share"][0])
    assert rnd(100 * sum(z[1:]) / sum(z), 1) == pct and x["valid_draws"] == 2000
    if label == "pathological_unassigned":
        assert rnd(100 * sum(raw[1:]) / sum(raw), 1) == 81.4
        assert sum(raw) == sum(
            support["q90"]["rows"]["unassigned"]["by_label"][name] for name in ["SPSW", "GPED", "PLED"]
        )
    print(
        "C1",
        label,
        "B+C weighted / annotation %",
        pct,
        rnd(100 * sum(raw[1:]) / sum(raw), 1),
        "weighted / raw denominators",
        sum(z),
        sum(raw),
    )
print("C2 Profile memberships, ARI and silhouette OK")
assert r"\label{tab:readout-sensitive}" in T


def check_readout_table():
    rs = load("v6-readout-sensitivity")
    assert rs["inputs"]["models"] == pro["models"] and rs["inputs"]["waveforms"] == pro["waveforms"]
    assert rs["draws"] == 10000 and rs["seed"] == 20261215 and max(rs["max_abs_errors"].values()) < 1e-10
    assert rs["plan_sha256"] == sha(A / "v6-readout-sensitivity-plan.md")
    assert rs["script_sha256"] == sha(S / "v6_readout_sensitivity.py") and rs["loader_sha256"] == sha(
        S / "v6_bridge_inputs.py"
    )
    rr = [r for r in tab("tab:readout-sensitive") if re.search(r"&\s+[02]\s+&", r)]
    assert len(rr) == 2
    for i in range(4):
        w = ["annotation", "waveform"][i // 2]
        sd = ["s0", "s2"][i % 2]
        exp = [int(sd[-1])]
        for endpoint in ["clipped_pac_r2", "kappa"]:
            row = rs[w][sd][endpoint]
            delta = row["difference"]
            same(row["rotation"]["value"] - row["identity"]["value"], delta["value"])
            assert (
                row["invalid_draws"] == 0
                and (delta["ci95"][0] > 0) == (endpoint == "clipped_pac_r2")
                and delta["ci95"][1] > 0
            )
            exp.extend([rnd(v, 4) for v in [delta["value"], *delta["ci95"]]])
        if sd == "s2":
            line = rr[i // 2]
            assert line.startswith("Annotation" if w == "annotation" else "Distinct waveform")
            check(line, exp)
        print("R" + str(i + 1), w, sd, "clipped ΔR2 and Δκ", exp[1:])
    assert ci(co["annotation"]["increment"]) == [0.068, 0.0307, 0.1089]
    assert ci(co["annotation"]["periodic_over_background"], 3) == [3.117, 1.990, 4.458]
    assert "0.142" in T and "0.098" in T
    print("R5 co-block values and readout sensitivities match the amended assembly")


check_readout_table()
sr = sleep["test"]["receipt"]
assert sr["manifest"] == D["isruc"]["inputs"]["manifest"] and sr["plan"] == sha(A / "v6-sleep-plan.md")
for k, v in sr["arrays"].items():
    assert v == D["isruc"]["inputs"]["splits"]["test"]["source_sha256"][k]
assert sha(S / "v6_sleep_measure.py") == sr["measurement"] and sha(S / "v6_sleep.py") == sr["summary"]
assert sha(S / "v6_sleep_controls.py") == sleep["evaluation"]["receipt"]["controls"]
assert sha(A / "v6-sleep.json") == load("v6-sleep-verification")["sha256"]
assert (
    sr["replicates"] == 10000
    and sum(sr["sequence_counts"]) * 20 == sum(sr["stage_counts"].values()) == 8700
)
assert sleep["calibration"]["params"] == dict(r=0.8, s=1.25, feasible=28)
rows = [r for r in tab("tab:sleep") if " & " in r and "$" in r and r.lstrip().startswith("$")]
assert len(rows) == 3
for i, protocol in enumerate(["delta_beta_5s", "slow_sigma_5s", "slow_sigma_30s"]):
    ctrl = sleep["evaluation"]["protocols"][protocol]["counts"]
    neg = ["random_packets", "sawtooth", "repeated_sharp", "isolated_sharp", "noise"]
    assert all(v["n"] == 600 for v in ctrl.values())
    e = [ctrl["sustained"]["hits"], ctrl["packets"]["hits"], max(ctrl[k]["hits"] for k in neg)]
    for k, v in ctrl.items():
        n = 600
        p = v["hits"] / 600
        z = statistics.NormalDist().inv_cdf(0.975)
        mid = (n * p + 0.5 * z * z) / (n + z * z)
        half = z * math.sqrt(n * p * (1 - p) + z * z / 4) / (n + z * z)
        for a, b in zip([mid - half, mid + half], v["unconditional"]["ci95"]):
            same(a, b)
    for gate in ["q90", "q75"]:
        f = sleep["test"]["protocols"][protocol][gate]["stages"]
        counts = f["all"]["counts"]
        assert counts["units"] == counts["valid"] == (313200 if i < 2 else 52200)
        for k in ["valid", "hits", "gated"]:
            assert counts[k] == sum(f[g]["counts"][k] for g in sr["stage_counts"])
        e.extend([counts["hits"], counts["gated"]])
    matchcols(rows[i], e)
    print("S" + str(i + 1), protocol, "sustained, packets, worst negative of 600, q90/75 counts", e)
d = sleep["test"]["protocols"]["slow_sigma_30s"]["q90"]
assert sleep["evaluation"]["protocols"]["slow_sigma_30s"]["counts"]["sparse"]["hits"] == 17
assert (
    sleep["test"]["protocols"]["slow_sigma_5s"]["q90"]["stages"]["all"]["counts"]["cycles_ok_gated"]
    == 7965
)
for metric, scale, value, interval in [
    ("hit_rate", 100, 0.0365, [-0.0655, 0.1261]),
    ("mean_mi", 1000, -0.2061, [-0.4971, 0.1253]),
]:
    v = d["n23_minus_w"][metric]
    assert v["n"] == 10
    same(
        v["mean"],
        d["stages"]["N2+N3"]["subjects"][metric]["mean"] - d["stages"]["W"]["subjects"][metric]["mean"],
    )
    assert (
        rnd(v["mean"] * scale, 4) == value
        and [rnd(x * scale, 4) for x in v["ci95"]] == interval
        and v["p_holm"] == 0.50
    )
    print("S4", metric, "mean, 95%, raw p, Holm", value, interval, v["p_sign"], v["p_holm"])
csv.field_size_limit(sys.maxsize)
with open("experiments/runs.csv", encoding="utf-8-sig") as fh:
    ledger = {r["record_id"]: r for r in csv.DictReader(fh)}
kappa = lambda k: float(ledger[k]["cohen_kappa"])
tids = ["491c3b552f8c14fbfcad", "930fc363622fe0f4f996", "55ab79f81fa6a6377b3e"]
assert len({ledger[k]["recipe_id"] for k in tids}) == 1
kaps = [kappa(i) for i in tids]
assert [rnd(x, 4) for x in [statistics.mean(kaps), statistics.stdev(kaps)]] == [0.6988, 0.0144]
assert max(tids, key=lambda k: float(ledger[k]["best_val"])) == tids[2]
assert rnd(kappa("bb3b9758768984586dd5"), 4) == 0.768 and rnd(kappa("e6f294c75a922850317b"), 4) == 0.7381
print("L1 TUEV κ", kaps, "mean ± SD", statistics.mean(kaps), statistics.stdev(kaps))
for tag, row in pro["models"].items():
    same(row["kappa"], kappa(row["record_id"]))
    assert row["weights_sha256"] == profile["models"][tag]["checkpoint_sha256"]
    assert row["probe_sha256"] == profile["models"][tag]["prediction_sha256"]
    if args.private_readouts is None:
        continue
    local = args.private_readouts / tag / "result.json"
    m = json.loads(local.read_text())
    layers = [e["endpoint"] for e in m["selection"]["encoder_peak"] if "PAC" in e["descriptor"]]
    print("L2", tag, "layers per X001/X002/X003", layers)
for a, b, delta in [
    ("195d7f4cb940a1233a26", tids[2], -0.0516),
    ("abd035fcc31537b9e622", tids[2], -0.1128),
    ("a4b42d8360b7d150f3ce", "45f54552dcdcf8d5522b", -0.0315),
    ("0035fa1c6db4a0bbf446", tids[2], -0.0072),
    ("c1c3ed0bc619238e9d4c", "ad7761798165111082e2", 0.0031),
]:
    assert rnd(kappa(a) - kappa(b), 4) == delta
print("L3 Ablation contrasts A-C from full precision OK")
for seed in ["s0", "s2"]:
    rows = profile["compare"][seed]["scopes"]
    for ep in ["tokenizer", "encoder_peak"]:
        x = rows[ep]["groups"]["PAC (X001-X003)"]
        print(
            "L4", seed, ep, "clipped estimate and interval", [rnd(j, 3) for j in [x["delta"], *x["ci"]]]
        )
assert sum(sum(v.values()) for v in profile["verdicts"]["H2"].values()) == 9
if not args.skip_plots:
    import tempfile

    config = tempfile.TemporaryDirectory()
    os.environ["MPLCONFIGDIR"] = config.name
    sys.dont_write_bytecode = True
    script = Path("papers/icml2027/evidence/make_v6_figures.py")
    print("Plot code", sha(script))
    pg = runpy.run_path(str(script))
    figs = dict()
    for name in ("atlas", "bridge", "profiles", "sleep"):
        assert "figures/v6_" + name + ".pdf" in T
        figs[name] = pg[name]()

    def marked(name, axis, y, v, ci, scale=1):
        ax = figs[name].axes[axis]
        lines = [l for l in ax.lines if all(abs(t - y) < 1e-9 for t in l.get_ydata())]
        bar, pt = lines
        assert len(bar.get_xdata()) == 2 and len(pt.get_xdata()) == 1
        same(pt.get_xdata()[0], v * scale)
        for t, x in zip(bar.get_xdata(), ci):
            same(t, scale * x)
            assert ax.get_xlim()[0] <= t <= ax.get_xlim()[1]

    for i, (key, group) in enumerate(zip(keys, groups)):
        row = D[key]
        for axis, v in enumerate(
            [row["test"]["increment"], row["mi"]["delta-beta"]["classes"][group]["ratio"]]
        ):
            marked("atlas", axis, 5 - i, v["value"], v["ci"])
    for y, lab in enumerate(["PLED", "GPED"]):
        a = bridge["classes"][lab]["annotation"]
        _, lo, med, hi, _ = a["slope"]["persistence_q10_25_50_75_90"]
        marked("bridge", 0, y, med, [lo, hi])
        v = a["coupled"]["s2"]
        for i, z in enumerate(
            [v["pac_error_reduction"], v["delta_pp"], a["slope"]["s2"]["adjusted"]], 1
        ):
            marked("bridge", i, y, z["estimate"], z["ci98_75" if i == 3 else "ci95"])
    for n, x in enumerate(["BCKG", "GPED", "PLED", "pathological_unassigned"]):
        p = cluster["composition"][x]
        marked(
            "profiles",
            1,
            3 - n + 0.09,
            sum(p["weighted_share"][1:]),
            [1 - t for t in reversed(p["ci"][0])],
            100,
        )
        (line,) = [
            l for l in figs["profiles"].axes[1].lines if abs(l.get_ydata()[0] - (3 - n - 0.12)) < 1e-9
        ]
        same(line.get_xdata()[0], 100 * sum(p["annotation_counts"][1:]) / sum(p["annotation_counts"]))
    for j, p in enumerate(c["3"]["profiles"]):
        for i, m in enumerate(p["mean_imputed"]):
            assert any(
                t.get_text() == f"{m:.2f}"
                and max(abs(a - b) for a, b in zip(t.get_position(), (2.04 + j, 3.2 - 0.96 * i))) < 1e-8
                for t in figs["profiles"].axes[0].texts
            )
    for y, g in enumerate(["random_packets", "sparse", "packets", "sustained"]):
        v = sleep["evaluation"]["protocols"]["slow_sigma_30s"]["counts"][g]["unconditional"]
        marked("sleep", 0, y, v["rate"], v["ci95"], 100)
    for y, g in enumerate(["REM", "N3", "N2", "N1", "W"]):
        v = d["stages"][g]["subjects"]["hit_rate"]
        marked("sleep", 1, y, v["mean"], v["ci95"], 100)
    import subprocess

    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, "-B", str(script), "--out", tmp], check=True)
        for name in figs:
            path = args.tex.parent / "figures" / f"v6_{name}.pdf"
            target = Path(tmp) / path.name
            if sha(target) == sha(path):
                print("F", name, "PDF matched byte for byte", sha(path))
            else:
                # On this host the embedded font subset can differ without changing page content.
                aa, bb = [
                    re.findall(rb"(\d+ 0 obj\n.*?)endobj", f.read_bytes(), re.S) for f in [target, path]
                ]
                assert len(aa) == len(bb)
                assert all(b"/Length1 " in x and b"/Length1 " in y for x, y in zip(aa, bb) if x != y)
                for args_ in (["pdftoppm", "-singlefile", "-r", "300"], ["pdftotext", "-layout"]):
                    a, b = [
                        subprocess.check_output(
                            args_ + [str(f)] + (["-"] if args_[0] == "pdftotext" else [])
                        )
                        for f in [target, path]
                    ]
                    assert a == b and a
                print(
                    "F",
                    name,
                    "Embedded font binary differs. PDF text, page content and 300-dpi pixels match",
                    sha(path),
                )
    config.cleanup()
print("All automated checks passed. Prose and interpretation require separate review.")
