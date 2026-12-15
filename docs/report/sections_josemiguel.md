# Jose Miguel Reyes Alegria: report text

Three blocks for `final_report.md`. All numbers from job 44313 (frozen commit 867d3a3)
unless another job ID is given. Times are medians of the valid runs.

---

## [Replaces the body section "Multi-node MPI scaling"]

## Multi-node MPI scaling

All multi-node results come from one two-node
allocation on fortran and julia at the frozen
commit 867d3a3 (job 44313; correctness: job
44314). Every case ran as an `srun` step with
five repetitions; at 16 ranks, both cases use
8 physical cores.

| Nodes | Ranks | Strong (s) | Weak (s) |
|---:|---:|---:|---:|
| 1 | 1 | 2.889 | 0.331 |
| 1 | 16 | 0.712 | 1.291 |
| 2 | 16 | 0.655 | 1.151 |
| 2 | 32 | 0.527 | 1.444 |

: Median execution times, job 44313. Strong
scaling uses $256^3$ cells, weak scaling 32 planes
per rank; 100 steps.

At 16 ranks, two nodes were 8% (strong) and 11%
(weak) faster than one, but the ranges overlap
(Appendix B.5): the difference is within
run-to-run variation, and a larger weak-scaling
gain seen earlier (job 42570) was not reproduced.
Strong-scaling speedup over one rank was 4.1x on
one node and 4.4x and 5.5x on two nodes at 16 and
32 ranks (efficiency 25%, 28%, 17%).
Communication plus waiting of the slowest rank
took 71--88% of the run time; it most likely
includes load imbalance on the shared nodes,
where other users held about 118 CPUs on fortran
at job start. Between nodes, MPI can only use TCP
(job 42003).

Under `srun`, one run per two-node case crashed
inside UCX on julia (job 44313), as did all runs
with haskell at 12 or more ranks (jobs 41359,
41363). After our final runs, the instructor and
cluster support traced these crashes to
UCX and suggested a workaround: Open MPI's ob1
messaging layer with the self, vader and tcp
transports (`OMPI_MCA_pml=ob1`,
`OMPI_MCA_btl=self,vader,tcp` before `srun`),
which ran 25 times without a crash in their test.
Our final runs did not use it, so we report the
four valid runs per two-node case and no
three-node results.

---

## [Replaces "A.4 Jose Miguel Reyes Alegria"]

## A.4 Jose Miguel Reyes Alegria {.unnumbered}

I was responsible for the multi-node MPI
experiments, the network diagnostics and the
EuroHPC scale-up plan. I re-ran the two-node
launch check with the current build and tested
`srun` as the MPI launcher (jobs 41287, 41329),
wrote `slurm/run_mpi_multinode.sh` for strong
scaling (jobs 41335, 41338) and added weak
scaling (jobs 42005, 42006). I ran the network
diagnostics on all three nodes (job 42003) and
documented the UCX crashes (jobs 41359, 41363,
44313). After review, I wrote
`slurm/run_j3fix.sh`, which runs all one- and
two-node cases as steps of one allocation with
per-case CPU records (jobs 42544, 42570), and
`scripts/plot_multinode.py`. I ran the frozen
re-run (job 44313, validated by job 44314) and
wrote `docs/eurohpc_plan.md`. Pull requests: #9,
#14, #23, #33, #40.

---

## [Replaces "B.5 Multi-node MPI measurements"]

## B.5 Multi-node MPI measurements {.unnumbered}

| Case | CPUs (physical cores) | Strong $256^3$ | Weak, 32 planes/rank |
|---|---|---|---|
| 1 node, 1 rank | fortran 51,307 (1) | 2.889 (1.58--2.94) | 0.331 (0.19--0.36) |
| 1 node, 16 ranks | fortran 51--58,307--314 (8) | 0.712 (0.57--1.38), 74% | 1.291 (1.14--1.59), 71% |
| 2 nodes, 16 ranks | fortran 51--54,307--310; julia 29--32,285--288 (4+4) | 0.655 (0.60--0.95), 78% | 1.151 (1.12--1.33), 73% |
| 2 nodes, 32 ranks | fortran 51--58,307--314; julia 29--36,285--292 (8+8) | 0.527 (0.38--1.08), 88% | 1.444 (1.32--5.14), 83% |
| 1 node, 16 ranks, ob1/vader | fortran 51--58,307--314 (8) | 0.703 (0.59--0.84), 77% | 1.280 (1.19--1.30), 69% |

: Job 44313, frozen commit 867d3a3. Median time in
seconds (min--max); percentage = communication
plus waiting of the slowest rank, median of the
per-run ratios. CPUs from a probe step of the same
shape. Two-node cases: four valid runs each; the
fifth crashed in UCX on julia (log lines 90, 256,
299, 472).

At 16 ranks, the one- and two-node cases use the
same number of physical cores (8, two ranks per
core through hyperthreading), not the same CPUs.
The one-rank reference varied widely (1.58--2.94
s), so the speedups in the main text are
indicative. Weak-scaling efficiency (T1/TP) was
26% on one node at 16 ranks and 29% and 23% on
two nodes at 16 and 32 ranks.

`srun` starts MPI across nodes through Slurm's
PMIx plugin (job 41329); `mpirun` with a hostfile
over ssh fails (job 41287). On one node, MPI
exchanges halos through shared memory, so the
ob1/vader case does not test the network; it made
no consistent difference (jobs 42544, 42570,
44313). Network diagnostics (job 42003): fortran
and julia expose only TCP and shared-memory UCX
transports and no InfiniBand devices; haskell
additionally exposes RDMA devices (irdma0--3).
