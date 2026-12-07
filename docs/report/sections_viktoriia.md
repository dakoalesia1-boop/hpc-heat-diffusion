<!-- Viktoriia's report sections (draft, 2 Dec). Every number has its job ID.
     After the code freeze, replace the job IDs with the final re-run IDs (task V-numbers).
     Alesia moves these sections into docs/report/README.md when the report is assembled. -->

## 1. Problem and application

We simulate how heat spreads through a 3D block of material. The temperature *u* follows the heat equation ∂u/∂t = D∇²u. We discretise it on a regular grid of n × n × n cells and advance it in time with the explicit (forward Euler) finite-difference scheme. Each step applies the 7-point Jacobi stencil to every interior cell:

u_new = u + α · (u_x−1 + u_x+1 + u_y−1 + u_y+1 + u_z−1 + u_z+1 − 6u)

with α = D·Δt/Δx² = 0.1. The explicit scheme is stable only for α ≤ 1/6, and the program refuses larger values. The initial condition is a cube of side n/4 with value 100 in the centre of the grid and 0 everywhere else. The outer faces are held at 0 (Dirichlet boundary). No input files are needed: every version generates the same initial field itself.

**Objectives.** (1) Build a correct solver in serial, OpenMP, MPI, OpenACC (GPU) and with the PETSc library, each validated against the serial version. (2) Measure on the SciTech cluster how each technology scales, and explain why. (3) Use these measurements to plan a scale-up on a EuroHPC system (§8).

**Why this workload is interesting.** Each cell update reads 7 values and does about 9 floating-point operations, but it moves about 16 bytes of memory (one 8-byte read and one 8-byte write, with ideal caching). That is roughly 0.56 flop per byte, far less work per byte than a modern CPU can do. The solver is therefore **memory-bandwidth bound**: its speed is limited by how fast memory delivers data, not by the number of cores. Our results in §4 confirm this.

**Application architecture.** One shared core (`src/heat3d.c`, `src/heat3d.h`) holds the grid layout, initial condition, stencil, timer and one machine-readable `RESULT` line. Each programming model is a small driver on top of it (`heat_serial`, `heat_omp`, `heat_mpi`, `heat_petsc`, GPU). All versions take the same command line, `./bin/heat_<version> nx ny nz steps [alpha] [dumpfile]`. Every Slurm job writes a log that records the job ID, git commit, node and allowed CPUs. `scripts/collect.py` gathers all `RESULT` lines into one CSV, and `scripts/plot.py` produces the scaling plots. Every number in this report can therefore be traced to a job ID and a commit.

## 2. HPC implementation (Viktoriia's part: shared design, Slurm, OpenMP, MPI)

**Shared design and build.** The grid is stored as one contiguous array, x fastest, then y, then z. Two arrays (old and new) are swapped after every step. The code is built with a Makefile using gcc 13.2 and OpenMPI 4.1.6 (toolchain `foss/2023b`) with `-O3`.

**Slurm.** Every experiment is a batch script in `slurm/` (`validate.sh`, `run_serial.sh`, `run_openmp.sh`, `run_mpi.sh`, `run_stream.sh`, `profile.sh`). Each script sources `slurm/env.sh`, which loads the modules and prints the log header. Each configuration is repeated 3 times and we report the median. Single-node runs use the nodes julia and fortran: 2 × AMD EPYC 9745 each (128 cores per socket, 2 hardware threads per core, 512 CPUs in total, 2 NUMA nodes). The student QoS allows at most 64 Slurm CPUs per user (job 41135; confirmed by our instructor on 7 Dec). A Slurm CPU is one hardware thread, so 64 CPUs are 32 physical cores plus their hyperthreads, and single-node experiments go up to 64 threads or ranks; no whole-node run was possible. OpenMP threads are pinned (`OMP_PLACES=cores`), while MPI ranks are not (`mpirun --bind-to none`, see `slurm/env.sh`), so the two place their work differently on the same CPUs.

