# Andrés Befeler Mizrahi: report text

Three blocks for `final_report.md`. All numbers come from job 44127 (fortran, STREAM, serial and the three OpenMP versions taking turns in one allocation) and job 44128 (profiling), both at commit 867d3a3. `src/` and the `Makefile` are identical at 1bdec39, 3e68b90 and 867d3a3, so this is the frozen code. Times are medians of 3 repetitions; speedup = serial time in the same job ÷ time.

---

## [Replaces the body sections "Identifying the computational bottleneck", "CPU compilation and cache blocking" and "Cache simulation"]

## Identifying the computational bottleneck

At $256^3$ cells and 100 steps, gprof attributes 94.9% of the serial run time to `heat_step_planes`, the stencil update, and 3.7% to initialisation (job 44128). The stencil is therefore the only optimisation target. Hardware counters were not available (`perf_event_paranoid=4` on the cluster), so we measured cache behaviour with Valgrind's Cachegrind, a simulator.

## CPU compilation and cache blocking

We compared three OpenMP versions: the plain one, the same code compiled with `-march=native` (instructions for the exact CPU), and a cache-blocked one (`heat_omp_blocked`), which splits the y dimension into blocks of BY rows so that the planes a thread needs are still in cache when it reuses them. We used 64 y-blocks (BY = 4 at $256^3$, BY = 8 at $512^3$) so that up to 64 threads all get work. The three versions ran in turns inside one job, with threads spread over the same 32 cores (`OMP_PROC_BIND=spread`, `OMP_PLACES=cores`).

| Size | Version | Best threads | Time (s) | Speedup | 1 thread (s) |
|---|---|---:|---:|---:|---:|
| $256^3$ | OpenMP | 32 | 0.150 | 9.50x | 1.497 |
| $256^3$ | `-march=native` | 32 | 0.151 | 9.42x | 1.241 |
| $256^3$ | Blocked, BY = 4 | 64 | **0.101** | **14.07x** | 1.599 |
| $512^3$ | OpenMP | 8 | 1.709 | 6.04x | 10.664 |
| $512^3$ | `-march=native` | 8 | 1.657 | 6.23x | 9.092 |
| $512^3$ | Blocked, BY = 8 | 64 | **1.244** | **8.30x** | 12.344 |

: Best median time per version, job 44127 (fortran, 100 steps). Serial in the same job: 1.421 s at $256^3$, 10.321 s at $512^3$. Full table: Appendix B.4.

**Compiling for the CPU** helps only when one thread does not use the full memory bandwidth: `-march=native` is 1.21x faster than plain OpenMP on one thread at $256^3$ and 1.17x at $512^3$, but from 16 threads on the two differ by at most 3.5%. Once memory bandwidth is the limit, faster arithmetic does not help.

**Cache blocking** is slower on few threads (7% at $256^3$ and 16% at $512^3$ on one thread, from the extra loop) but keeps gaining where plain OpenMP stops: plain OpenMP peaks at 32 threads ($256^3$) or 8 threads ($512^3$) and then slows down, while the blocked version is fastest at 64 threads. Its best time is **32.5% lower** than the best plain OpenMP time at $256^3$ (1.48x) and **27.2% lower** at $512^3$ (1.37x).

**Comparison with memory bandwidth.** STREAM in the same job reached 238.0 GB/s Copy and 191.9 GB/s Triad (32 threads). Plain OpenMP's best $256^3$ run updates 10,957 million cells per second (as logged), about 175 GB/s at the minimum of 16 bytes per update (74% of Copy), which matches the single-node baseline (§4.1, job 44119). The blocked version reaches 16,231 million updates per second (as logged), which would need about 260 GB/s at 16 bytes per update, more than STREAM Copy in the same job. Part of its data must therefore come from cache rather than main memory. Our explanation, which we did not measure: every thread updates the same y-blocks at every step, so part of its blocks is still in its chiplet's L3 cache from the previous step. At $512^3$ (2 × 1 GiB) this reuse is smaller: 10,664 million updates per second, about 171 GB/s, below STREAM.

