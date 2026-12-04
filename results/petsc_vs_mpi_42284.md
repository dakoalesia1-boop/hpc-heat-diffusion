# Z2: PETSc vs hand-written MPI (256³, julia)

Evidence: `results/logs/petsc_42284.log` (commit `6b9feb3` in header) vs `results/logs/mpi_32291.log`.
Serial reference: **1.593 s** (brief, profile logs excluded). Code size: `wc -l` → `heat_mpi.c` **123**, `heat_petsc.c` **156**.

## MPI library check (42284)

- `which mpirun` and `ldd bin/heat_petsc` both resolve Open MPI **4.1.6-GCC-13.2.0** under the same EESSI path as `foss/2023b`. Same `$MPIRUN` as `run_mpi.sh`. Slow PETSc comm is **not** a launcher mismatch.

## Medians (3 reps), speedup vs 1.593 s

| ranks | PETSc total (s) | MPI total (s) | PETSc × | MPI × | PETSc comm % | MPI comm % |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 5.199 | 1.550 | 0.31 | 1.03 | 14.0 | 0.0 |
| 2 | 3.081 | 0.835 | 0.52 | 1.91 | 18.4 | 3.1 |
| 4 | 2.216 | 0.503 | 0.72 | 3.17 | 26.3 | 8.1 |
| 8 | 1.551 | 0.374 | 1.03 | 4.26 | 57.6 | 17.3 |
| 16 | 1.674 | 0.364 | 0.95 | **4.38** | 82.9 | 58.9 |
| 32 | 1.186 | 0.563 | 1.34 | 2.83 | 86.8 | 88.1 |
| 64 | 1.068 | 0.644 | **1.49** | 2.47 | 87.7 | **94.0** |

- Best PETSc: **1.49×** at 64 ranks (job **42284**).
- Best MPI: **4.38×** at 16 ranks (job **32291**).
- At 64 ranks, PETSc comm share **87.7%** vs MPI **94%**.

## Honest single-rank / validation notes

- At 256³, 1 PETSc rank: median **5.199 s** compute-dominated (comm ~14%) — ~3.3× slower than MPI 1-rank / serial. Library overhead (DMDA ghost path, Vec access) shows up even with no neighbours.
- Validation job **41141** (64³): PETSc 1-rank compute **0.086 s** vs serial **0.032 s**; at 4 ranks PETSc comm **0.97 s** vs heat_mpi **0.035 s** on the same-style node (job **41133**). Those validation CPUs were only 2 physical cores + HT — not performance numbers; 256³ on julia is the comparison above.

## `-dm_view` / `-log_view` in 42284

Both diagnostic launches failed: options were placed **after** `nx ny nz steps`, so `heat_parse_args` read them as `alpha=0` and aborted. Fixed in `run_petsc.sh` (PETSc flags before the grid). Re-run those two lines on SciTech to attach a DMDA process-grid dump and a real `-log_view` of a completed step loop.

## Figure

`results/plots/petsc_vs_mpi_256.png` (from `scripts/plot_petsc_vs_mpi.py`).
