"""Verify the complete IIIC training sensitivity from aggregate JSON and sacct only.

Independent implementation. Uses standard-library arithmetic and reads no arrays.
Run from a fresh private directory after merge, on the approved aggregate inputs.
"""
import argparse
import collections
import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re

ROOT = Path("/scratch/zz5070/CFM4EEG-iiic-shape-20261215")
PLAN = "81be45abf5d4e23cc516e92779f323f9ebe5b13199222663a2571ac02bb2fc74"
CODE = "c559412098afb525b0332295d77e1d7d0aeeb4cc4a9faf9c5d4216543f473d2d"
READY = "318926725545fc7b4a1d2844f9f38e5587d2b031b4ccbc9060c277f0b672c341"
FITS = "d242777173b61bf5bee8f9cc7ebd09612ef71a7bde04c10252599465d1ee9bf8"
PRED = "0e0c1b67b995130b07a7a82c2da36494a281ea64f3569a6f3f98c0f60880c6dd"
PAIR = ("2v4", "3v5")
ARMS = ("B", "MI", "measured", "identity", "content")
CONTRAST = ("MI-B", "measured-B", "identity-B", "content-B", "measured-identity", "measured-content")
CAMPAIGN = (
    ("pilot-v2",   "26687672",    0,    1,  1),
    ("fits-wave1", "26687849",    1, 1001, 12),
    ("fits-wave2", "26695933", 1001, 1481,  6),
    ("fits-wave3", "26702828", 1481, 1853,  6),
    ("fits-wave4", "26705920", 1853, 2000,  3),
)
TOTAL = 2000
# sacct --array -Pn -j ... -o JobID%64,JobIDRaw%64,State%32,ExitCode,Elapsed,ElapsedRaw,AllocCPUS,MaxRSS,Start,End
FIELDS = ("JobID", "JobIDRaw", "State", "ExitCode", "Elapsed", "ElapsedRaw", "AllocCPUS", "MaxRSS", "Start", "End")


def verify(condition, label):
    if not condition:
        raise ValueError(label)


def scalar(x):
    return type(x) in (float, int) and math.isfinite(x)


def unique(items):
    d = {}
    for k, v in items:
        verify(k not in d, "duplicate JSON key")
        d[k] = v
    return d


def reject_special(x):
    raise ValueError("nonfinite JSON input")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def read(path, expected=None, tree=None, relative=None):
    verify(path.suffix == ".json" and path.is_file() and not path.is_symlink(), "aggregate JSON file " + path.name)
    b = path.read_bytes()
    h = sha(b)
    if expected is not None:
        verify(h == expected, "SHA mismatch for " + path.name)
    if tree is not None:
        tree.update((str(path.relative_to(relative)) + " " + h + "\n").encode())
    return json.loads(b, object_pairs_hook=unique, parse_constant=reject_special)


def layout():
    for folder, job, lo, hi, step in CAMPAIGN:
        for t in range(step):
            task = str(t) if step > 1 else None
            yield folder, t, job if task is None else job + "_" + task, task, range(lo+t, hi, step)


def parse_rss(s):
    if not s or s in ("N/A", "Unknown"):
        return None
    m = re.fullmatch(r"(\d+(?:\.\d+)?)([KMGT]?)", s, re.I)
    verify(m, "malformed MaxRSS")
    # sacct's canonical unit for MaxRSS is KiB. Keep original strings in the private log.
    return float(m[1]) * {"":1, "K":1, "M":1024, "G":1024**2, "T":1024**3}[m[2].upper()]


def accounting(raw):
    by_id = {}
    for line in raw.decode().splitlines():
        if not line.strip():
            continue
        cells = [x.strip() for x in line.split("|")]
        verify(len(cells)==len(FIELDS), "sacct field count")
        row = dict(zip(FIELDS, cells))
        job = row["JobID"]
        verify(job not in by_id, "duplicate sacct job")
        by_id[job] = row
    expected = {j for _,_,j,_,_ in layout()}
    verify({j for j in by_id if "." not in j} == expected, "sacct allocation coverage")
    ids, starts, ends, memory, total = set(), [], [], [], 0
    batch_rows = 0
    for name in sorted(expected):
        row = by_id[name]
        numeric = row["JobIDRaw"]
        verify(numeric.isdecimal() and numeric not in ids, "missing or duplicated raw job")
        verify("_" in name or numeric == name, "pilot raw id")
        ids.add(numeric)
        verify(row["State"]=="COMPLETED" and row["ExitCode"]=="0:0" and int(row["AllocCPUS"])==1, "allocation terminal state or CPUs")
        batch = by_id.get(name+".batch")
        if batch:
            batch_rows += 1
            verify(batch["JobIDRaw"]==numeric+".batch" and batch["State"]=="COMPLETED" and batch["ExitCode"]=="0:0", "batch terminal identity or state")
        rss = parse_rss((batch or {}).get("MaxRSS","") or row["MaxRSS"])
        if rss is not None:
            memory.append(rss)
        start,end = (datetime.datetime.fromisoformat(row[k]) for k in ("Start","End"))
        starts.append(start)
        ends.append(end)
        elapsed = int(row["ElapsedRaw"])
        verify(elapsed > 0 and abs((end-start).total_seconds()-elapsed)<=1, "elapsed vs terminal timestamps")
        total += elapsed
    return by_id, dict(allocations=len(ids), batch_rows=batch_rows, cpus_per_allocation=1,
        allocation_elapsed_sum_seconds=total, elapsed_first_start_to_last_end_seconds=(max(ends)-min(starts)).total_seconds(),
        max_rss_available=len(memory), peak_job_max_rss_kib=max(memory,default=None))


