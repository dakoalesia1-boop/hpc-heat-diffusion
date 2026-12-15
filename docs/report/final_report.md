<!--
Canonical source of the submitted PDF: docs/submission/sources/report/final_report.tex (keep both in sync).
Group 05 — Part 2 final report. Assembled 15 Dec 2026 from
docs/report/sections_*.md (kept as sources). Every measured number
is followed by its Slurm job ID; all final numbers come from the
frozen solver code (src/ and Makefile identical at 3e68b90, 867d3a3
and 6d2c5d8). Build: bash scripts/build_report.sh
-->

# Problem and application

We simulate how heat spreads through a three-dimensional block of material. The temperature $u$ follows the heat equation $\partial u/\partial t = D\nabla^2u$, discretised on an $n^3$ grid with the explicit (forward Euler) finite-difference scheme. Each time step applies the 7-point Jacobi stencil to every interior cell:

$$
u_{i,j,k}^{t+1}=u_{i,j,k}^{t}+\alpha\Big(\sum_{q\in N_6}u_q^t-6u_{i,j,k}^t\Big),\qquad \alpha=\frac{D\,\Delta t}{\Delta x^2}=0.1\le\frac16 .
$$

The initial field is 100 inside a central cube of side $n/4$ and 0 elsewhere; the outer faces stay at 0 (Dirichlet). Every version generates this field itself, so no external dataset is needed.

**Objectives.** (1) Build serial, OpenMP, MPI, PETSc and OpenACC (GPU) solvers, each validated against serial. (2) Measure on SciTech how each scales and explain why. (3) Use the measurements to plan a EuroHPC scale-up (§8).

**Why it is an HPC problem.** Each update reads 7 values and does about 9 floating-point operations but moves at least 16 bytes (one 8-byte read and one 8-byte write with ideal caching): about 0.56 flop/byte, far below what a modern CPU can compute per byte. We therefore expected the solver to be **memory-bandwidth bound** rather than compute bound, and §4–5 confirm it.

**Architecture.** A shared C11 core (`src/heat3d.c`) holds the grid (one contiguous array, x fastest; two arrays swapped each step), initial condition, stencil, timer and a machine-readable `RESULT` line. Each programming model is a small driver on top with the same command line, `./bin/heat_<version> nx ny nz steps`. Every job logs its ID, commit, node, allowed CPUs and the other jobs on the node, and `scripts/` turns the logs into the CSV files and figures used here.

# HPC implementation

**Slurm and build.** Every experiment is a batch script in `slurm/` that sources `slurm/env.sh` (modules, log header). CPU code is built with GCC 13.2.0 and Open MPI 4.1.6 (`foss/2023b`), `-O3`, and runs on fortran and julia (2 × AMD EPYC 9745, 128 cores per socket, 2 hardware threads per core).

**OpenMP.** The z and y loops are shared with `parallel for collapse(2) schedule(static)` and the inner x loop is vectorised with `omp simd`. Arrays are initialised in parallel with the same schedule (first touch), so pages land on the NUMA node that later uses them. Threads are pinned with `OMP_PLACES=cores` and `OMP_PROC_BIND=close` or `spread`. The optimised variant `heat_omp_blocked` adds cache blocking in y (§5).

**MPI.** The grid is cut into slabs along z; each rank owns a block of z-planes plus one ghost plane on each side. Every step, two `MPI_Sendrecv` calls exchange halos with the neighbours above and below (a z-plane is contiguous, so no derived datatypes), then the rank updates its planes. Compute and halo time are measured with `MPI_Wtime`; we report the slowest rank's halo time as **comm + wait**, because it includes waiting for neighbours. Single-node runs use `mpirun`; multi-node runs use `srun` with Slurm's PMIx integration.

**PETSc.** `src/heat_petsc.c` (PETSc 3.22.5) describes the grid with a 3D `DMDA` with a star stencil of width 1 and lets PETSc choose the process grid (2 × 2 × 4 at 16 ranks, 4 × 4 × 4 at 64; job 45413). Each step `DMGlobalToLocal` fills the ghost cells and our own loop applies the stencil. The library replaces all hand-written decomposition and halo code (169 lines against 123 for `heat_mpi.c`, but none of them communication code).

**OpenACC.** `src/heat_acc.c` is the serial code with directives, compiled with NVIDIA `nvc` 25.7 (`-O3 -acc -gpu=cc89`) for an NVIDIA RTX 6000 Ada on haskell. One source builds two versions: **v1** puts `copyin(in) copy(out)` on the stencil loop, so three 134 MB arrays cross PCIe every step; **v2** wraps the whole time loop in one `acc data copy(a,b)` region and uses `present(...)`, so the field crosses the bus only at the start and end. `acc_init()` runs before the timer and `acc wait` before it stops.

# Experimental methodology

**Workloads.** Cubic grids of $128^3$, $256^3$ and $512^3$ cells (16 MiB, 128 MiB and 1 GiB per array), 100 steps unless stated; $256^3$ is the reference case. Strong scaling varies workers at fixed size; weak scaling (multi-node) keeps 32 planes per rank.

