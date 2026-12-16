"""Check public L1 reports without private EEG, checkpoints or tabular arrays."""
from hashlib import sha256
import json
from math import isclose
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(name):
    return json.loads((ROOT / f"{name}.json").read_text())


def digest(name):
    return sha256((ROOT / name).read_bytes()).hexdigest()


def point(values, key):
    s = values[key]
    assert s["low"] <= s["high"]
    return s["point"]


def same(x, y):
    assert isclose(x, y, abs_tol=1e-12, rel_tol=0), (x, y)


def means(table):
    for name, a, b in (("waveform", "LPD-LRDA", "GPD-GRDA"), ("spatial", "LPD-GPD", "LRDA-GRDA")):
        for key in table[name]:
            same(point(table[name], key), (point(table[a], key) + point(table[b], key)) / 2)


def main():
    iiic, tuev, post, aac = map(load, ("iiic", "tuev", "followup", "aac"))
    assert iiic["plan"] == tuev["plan"] == digest("../cfc-centering-plan-20261216.md")
    assert post["plan"] == digest("../cfc-centering-followup-20261216.md")
    assert post["main"] == digest("iiic.json") and post["tuev"] == digest("tuev.json")
    assert aac["prior"] == digest("followup.json")
    assert aac["plan"] == digest("../cfc-centering-aac-20261216.md")
    assert aac["checks"] == 32
    jobs = [post["job"], aac["job"]]
    fits = 0
    for d in (iiic, tuev):
        jobs.extend([d["job"], d["inputs"]["job"]])
        qc = d["qc"]
        assert len(qc["shards"]) == 8
        for s in ("train", "val"):
            cursor = 0
            for shard in qc["shards"]:
                if shard["split"] != s:
                    continue
                assert cursor == shard["start"] and shard["error"] < 1e-9
                cursor = shard["end"]
                jobs.append(shard["job"])
            assert cursor == qc["splits"][s]["n"] == d["inputs"]["splits"][s]["n"]
        for bank in d["banks"].values():
            fits += sum(len(f) for f in bank["fits"].values())
            for p in bank["main"]["pairs"].values():
                u, v = p["auroc"], p["delta"]
                same(point(u, "phase") - point(u, "shuffle"), point(v, "phase_shuffle"))
                same(point(u, "phase") - point(u, "aac"), point(v, "phase_aac"))
                same(point(u, "both") - point(u, "aac"), point(v, "both_aac"))
    for source in (post["cross"], post["tokens"], aac["shards"], aac["fits"]):
        jobs.extend(x["job"] for x in source)
    assert len(set(jobs)) == len(jobs) == 50
    assert fits == 126
    fits += sum(len(x) for x in post["fits"].values())
    fits += sum(len(x["fits"]) for x in post["tokens"] + aac["fits"])
    assert fits == 222
    assert sum(r["draws_checked"] for r in post["checks"].values()) == 168
    for panel in (post["scores"], aac["main"], aac["no_flat"]):
        means(panel)
    for key, v in post["scores"].items():
        for prefix, bank in (("FF", "fixed"), ("SS", "sinc")):
            m = iiic["banks"][bank]["main"]
            row = m[key] if key in ("waveform", "spatial") else m["pairs"][key]
            for q in ("point", "low", "high"):
                same(v[prefix + "_phase_shuffle"][q], row["delta"]["phase_shuffle"][q])
        for scope in ("main", "no_flat"):
            s = aac[scope][key]
            for arm in ("marginals", "shifted", "mirrored"):
                same(point(s, "simultaneous") - point(s, arm), point(s, "simultaneous_minus_" + arm))
    for r in post["decision"].values():
        for name, row in r["rows"].items():
            assert sum(row["wins"]) == row["n"] == sum(row["tied"])
        for pair, s in r["spatial"].items():
            a, b = pair.split("-")
            for field, stat in (("above", "binary_errors"), ("wins", "six_way_swaps")):
                total = sum(r["rows"][x][field][r["labels"].index(y)] for x, y in [(a, b), (b, a)])
                assert total == s[stat]
    assert iiic["banks"]["fixed"]["main"]["waveform"]["delta"]["phase_aac"]["low"] < 0
    assert iiic["banks"]["sinc"]["main"]["waveform"]["delta"]["phase_shuffle"]["point"] < 0
    print(f"Verified {len(jobs)} jobs and {fits} readouts, paired summaries, six-way counts and L1 stop decision.")


if __name__ == "__main__":
    main()
