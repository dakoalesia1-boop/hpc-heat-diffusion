# Optimization results (Andres, N4)

## Final results at the frozen code (jobs 44127, 44128, commit 867d3a3)

These are the numbers the report uses; the tables further down are the development runs from 4 Dec and stay as history. Job 44127 ran on fortran with STREAM, serial and plain / `-march=native` / blocked OpenMP taking turns in one allocation (`slurm/run_compare_blocked.sh`, 64 y-blocks: BY=4 at 256^3, BY=8 at 512^3, `OMP_PROC_BIND=spread`, `OMP_PLACES=cores`). Median of 3 repetitions; full table in `docs/report/sections_andres.md` (B.4).

- Serial in the same job: 256^3 = 1.421 s, 512^3 = 10.321 s. STREAM: 238.0 GB/s Copy, 191.9 GB/s Triad (32 threads).
- 256^3: best plain 0.150 s (32 threads, 9.50x) -> best blocked 0.101 s (64 threads, 14.07x): 32.5% less time (1.48x).
- 512^3: best plain 1.709 s (8 threads, 6.04x) -> best blocked 1.244 s (64 threads, 8.30x): 27.2% less time (1.37x).
- -march=native at 1 thread: 1.21x at 256^3 (1.497 -> 1.241 s), 1.17x at 512^3 (10.664 -> 9.092 s); at most 3.5% apart from plain from 16 threads on.
- Blocked 256^3 at 64 threads: 16,231 MLUPS (as logged), i.e. about 260 GB/s at 16 B/update, above STREAM Copy in the same job, so part of the data comes from cache (not measured).
- Profiling (job 44128, julia): gprof 94.94% of the time in heat_step_planes (256^3, 100 steps). Cachegrind 256^3, 32 MB LL: 27.1M (plain) vs 28.4M (blocked) LL misses, no gain. SIMULATION 512^3, 2 MiB LL, BY=8: read misses 166.8M -> 79.5M, LL misses 250.3M -> 163.2M.

## Development runs (4 Dec, before the freeze)

### Headline results (development; jobs 42272-42277, serial 42285, fortran)