**Measurements.** Every configuration runs three times (five for multi-node) and we report the median. Speedup $S(p)=T_\text{serial}/T(p)$ and efficiency $E(p)=S(p)/p$ always use the **serial run from the same job**, and STREAM is measured in the same allocation, so reference and measurement share node, CPUs and load. We also report MLUPS (million lattice updates/s), effective bandwidth (MLUPS × 16 B, a lower bound) and comm + wait; `sacct` records are in `results/sacct/`.

**Correctness.** Every version is compared cell by cell with serial (`tools/compare_fields.c`, absolute tolerance $10^{-10}$). Serial, OpenMP, blocked OpenMP and MPI match exactly (max difference 0; job 44314); PETSc matches exactly at 1, 4 and 8 ranks (job 44117); both OpenACC versions match within $2.1\times10^{-14}$, most likely from fused multiply-add on the GPU (job 45105).

**Limitations.** (1) The QoS caps each user at **64 Slurm CPUs**, which are hardware threads: 64 CPUs = 32 physical cores plus their hyperthreads, so no full-node run was possible (job 41135 stayed pending with `QOSMaxCpuPerUserLimit`; confirmed by the instructor on 7 Dec). (2) Nodes are shared: the job header lists other users' jobs at start (e.g. about 118 CPUs on fortran in job 44313). The same baseline on julia (job 44118) reached only 120.1 GB/s STREAM Copy against 238.8 GB/s on fortran (job 44119), so all final single-node numbers come from fortran. (3) Between nodes only TCP is available (no InfiniBand on fortran or julia; job 42003), and multi-node `srun` runs crashed intermittently inside UCX (§4.4).

# Performance results

## Single-node CPU scaling

All values in Table 1 come from one job on fortran (job 44119): STREAM, serial, OpenMP and MPI on the same 64 CPUs (16 physical cores on each socket). Serial reference: 1.369 s.

| Threads / ranks | OpenMP spread | OpenMP close | MPI | MPI comm + wait |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1.04× (104%) | 1.00× (100%) | 0.93× (93%) | 0% |
| 4 | 3.34× (83%) | 3.00× (75%) | 2.34× (58%) | 6% |
| 8 | 6.22× (78%) | 3.45× (43%) | 2.79× (35%) | 57% |
| 16 | **9.41×** (59%) | 5.02× (31%) | 2.76× (17%) | 82% |
| 32 | 9.45× (30%) | 9.43× (29%) | **6.50×** (20%) | 78% |
| 64 | 8.23× (13%) | 8.35× (13%) | 3.81× (6%) | 93% |

: Speedup over serial (efficiency), $256^3$, 100 steps, median of 3 (job 44119). Full table with times: `results/csv/efficiency.csv`.

![Speedup against the memory-bandwidth limit, $256^3$ (job 44119). The dotted line is STREAM Copy in the same job divided by 16 B per update.](results/plots/speedup_vs_stream_256_job44119.png){width=58%}

**OpenMP stops at the memory-bandwidth limit.** STREAM Copy in the same job reaches 238.8 GB/s, which at 16 B per update allows at most 12.47× serial. The best OpenMP run (0.145 s, 9.45×) moves about 181 GB/s, **76% of that limit**, and adding threads beyond 16 gives nothing: the cores are waiting for memory, not computing.

**Placement matters before core count.** `spread` beats `close` up to 16 threads (6.22× against 3.45× at 8) because it spreads threads over both sockets and more chiplets, so more memory controllers serve them; at 32 threads both occupy all 32 cores and converge (9.43–9.45×). At 64 threads two threads share each core; hyperthreads add no bandwidth and speedup drops to 8.2–8.4×.

**MPI is slower than OpenMP at every count.** With slabs, every interior rank sends and receives one full $256^2$ plane (512 KiB) to each neighbour every step, however few planes it owns, so comm + wait jumps from 6% of the time at 4 ranks to 57% at 8 and 82% at 16. MPI's peak at 32 ranks (6.50×, all three repetitions) is most likely placement: ranks are not pinned (`--bind-to none`), and 32 ranks can occupy all 32 physical cores, one each.

## Problem-size sensitivity

With OpenMP spread (job 44119), the best speedup is 21.86× at 64 threads for $128^3$ (serial 0.151 s), 9.45× at 32 for $256^3$ (1.369 s) and 6.66× at 16 for $512^3$ (10.104 s). At $128^3$ the two arrays (2 × 16 MiB) most likely fit in the combined L3 cache of the chiplets in use, so efficiency exceeds 100% at 2 and 4 threads and speedup keeps rising to 64 threads. At $512^3$ every step streams two 1-GiB arrays from main memory, speedup peaks at 16 threads and falls to 5.27× at 64. The larger the problem, the harder it is bound by memory bandwidth. The 1,000-step run at $128^3$ shows the same pattern on julia: 31.6× over one OpenMP thread at 64 threads, but only 3% faster than at 32 (0.0648 against 0.0671 s; job 44134; Appendix B.1).

