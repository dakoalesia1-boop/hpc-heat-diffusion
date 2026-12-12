# Report sections: Kohana Rakipi (OpenACC GPU)

All GPU numbers come from job 45105 (freeze commit 3e68b90, node haskell, NVIDIA RTX 6000 Ada Generation), medians of 3 repetitions. CPU comparisons use serial job 32288 and the final baseline at the freeze commit (job 44119, fortran).

## For section 2 (HPC implementation): OpenACC

The GPU version (`src/heat_acc.c`) is the serial code with OpenACC directives: the same 7-point stencil, formula, neighbour order and data layout, and the same command line and `RESULT` line, so the CPU–GPU comparison is fair. It is compiled with NVIDIA nvc 25.7-0 (`-O3 -acc -gpu=cc89 -Minfo=accel`, module `nvhpc/25.7`) inside the Slurm job on haskell, whose NVIDIA RTX 6000 Ada Generation (49,140 MiB) is used for every GPU result (job 45105). The `acc` Makefile target is kept out of `make all`, because the CPU jobs load `foss/2023b`, not `nvhpc`.

One source file builds two versions. In v1 (`openacc-naive`, built with `-DACC_NAIVE`), the stencil loop is a `parallel loop collapse(3)` with `copyin(in)` and `copy(out)`, so three arrays of 134 MB cross the PCIe bus on every time step. We use `copy` instead of `copyout` for `out` because only interior cells are written, so the zero boundary has to come from the host. In v2 (`openacc`), one `acc data copy(a, b)` region surrounds the whole time loop and the loop uses `present(in, out)`, so the field stays on the GPU and crosses the bus only at the start and the end. `acc_init()` is called before the timer starts, so GPU start-up is not timed, and `acc wait` runs before the timer stops.

Both versions match serial at 64³ with 200 steps: maximum absolute difference 2.1 × 10⁻¹⁴, within the 10⁻¹⁰ tolerance (job 45105). The difference is not zero as on the CPU, most likely because the GPU uses fused multiply-add.

## For sections 4 and 5: final GPU results (replace the job 42286 numbers)

| Grid | v1 naive (s) | v2 data region (s) | v1 / v2 | v2 vs serial (job 32288) | v2 vs best CPU, fortran (job 44119) |
|---|---:|---:|---:|---:|---:|
| 128³ | 0.2531 | 0.00696 | 36.4× | 27.0× | 0.99× |
| 256³ | 2.0181 | 0.05989 | 33.7× | 26.6× | 2.42× |
| 512³ | 16.4022 | 0.46122 | 35.6× | 26.7× | 3.29× |

: Median times, 100 steps, 3 repetitions (job 45105). Best CPU run at the freeze commit on fortran: OpenMP, 0.00692 s at 128³ (64 threads), 0.14514 s at 256³ (32 threads), 1.51599 s at 512³ (16 threads) (job 44119).

- **v1 is slower than serial** at every size (0.74× to 0.79× of serial, job 32288). Nsight Systems shows why: at 256³ with 100 steps, v1 spends 1,962.5 ms in PCIe copies (200 host-to-device copies, 1,181.6 ms, about 22.7 GB/s; 100 device-to-host copies, 781.0 ms, about 17.2 GB/s; 134 MB each) against 27.3 ms of kernels, so 98.6% of its GPU time is data transfer (job 45105).
- **v2** makes only 4 copies (25.9 ms) against 32.7 ms of kernels (44.2% transfer at 100 steps). With 1,000 steps it reaches 44,293 MLUPS against 27,363 MLUPS at 100 steps, because the one-time copy is spread over more steps; from the two step counts we estimate about 25 ms of one-time cost and 0.34 ms per step, consistent with the profile (job 45105). v1 stays at about 819 MLUPS at 1,000 steps.
- **Effective bandwidth** (MLUPS × 16 B): v2 reaches 437.8 GB/s at 256³ with 100 steps and 708.7 GB/s with 1,000 steps, 46% and 74% of the 960 GB/s in NVIDIA's datasheet (https://resources.nvidia.com/en-us-briefcase-for-datasheets/proviz-print-rtx6000-1), against 180.6 GB/s for the best CPU run on fortran (job 44119). At 128³ the best CPU run is as fast as the GPU, most likely because the 2 × 16 MiB field fits in the CPUs' L3 cache.
- **Lesson:** on the GPU, data movement, not computation, decides performance.

## Technology matrix rows

| OpenACC (GPU) | Yes | Yes (`heat_acc`, data-region version) | v2 (one data region around the time loop) is 33.7× faster than v1 (copy every step) and 26.6× faster than serial at 256³; against the best CPU run on fortran in the final baseline it is 2.42× faster at 256³, 3.29× at 512³ and about equal at 128³. v1 is slower than serial: 98.6% of its GPU time is PCIe transfer. Both versions match serial (max diff 2.1e-14). | 45105, 32288, 44119 |
| Nsight Systems / `NV_ACC_TIME` | Nsight Systems: Yes (`nsys` from `nvhpc/25.7`); `NV_ACC_TIME`: not needed | Profiling (GPU) | Separates kernel time from transfer time: v1 spends 1,962.5 ms in PCIe copies against 27.3 ms of kernels at 256³ (98.6% transfer); v2 makes 4 copies (25.9 ms) against 32.7 ms of kernels. | 45105 (`results/profiling/*_stats.txt`) |

## For appendix A.3: Kohana Rakipi

Kohana Rakipi built and measured the GPU version: environment setup and validation (job 41138); a check of the GPU compilers and profiler on julia and haskell (jobs 41671, 41685); the OpenACC code with a naive version (v1) and a data-region version (v2) from one source file, the `acc` Makefile target and `slurm/run_gpu.sh` (PR #13); the choice of `copy(out)` over `copyout(out)` in v1, because the zero boundary must come from the host; `acc_init()` before the timer and `-gpu=cc89` for the RTX 6000 Ada, with the first validation log (PR #16); the measurement and profiling script `slurm/run_gpu_measure.sh`, the measurements at three grid sizes and with 1,000 steps, the Nsight Systems profiles and the results table `results/kohana_gpu.md` (PR #24, job 42286; corrections in PR #41). The final numbers come from the re-run at the freeze commit (job 45105, PR #42); all its medians are within 1% of job 42286.