**OpenMP (shared memory).** The z and y loops are split among threads with `#pragma omp parallel for collapse(2) schedule(static)`, and the inner x loop is vectorised with `#pragma omp simd`. The arrays are initialised in parallel with the same static schedule ("first touch"), so each thread's memory pages are placed on the NUMA node that later uses them. Thread placement is set with `OMP_PLACES=cores` and `OMP_PROC_BIND=close` or `spread`; we compare both in §4.

**MPI (distributed memory).** The grid is cut into slabs along z: each rank owns a contiguous block of z-planes, plus one ghost plane above and one below. Every step has two parts: (1) a halo exchange with two `MPI_Sendrecv` calls, to the rank above and the rank below; (2) the stencil update of the owned planes. A z-plane is contiguous in memory, so no derived MPI datatypes are needed. Communication and computation are timed separately with `MPI_Wtime`. The program reports the slowest rank's compute time and the slowest rank's halo-exchange time separately, and the exchange time includes waiting for neighbours, so we call it "comm + wait (slowest rank)"; compute and comm + wait can add up to more than the total. The assignment says MPI is normally launched with `srun`. Multi-node runs use `srun` with Slurm's PMIx integration (§4, Jose Miguel). The single-node runs use `mpirun` with Open MPI's shared-memory transport. A first comparison suggested `srun` was twice as slow on one node (0.70 s against 0.39 s at 256³ with 8 ranks, jobs 41339 and 41358), but the two jobs got different CPUs: 8 cores on one chiplet against 4 + 4 cores on two chiplets in both sockets. For memory-bound code that alone explains the gap, so we measured the launchers inside one job (§4, J3-fix) rather than attributing it to `srun`.

<!-- Kohana's OpenACC and Alejandro's PETSc subsections follow here. -->

## 4. Performance results (Viktoriia's part: single node and problem size)

### 4.1 Single-node scaling at 256³ (100 steps)

Serial reference: **1.593 s** (median of 3, job 32288). Speedup = serial time ÷ parallel time; efficiency = speedup ÷ number of threads or ranks.

| Threads / ranks | OpenMP spread (32290) | OpenMP close (32289) | MPI (32291) | MPI comm + wait (slowest rank), % of total |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.98× | 1.01× | 1.03× | 0% |
| 2 | 1.79× | 1.91× | 1.91× | 3% |
| 4 | 3.17× | 2.73× | 3.17× | 8% |
| 8 | 4.61× | 2.77× | 4.26× | 18% |
| 16 | **4.66×** (29%) | 3.49× | **4.38×** (27%) | 59% |
| 32 | 4.20× | 4.21× | 2.83× | 88% |
| 64 | 3.38× | 3.39× | 2.47× | 94% |

Figures: regenerated after the code freeze from the final baseline job, one set per node, with `python3 scripts/plot.py --jobs <job ID>` (file names end in `_job<ID>.png`). Until then: `results/plots/openmp_spread_scaling_256.png`, `mpi_scaling_256.png`.

**Memory bandwidth.** STREAM, run on julia in a separate job (32293), peaks at 8 threads: 89.5 GB/s Triad and 121.4 GB/s Copy. Our best OpenMP run in this table (4.66×, 0.342 s with 16 threads) corresponds to about 77 GB/s, assuming 16 bytes per update (a lower bound, see §5). This is **not a ceiling**: in a later job on fortran the same OpenMP code reached **9.8×** (0.141 s with 16 threads, job 42272, against a fortran serial median of 1.388 s, job 42285), an effective 186 GB/s, above both STREAM figures. A STREAM rate from another job, day and node cannot bound these runs, so the final results take STREAM and every run from one job per node (`slurm/run_baseline_job.sh`), and we compare only numbers from the same job. <!-- V3: replace with the final baseline job IDs after the freeze. -->

**Thread placement.** `spread` is clearly faster than `close` up to 16 threads (4.61× against 2.77× at 8 threads). Our explanation: `spread` places the threads on cores far apart, across more chiplets and memory channels, while `close` packs them onto neighbouring cores that share the same path to memory.