## PETSc versus hand-written MPI

Both programs ran in turns in one job on fortran with serial in the same job (1.426 s; job 45413).

| Ranks | PETSc (s) | MPI (s) | PETSc speedup | MPI speedup |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 4.091 | 1.376 | 0.35× | 1.04× |
| 4 | 1.286 | 0.456 | 1.11× | 3.13× |
| 16 | 0.694 | 0.237 | 2.06× | 6.02× |
| 32 | 0.533 | 0.224 | **2.67×** | **6.37×** |
| 64 | 0.534 | 0.427 | 2.67× | 3.34× |

: Medians of 3, $256^3$, 100 steps (job 45413); all rank counts in Appendix B.6.

Our MPI version is faster at every rank count. On 1 rank PETSc takes about 3× longer for two reasons: `DMGlobalToLocal` copies the whole field into the local vector every step even without neighbours (0.48 s, 12%), and our PETSc stencil loop takes 3.61 s against 1.38 s, most likely because it tests for the boundary on every cell and uses 3D pointer access that stops the compiler from vectorising. PETSc's own profile agrees: the halo exchange is about 11% of the run, the rest is our loop (job 43540). The gap closes only at 64 ranks (1.25×): MPI slabs still exchange 2 × 512 KiB per rank per step, while PETSc's 4 × 4 × 4 blocks exchange at most six $64^2$ faces (192 KiB), about 5× less, and PETSc's comm + wait is lower there (86% against 92%).

## Multi-node MPI

All multi-node results come from one two-node allocation (fortran + julia), each case an `srun` step with five repetitions (job 44313; validated by job 44314).

| Nodes | Ranks | Strong $256^3$ (s) | Weak, 32 planes/rank (s) |
|---:|---:|---:|---:|
| 1 | 1 | 2.889 | 0.331 |
| 1 | 16 | 0.712 | 1.291 |
| 2 | 16 | 0.655 | 1.151 |
| 2 | 32 | 0.527 | 1.444 |

: Median times, 100 steps, job 44313. Ranges and CPU lists in Appendix B.5.

At 16 ranks, two nodes were 8% (strong) and 11% (weak) faster than one, but the ranges overlap, so the difference is within run-to-run variation. Comm + wait took 71–88% of the time. A second node adds memory bandwidth, but over TCP the halo exchange cancels it. Weak-scaling efficiency was already 26% on one node at 16 ranks, which shows the shared memory system, not the network, is the first limit. One run in five per two-node case crashed inside UCX on julia, as did all runs with haskell at 12 or more ranks (jobs 41359, 41363), so we report four valid runs per case and no three-node results. Cluster support later traced this to UCX and suggested Open MPI's ob1/TCP layer (`OMPI_MCA_pml=ob1`, `OMPI_MCA_btl=self,vader,tcp`), too late for our final runs.

![One versus two nodes in one allocation (job 44313): strong scaling at $256^3$ (left) and weak scaling (right).](results/plots/multinode_scaling.png){width=85%}

## GPU (OpenACC)

| Grid | v1 naive (s) | v2 data region (s) | v1 / v2 | v2 vs best CPU (plain OpenMP, job 44119) |
|---|---:|---:|---:|---:|
| $128^3$ | 0.2531 | 0.00696 | 36.4× | 0.99× |
| $256^3$ | 2.0181 | 0.05989 | 33.7× | 2.42× |
| $512^3$ | 16.4022 | 0.46122 | 35.6× | 3.29× |

: Median times, 100 steps, 3 repetitions, RTX 6000 Ada (job 45105).

