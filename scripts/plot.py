#!/usr/bin/env python3
"""Turn results/csv/results.csv into the tables and plots for the slides and report.

Every figure is drawn from the job(s) you name, so all curves and the bandwidth limit come from
the same node, the same CPUs and the same moment (run collect.py first):

    python3 scripts/collect.py
    python3 scripts/plot.py --jobs 43001            # final baseline job on one node, 256^3
    python3 scripts/plot.py --jobs 43001 --n 512    # another grid size
    JOBS=43001 python3 scripts/plot.py 512          # the same, old-style size argument
    PLOT_STEPS=1000 python3 scripts/plot.py --jobs 41136 --n 128

Several job IDs are allowed only if they ran on the same node. --all-jobs mixes every log
(exploration only; the figures are then marked "mixed jobs" and must not go in the report).

Writes results/plots/<name>_<N>_job<IDs>.png and prints a summary table (median of repetitions).
Speedup = serial time / parallel time at the same grid size, from the same job(s).
Efficiency = speedup / workers. The bandwidth limit is the best STREAM Copy rate measured in the
same job(s) (results/csv/stream.csv, written by collect.py); STREAM Copy reads one array and
writes one, counting 16 bytes per element, the same 16 bytes per update we assume for the stencil.
"""
import argparse
import csv
import os
import statistics
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

CSV = "results/csv/results.csv"
STREAM_CSV = "results/csv/stream.csv"
OUT = "results/plots"
BYTES_PER_UPDATE = 16   # one 8-byte read + one 8-byte write per cell update: a lower bound


def parse_args():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("size", nargs="?", type=int, help="grid size N (same as --n)")
    ap.add_argument("--n", type=int, help="grid size N for every figure (default 256, else the largest common size)")
    ap.add_argument("--jobs", nargs="+", help="job IDs to plot (or set JOBS)")
    ap.add_argument("--all-jobs", action="store_true", help="mix every log (exploration only)")
    a = ap.parse_args()
    jobs = a.jobs or os.environ.get("JOBS", "").replace(",", " ").split()
    if not jobs and not a.all_jobs:
        ap.error("name the job(s) to plot with --jobs ID [ID ...] (or JOBS=...), so curves from "
                 "different days and nodes are never mixed; --all-jobs only for exploration")
    return a.n or a.size, set(jobs), a.all_jobs


def load(jobs, all_jobs):
    steps = int(os.environ.get("PLOT_STEPS", "100"))
    with open(CSV) as f:
        rows = [r for r in csv.DictReader(f)
                if int(r["steps"]) == steps and (all_jobs or r["jobid"] in jobs)]  # never mix run lengths
    if not rows:
        sys.exit(f"no RESULT rows with steps={steps} for job(s) {' '.join(sorted(jobs))} in {CSV}; run collect.py first")
    nodes = sorted({r["node"] for r in rows})
    if len(nodes) > 1 and not all_jobs:
        sys.exit(f"job(s) {' '.join(sorted(jobs))} ran on different nodes ({', '.join(nodes)}); plot one node at a time")
    return rows, nodes


def best_stream(jobs, all_jobs):
    """Best STREAM Copy and Triad (GB/s) over all thread counts in the selected job(s)."""
    if all_jobs or not os.path.exists(STREAM_CSV):
        return None
    with open(STREAM_CSV) as f:
        rs = [r for r in csv.DictReader(f) if r["jobid"] in jobs and r["copy_mbs"]]
    if not rs:
        return None
    best = max(rs, key=lambda r: float(r["copy_mbs"]))
    triad = max(float(r["triad_mbs"]) for r in rs if r["triad_mbs"]) / 1e3
    return dict(copy=float(best["copy_mbs"]) / 1e3, threads=best["threads"], triad=triad, jobid=best["jobid"],
                nodes=sorted({r["node"] for r in rs}))


