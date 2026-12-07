#!/usr/bin/env python3
"""Parallel efficiency table for the final runs (V5): results/csv/efficiency.csv.

Usage (from the repository root, after collect.py; standard library only):
    python3 scripts/collect.py
    python3 scripts/efficiency.py --jobs 43001 43002 43003 ...
    python3 scripts/efficiency.py --jobs 43010 --serial-job 43001   # e.g. the GPU job

One row per job, version, placement, grid and worker count, with the median of the repetitions.
Speedup = reference time / median time, efficiency = speedup / workers (workers = ranks x threads).
The reference is, in this order:
  1. the serial median at the same grid in the same job;
  2. the serial median at the same grid in --serial-job (for a job that has no serial run, such
     as the GPU job); the "reference" column then names that job;
  3. the 1-worker run of the same version in the same job (efficiency relative to 1 worker).
Weak-scaling rows (a different grid per rank count) usually have no reference at their size and
are left without speedup; their efficiency is t(1 rank) / t(P ranks), computed in the multi-node
section. GPU rows get a speedup but no efficiency (one GPU is not comparable to one CPU core).
"""
import argparse
import csv
import os
import statistics
import sys
from collections import defaultdict

CSV = "results/csv/results.csv"
OUT = "results/csv/efficiency.csv"
COLUMNS = ["jobid", "node", "version", "bind", "nx", "ny", "nz", "steps", "nodes", "ranks", "threads",
           "gpus", "workers", "reps", "median_s", "min_s", "max_s", "reference", "ref_s", "speedup", "efficiency"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", nargs="+", required=True, help="final job IDs to include")
    ap.add_argument("--serial-job", help="job whose serial runs are the reference for jobs without one")
    ap.add_argument("--out", default=OUT)
    a = ap.parse_args()
    jobs = set(a.jobs)

    with open(CSV) as f:
        allrows = list(csv.DictReader(f))
    rows = [r for r in allrows if r["jobid"] in jobs]
    missing = jobs - {r["jobid"] for r in rows}
    if missing:
        sys.exit(f"no RESULT rows for job(s) {' '.join(sorted(missing))} in {CSV}; run collect.py first")

    def grid(r):
        return (int(r["nx"]), int(r["ny"]), int(r["nz"]), int(r["steps"]))

    serial = defaultdict(list)           # (jobid, grid) -> serial times
    for r in allrows:
        if r["version"] == "serial" and (r["jobid"] in jobs or r["jobid"] == a.serial_job):
            serial[(r["jobid"], grid(r))].append(float(r["total_s"]))

    groups = defaultdict(list)
    for r in rows:
        if r["version"] == "serial":
            continue
        key = (r["jobid"], r["node"], r["version"], r.get("bind", ""), grid(r),
               int(r["nodes"]), int(r["ranks"]), int(r["threads"]), int(r["gpus"]))
        groups[key].append(float(r["total_s"]))

    one_worker = {}                       # (jobid, version, bind, grid, nodes) -> median at 1 worker
    for (jobid, node, version, bind, g, nodes, ranks, threads, gpus), ts in groups.items():
        if ranks * threads == 1:
            one_worker[(jobid, version, bind, g, nodes)] = statistics.median(ts)

    out = []
    for (jobid, node, version, bind, g, nodes, ranks, threads, gpus), ts in sorted(groups.items()):
        med = statistics.median(ts)
        workers = ranks * threads
        if serial.get((jobid, g)):
            ref, ref_s = f"serial, job {jobid}", statistics.median(serial[(jobid, g)])
        elif a.serial_job and serial.get((a.serial_job, g)):
            ref, ref_s = f"serial, job {a.serial_job}", statistics.median(serial[(a.serial_job, g)])
        elif (jobid, version, bind, g, 1) in one_worker:
            ref, ref_s = f"1 worker, job {jobid}", one_worker[(jobid, version, bind, g, 1)]
        else:
            ref, ref_s = "", None
        speedup = ref_s / med if ref_s else None
        eff = speedup / workers if speedup and gpus == 0 else None
        out.append(dict(jobid=jobid, node=node, version=version, bind=bind, nx=g[0], ny=g[1], nz=g[2], steps=g[3],
                        nodes=nodes, ranks=ranks, threads=threads, gpus=gpus, workers=workers, reps=len(ts),
                        median_s=f"{med:.6f}", min_s=f"{min(ts):.6f}", max_s=f"{max(ts):.6f}", reference=ref,
                        ref_s=f"{ref_s:.6f}" if ref_s else "", speedup=f"{speedup:.3f}" if speedup else "",
                        efficiency=f"{eff:.3f}" if eff else ""))
    # serial rows themselves, so every reference time is in the table
    for (jobid, g), ts in sorted(serial.items()):
        if jobid not in jobs:
            continue
        node = next(r["node"] for r in rows if r["jobid"] == jobid)
        med = statistics.median(ts)
        out.append(dict(jobid=jobid, node=node, version="serial", bind="", nx=g[0], ny=g[1], nz=g[2], steps=g[3],
                        nodes=1, ranks=1, threads=1, gpus=0, workers=1, reps=len(ts), median_s=f"{med:.6f}",
                        min_s=f"{min(ts):.6f}", max_s=f"{max(ts):.6f}", reference=f"serial, job {jobid}",
                        ref_s=f"{med:.6f}", speedup="1.000", efficiency="1.000"))

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(out)
    no_ref = sum(1 for r in out if not r["speedup"])
    print(f"{len(out)} rows from {len(jobs)} job(s) -> {a.out}" + (f"  ({no_ref} without a reference)" if no_ref else ""))


if __name__ == "__main__":
    main()
