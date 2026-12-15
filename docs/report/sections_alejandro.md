# Alejandro Zapata Pinto: report text (PETSc)

All comparison numbers come from job 45413: serial, hand-written MPI and PETSc taking turns in one allocation on fortran, 256³ cells, 100 steps, three repetitions each, median reported. Speedup = serial time in the same job (1.426 s) ÷ time. Validation: job 44117.

## 2. HPC implementation: PETSc

The library version (`src/heat_petsc.c`) solves the same problem with PETSc 3.22.5 (`PETSc/3.22.5-foss-2023b`). A 3D `DMDA` describes the grid with a star stencil of width 1, and PETSc chooses the process grid itself (`PETSC_DECIDE`): 1 × 2 × 2 at 4 ranks, 2 × 2 × 2 at 8, 2 × 2 × 4 at 16, 4 × 2 × 4 at 32 and 4 × 4 × 4 at 64 (job 45413). Each step, `DMGlobalToLocal` fills the ghost cells from the neighbouring ranks, our own loop applies the 7-point stencil, and boundary cells stay at zero. The program prints the same `RESULT` line as the other versions, and its timing is defined the same way as in our MPI version (compute = total − halo exchange, each the maximum over ranks). It matches the serial result exactly (maximum difference 0) at 1, 4 and 8 ranks, where 8 ranks split all three directions (job 44117; earlier 1 and 4 ranks, job 41141).

The library provides the decomposition and the ghost exchange that we wrote by hand for MPI: `heat_petsc.c` has 169 lines against 123 for `heat_mpi.c`, and contains no halo-exchange or decomposition code of its own.

## 4. Performance results: PETSc vs hand-written MPI

| Ranks | PETSc (s) | MPI (s) | PETSc speedup | MPI speedup | PETSc comm + wait | MPI comm + wait |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 4.091 | 1.376 | 0.35× | 1.04× | 12% | 0% |
| 2 | 2.106 | 0.709 | 0.68× | 2.01× | 15% | 2% |
| 4 | 1.286 | 0.456 | 1.11× | 3.13× | 25% | 21% |
| 8 | 0.909 | 0.312 | 1.57× | 4.57× | 54% | 36% |
| 16 | 0.694 | 0.237 | 2.06× | 6.02× | 67% | 58% |
| 32 | 0.533 | 0.224 | **2.67×** | **6.37×** | 79% | 77% |
| 64 | 0.534 | 0.427 | 2.67× | 3.34× | 86% | 92% |

: Median times, job 45413 (fortran, 256³, 100 steps, 3 repetitions). Comm + wait = slowest rank's halo time ÷ slowest rank's total, median of the per-run ratios. Figure: `results/plots/petsc_vs_mpi_256_job45413.png`.

Our MPI version is faster at every rank count. PETSc's best is 2.67× (32 and 64 ranks), MPI's 6.37× (32 ranks).

**Why 1 PETSc rank is about 3× slower (4.091 s against 1.376 s).** Two parts. (a) `DMGlobalToLocal` copies the whole field into the local vector every step, even on 1 rank, which has no neighbours: 0.48 s, 12% of the time. (b) The stencil loop itself takes 3.61 s against 1.38 s, about 2.6× slower, most likely because it tests for the boundary on every cell and uses 3D pointer access, which most likely stops the compiler from vectorising it. This is our own loop, not PETSc library overhead. PETSc's own profile (job 43540, 64³, 4 ranks, a different case) agrees: the halo exchange (`VecScatterBegin`/`End`) takes about 11% of the run, and most of the rest is our own loop, which PETSc does not time.

**Why the gap closes at 64 ranks.** From 32 to 64 ranks our MPI version slows from 0.224 s to 0.427 s, while PETSc stays at 0.53 s, so the gap shrinks from 2.4× to 1.25×. Our slabs exchange two full planes per rank and step, 2 × 256² × 8 B = 1 MiB, however few planes a rank owns (4 planes at 64 ranks). At 64 ranks PETSc uses 4 × 4 × 4 blocks of 64³ cells, and each rank exchanges at most 6 faces of 64 × 64 × 8 B = 32 KiB, 192 KiB in total, about 5× less. Comm + wait at 64 ranks is accordingly lower for PETSc (86%) than for MPI (92%), the only rank count where that holds. 64 ranks also means two ranks per physical core, which hurts both versions.

## 6. Technology comparison: PETSc

PETSc removed the hardest part of the MPI version, the decomposition and the halo exchange, and chose a 3D decomposition that sends less data per rank. In exchange it adds a full field copy per step and, in our implementation, a slower inner loop, so on this problem it is slower than hand-written MPI at every rank count we could test (up to 64, the per-user limit; job 45413). Its smaller halo only pays off where communication dominates, at 64 ranks. Looping only over interior cells would most likely recover much of the gap (not tested).

## Appendix A.5 Alejandro Zapata Pinto

My contribution was the PETSc library version of the solver and its comparison with our hand-written MPI version.

- Implemented the PETSc DMDA solver (`src/heat_petsc.c`, `make petsc`) and validated it against serial (job 41141; job 44117 adds 8 ranks, all PASS).
- Measured PETSc strong scaling at 256³ (job 42284) and fixed the diagnostic options so that `-log_view` and `-dm_view` run through `PETSC_OPTIONS` (job 43540).
- Wrote the same-job comparison `slurm/run_petsc_vs_mpi.sh` (test job 43544, serial reference in the same job: job 44116; final run job 45413) and the figure script `scripts/plot_petsc_vs_mpi.py`.
- Explained the PETSc results: the per-step field copy, the slower loop, and the smaller halo of the 3D decomposition.
- Did the final consolidation pass: combined all members' final texts into the report (LaTeX and Markdown) and the slides, added `scripts/verify_report_numbers.py` (recomputes 123 quoted numbers from the logs) and corrected the values the logs did not support.

| Pull request | Contribution |
| --- | --- |
| [PR #8](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/8) | PETSc DMDA solver and validation against serial |
| [PR #17](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/17) | PETSc 256³ scaling (job 42284) and first comparison |
| [PR #25](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/25) | Diagnostics through `PETSC_OPTIONS`, process-grid print |
| [PR #27](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/27) | Same-job PETSc vs MPI script and test (job 43544) |
| [PR #28](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/28) | Diagnostic log (job 43540) |
| [PR #36](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/36) | Serial reference in the comparison job, 8-rank validation |
| [PR #50](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/50) | Same-job figure (job 45413), section text, matrix row; final consolidation of the report and slides |
