<!-- Viktoriia's report sections (final numbers, 13 Dec). Every number has its job ID.
     Single-node numbers come from the final baseline on fortran (job 44119, frozen code 3e68b90).
     Alesia moves these sections into docs/report/final_report.md. -->

## 1. Problem and application

We simulate how heat spreads through a 3D block of material. The temperature *u* follows the heat equation ∂u/∂t = D∇²u. We discretise it on a regular grid of n × n × n cells and advance it in time with the explicit (forward Euler) finite-difference scheme. Each step applies the 7-point Jacobi stencil to every interior cell:

u_new = u + α · (u_x−1 + u_x+1 + u_y−1 + u_y+1 + u_z−1 + u_z+1 − 6u)

with α = D·Δt/Δx² = 0.1. The explicit scheme is stable only for α ≤ 1/6, and the program refuses larger values. The initial condition is a cube of side n/4 with value 100 in the centre of the grid and 0 everywhere else. The outer faces are held at 0 (Dirichlet boundary). No input files are needed: every version generates the same initial field itself.

**Objectives.** (1) Build a correct solver in serial, OpenMP, MPI, OpenACC (GPU) and with the PETSc library, each validated against the serial version. (2) Measure on the SciTech cluster how each technology scales, and explain why. (3) Use these measurements to plan a scale-up on a EuroHPC system (§8).

**Why this workload is interesting.** Each cell update reads 7 values and does about 9 floating-point operations, but it moves about 16 bytes of memory (one 8-byte read and one 8-byte write, with ideal caching). That is roughly 0.56 flop per byte, far less work per byte than a modern CPU can do. The solver is therefore **memory-bandwidth bound**: its speed is limited by how fast memory delivers data, not by the number of cores. Our results in §4 confirm this.

**Application architecture.** One shared core (`src/heat3d.c`, `src/heat3d.h`) holds the grid layout, initial condition, stencil, timer and one machine-readable `RESULT` line. Each programming model is a small driver on top of it (`heat_serial`, `heat_omp`, `heat_mpi`, `heat_petsc`, GPU). All versions take the same command line, `./bin/heat_<version> nx ny nz steps [alpha] [dumpfile]`. Every Slurm job writes a log that records the job ID, git commit, node and allowed CPUs. `scripts/collect.py` gathers all `RESULT` lines into one CSV, and `scripts/plot.py` produces the scaling plots. Every number in this report can therefore be traced to a job ID and a commit.

## 2. HPC implementation (Viktoriia's part: shared design, Slurm, OpenMP, MPI)

**Shared design and build.** The grid is stored as one contiguous array, x fastest, then y, then z. Two arrays (old and new) are swapped after every step. The code is built with a Makefile using gcc 13.2 and OpenMPI 4.1.6 (toolchain `foss/2023b`) with `-O3`.

**Slurm.** Every experiment is a batch script in `slurm/` (`validate.sh`, `run_serial.sh`, `run_openmp.sh`, `run_mpi.sh`, `run_stream.sh`, `profile.sh`). Each script sources `slurm/env.sh`, which loads the modules and prints the log header. Each configuration is repeated 3 times and we report the median. Single-node runs use the nodes julia and fortran: 2 × AMD EPYC 9745 each (128 cores per socket, 2 hardware threads per core, 512 CPUs in total, 2 NUMA nodes). The student QoS allows at most 64 Slurm CPUs per user (job 41135; confirmed by our instructor on 7 Dec). A Slurm CPU is one hardware thread, so 64 CPUs are 32 physical cores plus their hyperthreads, and single-node experiments go up to 64 threads or ranks; no whole-node run was possible. OpenMP threads are pinned (`OMP_PLACES=cores`), while MPI ranks are not (`mpirun --bind-to none`, see `slurm/env.sh`), so the two place their work differently on the same CPUs. The final single-node numbers come from fortran (job 44119); the same job on julia (job 44118) was slowed by other users' jobs and is not used (§4.1).

**OpenMP (shared memory).** The z and y loops are split among threads with `#pragma omp parallel for collapse(2) schedule(static)`, and the inner x loop is vectorised with `#pragma omp simd`. The arrays are initialised in parallel with the same static schedule ("first touch"), so each thread's memory pages are placed on the NUMA node that later uses them. Thread placement is set with `OMP_PLACES=cores` and `OMP_PROC_BIND=close` or `spread`; we compare both in §4.

