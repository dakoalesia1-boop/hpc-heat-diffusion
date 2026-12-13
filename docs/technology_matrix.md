# Technology matrix

<!-- One table for the whole team (brief section 3, Blackboard "Technology comparison").
     Each owner fills in their own row(s) after their PR is merged:
     Kohana: OpenACC + Nsight/NV_ACC_TIME · Jose Miguel: MPI multi-node · Alejandro: PETSc.
     Every observation gets its job ID. -->

| Technology | Tested | Used in final application | Main observation | Evidence (jobs) |
| --- | --- | --- | --- | --- |
| Slurm (`sbatch`, one script per experiment) | Yes | Yes | Every result comes from a batch job with a logged commit. The QoS limit of 64 Slurm CPUs per user (32 physical cores with hyperthreads; confirmed by the instructor, 7 Dec) blocked whole-node jobs. | all logs; 41135 |
| OpenMP | Yes | Yes | 4.66× at 16 threads (`spread`) on julia in November; 9.8× at 16 threads on fortran in a later job (0.141 s against serial 1.388 s). `spread` beats `close` up to 16 threads; no gain beyond 16. Final numbers from the same-job baseline after the freeze. Extended-step development experiment at 128³ and 1,000 steps achieved 26.31× speedup at 64 threads relative to its one-thread OpenMP baseline; only 2.07% execution-time reduction from 32 to 64 threads. | 32289, 32290, 42272, 42285, 41136 |
| MPI, single node | Yes | Yes | 4.38× at 16 ranks; beyond that comm + wait (slowest rank) dominates (59% → 94% of the total time). Ranks are not pinned (`--bind-to none`). | 32291 |
| MPI, multi-node (`srun`, fortran + julia) | Yes | Yes | One two-node allocation, every case an `srun` step. At 16 ranks, two nodes against one are within run-to-run variation (strong 0.655 vs 0.712 s, weak 1.151 vs 1.291 s, medians). Comm + wait (slowest rank) 71–88%. Between nodes only TCP is available. | 44313, 44314, 42003 |
| `srun` as MPI launcher | Yes | Yes | Starts MPI across nodes through Slurm's PMIx plugin. Intermittent segmentation faults inside UCX on multi-node runs: 1 of 5 runs per two-node case on fortran + julia, all runs with haskell at 12 or more ranks. Single-node runs never crashed. Reported to the administrators. | 41329, 44313, 41359, 41363 |
| `mpirun` with a hostfile over ssh | Yes | No | Fails between nodes ("no route found"). | 41287 |
| Three-node MPI (includes haskell) | Yes | No | Crashed inside UCX at 12, 24 and 48 ranks; only 3 and 6 ranks completed. | 41359 |
| InfiniBand / RDMA between nodes | Yes (diagnosed) | No | Not available: fortran and julia expose only TCP and shared-memory transports; only haskell has RDMA devices (irdma0–3). | 42003 |
| PETSc (DMDA) | Yes | TODO Alejandro | TODO | 41141 |
| OpenACC (GPU) | Yes | Yes (`heat_acc`, data-region version) | v2 (one data region around the time loop) is 33.7× faster than v1 (copy every step) and 26.6× faster than serial at 256³; against the best CPU run on fortran in the final baseline it is 2.42× faster at 256³, 3.29× at 512³ and about equal at 128³. v1 is slower than serial: 98.6% of its GPU time is PCIe transfer. Both versions match serial (max diff 2.1e-14). | 45105, 32288, 44119 |
| CUDA | No | No | We chose OpenACC: the same C code, which keeps the CPU–GPU comparison fair. | — |
| Hybrid MPI + OpenMP | No | No | Replaced by the PETSc library version after the 24 Nov feedback. | — |
| gprof | Yes | Profiling | 93.9% of serial time in the stencil loop. | 32297 |
| Valgrind cachegrind | Yes | Profiling | 20.9% of writes miss the last-level cache (simulation): output goes to main memory, most likely with write-allocate, so about 24 B per update rather than 16 B. | 32297 |
| STREAM | Yes | Reference | Julia, separate job: 89.5 GB/s Triad, 121.4 GB/s Copy. Not a ceiling for runs in other jobs: a fortran OpenMP run reached an effective 186 GB/s (16 B per update). The final limit is measured in the same job as the runs (`slurm/run_baseline_job.sh`, `make stream`). | 32293, 42272 |
| Cache blocking (`heat_omp_blocked`, `BY` rows per block) | Yes | Yes (optimised version) | 1.21× faster than plain OpenMP at 256³ (0.141 → 0.117 s, 16 threads) and 1.35× at 512³ (best plain 1.580 s → best blocked 1.173 s). Rows with fewer blocks than threads are re-measured. | 42272–42277 |
| `-march=native` | Yes | No | 1.21× at 256³ and 1.23× at 512³ on 1 thread, but about no gain at 16 threads (0.141 vs 0.138 s), where memory bandwidth limits. | 42272–42277 |
| perf / PAPI | Tried | No | Blocked on SciTech (`perf_event_paranoid = 4`): unsuccessful attempt. | — |
| Nsight Systems / `NV_ACC_TIME` | Nsight Systems: Yes (`nsys` from `nvhpc/25.7`); `NV_ACC_TIME`: not needed | Profiling (GPU) | Separates kernel time from transfer time: v1 spends 1,962.5 ms in PCIe copies against 27.3 ms of kernels at 256³ (98.6% transfer); v2 makes 4 copies (25.9 ms) against 32.7 ms of kernels. | 45105 (`results/profiling/*_stats.txt`) |