- 256^3 at 16 threads: 0.141 s -> 0.117 s blocked BY=16 (1.21x) (jobs 42272, 42274).
- 512^3: best plain 1.580 s (16 threads, 42275) -> best blocked 1.173 s (32 threads, 42277): 1.35x.
- -march=native vs plain OpenMP at 1 thread: 1.21x at 256^3 (1.491 -> 1.229 s, 42272/42273), 1.23x at 512^3 (10.904 -> 8.885 s, 42275/42276); about no gain at 16 threads (0.141 vs 0.138 s).
- Cache: the 1-thread 256^3 cachegrind run (32 MiB LL, job 42279) shows no reduction, most likely because the planes already fit; a SIMULATION at 512^3 with a 2 MiB LL (one core's share of the L3) is in profile.sh.

All runs: node fortran, BIND=spread, --cpus-per-task=64, same allowed cpus (0,13-43,256,269-299), back to back on 4 Dec.
Commit(s): 3f714b9, 840e618. Serial reference: job 42285 on the same node (median of 3).
Median of 3 repetitions. Effective bandwidth = MLUPS x 16 B per update (8 B read + 8 B write, ideal caching): a lower bound of the real memory traffic.

| Size | Version | Threads | Median time (s) | Speedup vs serial | MLUPS | Eff. bandwidth (GB/s) | Job |
|---|---|---|---|---|---|---|---|
| 256^3 | openmp | 1 | 1.491 | 0.93 | 1099 | 17.6 | 42272 |
| 256^3 | openmp | 2 | 0.772 | 1.80 | 2124 | 34.0 | 42272 |
| 256^3 | openmp | 4 | 0.406 | 3.42 | 4040 | 64.6 | 42272 |
| 256^3 | openmp | 8 | 0.217 | 6.40 | 7554 | 120.9 | 42272 |
| 256^3 | openmp | 16 | 0.141 | 9.82 | 11595 | 185.5 | 42272 |
| 256^3 | openmp | 32 | 0.145 | 9.56 | 11290 | 180.6 | 42272 |
| 256^3 | openmp | 64 | 0.163 | 8.54 | 10083 | 161.3 | 42272 |
| 256^3 | openmp -march=native | 1 | 1.229 | 1.13 | 1333 | 21.3 | 42273 |
| 256^3 | openmp -march=native | 2 | 0.640 | 2.17 | 2562 | 41.0 | 42273 |
| 256^3 | openmp -march=native | 4 | 0.318 | 4.37 | 5157 | 82.5 | 42273 |
| 256^3 | openmp -march=native | 8 | 0.170 | 8.18 | 9664 | 154.6 | 42273 |
| 256^3 | openmp -march=native | 16 | 0.138 | 10.07 | 11888 | 190.2 | 42273 |
| 256^3 | openmp -march=native | 32 | 0.140 | 9.91 | 11698 | 187.2 | 42273 |
| 256^3 | openmp -march=native | 64 | 0.163 | 8.51 | 10052 | 160.8 | 42273 |
| 256^3 | openmp-blocked BY=16 | 1 | 1.521 | 0.91 | 1077 | 17.2 | 42274 |
| 256^3 | openmp-blocked BY=16 | 2 | 0.784 | 1.77 | 2090 | 33.4 | 42274 |
| 256^3 | openmp-blocked BY=16 | 4 | 0.396 | 3.51 | 4141 | 66.3 | 42274 |
| 256^3 | openmp-blocked BY=16 | 8 | 0.204 | 6.82 | 8047 | 128.8 | 42274 |
| 256^3 | openmp-blocked BY=16 | 16 | 0.117 | 11.82 | 13952 | 223.2 | 42274 |
| 256^3 | openmp-blocked BY=16 | 32 | 0.224 | 6.19 | 7310 | 117.0 | 42274 |
| 256^3 | openmp-blocked BY=16 | 64 | 0.225 | 6.16 | 7271 | 116.3 | 42274 |
| 512^3 | openmp | 1 | 10.904 | 1.00 | 1217 | 19.5 | 42275 |
| 512^3 | openmp | 2 | 5.955 | 1.84 | 2228 | 35.6 | 42275 |
| 512^3 | openmp | 4 | 2.933 | 3.73 | 4522 | 72.4 | 42275 |
| 512^3 | openmp | 8 | 1.586 | 6.90 | 8365 | 133.8 | 42275 |
| 512^3 | openmp | 16 | 1.580 | 6.92 | 8397 | 134.4 | 42275 |
| 512^3 | openmp | 32 | 1.915 | 5.71 | 6926 | 110.8 | 42275 |
| 512^3 | openmp | 64 | 2.054 | 5.33 | 6460 | 103.4 | 42275 |
| 512^3 | openmp -march=native | 1 | 8.885 | 1.23 | 1493 | 23.9 | 42276 |
| 512^3 | openmp -march=native | 2 | 4.897 | 2.23 | 2709 | 43.3 | 42276 |
| 512^3 | openmp -march=native | 4 | 2.436 | 4.49 | 5446 | 87.1 | 42276 |
| 512^3 | openmp -march=native | 8 | 1.451 | 7.54 | 9142 | 146.3 | 42276 |
| 512^3 | openmp -march=native | 16 | 1.590 | 6.88 | 8342 | 133.5 | 42276 |
| 512^3 | openmp -march=native | 32 | 1.855 | 5.90 | 7153 | 114.4 | 42276 |
| 512^3 | openmp -march=native | 64 | 2.087 | 5.24 | 6355 | 101.7 | 42276 |
| 512^3 | openmp-blocked BY=16 | 1 | 12.100 | 0.90 | 1096 | 17.5 | 42277 |
| 512^3 | openmp-blocked BY=16 | 2 | 6.445 | 1.70 | 2058 | 32.9 | 42277 |
| 512^3 | openmp-blocked BY=16 | 4 | 3.324 | 3.29 | 3991 | 63.9 | 42277 |
| 512^3 | openmp-blocked BY=16 | 8 | 1.793 | 6.10 | 7398 | 118.4 | 42277 |
| 512^3 | openmp-blocked BY=16 | 16 | 1.262 | 8.67 | 10512 | 168.2 | 42277 |
| 512^3 | openmp-blocked BY=16 | 32 | 1.173 | 9.32 | 11306 | 180.9 | 42277 |
| 512^3 | openmp-blocked BY=16 | 64 | 2.170 | 5.04 | 6114 | 97.8 | 42277 |

Serial medians (job 42285): 128^3 = 0.151 s, 256^3 = 1.388 s, 512^3 = 10.936 s

## Cachegrind (job 42279, 1 thread, 256^3, 5 steps, simulated LL 32 MB)

- cachegrind: 256^3, 5 steps, last-level cache 32 MB: LL misses 27,104,261
- cachegrind: openmp (no blocking), 1 thread, 256^3, 5 steps, last-level cache 32 MB: LL misses 27,105,261
- cachegrind: openmp-blocked BY=16, 1 thread, 256^3, 5 steps, last-level cache 32 MB: LL misses 28,372,153