def median_times(rows, version, n, key, bind=None):
    """Median total time per worker count (key = 'threads' or 'ranks') for one version and grid size."""
    groups = defaultdict(list)
    for r in rows:
        if r["version"] == version and int(r["nx"]) == n and (bind is None or r.get("bind", "") == bind):
            groups[int(r[key])].append(float(r["total_s"]))
    return {k: statistics.median(v) for k, v in sorted(groups.items())}


def comm_wait_share(rows, n):
    """comm_s / total_s for MPI. comm_s is the slowest rank's halo exchange INCLUDING waiting for its
    neighbours, and compute_s and comm_s are separate maxima over ranks, so this is not a share of
    the run time that adds up to 100% with compute."""
    groups = defaultdict(list)
    for r in rows:
        if r["version"] == "mpi" and int(r["nx"]) == n and float(r["total_s"]) > 0:
            groups[int(r["ranks"])].append(float(r["comm_s"]) / float(r["total_s"]))
    return {k: statistics.median(v) for k, v in sorted(groups.items())}


def scaling_plot(name, label, times, t_ref, ref_label):
    workers = list(times)
    speedup = [t_ref / times[p] for p in workers]
    eff = [s / p for s, p in zip(speedup, workers)]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    ax1.plot(workers, speedup, "o-", label="measured")
    ax1.plot(workers, workers, "--", color="gray", label="ideal")
    ax1.set_xscale("log", base=2); ax1.set_yscale("log", base=2)
    ax1.set_xlabel(label); ax1.set_ylabel(f"speedup vs {ref_label}"); ax1.legend(); ax1.grid(alpha=0.3)
    ax2.plot(workers, [100 * e for e in eff], "o-")
    ax2.set_xscale("log", base=2); ax2.set_ylim(0, 110)
    ax2.set_xlabel(label); ax2.set_ylabel("parallel efficiency (%)"); ax2.grid(alpha=0.3)
    for ax in (ax1, ax2):
        ax.set_xticks(workers)
        ax.set_xticklabels([str(p) for p in workers])
    ax1.set_yticks(workers)
    ax1.set_yticklabels([str(p) for p in workers])
    fig.suptitle(name)
    fig.tight_layout()
    return fig, speedup, eff


