# L-node: Full-node scaling and extended-step experiment

## Experimental environment

- Date: 2026-12-01
- Node: julia
- Source commit: 69d1a85
- GCC: 13.2.0
- OpenMPI: 4.1.6
- OpenMP binding: OMP_PROC_BIND=spread
- OpenMP places: OMP_PLACES=cores
- Repetitions: 3 per configuration
- Statistic: median execution time

## OpenMP 128^3, 1000 steps

- SLURM job ID: 41136
- Job state: COMPLETED
- Exit code: 0:0
- Allocated logical CPUs: 64
- Total benchmark records: 21
- Raw log: [openmp_41136.log](logs/openmp_41136.log)
- Raw CSV: [alesia_openmp_128_1000.csv](csv/alesia_openmp_128_1000.csv)

Speedup is calculated relative to the median
single-thread execution time from the same job.
Parallel efficiency is speedup divided by thread count.

| Threads | Repetitions | Median time (s) | Speedup | Efficiency |
|--------:|------------:|----------------:|--------:|-----------:|
| 1       | 3           | 1.719539        | 1.00x   | 100.00%    |
| 2       | 3           | 0.778026        | 2.21x   | 110.51%    |
| 4       | 3           | 0.393117        | 4.37x   | 109.35%    |
| 8       | 3           | 0.200110        | 8.59x   | 107.41%    |
| 16      | 3           | 0.108747        | 15.81x  | 98.83%     |
| 32      | 3           | 0.066725        | 25.77x  | 80.53%     |
| 64      | 3           | 0.065345        | 26.31x  | 41.12%     |

## Findings

The previously observed superlinear speedup at 16 threads
does not persist in this 1000-step experiment. The measured
speedup is 15.8123x, corresponding to 98.83% parallel
efficiency and nearly ideal scaling.

Superlinear speedup remains observable at 2, 4 and 8 threads.
Performance improvement becomes smaller beyond 16 threads.
Increasing the thread count from 32 to 64 reduces median
execution time by approximately 2.07%.

The allowed logical CPU list was:

    75-80,86,99-123,331-336,342,355-379

This allocation is consistent with 32 physical cores and
two hardware threads per core, although the physical
mapping has not been independently verified.

Cache effects, memory bandwidth and simultaneous
multithreading are possible explanations for the observed
scaling behaviour, but these mechanisms were not directly
measured. The node was not requested exclusively.

## Full-node experiments: administrative restriction

The planned experiments were:

| Experiment | Requested CPUs | Status |
|------------|---------------:|--------|
| OpenMP 256^3 | 256 | Blocked by QoS |
| OpenMP 512^3 | 256 | Blocked by QoS |
| MPI 256^3 | 128 | Blocked by QoS |

The SciTech student QoS imposes a maximum allocation of
64 CPUs per user (MaxTRESPU: cpu=64).

OpenMP job 41135 requested 256 CPUs and remained pending
with QOSMaxCpuPerUserLimit reported by squeue --start.
The job was subsequently cancelled.

The remaining full-node experiments require an increased
CPU allowance or an explicitly agreed alternative
experimental configuration. No performance results are
reported for these unexecuted experiments.

## Validation

Gate 0 validation job 41133 completed successfully.
Both parallel implementations matched the serial reference,
with zero reported field differences.

Final validation message: ALL VERSIONS MATCH SERIAL.

## Reproducibility

The completed experiment was submitted using:

    N=128 STEPS=1000 BIND=spread sbatch --nodelist=julia --cpus-per-task=64 slurm/run_openmp.sh

The isolated CSV was generated using:

    python3 scripts/collect.py 'results/logs/openmp_41136.log' results/csv/alesia_openmp_128_1000.csv

Existing benchmark CSV files and plots were not modified.