**Beyond 16 threads.** There is no further gain, and at 64 threads the speedup drops to 3.38×. With 64 CPUs we have 32 physical cores, so 64 threads means two threads per core (hyperthreads). They add scheduling overhead but no memory bandwidth.

**MPI.** MPI follows OpenMP up to 16 ranks (4.38×), then slows down: 2.83× at 32 ranks and 2.47× at 64. Comm + wait (slowest rank) grows from 3% of the total time at 2 ranks to 59% at 16 and 94% at 64. With slabs, every interior rank sends one full plane to each of its two neighbours and receives one from each, every step (256² × 8 B = 512 KiB per plane, so 1 MiB sent and 1 MiB received per step), however few planes it owns. At 64 ranks each rank updates only 4 planes but still exchanges 2, so the exchange, including waiting for neighbours, dominates.

### 4.2 Problem-size sensitivity (OpenMP spread, 100 steps)

| Size | Memory per array | Serial (32288) | Best speedup | Job |
| --- | ---: | ---: | --- | --- |
| 128³ | 16 MiB | 0.188 s | 17.28× at 16 threads (108% efficiency); 25.2× at 64 | 32321 |
| 256³ | 128 MiB | 1.593 s | 4.66× at 16 threads | 32290 |
| 512³ | 1 GiB | 12.307 s | 3.55× at 8 threads | 32322 |

At 128³ the efficiency is above 100% from 2 to 16 threads. Our explanation: the two arrays (2 × 16 MiB) most likely fit in the combined L3 cache of the chiplets in use, so the threads read from cache rather than main memory, and main-memory bandwidth does not limit them. In these November runs the speedup levels off at 4.66× at 256³ and 3.55× at 512³. With 1000 steps the 128³ effect is smaller: 15.8× at 16 threads (98.8% efficiency, job 41136, §4 Alesia), and efficiency stays above 100% only at 2–8 threads. The two speedups use different references: 17.28× is against the serial program (job 32288), 15.8× against 1 OpenMP thread in job 41136 (1.720 s), so they are not directly comparable. Short runs exaggerate the cache effect, so the report uses the 1000-step result as the main 128³ number. The largest size scales worst; Andrés's cache-blocking optimisation (§5) targets exactly this case.

## 5. Profiling (Viktoriia's part: serial baseline)

<!-- Coordinate with Andrés: this is the "before" picture his optimisation builds on. -->

We profiled the serial version at 256³ (job 32297). Hardware counters were not available (`perf` and PAPI are blocked by `perf_event_paranoid = 4`), so we used gprof, Valgrind cachegrind and STREAM.

- **gprof:** 93.9% of the run time is spent in `heat_step_planes`, the stencil loop (1.52 s of about 1.6 s, 100 steps). Initialisation and everything else are negligible, so all optimisation effort belongs in this one loop.
- **cachegrind** (5 steps, simulated 32 MB last-level cache; a simulation, not a hardware measurement): the overall last-level miss rate is low (1.2%), but **20.9% of writes miss** the last-level cache. Each new value is written once and not reused before it is evicted, so it goes to main memory. A write that misses most likely first reads its cache line from memory (write-allocate), so each update moves about 24 bytes (8 B read of the old value, 8 B read and 8 B write-back of the new one), not the 16 bytes of our model. The 16-bytes-per-update bandwidths in this report are therefore lower bounds.

## 6. Technology comparison

The full technology matrix is in `docs/technology_matrix.md` (Technology | Tested | Used in final application | Main observation | Evidence). In short: in the November julia runs OpenMP and MPI both level off at about 4.4–4.7× on one node, and both stop gaining beyond 16 threads or ranks, so on a single node the choice of programming model matters less than the memory system. <!-- V3: replace with the final same-job numbers after the freeze. --> Hardware-counter profiling (`perf`, PAPI) was not possible on SciTech and is listed as an unsuccessful attempt. <!-- Add one sentence each for PETSc, multi-node MPI and OpenACC once their results are merged. -->
