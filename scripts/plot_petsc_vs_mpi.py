#!/usr/bin/env python3
"""Z2 figure: PETSc (job 42284) vs hand-written MPI (job 32291) at 256^3.
Median of 3 reps; speedup vs serial baseline 1.593 s; comm share = median(comm)/median(total)."""
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SERIAL = 1.593  # verified 256^3 median (profile logs excluded)
PETSC_LOG = "results/logs/petsc_42284.log"
MPI_LOG = "results/logs/mpi_32291.log"


def medians(path, version):
    by = {}
    for line in Path(path).read_text().splitlines():
        if not line.startswith(f"RESULT,{version},"):
            continue
        p = line.split(",")
        r = int(p[7])
        by.setdefault(r, []).append((float(p[10]), float(p[12])))
    ranks = sorted(by)
    # scaling sweep only: keep last 3 if diagnostics added extras
    tot, comm = [], []
    for r in ranks:
        reps = by[r][-3:]
        tot.append(statistics.median(t for t, _ in reps))
        comm.append(statistics.median(c for _, c in reps))
    return ranks, tot, comm


pr, pt, pc = medians(PETSC_LOG, "petsc")
mr, mt, mc = medians(MPI_LOG, "mpi")

print("ranks  PETSc_t  MPI_t  PETSc_x  MPI_x  Pcomm%  Mcomm%")
for r in pr:
    i = pr.index(r)
    j = mr.index(r)
    print(f"{r:5d}  {pt[i]:7.3f}  {mt[j]:6.3f}  {SERIAL/pt[i]:6.2f}  "
          f"{SERIAL/mt[j]:5.2f}  {100*pc[i]/pt[i]:5.1f}  {100*mc[j]/mt[j]:5.1f}")

fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.5))
a.plot(pr, [SERIAL / t for t in pt], "o-", label="PETSc (42284)")
a.plot(mr, [SERIAL / t for t in mt], "s-", label="MPI (32291)")
a.axhline(5.44, color="grey", ls=":", label="STREAM limit 5.44×")
a.set_xscale("log", base=2)
a.set_xlabel("ranks")
a.set_ylabel(f"speedup vs serial {SERIAL} s")
a.set_title("256³, 100 steps, julia")
a.grid(True, which="both", alpha=0.3)
a.legend()

b.plot(pr, [100 * c / t for c, t in zip(pc, pt)], "o-", label="PETSc comm %")
b.plot(mr, [100 * c / t for c, t in zip(mc, mt)], "s-", label="MPI comm %")
b.set_xscale("log", base=2)
b.set_xlabel("ranks")
b.set_ylabel("communication share (%)")
b.set_title("comm_s / total_s (median)")
b.grid(True, which="both", alpha=0.3)
b.legend()

fig.tight_layout()
out = Path("results/plots/petsc_vs_mpi_256.png")
out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, dpi=120)
print(f"wrote {out}")
