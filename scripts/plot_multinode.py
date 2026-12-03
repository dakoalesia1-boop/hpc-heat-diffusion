#!/usr/bin/env python3
"""J3 figure: MPI on 1, 2 and 3 nodes (strong and weak scaling).
Reads the RESULT lines of the listed logs, plots the median of the repetitions,
and prints the medians so they can be checked against the logs."""
import statistics

import matplotlib
matplotlib.use("Agg")  # no display on the cluster; write a PNG file
import matplotlib.pyplot as plt

# RESULT,version,nx,ny,nz,steps,nodes,ranks,threads,gpus,total_s,compute_s,comm_s,...
RANKS, TOTAL, COMM = 7, 10, 12  # 0-based positions after split(",")

STRONG = [  # 256^3, 100 steps, srun
    ("1 node (41339)", "results/logs/mpi_multinode_41339.log"),
    ("2 nodes, julia+fortran (41335)", "results/logs/mpi_multinode_41335.log"),
    ("3 nodes, partial (41359)", "results/logs/mpi_multinode_41359.log"),
]
WEAK = [  # 256 x 256 x (32*P), 100 steps, srun
    ("1 node (42005)", "results/logs/mpi_multinode_42005.log"),
    ("2 nodes, julia+fortran (42006)", "results/logs/mpi_multinode_42006.log"),
]


def medians(path):
    runs = {}
    with open(path) as f:
        for line in f:
            if line.startswith("RESULT,"):
                p = line.strip().split(",")
                runs.setdefault(int(p[RANKS]), []).append((float(p[TOTAL]), float(p[COMM])))
    ranks = sorted(runs)
    total = [statistics.median(t for t, _ in runs[r]) for r in ranks]
    comm = [statistics.median(c for _, c in runs[r]) for r in ranks]
    return ranks, total, comm


def panel(ax, series, title):
    for label, path in series:
        ranks, total, comm = medians(path)
        line, = ax.plot(ranks, total, "o-", label=label + " total")
        ax.plot(ranks, comm, "x--", color=line.get_color(), label=label + " comm")
        print(f"{title} | {label}")
        for r, t, c in zip(ranks, total, comm):
            print(f"  ranks={r:3d}  total={t:.3f} s  comm={c:.3f} s  ({100 * c / t:.0f}% comm)")
    ax.set_xscale("log", base=2)
    ax.set_xlabel("MPI ranks")
    ax.set_ylabel("time (s), median of 3")
    ax.set_title(title)
    ax.grid(True, which="both", alpha=0.3)


fig, (a, b) = plt.subplots(1, 2, figsize=(12, 5))
panel(a, STRONG, "Strong scaling, 256^3, 100 steps")
a.set_yscale("log")  # 3-node times are ~10x larger; log axis keeps the 1- and 2-node curves readable
panel(b, WEAK, "Weak scaling, 256x256x(32*P), 100 steps")
t1 = medians(WEAK[0][1])[1][0]
b.axhline(t1, color="grey", linestyle=":", label="ideal weak (flat)")
a.legend(fontsize=7)
b.legend(fontsize=7)
fig.suptitle("HEAT3D MPI across nodes (srun; inter-node network: TCP only, job 42003)")
fig.tight_layout()
fig.savefig("results/plots/multinode_scaling.png", dpi=150)
print("saved results/plots/multinode_scaling.png")
