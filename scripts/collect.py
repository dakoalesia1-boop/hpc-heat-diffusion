#!/usr/bin/env python3
"""Collect every RESULT line from the Slurm logs into one CSV.

Usage (from the repository root):
    python3 scripts/collect.py                 # reads results/logs/*.log -> results/csv/results.csv
    JOBS="43001 43002" python3 scripts/collect.py   # only these job IDs

STREAM lines ("--- stream threads=T" followed by "Copy:"/"Triad:") go to stream.csv in the same
folder as the results CSV, with the job ID and node, so plot.py can take the bandwidth limit
from the same job as the runs it bounds.

Only the Python standard library is used, so this runs on the cluster login node.
"""
import csv
import glob
import os
import re
import sys

FIELDS = ["version", "nx", "ny", "nz", "steps", "nodes", "ranks", "threads", "gpus",
          "total_s", "compute_s", "comm_s", "checksum", "center", "mlups"]


STREAM_FIELDS = ["jobid", "node", "commit", "log", "threads", "copy_mbs", "triad_mbs"]


def wanted_jobs():
    """Job IDs from the JOBS environment variable (spaces or commas), or None for all jobs."""
    raw = os.environ.get("JOBS", "").replace(",", " ").split()
    return set(raw) or None


def main(log_glob="results/logs/*.log", out_path="results/csv/results.csv"):
    jobs = wanted_jobs()
    rows = []
    streams = []
    for path in sorted(glob.glob(log_glob)):
        if os.path.basename(path).startswith("profile_"):
            continue  # profiling builds (gprof -pg, cachegrind) are not baseline timings
        m = re.search(r"_(\d+)\.log$", path)
        jobid = m.group(1) if m else ""
        if jobs is not None and jobid not in jobs:
            continue
        commit = ""
        bind = ""
        node = ""
        stream = None  # the STREAM row being filled, if inside a "--- stream" block
        with open(path, errors="replace") as f:
            for line in f:
                if line.startswith("--- stream threads="):
                    stream = dict(jobid=jobid, node=node, commit=commit, log=os.path.basename(path),
                                  threads=line.split("=", 1)[1].strip(), copy_mbs="", triad_mbs="")
                    streams.append(stream)
                    continue
                if stream is not None and line.startswith(("Copy:", "Triad:")):
                    key = "copy_mbs" if line.startswith("Copy:") else "triad_mbs"
                    stream[key] = line.split()[1]  # best rate in MB/s
                    continue
                if line.startswith("---") or line.startswith("RESULT,"):
                    stream = None
                if line.startswith("=== git commit:"):
                    commit = line.split(":", 1)[1].strip()
                if "OMP_PROC_BIND=" in line:
                    bind = line.split("OMP_PROC_BIND=", 1)[1].split()[0]
                if line.startswith("=== partition:") and "nodes:" in line:
                    node = line.split("nodes:", 1)[1].split()[0]
                if not line.startswith("RESULT,"):
                    continue
                values = line.strip().split(",")[1:]
                if len(values) != len(FIELDS):
                    print(f"skipping malformed line in {path}: {line.strip()}", file=sys.stderr)
                    continue
                row = dict(zip(FIELDS, values))
                row.update(jobid=jobid, commit=commit, log=os.path.basename(path), bind=bind, node=node)
                rows.append(row)

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS + ["jobid", "commit", "log", "bind", "node"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} results from {len(set(r['log'] for r in rows))} logs -> {out_path}")

    stream_path = os.path.join(os.path.dirname(out_path) or ".", "stream.csv")
    with open(stream_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=STREAM_FIELDS)
        w.writeheader()
        w.writerows(streams)
    print(f"{len(streams)} STREAM measurements from {len(set(s['log'] for s in streams))} logs -> {stream_path}")
    if jobs is not None:
        missing = sorted(jobs - {r["jobid"] for r in rows} - {s["jobid"] for s in streams})
        if missing:
            print(f"WARNING: no log found for job(s) {' '.join(missing)}", file=sys.stderr)


if __name__ == "__main__":
    main(*sys.argv[1:])
