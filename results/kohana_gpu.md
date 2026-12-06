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

## Against the CPU (CPU runs on julia, same EPYC 9745 model as haskell)

| Size | Serial median (s) | Best CPU run | v2 vs serial | v2 vs best CPU | v1 vs serial |
|---|---|---|---|---|---|
| 128^3 | 0.188 [serial job ID] | OpenMP spread, 64 threads, 25.2x, so about 0.00746 s (job 32321) | 26.8x | 1.06x | 0.74x |
| 256^3 | 1.593 [serial job ID] | OpenMP spread, 16 threads, 4.66x, so about 0.342 s (job 32290) | 26.4x | 5.67x | 0.78x |
| 512^3 | 12.307 [serial job ID] | OpenMP spread, 8 threads, 3.55x, so about 3.47 s (job 32322) | 26.6x | 7.49x | 0.75x |

The best-CPU times are derived from the serial median and the speedup in the brief; they should be checked against the medians in results/csv/results.csv.

## Effective bandwidth = MLUPS x 16 B

| Run | MLUPS | GB/s | vs CPU STREAM 89.5 GB/s (job 32293) | vs datasheet 960 GB/s |
|---|---|---|---|---|
| v2, 256^3, 100 steps (42286) | 27,167 | 434.7 | 4.9x | 45% |
| v2, 512^3, 100 steps (42286) | 28,669 | 458.7 | 5.1x | 48% |
| v2, 256^3, 1000 steps (42286) | 44,355 | 709.7 | 7.9x | 74% |
| v1, 256^3, 100 steps (42286) | 807 | 12.9 | 0.14x | 1.3% |
| best CPU, 256^3 (32290, derived) | about 4,794 | about 76.7 | 0.86x | - |

Datasheet: NVIDIA RTX 6000 Ada Generation, memory bandwidth 960 GB/s, 48 GB GDDR6, 384-bit. The NVIDIA product page https://www.nvidia.com/en-us/design-visualization/rtx-6000/ links the datasheet at https://resources.nvidia.com/en-us-briefcase-for-datasheets/proviz-print-rtx6000-1 ; the figure was read from a copy of that datasheet at https://www.comsol.com/sc/su/8/1/9/8/1/NVIDIA-rtx6000-datasheet.pdf (accessed 6 Dec 2026).

## Profile: nsys, 256^3, 100 steps (job 42286, results/profiling/*_stats.txt)

| Version | Kernel time | Host to device | Device to host | Share of GPU time in transfers |
|---|---|---|---|---|
| v1 | 27.4 ms (100 x 274 us) | 1,197 ms (200 x 134 MB = 26.8 GB, about 22.4 GB/s) | 756 ms (100 x 134 MB = 13.4 GB, about 17.8 GB/s) | 98.6% |
| v2 | 32.7 ms (100 x 327 us) | 12.2 ms (2 x 134 MB) | 14.2 ms (2 x 134 MB) | 44.7% |

## Findings

- We measured that v1 is slower than serial on the CPU at every size (0.74x to 0.78x). The profile shows why: 98.6% of the GPU time is PCIe transfer and the kernels take only 27 ms of about 2 s. Data movement, not computation, decides.
- v2 keeps the field on the GPU: about 26.5x faster than serial at all three sizes, 5.7x faster than the best CPU run at 256^3 and 7.5x at 512^3. At 128^3 it is only 1.06x faster than the best CPU run, most likely because the 128^3 field fits in the CPUs' L3 cache (job 32321).
- With 1000 steps instead of 100, v2 rises from 27,167 to 44,355 MLUPS: the one-time copy (26 ms in the profile) is spread over more steps. Our own fit from the 100- and 1000-step times gives about 26 ms one-time cost and about 0.34 ms per step, consistent with the profile. v1 stays at about 816 MLUPS, because it pays the copies on every step.
- Kernel-only bandwidth from the profile is about 958 GB/s (v1, 274 us per step) and 802 GB/s (v2, 327 us), close to the datasheet's 960 GB/s. The 16 B per cell model assumes ideal caching, so part of the traffic is most likely served from the GPU's cache; we do not claim more than that. Why the v2 kernels are slower than the v1 kernels (327 against 274 us median) is not explained by our data.
- acc_init: in the 64^3 validation run, v2 dropped from 0.134 s (job 41685) to 0.0027 s (job 42286). These are validation timings, and -gpu=cc89 changed at the same time, so this is qualitative only.

## Open points

- [serial job ID]: add the job IDs of the serial medians (0.188 / 1.593 / 12.307 s).
- Check the derived best-CPU times against results/csv/results.csv.
- Confirm the 960 GB/s figure in NVIDIA's own datasheet PDF (link above).

## Note on the CPU comparison (brief update, Fri 4 Dec)

The STREAM figure of 89.5 GB/s (job 32293, julia) was measured in a different job from the runs it bounds. On a clean fortran node, OpenMP alone reached 186 GB/s effective (job 42272), with a plateau of about 10x instead of 4.66x. The "best CPU" column above uses the julia runs of 18 Nov (jobs 32290, 32321, 32322), so the GPU-vs-best-CPU factors (1.06x, 5.67x, 7.49x) are upper estimates. They will be updated against the final baseline (STREAM measured in the same job, per node) after the freeze. The GPU numbers themselves (job 42286) do not depend on this.
