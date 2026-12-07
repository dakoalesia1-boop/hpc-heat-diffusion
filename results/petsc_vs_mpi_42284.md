# Z2: PETSc vs hand-written MPI (preliminary vs fair)

## Important (fairness)

The table below compares **two different jobs on different days**:
- PETSc: job **42284** (Fri 4 Dec, julia, CPUs spread over both sockets on a busy node)
- MPI: job **32291** (Wed 18 Nov, julia)

So it is **not** a same-CPU, same-load comparison. Use it only as a rough preview.
The fair comparison is `slurm/run_petsc_vs_mpi.sh` (both programs alternating in **one** job).
Replace these numbers with that job’s medians after the Tue test (N=64) and the Wed relay (N=256).

**Labeling:** the last two columns are **comm + wait (slowest rank)** as a % of that rank’s
reported total. Our code takes `MPI_MAX` of compute and of comm separately, so
`compute + comm` can exceed `total`; this is waiting, not pure network bytes.

Serial reference used below: **1.593 s** (older baseline; final report should use the
same-job serial from Viktoriia’s baseline / the fair compare job). Code size:
`wc -l` → `heat_mpi.c` **123**, `heat_petsc.c` **156** (+ DMDA grid print).

## MPI library check (42284)

- `which mpirun` and `ldd bin/heat_petsc` both resolve Open MPI **4.1.6-GCC-13.2.0**
  under the same EESSI path as `foss/2023b`. Same `$MPIRUN` as `run_mpi.sh`.
  Slow PETSc timing is **not** a launcher mismatch.

## Preliminary medians (3 reps) — different jobs (42284 vs 32291)

| ranks | PETSc total (s) | MPI total (s) | PETSc × | MPI × | PETSc comm+wait % | MPI comm+wait % |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 5.199 | 1.550 | 0.31 | 1.03 | 14.0 | 0.0 |
| 2 | 3.081 | 0.835 | 0.52 | 1.91 | 18.4 | 3.1 |
| 4 | 2.216 | 0.503 | 0.72 | 3.17 | 26.3 | 8.1 |
| 8 | 1.551 | 0.374 | 1.03 | 4.26 | 57.6 | 17.3 |
| 16 | 1.674 | 0.364 | 0.95 | **4.38** | 82.9 | 58.9 |
| 32 | 1.186 | 0.563 | 1.34 | 2.83 | 86.8 | 88.1 |
| 64 | 1.068 | 0.644 | **1.49** | 2.47 | 87.7 | **94.0** |

- Best PETSc (42284): **1.49×** at 64 ranks.
- Best MPI (32291): **4.38×** at 16 ranks.
- At 64 ranks, PETSc comm+wait **87.7%** vs MPI **94%** (slowest-rank definition above).

## Single-rank / validation notes

- At 256³, 1 PETSc rank: median **5.199 s** (comm+wait ~14%) — much slower than MPI /
  serial. Library overhead (DMGlobalToLocal even on 1 rank; 3D array + boundary tests)
  is the leading explanation; see diagnostic job **43540** (`-log_view`, DMDA grid).
- Validation job **41141** (64³): timings are **not** performance numbers (2 physical
  cores + HT). Correctness only: PASS vs serial.

## Diagnostics (Z1)

Job **43540** (`slurm/test_petsc_diag.sh`): DMDA process grid **1×2×2** at 4 ranks on
64³, plus PETSc Performance Summary via `PETSC_OPTIONS=-log_view`.

## Figure

`results/plots/petsc_vs_mpi_256.png` (from the preliminary jobs above). Redraw after
the fair same-job run.
