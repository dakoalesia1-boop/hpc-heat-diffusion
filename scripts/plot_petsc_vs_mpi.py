#!/usr/bin/env python3
"""PETSc vs hand-written MPI from ONE job of slurm/run_petsc_vs_mpi.sh (same node, CPUs and moment).

Usage (from the repository root):
    ~/plotenv/bin/python scripts/plot_petsc_vs_mpi.py results/logs/petsc_vs_mpi_<ID>.log
    # a log without serial runs (made before Z3): take the serial reference from another job
    ~/plotenv/bin/python scripts/plot_petsc_vs_mpi.py results/logs/petsc_vs_mpi_<ID>.log \
        --serial-from results/logs/baseline_<ID>.log

Reads the RESULT lines of the log, takes the median of the repetitions per rank count, and:
  - speedup = median serial time / median total time, serial at the same grid size, from the same
    log (or from --serial-from, which the figure and the printout then name);
  - comm + wait (slowest rank) = median over repetitions of comm_s / total_s. compute_s and comm_s
    are each the maximum over ranks, taken separately, so this is not a share that adds up to 100%
    with compute; it includes waiting for neighbours.
Writes results/plots/petsc_vs_mpi_<N>_job<ID>.png and prints a Markdown table for the notes.
"""
import argparse
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

# RESULT,version,nx,ny,nz,steps,nodes,ranks,threads,gpus,total_s,compute_s,comm_s,...
VERSION, NX, NY, NZ, STEPS, RANKS, TOTAL, COMM = 1, 2, 3, 4, 5, 7, 10, 12


def read_results(path):
    rows = []
    for line in Path(path).read_text(errors="replace").splitlines():
        if line.startswith("RESULT,"):
            p = line.strip().split(",")
            rows.append(dict(version=p[VERSION], n=(int(p[NX]), int(p[NY]), int(p[NZ])),
                             steps=int(p[STEPS]), ranks=int(p[RANKS]),
                             total=float(p[TOTAL]), comm=float(p[COMM])))
    return rows


def job_and_node(path):
    text = Path(path).read_text(errors="replace")
    m = re.search(r"^=== job (\S+) \S* on (\S+)", text, re.M)
    if m:
        return m.group(1), m.group(2)
    m = re.search(r"_(\d+)\.log$", str(path))
    return (m.group(1) if m else "?"), "?"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("log", help="log of one run_petsc_vs_mpi.sh job")
    ap.add_argument("--serial-from", help="another log to take the serial reference from")
    a = ap.parse_args()

    rows = read_results(a.log)
    job, node = job_and_node(a.log)
    runs = [r for r in rows if r["version"] in ("mpi", "petsc")]
    if not runs:
        sys.exit(f"no RESULT,mpi or RESULT,petsc lines in {a.log}")
    grids = {(r["n"], r["steps"]) for r in runs}
    if len(grids) != 1:
        sys.exit(f"{a.log} mixes grid sizes or step counts: {sorted(grids)}")
    (n, steps), = grids

    ref_log, ref_job = (a.serial_from, job_and_node(a.serial_from)[0]) if a.serial_from else (a.log, job)
    serial = [r["total"] for r in read_results(ref_log)
              if r["version"] == "serial" and r["n"] == n and r["steps"] == steps]
    if not serial:
        sys.exit(f"no serial run at {n[0]}x{n[1]}x{n[2]}, {steps} steps in {ref_log}; "
                 "use --serial-from with a log that has one")
    t_serial = statistics.median(serial)
    same_job = ref_job == job

    by = defaultdict(list)
    for r in runs:
        by[(r["version"], r["ranks"])].append(r)

    def series(version):
        ranks = sorted(p for v, p in by if v == version)
        tot = [statistics.median(x["total"] for x in by[(version, p)]) for p in ranks]
        cw = [100 * statistics.median(x["comm"] / x["total"] for x in by[(version, p)]) for p in ranks]
        reps = [len(by[(version, p)]) for p in ranks]
        return ranks, tot, cw, reps

    pr, pt, pc, prep = series("petsc")
    mr, mt, mc, mrep = series("mpi")
    if pr != mr:
        sys.exit(f"PETSc and MPI ran different rank counts: {pr} vs {mr}")

    ref_txt = f"serial {t_serial:.3f} s, " + ("same job" if same_job else f"job {ref_job}")
    print(f"Job {job} on {node}: {n[0]}^3, {steps} steps; reference {ref_txt} (median of {len(serial)})")
    print("\n| ranks | PETSc total (s) | MPI total (s) | PETSc speedup | MPI speedup "
          "| PETSc comm + wait (%) | MPI comm + wait (%) | reps |")
    print("| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for i, p in enumerate(pr):
        print(f"| {p} | {pt[i]:.3f} | {mt[i]:.3f} | {t_serial / pt[i]:.2f} | {t_serial / mt[i]:.2f} "
              f"| {pc[i]:.1f} | {mc[i]:.1f} | {min(prep[i], mrep[i])} |")

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.5))
    a1.plot(pr, [t_serial / t for t in pt], "o-", label="PETSc (DMDA, 3D blocks)")
    a1.plot(mr, [t_serial / t for t in mt], "s-", label="hand-written MPI (z slabs)")
    a1.set_xscale("log", base=2)
    a1.set_xticks(pr)
    a1.set_xticklabels([str(p) for p in pr])
    a1.set_xlabel("MPI ranks")
    a1.set_ylabel(f"speedup vs {ref_txt}")
    a1.grid(True, which="both", alpha=0.3)
    a1.legend()
    a2.plot(pr, pc, "o-", label="PETSc")
    a2.plot(mr, mc, "s-", label="hand-written MPI")
    a2.set_xscale("log", base=2)
    a2.set_xticks(pr)
    a2.set_xticklabels([str(p) for p in pr])
    a2.set_ylim(0, 100)
    a2.set_xlabel("MPI ranks")
    a2.set_ylabel("comm + wait (slowest rank), % of total")
    a2.grid(True, which="both", alpha=0.3)
    a2.legend()
    fig.suptitle(f"PETSc vs hand-written MPI, {n[0]}³ grid, {steps} steps, {node}, job {job} (median per rank count)")
    fig.tight_layout()
    out = Path(f"results/plots/petsc_vs_mpi_{n[0]}_job{job}.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
