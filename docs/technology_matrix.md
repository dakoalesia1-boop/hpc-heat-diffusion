# Technology matrix

<!-- One table for the whole team (brief section 3, Blackboard "Technology comparison").
     Each owner fills in their own row(s) after their PR is merged:
     Kohana: OpenACC + Nsight/NV_ACC_TIME · Jose Miguel: MPI multi-node · Alejandro: PETSc.
     Every observation gets its job ID. -->

| Technology | Tested | Used in final application | Main observation | Evidence (jobs) |
| --- | --- | --- | --- | --- |
| Slurm (`sbatch`, one script per experiment) | Yes | Yes | Every result comes from a batch job with a logged commit. The QoS limit of 64 Slurm CPUs per user (32 physical cores with hyperthreads; confirmed by the instructor, 7 Dec) blocked whole-node jobs. | all logs; 41135 |
| OpenMP | Yes | Yes | Final baseline on fortran (job 44119, same job as serial and STREAM): 9.41× at 16 threads with `spread` (0.145 s against serial 1.369 s), 76% of the bandwidth limit measured in the same job; `close` needs 32 threads for the same speed (9.43×). 64 threads (two per core) are slower (8.2–8.4×). Julia's run of the same job (44118) was slowed by other users' jobs and is not used. Extended-step development experiment at 128³ and 1,000 steps achieved 26.31× speedup at 64 threads relative to its one-thread OpenMP baseline; only 2.07% execution-time reduction from 32 to 64 threads. | 44119, 44118, 41136 |
| MPI, single node | Yes | Yes | Final baseline on fortran (job 44119): 2.79× at 8 ranks, 2.76× at 16, 6.50× at 32 (all three repetitions), 3.81× at 64; slower than OpenMP at every count. Comm + wait (slowest rank) 57% of the total time at 8 ranks and 78–93% from 16 to 64. Ranks are not pinned (`--bind-to none`), so their placement, which we did not record, most likely explains the jump at 32. | 44119 |
| MPI, multi-node (`srun`, fortran + julia) | Yes | Yes | One two-node allocation, every case an `srun` step. At 16 ranks, two nodes against one are within run-to-run variation (strong 0.655 vs 0.712 s, weak 1.151 vs 1.291 s, medians). Comm + wait (slowest rank) 71–88%. Between nodes only TCP is available. | 44313, 44314, 42003 |
| `srun` as MPI launcher | Yes | Yes | Starts MPI across nodes through Slurm's PMIx plugin. Intermittent segmentation faults inside UCX on multi-node runs: 1 of 5 runs per two-node case on fortran + julia, all runs with haskell at 12 or more ranks. Single-node runs never crashed. Reported to the administrators. | 41329, 44313, 41359, 41363 |
| `mpirun` with a hostfile over ssh | Yes | No | Fails between nodes ("no route found"). | 41287 |
| Three-node MPI (includes haskell) | Yes | No | Crashed inside UCX at 12, 24 and 48 ranks; only 3 and 6 ranks completed. | 41359 |
| InfiniBand / RDMA between nodes | Yes (diagnosed) | No | Not available: fortran and julia expose only TCP and shared-memory transports; only haskell has RDMA devices (irdma0–3). | 42003 |
| PETSc (DMDA) | Yes | TODO Alejandro | TODO | 41141 |
| OpenACC (GPU) | Yes | Yes (`heat_acc`, data-region version) | v2 (one data region around the time loop) is 33.7× faster than v1 (copy every step) and 26.6× faster than serial at 256³; against the best CPU run on fortran in the final baseline it is 2.42× faster at 256³, 3.29× at 512³ and about equal at 128³. v1 is slower than serial: 98.6% of its GPU time is PCIe transfer. Both versions match serial (max diff 2.1e-14). | 45105, 32288, 44119 |
| CUDA | No | No | We chose OpenACC: the same C code, which keeps the CPU–GPU comparison fair. | — |
| Hybrid MPI + OpenMP | No | No | Replaced by the PETSc library version after the 24 Nov feedback. | — |
| gprof | Yes | Profiling | 94.9% of serial time in the stencil loop, 3.7% in initialisation (256³, 100 steps). | 44128 |
| Valgrind cachegrind | Yes | Profiling | 20.9% of writes miss the last-level cache (simulation): output goes to main memory, most likely with write-allocate, so about 24 B per update rather than 16 B. | 44128 |
| STREAM | Yes | Reference | Measured in the same job as every final single-node run (`slurm/run_baseline_job.sh`, `make stream`): fortran 238.8 GB/s Copy, 213.7 GB/s Triad. At 16 B per update the limit at 256³ is 12.47× serial; OpenMP reaches 9.45× (76%). Julia reached only 120.1 GB/s Copy in job 44118 (node shared with other users). An earlier separate-job limit (job 32293) was not a ceiling for other jobs and is not used. | 44119, 44118, 32293 |
| Cache blocking (`heat_omp_blocked`, `BY` rows per block) | Yes | Yes (optimised version) | 1.21× faster than plain OpenMP at 256³ (0.141 → 0.117 s, 16 threads) and 1.35× at 512³ (best plain 1.580 s → best blocked 1.173 s). Rows with fewer blocks than threads are re-measured. | 42272–42277 |
| `-march=native` | Yes | No | 1.21× at 256³ and 1.23× at 512³ on 1 thread, but about no gain at 16 threads (0.141 vs 0.138 s), where memory bandwidth limits. | 42272–42277 |
| perf / PAPI | Tried | No | Blocked on SciTech (`perf_event_paranoid = 4`): unsuccessful attempt. | — |
| Nsight Systems / `NV_ACC_TIME` | Nsight Systems: Yes (`nsys` from `nvhpc/25.7`); `NV_ACC_TIME`: not needed | Profiling (GPU) | Separates kernel time from transfer time: v1 spends 1,962.5 ms in PCIe copies against 27.3 ms of kernels at 256³ (98.6% transfer); v2 makes 4 copies (25.9 ms) against 32.7 ms of kernels. | 45105 (`results/profiling/*_stats.txt`) |
