"""Numerical and corruption fixtures. No real data, results, or clusters."""

import json
import hashlib
import copy
import numpy as np
import pytest

from scripts.experiments import iiic_shape_check_refit as m


def put(path, data):
    payload = json.dumps(data).encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return hashlib.sha256(payload).hexdigest()


def test_exact_interpolation_and_nonuniform_data():
    assert m.describe([]) == {"valid": 0}
    assert m.describe([2]) == {"valid": 1, "mean": 2.0, "median": 2, "ci": [2, 2]}
    assert m.describe([0, 40]) == {"valid": 2, "mean": 20, "median": 20, "ci": [1, 39]}
    rng = np.random.default_rng(30)
    for count in (3, 40, 41, 1999, 2000):
        x = rng.uniform(-1, 1, size=count)
        val = m.describe(x.tolist())
        assert val["mean"] == pytest.approx(np.mean(x), abs=1e-14)
        np.testing.assert_allclose(
            [*val["ci"], val["median"]], np.quantile(x, [0.025, 0.975, 0.5]), atol=1e-14
        )


def expected_summaries(a):
    required = {}
    for h, l in ((1, 0), (2, 0), (3, 0), (4, 0), (2, 3), (2, 4)):
        names = ("B", "MI", "measured", "identity", "content")
        diffs = a[:, :, h] - a[:, :, l]
        row = {}
        for name, x in zip(("2v4", "3v5", "morphology"), (diffs[:, 0], diffs[:, 1], diffs.mean(1))):
            x = x[np.isfinite(x)]
            row[name] = {
                "valid": int(x.shape[0]),
                "mean": float(x.mean()),
                "median": float(np.median(x)),
                "ci": np.quantile(x, [0.025, 0.975]).tolist(),
            }
        required[names[h] + "-" + names[l]] = row
    return required


@pytest.fixture(scope="module")
def fixture(tmp_path_factory):
    qa = tmp_path_factory.mktemp("synthetic_iiic")
    fixture_files = {label + ".npy": "a" * 64 for label in ["train", "val"]}
    for pair in ("2v4", "3v5"):
        for arm in ("B", "MI", "measured", "identity", "content"):
            for split in ("train", "val"):
                fixture_files[f"{pair}_{arm}_{split}.npy"] = "b" * 64
    ready = put(
        qa / "cache-v2/ready.json",
        {"plan": m.PLAN, "code": m.CODE, "fits": m.FITS, "predictions": m.PRED, "files": fixture_files},
    )
    rng = np.random.default_rng(4)
    reference = rng.uniform(size=(2000, 2, 5))
    reference[13, 0, 1] = np.nan
    reference[4, 1, :] = np.nan
    reference[901, 1, 3] = np.nan
    tasks = []
    accounting = []
    series = [
        ("pilot-v2", 26687672, 0, 1, 1),
        ("fits-wave1", 26687849, 1, 1001, 12),
        ("fits-wave2", 26695933, 1001, 1481, 6),
        ("fits-wave3", 26702828, 1481, 1853, 6),
        ("fits-wave4", 26705920, 1853, 2000, 3),
    ]
    sums = []
    for folder, job, low, high, size in series:
        for u in range(size):
            jid = f"{job}_{u}" if size > 1 else str(job)
            raw = str(job + size - 1 - u)
            for suffix in ("", ".batch", ".extern"):
                peak = "1092K" if suffix == ".batch" else ""
                accounting.append(
                    f"{jid}{suffix}|{raw}{suffix}|COMPLETED|0:0|00:30:00|1800|1|{peak}|2026-12-16T01:15:00|2026-12-16T01:45:00\n"
                )
            directory = qa / folder / f"part-{u}"
            meta = {
                "job": raw,
                "cache": ready,
                "code": m.CODE,
                "plan": m.PLAN,
                "task": str(u) if size > 1 else None,
                "numpy": "2.0.2",
                "sklearn": "1.6.1",
                "start": low + u,
                "step": size,
                "stop": high,
            }
            put(directory / "meta.json", meta)
            tasks.append(dict(meta, finished=True))
            run = []
            for i in range(low + u, high, size):
                pair_values = {}
                for p, pair in enumerate(("2v4", "3v5")):
                    if i == 4 and p == 1:
                        pair_values[pair] = {"error": "missing class"}
                        continue
                    arms = {}
                    for j, name in enumerate(("B", "MI", "measured", "identity", "content")):
                        score = reference[i, p, j]
                        retry = i == 732 and j == 2
                        arms[name] = (
                            {"error": "nonconvergence"}
                            if np.isnan(score)
                            else {
                                "auc": float(score),
                                "iterations": 6123 if retry else 200 + j,
                                "retry": retry,
                            }
                        )
                    pair_values[pair] = arms
                elapsed = 2.51 + i / 2018
                run.append(elapsed)
                put(directory / f"draw-{i:04d}.json", dict(index=i, results=pair_values, seconds=elapsed))
            sums.extend(run)
            put(directory / "finished.json", dict(completed=len(run), seconds=sum(run) + 11))
    merged = dict(
        plan=m.PLAN,
        code=m.CODE,
        requested=2000,
        completed=2000,
        accepted_prefix=2000,
        block=368,
        excluded_after_gap=0,
        excluded_pairs_with_errors=0,
        jobs=tasks[::-1],
        probe_retries=2,
        failures=[
            [4, "3v5", "missing class"],
            [13, "2v4", "MI", "nonconvergence"],
            [901, "3v5", "identity", "nonconvergence"],
        ],
        prefix_fit_seconds=sum(sums),
        fit_seconds=sum(reversed(sums)),
        contrasts=expected_summaries(reference),
    )
    return qa, ready, "".join(accounting).encode(), merged