**MPI (distributed memory).** The grid is cut into slabs along z: each rank owns a contiguous block of z-planes, plus one ghost plane above and one below. Every step has two parts: (1) a halo exchange with two `MPI_Sendrecv` calls, to the rank above and the rank below; (2) the stencil update of the owned planes. A z-plane is contiguous in memory, so no derived MPI datatypes are needed. Communication and computation are timed separately with `MPI_Wtime`. The program reports the slowest rank's compute time and the slowest rank's halo-exchange time separately, and the exchange time includes waiting for neighbours, so we call it "comm + wait (slowest rank)"; compute and comm + wait can add up to more than the total. The assignment says MPI is normally launched with `srun`. Multi-node runs use `srun` with Slurm's PMIx integration (§4, Jose Miguel). The single-node runs use `mpirun` with Open MPI's shared-memory transport. A first comparison suggested `srun` was twice as slow on one node (0.70 s against 0.39 s at 256³ with 8 ranks, jobs 41339 and 41358), but the two jobs got different CPUs: 8 cores on one chiplet against 4 + 4 cores on two chiplets in both sockets. For memory-bound code that alone explains the gap, so we measured the launchers inside one job (§4, J3-fix) rather than attributing it to `srun`.

<!-- Kohana's OpenACC and Alejandro's PETSc subsections follow here. -->

## 4. Performance results (Viktoriia's part: single node and problem size)

### 4.1 Single-node scaling at 256³ (100 steps)

All single-node numbers come from one job on fortran at the frozen code (job 44119): STREAM, serial, OpenMP and MPI ran one after the other on the same 64 CPUs (32 physical cores, 16 on each socket). Serial reference: **1.369 s** (median of 3, same job). Speedup = serial time ÷ parallel time; efficiency = speedup ÷ number of threads or ranks; every value is the median of 3 repetitions.

| Threads / ranks | OpenMP spread | OpenMP close | MPI | MPI comm + wait (slowest rank), % of total |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1.04× (104%) | 1.00× (100%) | 0.93× (93%) | 0% |
| 2 | 1.90× (95%) | 1.93× (97%) | 1.77× (88%) | 4% |
| 4 | 3.34× (83%) | 3.00× (75%) | 2.34× (58%) | 6% |
| 8 | 6.22× (78%) | 3.45× (43%) | 2.79× (35%) | 57% |
| 16 | **9.41×** (59%) | 5.02× (31%) | 2.76× (17%) | 82% |
| 32 | 9.45× (30%) | 9.43× (29%) | **6.50×** (20%) | 78% |
| 64 | 8.23× (13%) | 8.35× (13%) | 3.81× (6%) | 93% |

Figures (`scripts/plot.py --jobs 44119`): `results/plots/openmp_spread_scaling_256_job44119.png`, `openmp_close_scaling_256_job44119.png`, `mpi_scaling_256_job44119.png` and `speedup_vs_stream_256_job44119.png` (all three curves against the bandwidth limit). The full table with times is in `results/csv/efficiency.csv`.

**Why fortran and not julia.** We ran the same job on julia at the same code (job 44118). There, OpenMP with 1 thread took 3.44–3.61 s against 1.900 s for serial in the same job (0.53–0.55×), and STREAM Copy reached only 120.1 GB/s against 238.8 GB/s on fortran. The job header lists 62 CPUs of other users' jobs on julia at start, so that run was most likely slowed by shared memory bandwidth. We therefore use fortran for all single-node numbers; julia's log stays in the repository.

**Memory bandwidth.** In the same job, STREAM reaches 238.8 GB/s Copy (16 threads) and 213.7 GB/s Triad. At 16 bytes per update (a lower bound, see §5) the Copy rate allows at most **12.47×** the serial speed at 256³ (dotted line in the figure). The best OpenMP run (0.145 s, 9.45×) moves about 181 GB/s at 16 B per update, **76% of that limit**. STREAM Copy counts its traffic the same way (16 B per element, without write-allocate), so the two are comparable. The November limit of 5.44× (job 32293) came from another job, day and node and is not used: later runs went past it.

