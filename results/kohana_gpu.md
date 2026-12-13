# K3: OpenACC GPU results (Kohana)

GPU: NVIDIA RTX 6000 Ada Generation, 49140 MiB (node haskell). nvc 25.7-0, flags -O3 -acc -gpu=cc89 -Minfo=accel, acc_init() before the timer.
Job 42286 (commit 6ca9e12): build, then validation (v1 and v2 PASS against serial at 64^3 x 200 steps, max abs diff 2.132e-14, tolerance 1e-10), then 3 repetitions per point. All values are medians of 3.
v1 = openacc-naive: copyin(in) + copy(out) every step, so 3 arrays of 134 MB cross PCIe per step. v2 = openacc: one data region around the time loop.

## Time and MLUPS, 100 steps (job 42286)

| Size | v1 time (s) | v1 MLUPS | v2 time (s) | v2 MLUPS | v1 time / v2 time |
|---|---|---|---|---|---|
| 128^3 | 0.2552 | 784 | 0.00702 | 28,488 | 36.3x |
| 256^3 | 2.0308 | 807 | 0.06032 | 27,167 | 33.7x |
| 512^3 | 16.4963 | 804 | 0.46269 | 28,669 | 35.7x |
| 256^3, 1000 steps | 20.0896 | 816 | 0.36945 | 44,355 | 54.4x |

## Against the CPU (measured medians, 100 steps)

GPU: v2 from job 42286. Serial: job 32288 (julia, 18 Nov). Best CPU run: the fastest CPU configuration in the final baseline at the freeze commit 3e68b90, measured per node (job 44118 on julia, job 44119 on fortran; OpenMP was the fastest CPU version at every size). All CPU nodes have the same CPU model (2 x AMD EPYC 9745).

| Size | v2 (s) | Serial (s), job 32288 | v2 vs serial | Best CPU julia (s), job 44118 | v2 vs best julia | Best CPU fortran (s), job 44119 | v2 vs best fortran |
|---|---|---|---|---|---|---|---|
| 128^3 | 0.00702 | 0.1880 | 26.8x | 0.01406 (OpenMP, 32 threads) | 2.00x | 0.00692 (OpenMP, 64 threads) | 0.99x |
| 256^3 | 0.06032 | 1.5926 | 26.4x | 0.57626 (OpenMP, 32 threads) | 9.55x | 0.14514 (OpenMP, 32 threads) | 2.41x |
| 512^3 | 0.46269 | 12.3071 | 26.6x | 6.12575 (OpenMP, 64 threads) | 13.24x | 1.51599 (OpenMP, 16 threads) | 3.28x |

The two nodes give very different CPU results in the same final baseline: fortran is about 4x faster than julia at 256^3 and 512^3. The fortran figures are the fairer comparison; the julia figures are most likely slowed by other jobs on the node (see the node-load lines in the log header of job 44118).

## Effective bandwidth = MLUPS x 16 B

| Run | MLUPS | GB/s | vs datasheet 960 GB/s |
|---|---|---|---|
| v2, 256^3, 100 steps (42286) | 27,167 | 434.7 | 45% |
| v2, 512^3, 100 steps (42286) | 28,669 | 458.7 | 48% |
| v2, 256^3, 1000 steps (42286) | 44,355 | 709.7 | 74% |
| v1, 256^3, 100 steps (42286) | 807 | 12.9 | 1.3% |
| best CPU, 256^3, fortran (44119) | 11,290 | 180.6 | - |

Datasheet: NVIDIA RTX 6000 Ada Generation, memory bandwidth 960 GB/s, 48 GB GDDR6, 384-bit. NVIDIA datasheet: https://resources.nvidia.com/en-us-briefcase-for-datasheets/proviz-print-rtx6000-1 (linked from https://www.nvidia.com/en-us/design-visualization/rtx-6000/).

## Profile: nsys, 256^3, 100 steps (job 42286, results/profiling/*_stats.txt)

| Version | Kernel time | Host to device | Device to host | Share of GPU time in transfers |
|---|---|---|---|---|
| v1 | 27.4 ms (100 x 274 us) | 1,197 ms (200 x 134 MB = 26.8 GB, about 22.4 GB/s) | 756 ms (100 x 134 MB = 13.4 GB, about 17.8 GB/s) | 98.6% |
| v2 | 32.7 ms (100 x 327 us) | 12.2 ms (2 x 134 MB) | 14.2 ms (2 x 134 MB) | 44.7% |

## Findings

- We measured that v1 is slower than serial on the CPU at every size (0.74x to 0.78x of serial, job 32288). The profile shows why: 98.6% of the GPU time is PCIe transfer and the kernels take only 27 ms of about 2 s. Data movement, not computation, decides.
- v2 keeps the field on the GPU: about 26.5x faster than serial (job 32288) at all three sizes. Against the best CPU run on fortran in the final baseline (job 44119) it is 2.41x faster at 256^3 and 3.28x at 512^3, and about equal at 128^3 (0.99x), most likely because the 128^3 field fits in the CPUs' L3 cache.
- With 1000 steps instead of 100, v2 rises from 27,167 to 44,355 MLUPS: the one-time copy (26 ms in the profile) is spread over more steps. Our own fit from the 100- and 1000-step times gives about 26 ms one-time cost and about 0.34 ms per step, consistent with the profile. v1 stays at about 816 MLUPS, because it pays the copies on every step.
- v2's effective bandwidth at 256^3 (434.7 GB/s) is 2.4x the best CPU run on fortran (180.6 GB/s, job 44119).
- Kernel-only bandwidth from the profile is about 958 GB/s (v1, 274 us per step) and 802 GB/s (v2, 327 us), close to the datasheet's 960 GB/s. The 16 B per cell model assumes ideal caching, so part of the traffic is most likely served from the GPU's cache; we do not claim more than that. Why the v2 kernels are slower than the v1 kernels (327 against 274 us median) is not explained by our data.
- acc_init: in the 64^3 validation run, v2 dropped from 0.134 s (job 41685) to 0.0027 s (job 42286). These are validation timings, and -gpu=cc89 changed at the same time, so this is qualitative only.

## Open points

- The GPU numbers come from job 42286 (commit 6ca9e12). The re-run from the freeze commit 3e68b90 (K-rerun) replaces them; any number that moves by more than about 10% gets an explanation.