def describe(sample):
    """Linear interpolation at (n-1)p using exact rational positions."""
    vals = sorted(sample)
    n = len(vals)
    if n==0:
        return {"valid": 0}
    def quantile(a,b):
        i, rem = divmod(a*(n-1), b)
        return vals[i] if rem==0 else ((b-rem)*vals[i]+rem*vals[i+1])/b
    return {"valid":n, "mean":math.fsum(vals)/n, "median":quantile(1,2),
            "ci":[quantile(1,40),quantile(39,40)]}


def summaries(draws):
    out = {}
    for contrast in CONTRAST:
        high,low=contrast.split("-")
        sets = {k:[] for k in (*PAIR,"morphology")}
        for draw in draws:
            differences = []
            for p in PAIR:
                row = draw[p]
                if high in row and low in row:
                    difference = row[high]-row[low]
                    differences.append(difference)
                    sets[p].append(difference)
            if len(differences)==2:
                sets["morphology"].append(math.fsum(differences)/2)
        out[contrast]={name:describe(v) for name,v in sets.items()}
    return out


def compare(ref, got):
    verify(type(got) is dict and set(ref)==set(got), "contrast coverage")
    errors = []
    for key,row in ref.items():
        verify(set(row)==set(got[key]), "contrast pair coverage")
        for pair,target in row.items():
            actual = got[key][pair]
            verify(set(target)==set(actual) and type(actual["valid"]) is int and target["valid"]==actual["valid"], "contrast denominator")
            if not target["valid"]:
                continue
            verify(len(actual["ci"])==2, "CI length")
            def fields(z):
                return z["mean"],z["median"],*z["ci"]
            for want,value in zip(fields(target),fields(actual)):
                verify(scalar(value) and abs(value-want)<1e-12, "contrast summary "+key+" "+pair)
                errors.append(abs(value-want))
    return {"contrasts":len(ref),"summaries":sum(map(len,ref.values())), "numeric_checks":len(errors),
            "max_absolute_error":max(errors,default=0.0)}


def read_scores(record, index, failures, counts, iterations):
    verify(set(record)=={"index","results","seconds"} and type(record["index"]) is int and record["index"]==index, "draw index or schema")
    verify(scalar(record["seconds"]) and record["seconds"]>0, "draw time")
    verify(set(record["results"])==set(PAIR), "pair coverage")
    scores = {k:{} for k in PAIR}
    for pair in PAIR:
        cells = record["results"][pair]
        if cells=={"error":"missing class"}:
            failures.append([index,pair,"missing class"])
            counts["missing_class_pairs"]+=1
            continue
        verify(set(cells)==set(ARMS), "arm coverage")
        for arm in ARMS:
            c=cells[arm]
            if c=={"error":"nonconvergence"}:
                failures.append([index,pair,arm,"nonconvergence"])
                counts["failed_after_retry"]+=1
                continue
            verify(set(c)=={"auc","iterations","retry"} and type(c["retry"]) is bool, "arm schema")
            verify(scalar(c["auc"]) and 0<=c["auc"]<=1, "AUROC domain")
            verify(type(c["iterations"]) is int and 0<=c["iterations"]<=(20000 if c["retry"] else 5000), "iteration budget")
            scores[pair][arm]=c["auc"]
            counts["converged_after_retry" if c["retry"] else "converged_first_attempt"]+=1
            iterations.append(c["iterations"])
    return scores