**Thread placement.** `spread` is faster than `close` up to 16 threads (6.22× against 3.45× at 8 threads, 9.41× against 5.02× at 16). `spread` places the threads far apart, over both sockets and more chiplets, so more memory controllers serve them; `close` fills neighbouring cores first. At 32 threads both use all 32 cores and reach the same speed (9.43–9.45×).

**Beyond 32 threads.** 64 threads means two per physical core (hyperthreads). They add no memory bandwidth, and the speedup drops to 8.2–8.4×.

**MPI.** MPI is slower than OpenMP at every count. Comm + wait (slowest rank) jumps from 6% of the total time at 4 ranks to 57% at 8 and 82% at 16: with slabs, every interior rank sends one full plane to each of its two neighbours and receives one from each, every step (256² × 8 B = 512 KiB per plane, so 1 MiB sent and 1 MiB received per step), however few planes it owns, and waits for the slowest neighbour. At 32 ranks MPI reaches 6.50×, in all three repetitions (0.187–0.211 s), against 2.76× at 16 and 3.81× at 64. Our ranks are not pinned (`mpirun --bind-to none`) and we did not record where they ran, so the most likely explanation is placement: 32 ranks can occupy all 32 physical cores, one each, while with fewer ranks the operating system may place them on fewer chiplets, and 64 ranks put two on every core.

### 4.2 Problem-size sensitivity (OpenMP spread, 100 steps, job 44119)

| Size | Memory per array | Serial | Best speedup (efficiency) |
| --- | ---: | ---: | --- |
| 128³ | 16 MiB | 0.151 s | 21.86× at 64 threads (34%) |
| 256³ | 128 MiB | 1.369 s | 9.45× at 32 threads (30%) |
| 512³ | 1 GiB | 10.104 s | 6.66× at 16 threads (42%) |

At 128³ the efficiency is above 100% at 2 and 4 threads (107.6% and 101.3%), and the speedup keeps rising up to 64 threads. Our explanation: the two arrays (2 × 16 MiB) most likely fit in the combined L3 cache of the chiplets in use, so the threads read from cache rather than main memory. At 512³ each step streams two 1-GiB arrays through main memory; the speedup peaks at 16 threads and falls to 5.27× at 64. The largest size scales worst; Andrés's cache-blocking optimisation (§5) targets exactly this case. The 1,000-step runs at 128³ are in §4 (Alesia, job 44134). Figures: `openmp_spread_scaling_128_job44119.png`, `openmp_spread_scaling_512_job44119.png`.

## 5. Profiling (Viktoriia's part: serial baseline)

We profiled the serial version at 256³ at the frozen code (job 44128). Hardware counters were not available (`perf` and PAPI are blocked by `perf_event_paranoid = 4`), so we used gprof, Valgrind cachegrind and STREAM.

- **gprof:** 94.9% of the run time is spent in `heat_step_planes`, the stencil loop, and 3.7% in initialisation (100 steps). Everything else is negligible, so all optimisation effort belongs in this one loop.
- **cachegrind** (5 steps, simulated 32 MB last-level cache; a simulation, not a hardware measurement): the overall last-level miss rate is low (1.2%), but **20.9% of writes miss** the last-level cache. Each new value is written once and not reused before it is evicted, so it goes to main memory. A write that misses most likely first reads its cache line from memory (write-allocate), so each update moves about 24 bytes (8 B read of the old value, 8 B read and 8 B write-back of the new one), not the 16 bytes of our model. The 16-bytes-per-update bandwidths in this report are therefore lower bounds.

## 6. Technology comparison

The full technology matrix is in `docs/technology_matrix.md` (Technology | Tested | Used in final application | Main observation | Evidence). In short: in the final baseline on fortran (job 44119), OpenMP reaches 9.4× on one node and MPI at most 6.5× (2.8× up to 16 ranks); both stay below the bandwidth limit measured in the same job (12.5×), so on a single node the memory system, more than the programming model, sets the limit. Cache blocking is the only CPU change that goes beyond that limit, to 14.1× serial, because part of the data then comes from cache (job 44127, §5). PETSc removed the hand-written decomposition and halo exchange but was slower than our MPI at every rank count in the same job (best 2.67× against 6.37×, job 45413); only at 64 ranks, where every slab still exchanges two full planes, did the gap close to 1.25×. A second node gave no gain beyond run-to-run variation over TCP, the only transport between the nodes (job 44313). The GPU was the fastest option once the field stayed in GPU memory: OpenACC v2 is 1.69× faster than the best CPU run at 256³ and 2.70× at 512³ (jobs 45105, 44127), while v1, which copies the field every step, is slower than serial. Hardware-counter profiling (`perf`, PAPI) was not possible on SciTech and is listed as an unsuccessful attempt.