def run(fixture, patch=None):
    qa, ready, account, merged = fixture
    data = copy.deepcopy(merged)
    if patch:
        patch(data)
    pin = put(qa / "merged-v2/refit.json", data)
    return m.audit(qa, pin, account, ready)


def test_2000_permuted_jobs_paired_missing_and_failed_fits(fixture):
    report = run(fixture)
    assert report["matched_draws"] == 2000 and report["matched_jobs"] == 28
    assert report["summary_validation"]["numeric_checks"] == 72
    assert report["summary_validation"]["max_absolute_error"] <= 1e-14
    assert report["scheduler"]["peak_job_max_rss_kib"] == 1092
    assert report["scheduler"]["allocation_elapsed_sum_seconds"] == 28 * 1800
    assert report["scheduler"]["elapsed_first_start_to_last_end_seconds"] == 1800
    assert report["converged_first_attempt"] == 19991
    assert report["converged_after_retry"] == report["failed_after_retry"] == 2
    assert report["skipped_slots"] == 5 and report["missing_class_pairs"] == 1
    assert report["contrasts"]["MI-B"]["morphology"]["valid"] == 1998
    assert report["contrasts"]["measured-content"]["morphology"]["valid"] == 1999
    assert set(report["contrasts"]) == set(m.CONTRAST)
    assert "jobs" not in report and "failures" not in report
    json.dumps(report, allow_nan=False)


@pytest.mark.parametrize(
    "patch,err",
    [
        (
            lambda d: d["contrasts"]["measured-content"]["morphology"]["ci"].__setitem__(0, 0.123456),
            "contrast summary",
        ),
        (lambda d: d["contrasts"]["MI-B"]["2v4"].update(valid=2000), "contrast denominator"),
        (lambda d: d.update(fit_seconds=d["fit_seconds"] + 0.01), "gross duration"),
        (lambda d: d.update(accepted_prefix=1999), "incomplete merge"),
        (lambda d: d.update(probe_retries=1), "retry count"),
        (lambda d: d["jobs"][0].update(finished=False), "metadata absent"),
        (lambda d: d["jobs"].pop(), "job count"),
    ],
)
def test_incorrect_merged_values_fail(fixture, patch, err):
    with pytest.raises(ValueError, match=err):
        run(fixture, patch)


@pytest.mark.parametrize(
    "name,field,wrong,err",
    [
        ("meta.json", "cache", "different", "provenance"),
        ("meta.json", "job", "2", "misassigned"),
        ("meta.json", "step", 2, "stride"),
        ("finished.json", "completed", 2, "missing"),
        ("finished.json", "seconds", 1.1, "part time below"),
        ("draw-0000.json", "index", 1, "draw index"),
    ],
)
def test_damaged_original_records(fixture, name, field, wrong, err):
    p = fixture[0] / "pilot-v2" / "part-0" / name
    original = p.read_bytes()
    obj = json.loads(original)
    obj[field] = wrong
    try:
        put(p, obj)
        with pytest.raises(ValueError, match=err):
            run(fixture)
    finally:
        p.write_bytes(original)


def test_scheduler_terminal_binding_and_sha(fixture):
    qa, ready, account, doc = fixture
    corrupted = account.replace(b"COMPLETED", b"TIMEOUT", 1)
    with pytest.raises(ValueError, match="terminal"):
        m.accounting(corrupted)
    duplicated = account + account.splitlines(keepends=True)[0]
    with pytest.raises(ValueError, match="duplicate"):
        m.accounting(duplicated)
    with pytest.raises(ValueError, match="coverage"):
        m.accounting(account.split(b"\n", 1)[1])
    only_alloc = b"\n".join(x for x in account.splitlines() if b"." not in x)
    assert m.accounting(only_alloc)[1]["batch_rows"] == 0
    with pytest.raises(ValueError, match="SHA mismatch"):
        run((qa, "0" * 64, account, doc))
    with pytest.raises(ValueError, match="SHA mismatch"):
        m.audit(qa, "f" * 64, account, ready)