def audit(qa, merged_sha, sacct_bytes, ready_sha=READY):
    scheduler, resource = accounting(sacct_bytes)
    ready = read(qa/"cache-v2"/"ready.json", ready_sha)
    for key,expected in (("plan",PLAN), ("code",CODE), ("fits",FITS), ("predictions",PRED)):
        verify(ready[key]==expected, "incorrect cache provenance "+key)
    files = {x+".npy" for x in ("train","val")}
    files |= {f"{p}_{a}_{s}.npy" for p in PAIR for a in ARMS for s in ("train","val")}
    verify(set(ready["files"])==files and all(re.fullmatch("[0-9a-f]{64}",h) for h in ready["files"].values()), "cache references")
    r = read(qa/"merged-v2"/"refit.json", merged_sha)
    verify(r["plan"]==PLAN and r["code"]==CODE and r["block"]==368, "merge provenance")
    for name,value in (("requested",TOTAL),("completed",TOTAL),("accepted_prefix",TOTAL),
                       ("excluded_after_gap",0),("excluded_pairs_with_errors",0)):
        verify(type(r[name]) is int and r[name]==value, "incomplete merge "+name)
    merged_jobs = {entry["job"]:entry for entry in r["jobs"]}
    verify(len(r["jobs"])==len(merged_jobs)==resource["allocations"], "merged job count")
    for folder,_,_,_,n in CAMPAIGN[1:]:
        verify({d.name for d in (qa/folder).glob("part-*")}=={f"part-{i}" for i in range(n)}, "unexpected array part")
    tree = hashlib.sha256()
    records, failures, counts, iterations = {}, [], collections.Counter(), []
    fit_seconds, task_seconds, versions = [], [], set()
    coverage = collections.Counter()
    for folder,part,jobid,task,ids in layout():
        base = qa/folder/f"part-{part}"
        verify(base.is_dir() and not base.is_symlink(), "part directory")
        def get(name):
            return read(base/name,tree=tree,relative=qa)
        m=get("meta.json")
        done=get("finished.json")
        raw = scheduler[jobid]["JobIDRaw"]
        verify(m["job"]==raw and m["task"]==task,"job or task misassigned")
        verify(m["cache"]==ready_sha and m["code"]==CODE and m["plan"]==PLAN, "part provenance")
        verify(all(type(m[k]) is int for k in ("start","stop","step")) and
               (m["start"],m["stop"],m["step"])==(ids.start,ids.stop,ids.step), "part stride or endpoints")
        verify(merged_jobs.pop(raw,None)==dict(m,finished=True), "metadata absent or changed after merge")
        versions.add((m["numpy"],m["sklearn"]))
        names={x.name for x in base.glob("draw-*")}
        verify(type(done["completed"]) is int and done["completed"]==len(ids) and
               names=={f"draw-{i:04d}.json" for i in ids}, "draw files missing, partial or duplicated")
        durations=[]
        for i in ids:
            verify(i not in records, "overlapping partitions")
            draw=get(f"draw-{i:04d}.json")
            errors=[]
            scores=read_scores(draw,i,errors,counts,iterations)
            records[i]=(scores,errors)
            durations.append(draw["seconds"])
        verify(scalar(done["seconds"]) and math.fsum(durations)<=done["seconds"]+1e-5, "part time below draw sum")
        verify(done["seconds"]<=int(scheduler[jobid]["ElapsedRaw"])+2, "part time above elapsed allocation")
        fit_seconds.extend(durations)
        task_seconds.append(done["seconds"])
        coverage[folder]+=len(ids)
    verify(not merged_jobs and set(records)==set(range(TOTAL)), "missing or duplicated draw")
    verify(len(versions)==1 and all(isinstance(x,str) and x for x in next(iter(versions))), "software identity")
    draws=[]
    for i in range(TOTAL):
        score,errors=records[i]
        draws.append(score)
        failures.extend(errors)
    verify(r["failures"]==failures and type(r["probe_retries"]) is int and
           r["probe_retries"]==counts["converged_after_retry"], "failure or retry count")
    skipped = counts["missing_class_pairs"]*len(ARMS)
    verify(len(iterations)+counts["failed_after_retry"]+skipped==TOTAL*len(ARMS)*len(PAIR), "fit slot accounting")
    gross=math.fsum(fit_seconds)
    for key in ("prefix_fit_seconds","fit_seconds"):
        verify(scalar(r[key]) and math.isclose(gross,r[key],rel_tol=1e-12,abs_tol=1e-8), "gross duration disagreement")
    sums=summaries(draws)
    checked=compare(sums,r["contrasts"])
    return {
        "status":"passed", "checker_sha256":sha(Path(__file__).read_bytes()), "checker_job":os.getenv("SLURM_JOB_ID"),
        "plan":PLAN,"code":CODE,"ready_sha256":ready_sha,"merged_sha256":merged_sha,"sacct_sha256":sha(sacct_bytes),
        "aggregate_records_sha256":tree.hexdigest(),
        "coverage":dict(coverage),"matched_draws":len(draws),"matched_jobs":len(task_seconds),
        "software":dict(zip(("numpy","sklearn"),next(iter(versions)))),
        "fit_seconds":gross, "summed_part_seconds":math.fsum(task_seconds),"scheduler":resource,
        "fit_slots":TOTAL*len(ARMS)*len(PAIR), "missing_class_pairs":counts["missing_class_pairs"],
        "skipped_slots":skipped,"converged":len(iterations),"converged_first_attempt":counts["converged_first_attempt"],
        "converged_after_retry":counts["converged_after_retry"],"failed_after_retry":counts["failed_after_retry"],
        "iterations_min":min(iterations,default=None),"iterations_max":max(iterations,default=None),
        "summary_validation":checked,"contrasts":sums,
    }


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--merged-sha256",required=True)
    parser.add_argument("--accounting-sha256",required=True)
    args=parser.parse_args()
    data=Path("accounting.txt").read_bytes()
    verify(sha(data)==args.accounting_sha256,"accounting digest")
    answer=audit(ROOT/"qa",args.merged_sha256,data)
    output=json.dumps(answer,indent=2,sort_keys=True,allow_nan=False)+"\n"
    with Path("receipt.json").open("x") as handle:
        handle.write(output)
    print("refit aggregate verification passed",sha(output.encode()))
