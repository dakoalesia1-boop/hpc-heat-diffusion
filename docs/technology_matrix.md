# Technology matrix

<!-- One table for the whole team (brief section 3, Blackboard "Technology comparison").
     Each owner fills in their own row(s) after their PR is merged:
     Kohana: OpenACC + Nsight/NV_ACC_TIME · Jose Miguel: MPI multi-node · Alejandro: PETSc.
     Every observation gets its job ID. -->

| Technology | Tested | Used in final application | Main observation | Evidence (jobs) |
| --- | --- | --- | --- | --- |
| Slurm (`sbatch`, one script per experiment) | Yes | Yes | Every result comes from a batch job with a logged commit. The QoS limit of 64 CPUs per user blocked whole-node jobs. | all logs; 41135 |
| OpenMP | Yes | Yes | 4.66× at 16 threads (`spread`), 86% of the STREAM ceiling. `spread` beats `close` up to 16 threads; no gain beyond 16. | 32289, 32290, 32293 |
| MPI, single node | Yes | Yes | 4.38× at 16 ranks; beyond that communication dominates (59% → 94% of run time). | 32291 |
| MPI, multi-node | Yes | TODO Jose Miguel | TODO | TODO |
| PETSc (DMDA) | Yes | TODO Alejandro | TODO | 41141 |
| OpenACC (GPU) | TODO Kohana | TODO | TODO | TODO |
| CUDA | No | No | We chose OpenACC: the same C code, which keeps the CPU–GPU comparison fair. | — |
| Hybrid MPI + OpenMP | No | No | Replaced by the PETSc library version after the 24 Nov feedback. | — |
| gprof | Yes | Profiling | 93.9% of serial time in the stencil loop. | 32297 |
| Valgrind cachegrind | Yes | Profiling | 20.9% of writes miss the last-level cache: output goes to main memory. | 32297 |
| STREAM | Yes | Reference | 89.5 GB/s Triad; sets the 5.44× ceiling at 256³. | 32293 |
| perf / PAPI | Tried | No | Blocked on SciTech (`perf_event_paranoid = 4`): unsuccessful attempt. | — |
| Nsight Systems / `NV_ACC_TIME` | TODO Kohana | TODO | TODO | TODO |