def main():
    want, jobs, all_jobs = parse_args()
    rows, nodes = load(jobs, all_jobs)
    stream = best_stream(jobs, all_jobs)
    if stream and not all_jobs and stream["nodes"] != nodes:
        sys.exit(f"STREAM ran on {', '.join(stream['nodes'])} but the runs on {', '.join(nodes)}: "
                 "a bandwidth limit only bounds runs on the same node; plot one node at a time")
    if not all_jobs:
        used = {r["jobid"] for r in rows} | ({stream["jobid"]} if stream else set())
        if jobs - used:
            print(f"WARNING: nothing to plot from job(s) {' '.join(sorted(jobs - used))} "
                  f"(no results with steps={os.environ.get('PLOT_STEPS', '100')} and no STREAM)", file=sys.stderr)
    os.makedirs(OUT, exist_ok=True)
    tag_jobs = "alljobs" if all_jobs else "job" + "-".join(sorted(jobs))
    source = "mixed jobs (not for the report)" if all_jobs else f"job {', '.join(sorted(jobs))} on {nodes[0]}"

    specs = [("openmp", "threads", "OpenMP threads", "close"),
             ("openmp", "threads", "OpenMP threads", "spread"),
             ("mpi", "ranks", "MPI ranks", None)]
    have = {}
    for version, key, label, bind in specs:
        sizes = {int(r["nx"]) for r in rows if r["version"] == version and (bind is None or r.get("bind") == bind)}
        if sizes:
            have[(version, bind)] = sizes
    if not have:
        sys.exit("no OpenMP or MPI results in the selected job(s)")
    common = set.intersection(*have.values())
    if want:
        n = want
    elif 256 in common:
        n = 256
    elif common:
        n = max(common)
    else:
        sys.exit(f"the versions in these job(s) share no grid size ({have}); choose one with --n")

    serial = [float(r["total_s"]) for r in rows if r["version"] == "serial" and int(r["nx"]) == n]
    t_serial = statistics.median(serial) if serial else None
    print(f"\nSource: {source}, grid {n}^3, steps={os.environ.get('PLOT_STEPS', '100')}")
    print(f"Serial reference: {t_serial:.3f} s (median of {len(serial)})" if serial
          else "Serial reference: none in these job(s); speedups are against 1 worker of each version")

    series = {}
    for version, key, label, bind in specs:
        times = median_times(rows, version, n, key, bind)
        if not times:
            continue
        tag = f"{version}_{bind}" if bind else version
        t_ref, ref_label = (t_serial, "serial") if t_serial else (times.get(1), f"1 {key[:-1]}")
        if t_ref is None:
            print(f"no serial or 1-worker run for {tag} at {n}^3; skipping")
            continue
        fig, sp, ef = scaling_plot(f"{tag} strong scaling, {n}^3 grid ({source})", label, times, t_ref, ref_label)
        path = f"{OUT}/{tag}_scaling_{n}_{tag_jobs}.png"
        fig.savefig(path, dpi=150)
        plt.close(fig)
        series[tag] = (times, t_ref)
        print(f"\n{tag} at {n}^3 (reference {t_ref:.3f} s, {ref_label}) -> {path}")
        print(f"  {label:>15}  time_s   speedup  efficiency")
        for (p, t), s, e in zip(times.items(), sp, ef):
            print(f"  {p:15d}  {t:7.3f}  {s:7.2f}  {100 * e:6.1f}%")
        if version == "mpi":
            print("  comm + wait (slowest rank), as a fraction of total time:")
            for p, c in comm_wait_share(rows, n).items():
                print(f"    ranks={p:3d}: {100 * c:5.1f}%")

    if not series:
        return
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ticks = set()
    for tag, (times, t_ref) in series.items():
        ps = list(times)
        ticks.update(ps)
        ax.plot(ps, [t_ref / times[p] for p in ps], "o-", label=tag)
    ticks = sorted(ticks)
    ax.plot(ticks, ticks, "--", color="gray", label="ideal")
    ser_mlups = [float(r["mlups"]) for r in rows if r["version"] == "serial" and int(r["nx"]) == n]
    if stream and ser_mlups:
        bound = stream["copy"] * 1e3 / BYTES_PER_UPDATE / statistics.median(ser_mlups)
        ax.axhline(bound, color="red", linestyle=":",
                   label=f"bandwidth limit: STREAM Copy {stream['copy']:.1f} GB/s "
                         f"({'same job' if len(jobs) == 1 else 'same node'}), 16 B/update")
        print(f"\nSTREAM in the selected job(s): best Copy {stream['copy']:.1f} GB/s ({stream['threads']} threads), "
              f"best Triad {stream['triad']:.1f} GB/s (job {stream['jobid']})")
        print(f"memory-bandwidth speedup limit at {n}^3, assuming 16 B per update: {bound:.2f}x")
    elif not stream:
        print("\nno STREAM measurement in the selected job(s): the comparison plot has no bandwidth line")
    else:
        print("\nno serial run at this size in the selected job(s): the comparison plot has no bandwidth line")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log", base=2)
    ax.set_xticks(ticks)
    ax.set_xticklabels([str(p) for p in ticks])
    ax.set_yticks(ticks)
    ax.set_yticklabels([str(p) for p in ticks])
    ax.set_xlabel("OpenMP threads / MPI ranks")
    ax.set_ylabel("speedup vs serial" if t_serial else "speedup vs 1 worker")
    ax.set_title(f"Speedup vs memory-bandwidth limit, {n}^3 grid\n{source}", fontsize=10)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8)
    fig.tight_layout()
    path = f"{OUT}/speedup_vs_stream_{n}_{tag_jobs}.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"comparison plot -> {path}")


if __name__ == "__main__":
    main()
