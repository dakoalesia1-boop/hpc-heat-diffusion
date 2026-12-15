# Z2: PETSc vs hand-written MPI (preliminary vs fair)

## Important (fairness)

The table below compares **two different jobs on different days**:
- PETSc: job **42284** (Fri 4 Dec, julia, CPUs scattered over both sockets: see the allowed-CPU list in the log header)
- MPI: job **32291** (Wed 18 Nov, julia)

So it is **not** a same-CPU, same-load comparison. Use it only as a rough preview.
The fair comparison is `slurm/run_petsc_vs_mpi.sh` (both programs alternating in **one** job).
Its test ran on Mon 7 Dec (job 43544, 64³); replace these numbers with the medians of the final same-job run (256³),
printed by `~/plotenv/bin/python scripts/plot_petsc_vs_mpi.py results/logs/petsc_vs_mpi_<ID>.log`.

**Labeling:** the last two columns are **comm + wait (slowest rank)**: the slowest rank's comm time
÷ the slowest rank's total time (each maximum taken separately over the ranks), as the median of the
per-run ratios (the same definition as `scripts/plot.py`). Our code takes `MPI_MAX` of compute and of
comm separately, so `compute + comm` can exceed `total`; this includes waiting, not only network bytes.

Serial reference used below: **1.593 s** (older baseline; final report should use the
same-job serial from Viktoriia’s baseline / the fair compare job). Code size:
`wc -l` → `heat_mpi.c` **123**, `heat_petsc.c` **169** (including the DMDA grid print).

## MPI library check (42284)

- `which mpirun` and `ldd bin/heat_petsc` both resolve Open MPI **4.1.6-GCC-13.2.0**
  under the same EESSI path as `foss/2023b`. Same `$MPIRUN` as `run_mpi.sh`.
  Slow PETSc timing is **not** a launcher mismatch.

## Preliminary medians (3 reps) — different jobs (42284 vs 32291)

| ranks | PETSc total (s) | MPI total (s) | PETSc × | MPI × | PETSc comm+wait % | MPI comm+wait % |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 5.199 | 1.550 | 0.31 | 1.03 | 14.0 | 0.0 |
| 2 | 3.081 | 0.835 | 0.52 | 1.91 | 18.4 | 3.1 |
| 4 | 2.216 | 0.503 | 0.72 | 3.17 | 26.3 | 8.3 |
| 8 | 1.551 | 0.374 | 1.03 | 4.26 | 57.6 | 17.8 |
| 16 | 1.674 | 0.364 | 0.95 | **4.38** | 82.9 | 58.9 |
| 32 | 1.186 | 0.563 | 1.34 | 2.83 | 86.8 | 88.1 |
| 64 | 1.068 | 0.644 | **1.49** | 2.47 | 89.0 | **94.0** |

- Best PETSc (42284): **1.49×** at 64 ranks.
- Best MPI (32291): **4.38×** at 16 ranks.
- At 64 ranks, PETSc comm + wait **89.0%** vs MPI **94.0%** (definition above).

## Single-rank / validation notes

- At 256³, 1 PETSc rank: median **5.199 s** against 1.550 s for 1 MPI rank (3.4× slower). Two parts:
  (a) `DMGlobalToLocal` still copies the whole field into the local vector every step, although
  1 rank has no neighbours: comm 0.73 s, 14% of the time; (b) the stencil loop itself takes 4.47 s
  against 1.55 s (about 2.9×), most likely because our PETSc loop tests for the boundary on every
  cell and uses 3D pointer access, which most likely stops the compiler from vectorising it. This is
  our own loop, not PETSc library overhead. Diagnostic job **43540** (64³, 4 ranks, a different case)
  shows the halo exchange (`VecScatterBegin`/`End`) taking about 11% of the run there; most of the
  rest is our own loop, which PETSc's profile does not time.
- Validation job **41141** (64³): timings are **not** performance numbers (2 physical
  cores + HT). Correctness only: PASS vs serial.

## Diagnostics (Z1)

Job **43540** (`slurm/test_petsc_diag.sh`): DMDA process grid **1×2×2** at 4 ranks on
64³, plus PETSc Performance Summary via `PETSC_OPTIONS=-log_view`. Its timings are not performance
numbers: the 4 ranks ran on 2 physical cores (allowed CPUs 0, 130, 256, 386).

## Final same-job result (job 45413)

The fair comparison ran on 13 Dec (job 45413, fortran, 256³, serial in the same job: 1.426 s).
MPI is faster at every rank count: best MPI 6.37× (32 ranks), best PETSc 2.67× (32 and 64 ranks);
1 rank: PETSc 4.091 s against MPI 1.376 s. Full table: `docs/report/sections_alejandro.md`.
The development numbers above are kept as history only.

## Figure

`results/plots/petsc_vs_mpi_256_job45413.png`, made with
`~/plotenv/bin/python scripts/plot_petsc_vs_mpi.py results/logs/petsc_vs_mpi_45413.log`.
The old two-job figure `petsc_vs_mpi_256.png` was deleted.