## Cache simulation

Cachegrind simulates one thread with a chosen cache size. With a 32 MiB last-level cache at $256^3$ (5 steps), blocking did not reduce last-level misses (27.1 million plain, 28.4 million blocked): the three planes the stencil needs (3 × 512 KiB) already fit. With a 2 MiB last-level cache at $512^3$ (3 steps, about one core's share of the L3), where three planes (3 × 2 MiB) no longer fit, blocking with BY = 8 cut read misses from 166.8 million to 79.5 million (−52%) and all last-level misses from 250.3 million to 163.2 million (−35%) (job 44128). This supports the locality explanation, but it is a simulation of one thread, not a measurement of the real caches.

---

## [Replaces "A.2 Andrés Befeler Mizrahi"]

## A.2 Andrés Befeler Mizrahi {.unnumbered}

I was responsible for profiling and CPU optimisation. I measured the plain OpenMP version before optimisation and tested `-march=native` (jobs 41413–41425, 41688–41691), then wrote the cache-blocked version `src/heat_omp_blocked.c` (y-blocking with the block size set by the `BY` variable and first-touch initialisation with the same split as the update), added it to the Makefile and to `validate.sh` (job 41703, identical to serial) and swept the block size at $512^3$ (jobs 41708–41712). I wrote `slurm/run_compare_blocked.sh`, which runs STREAM, serial and the three OpenMP versions in turns inside one job, and extended `slurm/profile.sh` with the Cachegrind simulation at $512^3$ with a 2 MiB cache. I ran the development measurements (jobs 42272–42279, 43989, 43990) and the final runs at the frozen code (jobs 44127, 44128), and wrote `results/andres_optimization.md` and the profiling and optimisation section. Pull requests: #10, #15, #19, #32, #38; this final text is integrated in PR #50.

---

## [Replaces "B.4 CPU optimisation measurements"]

## B.4 CPU optimisation measurements {.unnumbered}

| Threads | OpenMP $256^3$ | Native $256^3$ | Blocked $256^3$ | OpenMP $512^3$ | Native $512^3$ | Blocked $512^3$ |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1.497 (0.95x) | 1.241 (1.14x) | 1.599 (0.89x) | 10.664 (0.97x) | 9.092 (1.14x) | 12.344 (0.84x) |
| 2 | 0.787 (1.80x) | 0.634 (2.24x) | 0.823 (1.73x) | 6.215 (1.66x) | 5.021 (2.06x) | 6.685 (1.54x) |
| 4 | 0.410 (3.47x) | 0.326 (4.36x) | 0.461 (3.09x) | 3.155 (3.27x) | 2.543 (4.06x) | 3.484 (2.96x) |
| 8 | 0.226 (6.28x) | 0.184 (7.74x) | 0.251 (5.67x) | 1.709 (6.04x) | 1.657 (6.23x) | 1.989 (5.19x) |
| 16 | 0.154 (9.22x) | 0.152 (9.32x) | 0.139 (10.21x) | 1.724 (5.99x) | 1.722 (5.99x) | 1.406 (7.34x) |
| 32 | 0.150 (9.50x) | 0.151 (9.42x) | 0.110 (12.88x) | 2.036 (5.07x) | 1.966 (5.25x) | 1.340 (7.70x) |
| 64 | 0.172 (8.26x) | 0.174 (8.17x) | 0.101 (14.07x) | 2.156 (4.79x) | 2.150 (4.80x) | 1.244 (8.30x) |

: Job 44127, fortran, commit 867d3a3, 100 steps. Median time in seconds of 3 repetitions (speedup over serial in the same job: 1.421 s at $256^3$, 10.321 s at $512^3$). Blocked: BY = 4 at $256^3$, BY = 8 at $512^3$ (64 y-blocks). 64 threads = two per physical core.
