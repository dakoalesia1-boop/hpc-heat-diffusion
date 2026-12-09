#!/usr/bin/env python3
"""J3 figure from ONE j3fix job (all cases on the same CPUs at the same moment).
Usage: ~/plotenv/bin/python scripts/plot_multinode.py results/logs/j3fix_<jobid>.log
Groups RESULT lines by the preceding '--- case=<name> nodes=... rep=...' line,
plots the median of the repetitions and prints every median it plots."""
import re
import statistics
import sys

import matplotlib
matplotlib.use("Agg")  # no display on the cluster; write a PNG file
import matplotlib.pyplot as plt

# RESULT,version,nx,ny,nz,steps,nodes,ranks,threads,gpus,total_s,compute_s,comm_s,...
NODES, RANKS, TOTAL, COMM = 6, 7, 10, 12  # 0-based positions after split(",")

log = sys.argv[1]
job = re.search(r"(\d+)\.log$", log).group(1)

runs = {}  # (case, ranks) -> [(total, comm), ...]
case = None
with open(log) as f:
    for line in f:
        m = re.match(r"--- case=(\S+) nodes=", line)
        if m:
            case = m.group(1)
        elif line.startswith("RESULT,") and case:
            p = line.strip().split(",")
            runs.setdefault((case, int(p[RANKS])), []).append((float(p[TOTAL]), float(p[COMM])))

STYLE = {"1node": ("1 node", "tab:blue", "o-"),
         "2node": ("2 nodes", "tab:orange", "o-"),
         "1node-ob1": ("1 node, ob1/vader ($MPIRUN settings)", "tab:green", "s")}


def panel(ax, kind, title):
    print(title)
    for suffix, (label, color, marker) in STYLE.items():
        name = f"{kind}-{suffix}"
        ranks = sorted(r for c, r in runs if c == name)
        if not ranks:
            continue
        total = [statistics.median(t for t, _ in runs[(name, r)]) for r in ranks]
        comm = [statistics.median(c for _, c in runs[(name, r)]) for r in ranks]
        ax.plot(ranks, total, marker, color=color, label=f"{label} total")
        ax.plot(ranks, comm, "x--" if len(ranks) > 1 else "x", color=color, label=f"{label} comm + wait (slowest rank)")
        for r, t, c in zip(ranks, total, comm):
            ts = [x for x, _ in runs[(name, r)]]
            print(f"  {name:18s} ranks={r:3d}  total={t:.3f} s (min {min(ts):.3f}, max {max(ts):.3f}, n={len(ts)})"
                  f"  comm+wait={c:.3f} s  ({100 * statistics.median(cc / tt for tt, cc in runs[(name, r)]):.0f}% of total, median of per-run ratios)")
    ax.set_xscale("log", base=2)
    ax.set_xlabel("MPI ranks")
    ax.set_ylabel("time (s), median of repetitions")
    ax.set_title(title)
    ax.grid(True, which="both", alpha=0.3)
    ax.legend(fontsize=7)


fig, (a, b) = plt.subplots(1, 2, figsize=(12, 5))
panel(a, "strong", "Strong scaling, 256^3, 100 steps")
panel(b, "weak", "Weak scaling, 256x256x(32*P), 100 steps")
t1 = statistics.median(t for t, _ in runs[("weak-1node", 1)])
b.axhline(t1, color="grey", linestyle=":", label="ideal weak (flat)")
b.legend(fontsize=7)
fig.suptitle(f"HEAT3D MPI, 1 vs 2 nodes in one job ({job}, julia+fortran): same job, same number of physical cores; inter-node TCP only (42003)")
fig.tight_layout()
fig.savefig("results/plots/multinode_scaling.png", dpi=150)
print("saved results/plots/multinode_scaling.png")
