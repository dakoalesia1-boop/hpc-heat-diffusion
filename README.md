# 3D Heat Diffusion HPC Project

## Project Overview
This repository contains our group project for the High Performance Computing course.
We are developing a 3D heat diffusion application that simulates temperature spread over a volume using finite difference stencil updates.

The main goal is to study how different HPC techniques affect performance, scalability, and resource usage on the SciTech HPC cluster.

## Group Members and Responsibilities
| Member | Main responsibilities |
| --- | --- |
| [Alesia Dako](https://github.com/dakoalesia1-boop) | Extended-step OpenMP experiments, reproducibility, documentation and the first consolidated report draft |
| [Andrés Befeler Mizrahi](https://github.com/Toby2200) | Profiling, performance bottleneck analysis and CPU optimization |
| [Kohana Rakipi](https://github.com/krakipii) | GPU acceleration, OpenACC experiments and optimization analysis |
| [Jose Miguel Reyes Alegria](https://github.com/JoseReyes999) | Multi-node MPI experiments, scalability analysis and EuroHPC scale-up plan |
| [Viktoriia Stepanenko](https://github.com/viktoriiastepp) | Core implementation, baseline experiments, performance analysis and integration |
| [Alejandro Zapata Pinto](https://github.com/TheAleZap) | PETSc implementation, PETSc versus MPI comparison, and final consolidation of the report and slides |

All members contribute to experimental analysis, correctness verification, documentation and the final presentation.


## Objectives
- Build a correct serial baseline
- Parallelize the application using OpenMP and MPI
- Investigate PETSc as an alternative HPC programming approach
- Experiment with GPU acceleration using OpenACC
- Measure runtime, speedup, parallel efficiency, and scalability
- Profile the application and identify computational bottlenecks
- Implement at least one meaningful performance optimization
- Investigate scaling across multiple compute nodes
- Ensure experimental results are reproducible
- Prepare a report and EuroHPC scale-up plan

## HPC Technologies

| Technology | Purpose | Status |
| --- | --- | --- |
| C | Shared computational core and serial reference | Implemented |
| OpenMP | Shared-memory CPU parallelism | Implemented and validated |
| MPI | Distributed-memory parallelism | Implemented and validated |
| PETSc | Structured-grid parallel computation using DMDA | Implemented; validated at the frozen code with 1, 4 and 8 ranks (job 44117); final 256^3 comparison with MPI in job 45413 |
| OpenACC | GPU acceleration using naive and persistent data-region implementations | Implemented, validated and benchmarked at the frozen code (job 45105) |
| Cache-blocked OpenMP | CPU cache locality and parallel first-touch optimization | Implemented, validated and compared with plain and `-march=native` OpenMP at the frozen code (job 44127) |
| Multi-node MPI | Distributed-memory strong and weak scaling across compute nodes | Final same-job one- and two-node comparison at the frozen code (job 44313, validated by job 44314) |
| Slurm | HPC resource allocation and experiment execution | In use |
| Python | Result collection and performance visualization | In use |

## Repository Structure

| Directory | Contents |
| --- | --- |
| `src/` | Solver implementations and shared computational core |
| `slurm/` | Slurm batch scripts and environment configuration |
| `scripts/` | Result collection and plotting tools |
| `tools/` | Correctness comparison utilities |
| `results/logs/` | Raw experimental and validation logs |
| `results/csv/` | Processed experimental data |
| `results/plots/` | Performance graphs and visualizations |
| `docs/` | Report, presentation and EuroHPC scale-up documentation |
| `data/` | Initial condition and reference data documentation |
| `env/` | Hardware, compiler, module and runtime configuration |


## Current Status

### Implementation
- [x] Shared computational core and Makefile.
- [x] Serial reference, OpenMP, cache-blocked OpenMP and MPI (slab decomposition, halo exchange).
- [x] PETSc implementation using DMDA.
- [x] Naive (v1) and persistent data-region (v2) OpenACC implementations.
- [x] Result collection, efficiency table, sacct records and job-specific plotting.
- [x] Report and slides PDF generation from LaTeX (`scripts/build_report_latex.sh`); every report number re-checked against the logs (`scripts/verify_report_numbers.py`).

### Final experiments at the frozen code
The code (`src/`, `tools/`, `Makefile`, `slurm/env.sh`) is identical at the commits
`3e68b90`, `867d3a3`, `2373d4b` and `6d2c5d8` (PETSc 256^3 and fresh-clone jobs); see [REPRODUCE.md](REPRODUCE.md#8-final-results-and-reproducibility).

- [x] Correctness: CPU versions (job 44314), PETSc with 1, 4 and 8 ranks (job 44117), OpenACC v1 and v2 (job 45105).
- [x] Single-node baseline: STREAM, serial, OpenMP and MPI in one job (job 44119 on fortran; job 44118 on julia, not used).
- [x] CPU optimisation: plain, `-march=native` and cache-blocked OpenMP in one job (job 44127).
- [x] Profiling: gprof and Cachegrind (job 44128).
- [x] Extended-step OpenMP, 128^3 and 1,000 steps (job 44134).
- [x] Multi-node MPI strong and weak scaling (job 44313).
- [x] GPU measurements and Nsight Systems profiles (job 45105).
- [x] PETSc versus hand-written MPI at 256^3 in one job (job 45413, fortran).

### Remaining
- [x] Fresh-clone reproducibility verification (jobs 45411 and 45412 at commit `6d2c5d8`, all PASS).
- [x] Final report assembly and EuroHPC plan review ([PDF](docs/submission/Group05_Part2_Final_Report.pdf)).
- [x] Final presentation slides ([PDF](docs/submission/Group05_Final_Slides.pdf)).
- [x] Submission tag `v1.1-final` (after the final consistency pass; `v1.0-final` marks the first submission build).

### Resource-constrained experiments

The planned full-node experiments exceeding 64 allocated logical CPUs could not be performed because of the student QoS restriction.

On 7 December 2026, the course professor confirmed that the team should proceed with the available results and explicitly document the 64 Slurm CPU limit. A full-node allocation was not confirmed.

The extended-step OpenMP experiment was completed within the permitted allocation, and the resource limitation is documented in `results/alesia_fullnode.md`.

## Correctness Verification

All parallel implementations are evaluated against the serial reference temperature field.

Final validation at the frozen code (64^3 grid, 200 steps, absolute tolerance 1e-10):

| Validation | Job ID | Result |
| --- | --- | --- |
| OpenMP, cache-blocked OpenMP and MPI | [44314](results/logs/validate_44314.log) | All match serial, maximum absolute difference 0 |
| PETSc with 1, 4 and 8 MPI ranks (8 ranks split all three directions) | [44117](results/logs/validate_petsc_44117.log) | All match serial, maximum absolute difference 0 |
| OpenACC v1 (naive) and v2 (data region) | [45105](results/logs/gpu_measure_45105.log) | Both match serial, maximum absolute difference 2.132e-14 |

Earlier development validations are kept in `results/logs/` as history: 41133, 41141, 41703, 43537 (CPU and PETSc) and 42286 (OpenACC).

## Performance Experiments

The project evaluates:

- Serial execution time across different problem sizes.
- OpenMP strong scaling and thread affinity.
- MPI strong scaling and communication overhead.
- PETSc performance relative to the existing CPU implementations.
- Extended-step OpenMP scaling.
- CPU optimization and memory-related bottlenecks.
- Multi-node MPI strong and weak scaling.
- GPU acceleration and optimization.

Raw logs, processed CSV files and plots are available in the `results/` directory.

### Headline results (frozen code, 100 steps, medians)

| Experiment | Result | Job |
| --- | --- | --- |
| Serial, 256^3, fortran | 1.369 s | 44119 |
| STREAM Copy, same job | 238.8 GB/s | 44119 |
| OpenMP, 256^3, `spread` | 9.41x at 16 threads, 9.45x at 32 (0.145 s), about 76% of the STREAM limit | 44119 |
| MPI, 256^3, one node | best 6.50x at 32 ranks; comm + wait (slowest rank) 78-93% from 16 to 64 ranks | 44119 |
| Cache-blocked OpenMP, 256^3 | 0.101 s at 64 threads (14.07x serial in the same job), 1.48x faster than the best plain OpenMP | 44127 |
| Cache-blocked OpenMP, 512^3 | 1.244 s at 64 threads, 1.37x faster than the best plain OpenMP | 44127 |
| OpenACC v2 vs v1, 256^3 | 0.0599 s vs 2.018 s (33.7x); v2 reaches 44,293 MLUPS at 1,000 steps | 45105 |
| Two nodes vs one, MPI 16 ranks | within run-to-run variation (strong 0.655 vs 0.712 s, weak 1.151 vs 1.291 s) | 44313 |
| PETSc vs hand-written MPI, 256^3 | measured; analysis in the report | 45413 |

The report explains each result; `results/csv/efficiency.csv` holds the full single-node table.

## Cluster Resource Limitations

During the extended-step OpenMP experiments, the student QoS restricted the account to 64 allocated CPUs per user.

The extended-step experiment completed successfully using 64 allocated CPUs on the julia node (job 41136).

A larger 256-CPU submission was blocked by the QoS limit and cancelled (job 41135). The professor confirmed on 7 December 2026 that the team should proceed with the available results under the existing 64 Slurm CPU limit.

A Slurm CPU represents a logical hardware thread on this cluster and must not automatically be interpreted as a distinct physical core.

Multi-node MPI runs launched with `srun` crashed inside UCX: all runs with haskell at 12 or more ranks (jobs 41359 and 41363), and one run in five per two-node case on julia in the final experiment (job 44313, which Slurm still reports as COMPLETED). After our final runs, the instructor and cluster support traced the crashes to UCX and suggested a workaround, which they ran 25 times without a crash: set the following before any `srun` command.

```bash
export OMPI_MCA_pml=ob1
export OMPI_MCA_btl=self,vader,tcp
```

Our final runs did not use it, so the report uses the four valid runs per two-node case and no three-node results. The final multi-node experiment uses fortran and julia, for which network diagnostics reported TCP and no RDMA transport (job 42003). Always check the job log for crashes, even when Slurm reports the job as completed.

See [extended-step experiment findings](results/alesia_fullnode.md) for the experimental configuration, results and limitations.

## Reproducibility

The repository includes source code, build instructions, Slurm scripts, environment configuration and experimental evidence.

- [Reproduction instructions](REPRODUCE.md)
- [Input and reference data](data/README.md)
- [Compiler flags](env/compiler_flags.txt)
- [Compiler versions](env/compiler_version.txt)
- [Software modules](env/modules.txt)
- [Software dependencies](env/dependencies.txt)
- [Runtime environment variables](env/runtime_variables.txt)

No external input dataset is required. The initial temperature field is generated deterministically by the application.

## Quick Start

Run the following commands on SciTech from the repository root.

### Build standard CPU implementations and STREAM

```bash
source slurm/env.sh
make
make stream
```

### Validate correctness

```bash
sbatch slurm/validate.sh
```

Wait for the validation job to finish and confirm that all versions match serial.

Then submit the PETSc validation:

```bash
sbatch slurm/validate_petsc.sh
```

Wait for PETSc validation to finish and confirm that all three configurations (1, 4 and 8 ranks) match serial before running performance experiments.

After PETSc validation has completed, the OpenACC build and validation job can be submitted:

```bash
sbatch slurm/run_gpu.sh
```

This job requires a GPU allocation and the NVIDIA HPC SDK module `nvhpc/25.7`. It builds both OpenACC variants and compares their output against the serial reference.

Inspect both numerical comparison results in the completed GPU log before accepting the implementations as validated.

Run CPU, PETSc and OpenACC validation jobs sequentially because they write to the same serial reference file.


### OpenACC performance measurements and profiling

After building the standard CPU executables, submit:

```bash
sbatch slurm/run_gpu_measure.sh
```

This script requests one GPU on haskell, builds both OpenACC
variants, validates them against serial and performs measurements
only after both numerical comparisons pass.

It measures 128^3, 256^3 and 512^3 grids for 100 time steps,
plus 256^3 for 1000 time steps, with three repetitions per point.

Nsight Systems profiles are generated for both variants at
256^3 and 100 time steps.

Final evidence at the frozen code: [job 45105](results/logs/gpu_measure_45105.log)
(all medians within 1% of the development run, [job 42286](results/logs/gpu_measure_42286.log)).

### Controlled baseline experiments

The baseline script measures STREAM memory bandwidth, serial execution,
OpenMP scaling and MPI scaling within one Slurm allocation.

Build the required executables first, as described above.

```bash
sbatch -w julia slurm/run_baseline_job.sh
```

After completion, repeat on fortran:

```bash
sbatch -w fortran slurm/run_baseline_job.sh
```

Each job requests 64 logical CPUs on one node. The default configuration
uses 100 time steps and three repetitions for solver measurements.

A short functional test is available:

```bash
N_TEST=64 REPS=1 sbatch slurm/run_baseline_job.sh
```

Final baselines at the frozen code: [job 44119](results/logs/baseline_44119.log) on fortran, used in the report, and [job 44118](results/logs/baseline_44118.log) on julia, not used because other users' jobs on the node slowed it (STREAM Copy 120.1 GB/s against 238.8 GB/s on fortran). Functional test: job 43539.

### Controlled PETSc versus MPI comparison

```bash
sbatch slurm/run_petsc_vs_mpi.sh
```

The script alternates hand-written MPI and PETSc measurements for each
rank count and repetition within the same Slurm allocation.

The default workload is 256^3, 100 time steps and three repetitions,
using up to 64 MPI ranks.

Test runs at 64^3: job 43544 (development) and job 44116 (frozen code,
serial reference in the same job). The final 256^3 run is submitted on fortran:

```bash
sbatch --nodelist=fortran slurm/run_petsc_vs_mpi.sh
```

### PETSc diagnostics

```bash
sbatch slurm/test_petsc_diag.sh
```

The diagnostic script reports the DMDA process grid and PETSc timing
information using PETSC_OPTIONS. Development evidence: job 43540.

### Run individual performance experiments

```bash
sbatch slurm/run_serial.sh
sbatch slurm/run_openmp.sh
sbatch slurm/run_mpi.sh
sbatch slurm/run_petsc.sh
sbatch -w julia,fortran slurm/run_j3fix.sh
sbatch -w fortran slurm/run_compare_blocked.sh   # STREAM, serial, plain, -march=native and blocked OpenMP in one job
sbatch slurm/profile.sh                          # gprof and Cachegrind
```

Monitor submitted jobs:

```bash
squeue -u "$USER"
```

Wait for the experiments to finish before collecting their results.

### Collect results and generate plots

```bash
python3 scripts/collect.py
```

If matplotlib is unavailable, create a Python virtual environment:

```bash
python3 -m venv ~/plotenv
~/plotenv/bin/pip install matplotlib
```

Generate the performance plots:

```bash
~/plotenv/bin/python scripts/plot.py --jobs 44119 --n 256
```

Job 44119 is the final single-node baseline; use `--n 128` and `--n 512` for the other grid sizes.
The efficiency table and the resource records are produced with:

```bash
python3 scripts/efficiency.py --jobs 44118 44119 44127 44134
bash scripts/sacct_records.sh 44116 44117 44118 44119 44127 44128 44134 44313 44314 45105
```

The plotting script requires explicitly selected job IDs and rejects
jobs from different nodes unless exploration mode is requested.

For final report figures, prefer measurements from a single controlled
baseline job. The `--all-jobs` option is for exploration only.

The plotting script uses `PLOT_STEPS=100` by default to prevent
comparisons between different workload lengths.

For extended-step experiments, use:

```bash
PLOT_STEPS=1000 ~/plotenv/bin/python scripts/plot.py --jobs 41136 --n 128
```

Plot filenames include the selected job IDs but not the number of
time steps. Preserve existing figures when changing the time-step
filter for the same job and grid size.

### Multi-node MPI experiments

The controlled multi-node experiment uses `slurm/run_j3fix.sh`
(PR #23). Single-node and two-node cases execute as sequential
`srun` steps within one two-node Slurm allocation.

Build the CPU executables and submit:

```bash
source slurm/env.sh
make
sbatch -w julia,fortran slurm/run_j3fix.sh
```

For new runs, add the two UCX workaround lines from
[Cluster Resource Limitations](#cluster-resource-limitations)
to the script before the first `srun`. The final run (job 44313)
predates the workaround.

The default configuration measures strong scaling at 256^3
and weak scaling at 256 x 256 x (32 * ranks), using 100 time
steps and five repetitions per configuration.

At 16 ranks, the experiment compares the same number of
physical cores within the same job, rather than identical
CPU IDs across nodes (final job 44313; development job 42570).

To regenerate the final figure:

```bash
~/plotenv/bin/python scripts/plot_multinode.py results/logs/j3fix_44313.log
```

The figure is saved to `results/plots/multinode_scaling.png`.
Correctness at the same commit: job 44314.

The figure reports median total execution time and
comm + wait (slowest rank). The single-node ob1/vader
comparison uses shared memory and is not a network test.

See [REPRODUCE.md](REPRODUCE.md) for resource requests,
experimental configurations and network limitations.

## Code Layout

| File | Description |
| --- | --- |
| `src/heat3d.h` | Shared data structures and function declarations |
| `src/heat3d.c` | Grid initialization, stencil operations, timing and result reporting |
| `src/heat_serial.c` | Serial reference solver |
| `src/heat_omp.c` | OpenMP shared-memory solver |
| `src/heat_omp_blocked.c` | Cache-blocked OpenMP solver |
| `tools/stream.c` | STREAM memory-bandwidth benchmark |
| `src/heat_mpi.c` | MPI solver using slab decomposition and halo exchange |
| `src/heat_petsc.c` | PETSc solver using distributed structured grids |
| `src/heat_acc.c` | Naive and optimized OpenACC GPU implementations |
| `slurm/run_j3fix.sh` | Controlled single-node and two-node MPI strong- and weak-scaling comparison |
| `slurm/run_mpi_multinode.sh` | Historical multi-node development experiments |
| `slurm/run_gpu.sh` | GPU compilation and numerical correctness validation |
| `slurm/run_gpu_measure.sh` | GPU validation, performance measurements and Nsight Systems profiling |
| `slurm/check_nvhpc.sh` | NVIDIA compiler and GPU environment verification |
| `tools/compare_fields.c` | Numerical comparison of temperature fields |
| `slurm/env.sh` | Common CPU software environment |
| `slurm/run_baseline_job.sh` | Controlled STREAM, serial, OpenMP and MPI benchmark |
| `slurm/run_compare_blocked.sh` | Controlled STREAM, serial, plain, `-march=native` and cache-blocked OpenMP comparison |
| `slurm/profile.sh` | gprof and Cachegrind profiling, including the 512^3 cache simulation |
| `slurm/run_petsc_vs_mpi.sh` | Controlled PETSc versus MPI comparison |
| `slurm/test_petsc_diag.sh` | PETSc process-grid and timing diagnostics |
| `scripts/collect.py` | Extraction of experimental results into CSV files |
| `scripts/plot.py` | Performance analysis and plot generation |
| `scripts/plot_multinode.py` | Multi-node MPI strong- and weak-scaling visualization from raw logs |
| `scripts/plot_petsc_vs_mpi.py` | PETSc versus MPI figure |
| `scripts/efficiency.py` | Speedup and parallel-efficiency table (`results/csv/efficiency.csv`) |
| `scripts/sacct_records.sh` | Slurm resource records for cited jobs (`results/sacct/`) |
| `scripts/build_report_latex.sh` | Final report and slides PDFs from the LaTeX sources (XeLaTeX) |
| `scripts/build_report.sh` | Alternative report PDF from `final_report.md` (Pandoc) |
| `scripts/verify_report_numbers.py` | Recomputes every number quoted in the report from the raw logs |
| `scripts/plot_summary.py` | Summary figure: fastest run of each version at 256^3 |

## Final Report and Presentation

| Deliverable | File | Source |
| --- | --- | --- |
| Final report (5–7 pages + EuroHPC plan + appendices) | [docs/submission/Group05_Part2_Final_Report.pdf](docs/submission/Group05_Part2_Final_Report.pdf) | [docs/submission/sources/report/final_report.tex](docs/submission/sources/report/final_report.tex) (same text in [final_report.md](docs/report/final_report.md)) |
| Presentation slides | [docs/submission/Group05_Final_Slides.pdf](docs/submission/Group05_Final_Slides.pdf) | [docs/submission/sources/slides/slides.tex](docs/submission/sources/slides/slides.tex) |
| Presentation video (about 5 minutes) | [docs/submission/Group05_Final_Presentation.mp4](docs/submission/Group05_Final_Presentation.mp4) | — |
| EuroHPC scale-up plan (full version) | [docs/eurohpc_plan.md](docs/eurohpc_plan.md) | — |
| Technology matrix (full version) | [docs/technology_matrix.md](docs/technology_matrix.md) | — |

Rebuild both PDFs with `bash scripts/build_report_latex.sh` and re-check every quoted number against the raw logs with `python3 scripts/verify_report_numbers.py`. Every final result is associated with a frozen commit and its Slurm job ID; the full list is in [REPRODUCE.md](REPRODUCE.md#8-final-results-and-reproducibility).

## Notes
This project focuses on experimentation and performance analysis, not just final runtime.
We will compare serial and parallel versions, test scalability, and explain bottlenecks and optimization results.