## Appendix A.1 Viktoriia Stepanenko

Team lead. My contribution covered the shared solver design, the serial, OpenMP and MPI versions, the Slurm workflow, the single-node baseline and its memory-bandwidth reference, and the coordination of the team.

Completed contributions:

- Designed and implemented the shared core (`src/heat3d.c`, `src/heat3d.h`: grid layout, initial condition, 7-point stencil, timer and the machine-readable `RESULT` line) and the serial, OpenMP and MPI versions (z-slabs with an `MPI_Sendrecv` halo exchange), together with the Makefile and the Slurm scripts (PR #1, #2).
- Validated serial, OpenMP and MPI against each other (job 32282) and, after making `validate.sh` stop when a program is missing, re-validated all CPU versions including the cache-blocked one (job 43537, all PASS).
- Ran the first clean single-node baseline on julia (jobs 32288–32293, PR #3), the problem-size study (jobs 32321, 32322, PR #5) and the serial profile with gprof and Valgrind cachegrind (job 32297, PR #4).
- Wrote the one-job baseline (`make stream`, `slurm/run_baseline_job.sh`: STREAM, serial, OpenMP and MPI on the same 64 CPUs; test job 43539) and ran the final baselines at the frozen code on julia and fortran (jobs 44118, 44119; PR #37). Identified that the julia run was slowed by other users' jobs and based the single-node results on fortran.
- Built the results pipeline (`scripts/collect.py`, `scripts/plot.py`; PR #1, #6, #12), restricted every figure to named jobs with the bandwidth limit from STREAM in the same job, and added the efficiency-table and resource-record tools (`scripts/efficiency.py`, `scripts/sacct_records.sh`) (PR #26).
- Added node-load logging to every job header (`slurm/env.sh`, PR #20), which later showed why the julia baseline was slow.
- Wrote report sections 1, 2, 4 (single node and problem size), 5 (serial baseline) and 6, and the OpenMP, MPI, STREAM, gprof and cachegrind rows of the technology matrix (PR #18, #26, #45).
- Brought README, REPRODUCE, data and environment documentation up to the final jobs, including one table that lists every final job with its commit, node and submit command (PR #46).
- Ran the fresh-clone reproducibility check (jobs 45411 and 45412, all PASS) and submitted the final 256³ PETSc versus MPI run (job 45413) (PR #47).
- Coordinated the team: task plans and per-person fix lists, the code freeze and the re-run relay, pull-request reviews and merges, and the correspondence with the instructor about the 64-CPU limit and the UCX crashes.

Merged repository contributions:

| Pull request | Contribution |
| --- | --- |
| [PR #1](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/1) | Shared core, serial/OpenMP/MPI versions, Slurm scripts, first results |
| [PR #2](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/2) | Makefile uses gcc and mpicc explicitly |
| [PR #3](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/3) | Clean single-node baseline on julia, plots by OpenMP binding |
| [PR #4](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/4) | gprof and cachegrind profile of the serial version |
| [PR #5](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/5) | Problem-size study and temperature-field figure |
| [PR #6](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/6) | collect.py skips profiling logs; corrected 256³ baseline |
| [PR #12](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/12) | plot.py compares only runs with the same step count |
| [PR #18](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/18) | Report sections 1, 2, 4, 5, 6 and technology matrix |
| [PR #20](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/20) | Node-load logging in every job header |
| [PR #26](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/26) | Validation fix and re-run, one-job baseline, same-job plots, text corrections, efficiency tools |
| [PR #37](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/37) | Final baselines at the frozen code (jobs 44118, 44119) |
| [PR #45](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/45) | Final single-node numbers (job 44119), efficiency table, figures, sacct records |
| [PR #46](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/46) | Documentation updated to the final jobs; final-jobs table; UCX workaround |
| [PR #47](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/47) | Final PETSc versus MPI run (job 45413) and fresh-clone verification (jobs 45411, 45412) |

