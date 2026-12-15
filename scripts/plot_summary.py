#!/usr/bin/env python3
"""Summary figure: best median time per technology at 256^3, 100 steps, frozen-code jobs.

Each value is a median of 3 repetitions taken from the named job's log; see the report
(sections 4-6) for the full tables. Writes results/plots/summary_256.png.
Usage: python3 scripts/plot_summary.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# (label, best median time in s, job)
ROWS = [
    ("OpenACC v1 (copy every step)", 2.0181, "45105"),
    ("Serial", 1.369, "44119"),
    ("PETSc DMDA, 32 ranks", 0.533, "45413"),
    ("MPI slabs, 32 ranks", 0.211, "44119"),
    ("OpenMP spread, 32 threads", 0.145, "44119"),
    ("OpenMP blocked, 64 threads", 0.101, "44127"),
    ("OpenACC v2 (data region), 1 GPU", 0.0599, "45105"),
]


def main():
    labels = [f"{r[0]}  [job {r[2]}]" for r in ROWS]
    times = [r[1] for r in ROWS]
    colors = ["#bbbbbb" if "Serial" in r[0] or "v1" in r[0] else "#2a6fb0" for r in ROWS]
    colors[-1] = "#d1652a"
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.barh(range(len(ROWS)), times, color=colors)
    ax.set_yticks(range(len(ROWS)))
    ax.set_yticklabels(labels, fontsize=8.5)
    ax.set_xscale("log")
    ax.set_xlabel("best median time, 256³ grid, 100 steps (s, log scale)")
    for i, t in enumerate(times):
        ax.text(t * 1.05, i, f"{t:.3g} s", va="center", fontsize=8)
    ax.set_xlim(0.04, 4)
    ax.grid(True, axis="x", which="both", alpha=0.3)
    ax.set_title("Fastest run of each version (CPU: fortran, 64 Slurm CPUs; GPU: RTX 6000 Ada)", fontsize=9, loc="right")
    fig.tight_layout()
    out = Path("results/plots/summary_256.png")
    fig.savefig(out, dpi=150)
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
