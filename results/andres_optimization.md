# Optimization results (Andres, N4)

All runs: node fortran, BIND=spread, --cpus-per-task=64, same allowed cpus (0,13-43,256,269-299), back to back on 4 Dec.
Commit(s): 3f714b9, 840e618. Serial reference: job 42285 on the same node (median of 3).
Median of 3 repetitions. Effective bandwidth = MLUPS x 16 B.
STREAM 89.5 GB/s is the Triad result from julia, job 32293 (18 Nov); % of STREAM is only indicative until STREAM is re-run on a clean node.

| Size | Version | Threads | Median time (s) | Speedup vs serial | MLUPS | Eff. bandwidth (GB/s) | % of STREAM 89.5 | Job |
|---|---|---|---|---|---|---|---|---|
| 256^3 | openmp | 1 | 1.491 | 0.93 | 1099 | 17.6 | 20% | 42272 |
| 256^3 | openmp | 2 | 0.772 | 1.80 | 2124 | 34.0 | 38% | 42272 |
| 256^3 | openmp | 4 | 0.406 | 3.42 | 4040 | 64.6 | 72% | 42272 |
| 256^3 | openmp | 8 | 0.217 | 6.40 | 7554 | 120.9 | 135% | 42272 |
| 256^3 | openmp | 16 | 0.141 | 9.82 | 11595 | 185.5 | 207% | 42272 |
| 256^3 | openmp | 32 | 0.145 | 9.56 | 11290 | 180.6 | 202% | 42272 |
| 256^3 | openmp | 64 | 0.163 | 8.54 | 10083 | 161.3 | 180% | 42272 |
| 256^3 | openmp -march=native | 1 | 1.229 | 1.13 | 1333 | 21.3 | 24% | 42273 |
| 256^3 | openmp -march=native | 2 | 0.640 | 2.17 | 2562 | 41.0 | 46% | 42273 |
| 256^3 | openmp -march=native | 4 | 0.318 | 4.37 | 5157 | 82.5 | 92% | 42273 |
| 256^3 | openmp -march=native | 8 | 0.170 | 8.18 | 9664 | 154.6 | 173% | 42273 |
| 256^3 | openmp -march=native | 16 | 0.138 | 10.07 | 11888 | 190.2 | 213% | 42273 |
| 256^3 | openmp -march=native | 32 | 0.140 | 9.91 | 11698 | 187.2 | 209% | 42273 |
| 256^3 | openmp -march=native | 64 | 0.163 | 8.51 | 10052 | 160.8 | 180% | 42273 |
| 256^3 | openmp-blocked BY=16 | 1 | 1.521 | 0.91 | 1077 | 17.2 | 19% | 42274 |
| 256^3 | openmp-blocked BY=16 | 2 | 0.784 | 1.77 | 2090 | 33.4 | 37% | 42274 |
| 256^3 | openmp-blocked BY=16 | 4 | 0.396 | 3.51 | 4141 | 66.3 | 74% | 42274 |
| 256^3 | openmp-blocked BY=16 | 8 | 0.204 | 6.82 | 8047 | 128.8 | 144% | 42274 |
| 256^3 | openmp-blocked BY=16 | 16 | 0.117 | 11.82 | 13952 | 223.2 | 249% | 42274 |
| 256^3 | openmp-blocked BY=16 | 32 | 0.224 | 6.19 | 7310 | 117.0 | 131% | 42274 |
| 256^3 | openmp-blocked BY=16 | 64 | 0.225 | 6.16 | 7271 | 116.3 | 130% | 42274 |
| 512^3 | openmp | 1 | 10.904 | 1.00 | 1217 | 19.5 | 22% | 42275 |
| 512^3 | openmp | 2 | 5.955 | 1.84 | 2228 | 35.6 | 40% | 42275 |
| 512^3 | openmp | 4 | 2.933 | 3.73 | 4522 | 72.4 | 81% | 42275 |
| 512^3 | openmp | 8 | 1.586 | 6.90 | 8365 | 133.8 | 150% | 42275 |
| 512^3 | openmp | 16 | 1.580 | 6.92 | 8397 | 134.4 | 150% | 42275 |
| 512^3 | openmp | 32 | 1.915 | 5.71 | 6926 | 110.8 | 124% | 42275 |
| 512^3 | openmp | 64 | 2.054 | 5.33 | 6460 | 103.4 | 115% | 42275 |
| 512^3 | openmp -march=native | 1 | 8.885 | 1.23 | 1493 | 23.9 | 27% | 42276 |
| 512^3 | openmp -march=native | 2 | 4.897 | 2.23 | 2709 | 43.3 | 48% | 42276 |
| 512^3 | openmp -march=native | 4 | 2.436 | 4.49 | 5446 | 87.1 | 97% | 42276 |
| 512^3 | openmp -march=native | 8 | 1.451 | 7.54 | 9142 | 146.3 | 163% | 42276 |
| 512^3 | openmp -march=native | 16 | 1.590 | 6.88 | 8342 | 133.5 | 149% | 42276 |
| 512^3 | openmp -march=native | 32 | 1.855 | 5.90 | 7153 | 114.4 | 128% | 42276 |
| 512^3 | openmp -march=native | 64 | 2.087 | 5.24 | 6355 | 101.7 | 114% | 42276 |
| 512^3 | openmp-blocked BY=16 | 1 | 12.100 | 0.90 | 1096 | 17.5 | 20% | 42277 |
| 512^3 | openmp-blocked BY=16 | 2 | 6.445 | 1.70 | 2058 | 32.9 | 37% | 42277 |
| 512^3 | openmp-blocked BY=16 | 4 | 3.324 | 3.29 | 3991 | 63.9 | 71% | 42277 |
| 512^3 | openmp-blocked BY=16 | 8 | 1.793 | 6.10 | 7398 | 118.4 | 132% | 42277 |
| 512^3 | openmp-blocked BY=16 | 16 | 1.262 | 8.67 | 10512 | 168.2 | 188% | 42277 |
| 512^3 | openmp-blocked BY=16 | 32 | 1.173 | 9.32 | 11306 | 180.9 | 202% | 42277 |
| 512^3 | openmp-blocked BY=16 | 64 | 2.170 | 5.04 | 6114 | 97.8 | 109% | 42277 |

Serial medians (job 42285): 128^3 = 0.151 s, 256^3 = 1.388 s, 512^3 = 10.936 s

## Cachegrind (job 42279, 1 thread, 256^3, 5 steps, simulated LL 32 MB)

- cachegrind: 256^3, 5 steps, last-level cache 32 MB: LL misses 27,104,261
- cachegrind: openmp (no blocking), 1 thread, 256^3, 5 steps, last-level cache 32 MB: LL misses 27,105,261
- cachegrind: openmp-blocked BY=16, 1 thread, 256^3, 5 steps, last-level cache 32 MB: LL misses 28,372,153