v1 is slower than serial at every size; v2 is 33.7× faster than v1 and 2.42× faster than the best plain OpenMP run at $256^3$ (1.69× faster than blocked OpenMP, §5). With 1,000 steps v2 reaches 44,293 MLUPS (about 709 GB/s at 16 B per update, 74% of the 960 GB/s in NVIDIA's datasheet) against 27,363 MLUPS with 100 steps, because the one-time copies are spread over more steps (job 45105). At $128^3$ the CPU is as fast as the GPU, most likely because the field fits in the CPUs' L3 cache.

![Fastest run of each version at $256^3$, 100 steps.](results/plots/summary_256.png){width=70%}

# Profiling and optimisation

## Bottleneck analysis

**Where the time goes.** gprof attributes 94.9% of serial time to `heat_step_planes`, the stencil loop, and 3.7% to initialisation ($256^3$, 100 steps; job 44128), so all optimisation effort belongs in this loop. Secondary bottlenecks are the halo exchange for MPI (§4) and host–device transfer on the GPU (§5.3). Hardware counters were unavailable (`perf` and PAPI are blocked by `perf_event_paranoid=4`), so we used gprof, Valgrind Cachegrind and STREAM.

**What limits the loop: memory bandwidth.** Four pieces of evidence point the same way. (1) OpenMP reaches 76% of the STREAM-based limit and stops gaining after 16 threads (§4.1). (2) Hyperthreads, which add compute but no bandwidth, make it slower. (3) The larger the grid, the earlier scaling stops (§4.2). (4) Cachegrind (5 steps, simulated 32 MiB last-level cache) shows that 20.9% of writes miss the last-level cache. Each new value is written once and evicted before reuse, so it goes to memory, most likely with a write-allocate read first. Real traffic is therefore closer to 24 B per update than 16 B, and our bandwidth figures are lower bounds (job 44128).

## Optimisation 1: cache blocking (CPU)

`heat_omp_blocked` splits the y dimension into 64 blocks (BY = 4 rows at $256^3$, BY = 8 at $512^3$), so the planes a thread needs are still in cache when it reuses them, and each thread keeps the same blocks every step. Plain, `-march=native` and blocked OpenMP ran in turns in one job with STREAM and serial (job 44127).

| Size | Version | Best threads | Time (s) | Speedup vs serial |
|---|---|---:|---:|---:|
| $256^3$ | OpenMP | 32 | 0.150 | 9.50× |
| $256^3$ | `-march=native` | 32 | 0.151 | 9.42× |
| $256^3$ | **Blocked** | 64 | **0.101** | **14.07×** |
| $512^3$ | OpenMP | 8 | 1.709 | 6.04× |
| $512^3$ | **Blocked** | 64 | **1.244** | **8.30×** |

: Before and after, job 44127 (fortran, 100 steps; serial 1.421 s at $256^3$ and 10.321 s at $512^3$). Full table: Appendix B.4.

Blocking cuts the best time by **32.5% at $256^3$** and **27.2% at $512^3$**. It is slower on few threads (7% at one thread, from the extra loop) but keeps gaining where plain OpenMP stops. At $256^3$ it reaches 16,231 MLUPS, which would need about 260 GB/s at 16 B per update, more than STREAM Copy in the same job (238.0 GB/s), so part of the data must come from cache. That makes blocking the only CPU change that beat the bandwidth limit. Cachegrind supports the mechanism: with a 2 MiB simulated last-level cache at $512^3$ (one core's share), blocking cut read misses from 166.8 to 79.5 million and all last-level misses by 35% (job 44128; a one-thread simulation, not a hardware measurement). `-march=native` is 1.21× faster on one thread but within 3.5% from 16 threads on: once memory is the limit, faster arithmetic does not help. It was therefore not kept.

## Optimisation 2: GPU data residency

Nsight Systems shows why v1 is slow: at $256^3$ it spends 1,962.5 ms in 300 PCIe copies against 27.3 ms of kernels, so **98.6% of its GPU time is transfer**. v2 makes 4 copies (25.9 ms) against 32.7 ms of kernels (job 45105). Keeping the field on the GPU gave the 33.7× improvement in §4.5. On the GPU, as on the CPU, data movement rather than computation decides performance.

# Technology comparison

| Technology | Tested | Used in final | Main observation (job) |
|-------------------------|-------|-------|--------------------------------------------------------------|
| Slurm (`sbatch`, `srun`) | Yes | Yes | Every result from a batch job with logged commit; 64-CPU QoS cap (41135) |
| OpenMP | Yes | Yes | 9.45× at $256^3$, 76% of the bandwidth limit (44119) |
| Cache blocking | Yes | Yes | −32.5% time at $256^3$, beats STREAM via cache reuse (44127) |
| `-march=native` | Yes | No | 1.21× on 1 thread, no gain from 16 threads (44127) |
| MPI, one node | Yes | Yes | Best 6.50×; comm + wait 57–93% from 8 ranks (44119) |
| MPI, two nodes (`srun`) | Yes | Yes | Within variation of one node; TCP only (44313, 42003) |
| Three nodes / InfiniBand | Yes | No | UCX crashes with haskell; no RDMA on fortran/julia (41359, 42003) |
| PETSc (DMDA) | Yes | Yes | No hand-written halo code, but slower than MPI at every count (45413) |
| OpenACC (GPU) | Yes | Yes | v2 fastest overall: 2.42× best plain OpenMP at $256^3$ (45105) |
| CUDA | No | No | OpenACC chosen to keep the same C code and a fair comparison |
| Hybrid MPI + OpenMP | No | No | Replaced by PETSc after the 24 Nov feedback |
| gprof, Cachegrind, STREAM | Yes | Profiling | Stencil = 94.9% of time; 20.9% write misses (44128) |
| Nsight Systems | Yes | Profiling | v1: 98.6% of GPU time in transfers (45105) |
| perf / PAPI | Tried | No | Blocked by `perf_event_paranoid=4`: unsuccessful attempt |

: Technology matrix; the full version with evidence is Appendix B.8 (`docs/technology_matrix.md`).

**Trade-offs.** OpenMP was the cheapest to write and the fastest CPU model, but cannot leave the node. MPI can, yet on one node pays for halo exchange that shared memory gets for free, and across two nodes TCP cancelled the extra bandwidth. PETSc removed the hardest code and chose a better decomposition, but its field copy and our slower loop made it the slowest parallel CPU version: abstraction saved development time, not run time. OpenACC was fastest, but only with data resident on the device; the naive port, slower than serial, was our most instructive negative result. Since every version stays below or near the memory-bandwidth limit, **on this problem the memory system, not the programming model, sets the ceiling**, and the only wins came from moving less data (blocking, GPU residency, PETSc's smaller halos at 64 ranks).

# Reproducibility

Repository: <https://github.com/dakoalesia1-boop/hpc-heat-diffusion>. `REPRODUCE.md` lists, for every final result, the commit, node, Slurm script and submit command; `env/` records modules, compiler version and flags, dependencies and runtime variables. The solver code (`src/`, `Makefile`) is identical at the three commits used for final runs (3e68b90, 867d3a3, 6d2c5d8). A fresh clone at 6d2c5d8 rebuilt and re-validated all versions (jobs 45411 and 45412, all PASS). Raw logs are in `results/logs/`, `sacct` records in `results/sacct/`, and CSV files and figures are regenerated by the scripts in `scripts/`. Input fields are generated deterministically, so no dataset needs to be downloaded.

# EuroHPC scale-up plan

The full plan with all calculations is `docs/eurohpc_plan.md`; this is its summary.

**Why a larger system.** On SciTech we hit three ceilings: 64 Slurm CPUs per user (32 physical cores), TCP-only links between nodes with UCX crashes, and one 48 GB GPU per student. Our fastest version (OpenACC v2) cannot hold a production field: a $2048^3$ grid needs $2\times2048^3\times8\ \text{B}=137$ GB.

**Target system.** The **JUPITER Booster** (Forschungszentrum Jülich): per node 4 NVIDIA GH200 superchips, i.e. 4 Hopper GPUs with 96 GB HBM3 at 4 TB/s each, 4 Grace Arm CPUs, NVLink inside the node and 4 × 200 Gbit/s InfiniBand NDR between nodes. Because the stencil is bandwidth bound (§5), the 4 TB/s HBM per GPU is the property that matters, against 960 GB/s on our RTX 6000 Ada.

**Workload and memory.** $2048^3$ cells for 100,000 steps ($8.59\times10^{14}$ updates). 137 GB fits on one node (384 GB HBM): 34 GB per GPU on 1 node, 8.6 GB per GPU on 4 nodes, plus 67 MB of ghost planes per GPU.

**Nodes and run time.** Each GPU would exchange two $2048^2$ planes (67 MB) per step: about 0.45 ms over NVLink and 2.7 ms over one 200 Gbit/s link, against about 48 ms of compute per GPU per step at our measured 44,355 MLUPS (job 42286; 44,293 at the frozen code, job 45105). At 4 × 44,355 MLUPS one node needs 1.35 h per production run; production uses **4 nodes (16 GPUs)** at an assumed 50% efficiency, 0.67 h per run.

| Test | Grid, steps | Nodes | Runs |
|---|---|---|---:|
| A strong scaling | $2048^3$, 1,000 | 1, 2, 4, 8, 16 | 15 |
| B weak scaling | $2048^2\times(2048k)$, 1,000 | $k$ = 1–16 | 15 |
| C production | $2048^3$, 100,000 | 4 | 3 |

**Resource request.** A: 0.40, B: 2.50, C: 8.07 node-hours; 10.97 × 1.5 safety margin = **17 node-hours (68 GPU-hours)**, requested first as EuroHPC **Development Access** (porting and validation) and then **Benchmark Access** for tests A and B.

**Software and support.** C11, GCC/Open MPI, NVIDIA HPC SDK (`nvc`), CUDA-aware MPI, PETSc, Nsight Systems, rebuilt for Arm (aarch64); JSC support for modules, CUDA-aware MPI on GH200 and Nsight at scale.

**Scaling challenges and risks.** The multi-GPU MPI + OpenACC version does not exist yet; slab halos do not shrink with rank count (3D blocks as in PETSc's DMDA would); host–device copies must be avoided entirely (98.6% of v1's GPU time); the 50% efficiency is an assumption, above the 17–28% per-CPU-rank efficiency we measured on two SciTech nodes (job 44313), which mostly reflected shared memory bandwidth rather than the network. Our rate comes from a different GPU, so the request is an extrapolation, not a measurement.

# Conclusions

**What worked.** All six versions produce the serial result (exactly on the CPU, within $2.1\times10^{-14}$ on the GPU). Measuring STREAM and serial in the same job as every solver turned "it stopped scaling" into a quantitative answer: OpenMP reaches 76% of the memory-bandwidth limit, so the stencil is bandwidth bound, as the arithmetic intensity predicted. The two optimisations that moved less data paid off: cache blocking cut CPU time by 32.5% at $256^3$ and beat the bandwidth limit, and keeping the field on the GPU made OpenACC 33.7× faster than the naive port and the fastest version overall.

**What did not.** MPI never beat OpenMP on one node, a second node over TCP gave no measurable gain, PETSc was slower than hand-written MPI at every rank count, `-march=native` gave nothing once bandwidth limited, and hardware counters were unavailable.

**Limitations.** At most 64 Slurm CPUs (32 physical cores), shared nodes with visible interference (the julia baseline), unpinned MPI ranks, TCP-only inter-node links and intermittent UCX crashes, one GPU, and cache explanations supported only by simulation.

**Lessons and next steps.** Same-allocation comparisons mattered more than any single optimisation: early conclusions (a 5.44× "limit", `srun` being twice as slow) disappeared once runs shared node, CPUs and moment. Next we would pin MPI ranks, rerun multi-node with the ob1/TCP workaround, replace slabs with 3D blocks, loop only over interior cells in PETSc, and build the multi-GPU MPI + OpenACC version that the EuroHPC plan depends on.

\newpage

# Appendix A — Individual contributions {.unnumbered}

Each member wrote the text and ran the jobs for their own part in their own pull requests (listed below; the section files are kept in `docs/report/sections_*.md`). In a final consolidation pass (PR #50), these texts were combined into this report and the slides, every quoted number was re-checked against the logs, and a few values were corrected (see A.5).

## A.1 Viktoriia Stepanenko {.unnumbered}

Team lead. Designed and implemented the shared core (`src/heat3d.c`, `src/heat3d.h`), the serial, OpenMP and MPI versions, the Makefile and the Slurm scripts (PR #1, #2); validated the CPU versions (jobs 32282, 43537); ran the first single-node baseline, the problem-size study and the serial profile (PR #3, #4, #5); wrote the one-job baseline with STREAM, serial, OpenMP and MPI on the same CPUs and ran the final baselines at the frozen code (jobs 44118, 44119; PR #37, #45); built the results pipeline (`collect.py`, `plot.py`, `efficiency.py`, `sacct_records.sh`; PR #6, #12, #26) and node-load logging (PR #20); wrote report sections 1, 2, 4.1–4.2, 5 (serial profile) and 6 and the matching matrix rows (PR #18, #26, #45); updated README, REPRODUCE and env to the final jobs (PR #46); ran the fresh-clone verification and the final PETSc versus MPI run (jobs 45411, 45412, 45413; PR #47); and coordinated the team, the code freeze, reviews and the correspondence with the instructor.

## A.2 Andrés Befeler Mizrahi {.unnumbered}

Profiling and CPU optimisation. Measured plain OpenMP before optimisation and tested `-march=native` (jobs 41413–41425, 41688–41691); wrote the cache-blocked version `src/heat_omp_blocked.c` with first-touch initialisation, added it to the Makefile and `validate.sh` (job 41703) and swept the block size (jobs 41708–41712); wrote `slurm/run_compare_blocked.sh` (STREAM, serial and three OpenMP versions in one job) and the Cachegrind simulation in `slurm/profile.sh`; ran the development measurements (jobs 42272–42279, 43989, 43990) and the final runs at the frozen code (jobs 44127, 44128); wrote `results/andres_optimization.md` and the profiling and optimisation section. PR #10, #15, #19, #32, #38; his final text is integrated in PR #50.

## A.3 Kohana Rakipi {.unnumbered}

GPU version. Set up and validated the environment (job 41138) and checked the GPU compilers and profiler (jobs 41671, 41685); wrote the OpenACC code with v1 and v2 from one source file, the `acc` Makefile target and `slurm/run_gpu.sh` (PR #13); chose `copy(out)` for v1 so the zero boundary comes from the host, `acc_init()` before the timer and `-gpu=cc89` (PR #16); wrote `slurm/run_gpu_measure.sh`, measured three grid sizes and 1,000 steps, profiled with Nsight Systems and wrote `results/kohana_gpu.md` (PR #24, job 42286; corrections in PR #41); re-ran at the freeze commit (job 45105, PR #42; all medians within 1% of job 42286) and wrote the OpenACC report text (PR #43).

## A.4 Jose Miguel Reyes Alegria {.unnumbered}

Multi-node MPI, network diagnostics and the EuroHPC plan. Re-ran the two-node launch check and tested `srun` as the launcher (jobs 41287, 41329); wrote `slurm/run_mpi_multinode.sh` for strong and weak scaling (jobs 41335, 41338, 42005, 42006); ran network diagnostics on all three nodes (job 42003) and documented the UCX crashes (jobs 41359, 41363, 44313); wrote `slurm/run_j3fix.sh`, which runs all one- and two-node cases as steps of one allocation with per-case CPU records (jobs 42544, 42570), and `scripts/plot_multinode.py`; ran the frozen re-run (job 44313, validated by job 44314); wrote `docs/eurohpc_plan.md` and its final revision with the UCX cause and workaround. PR #9, #14, #23, #33, #40 and #49; the content of #49 is integrated in PR #50, so #49 was closed without a separate merge.

## A.5 Alejandro Zapata Pinto {.unnumbered}

PETSc version and its comparison with hand-written MPI. Implemented the PETSc DMDA solver (`src/heat_petsc.c`, `make petsc`) and validated it against serial (job 41141; job 44117 adds 8 ranks, all PASS); measured PETSc scaling at $256^3$ (job 42284) and made `-log_view` and `-dm_view` work through `PETSC_OPTIONS` (job 43540); wrote the same-job comparison `slurm/run_petsc_vs_mpi.sh` (test job 43544, serial in the same job 44116, final run 45413) and `scripts/plot_petsc_vs_mpi.py`; explained the PETSc results (per-step field copy, slower loop, smaller 3D halo) and wrote the PETSc report text and matrix row. Did the final consolidation pass (PR #50): combined all members' final texts into this report (LaTeX and Markdown) and the slides, added `scripts/verify_report_numbers.py`, which recomputes 123 quoted numbers from the logs, and corrected the values the logs did not support (MPI comm + wait at 32 ranks in job 45413, the 64-thread speedup in job 44134, the blocked-OpenMP MLUPS in job 44127, and two PETSc statements that the final run 45413 changed). PR #8, #17, #25, #27, #28, #36, #50.

## A.6 Alesia Dako {.unnumbered}

Experimental scalability, reproducibility, repository coordination and report preparation. Set up repository access and the branch and pull request workflow; validated serial, OpenMP and MPI on SciTech (job 41133); ran the extended-step OpenMP experiment at $128^3$ and 1,000 steps (development job 41136; frozen re-run job 44134); investigated and documented the QoS limit that blocked full-node runs (job 41135); processed benchmark logs into CSV with medians, speedup and efficiency; created the report structure and page budgets and removed the obsolete serial prototype (PR #7, #11); wrote the methodology and limitations text (PR #29); selected Pandoc and Tectonic and wrote the PDF build (`scripts/build_report.sh`, PR #30); updated README and REPRODUCE (PR #34) and assembled the first consolidated report draft (PR #35).

\newpage

# Appendix B — Supporting experimental evidence {.unnumbered}

## B.1 Extended-step OpenMP scaling {.unnumbered}

| Threads | 1 | 2 | 4 | 8 | 16 | 32 | 64 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Median time (s) | 2.0456 | 0.8044 | 0.3999 | 0.2048 | 0.1084 | 0.0671 | 0.0648 |
| Speedup vs 1 thread | 1.00× | 2.54× | 5.12× | 9.99× | 18.87× | 30.49× | 31.55× |

: $128^3$, 1,000 steps, spread binding, julia, frozen commit 867d3a3 (job 44134). The reference is one OpenMP thread, not serial; the one-thread run was on a shared node (about 140 CPUs of other jobs at start), which most likely inflates the efficiencies above 100%. Development run: job 41136 (26.31× at 64 threads).

## B.2 Correctness validation {.unnumbered}

| Versions | Job | Commit | Result |
|---|---:|---|---|
| OpenMP, blocked OpenMP, MPI vs serial | 44314 | 867d3a3 | PASS, max diff 0 |
| PETSc at 1, 4, 8 ranks vs serial | 44117 | 2373d4b | PASS, max diff 0 |
| OpenACC v1, v2 vs serial | 45105 | 3e68b90 | PASS, max diff $2.1\times10^{-14}$ |
| Fresh clone: all CPU versions; PETSc | 45411, 45412 | 6d2c5d8 | PASS |

## B.3 Single-node CPU measurements {.unnumbered}

Full medians, minima, maxima, speedup and efficiency for every version, binding and size of the final baseline: `results/csv/efficiency.csv` (job 44119; julia job 44118 kept for comparison). Figures: `results/plots/*_job44119.png`. STREAM in job 44119: 238.8 GB/s Copy, 213.7 GB/s Triad.

## B.4 CPU optimisation measurements {.unnumbered}

| Threads | OpenMP $256^3$ | Native $256^3$ | Blocked $256^3$ | OpenMP $512^3$ | Native $512^3$ | Blocked $512^3$ |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1.497 (0.95×) | 1.241 (1.14×) | 1.599 (0.89×) | 10.664 (0.97×) | 9.092 (1.14×) | 12.344 (0.84×) |
| 2 | 0.787 (1.80×) | 0.634 (2.24×) | 0.823 (1.73×) | 6.215 (1.66×) | 5.021 (2.06×) | 6.685 (1.54×) |
| 4 | 0.410 (3.47×) | 0.326 (4.36×) | 0.461 (3.09×) | 3.155 (3.27×) | 2.543 (4.06×) | 3.484 (2.96×) |
| 8 | 0.226 (6.28×) | 0.184 (7.74×) | 0.251 (5.67×) | 1.709 (6.04×) | 1.657 (6.23×) | 1.989 (5.19×) |
| 16 | 0.154 (9.22×) | 0.152 (9.32×) | 0.139 (10.21×) | 1.724 (5.99×) | 1.722 (5.99×) | 1.406 (7.34×) |
| 32 | 0.150 (9.50×) | 0.151 (9.42×) | 0.110 (12.88×) | 2.036 (5.07×) | 1.966 (5.25×) | 1.340 (7.70×) |
| 64 | 0.172 (8.26×) | 0.174 (8.17×) | 0.101 (14.07×) | 2.156 (4.79×) | 2.150 (4.80×) | 1.244 (8.30×) |

: Job 44127, fortran, commit 867d3a3, 100 steps; median of 3 in seconds (speedup over serial in the same job). Blocked: 64 y-blocks. 64 threads = two per physical core.

## B.5 Multi-node MPI measurements {.unnumbered}

| Case | CPUs (physical cores) | Strong $256^3$ | Weak, 32 planes/rank |
|---|---|---|---|
| 1 node, 1 rank | fortran (1) | 2.889 (1.58–2.94) | 0.331 (0.19–0.36) |
| 1 node, 16 ranks | fortran (8) | 0.712 (0.57–1.38), 74% | 1.291 (1.14–1.59), 71% |
| 2 nodes, 16 ranks | fortran + julia (4 + 4) | 0.655 (0.60–0.95), 78% | 1.151 (1.12–1.33), 73% |
| 2 nodes, 32 ranks | fortran + julia (8 + 8) | 0.527 (0.38–1.08), 88% | 1.444 (1.32–5.14), 83% |
| 1 node, 16 ranks, ob1/vader | fortran (8) | 0.703 (0.59–0.84), 77% | 1.280 (1.19–1.30), 69% |

: Job 44313, commit 867d3a3. Median time in seconds (min–max); percentage = comm + wait of the slowest rank. Two-node cases: four valid runs each; the fifth crashed in UCX on julia. Exact CPU lists: `docs/report/sections_josemiguel.md`.

`srun` starts MPI across nodes through Slurm's PMIx plugin (job 41329); `mpirun` with a hostfile over ssh fails (job 41287). fortran and julia expose only TCP and shared-memory UCX transports; haskell additionally has RDMA devices (job 42003).

## B.6 PETSc comparison {.unnumbered}

| Ranks | PETSc (s) | MPI (s) | PETSc speedup | MPI speedup | PETSc comm + wait | MPI comm + wait |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 4.091 | 1.376 | 0.35× | 1.04× | 12% | 0% |
| 2 | 2.106 | 0.709 | 0.68× | 2.01× | 15% | 2% |
| 4 | 1.286 | 0.456 | 1.11× | 3.13× | 25% | 21% |
| 8 | 0.909 | 0.312 | 1.57× | 4.57× | 54% | 36% |
| 16 | 0.694 | 0.237 | 2.06× | 6.02× | 67% | 58% |
| 32 | 0.533 | 0.224 | 2.67× | 6.37× | 79% | 77% |
| 64 | 0.534 | 0.427 | 2.67× | 3.34× | 86% | 92% |

: Job 45413, fortran, $256^3$, 100 steps, serial in the same job 1.426 s. Process grids: 1×1×2, 1×2×2, 2×2×2, 2×2×4, 4×2×4, 4×4×4.

![PETSc versus hand-written MPI (job 45413).](results/plots/petsc_vs_mpi_256_job45413.png){width=92%}

## B.7 GPU measurements {.unnumbered}

Nsight Systems, $256^3$, 100 steps (job 45105; `results/profiling/acc_naive_256_stats.txt`, `acc_256_stats.txt`): v1 200 host-to-device copies (1,181.6 ms, about 22.7 GB/s) and 100 device-to-host copies (781.0 ms, about 17.2 GB/s) of 134 MB each, against 27.3 ms of kernels; v2 4 copies (25.9 ms) against 32.7 ms of kernels. From the 100- and 1,000-step runs we estimate about 25 ms of one-time cost and 0.34 ms per step. Details: `results/kohana_gpu.md`.

## B.8 Complete technology matrix {.unnumbered}

`docs/technology_matrix.md` (every row with its observation and job IDs).

## B.9 Experimental provenance {.unnumbered}

| Result | Job(s) | Commit | Node |
|---|---|---|---|
| Single-node baseline, STREAM | 44119 (44118) | 3e68b90 | fortran (julia) |
| CPU optimisation | 44127 | 867d3a3 | fortran |
| Profiling (gprof, Cachegrind) | 44128 | 867d3a3 | julia |
| Extended-step OpenMP | 44134 | 867d3a3 | julia |
| Multi-node MPI | 44313, 44314 | 867d3a3 | fortran + julia |
| GPU | 45105 | 3e68b90 | haskell |
| PETSc vs MPI | 45413 | 6d2c5d8 | fortran |
| Fresh-clone validation | 45411, 45412 | 6d2c5d8 | fortran |

`src/` and the `Makefile` are identical at 3e68b90, 867d3a3 and 6d2c5d8. The exact submit command for each job is in `REPRODUCE.md`.
