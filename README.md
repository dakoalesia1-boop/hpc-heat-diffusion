# 3D Heat Diffusion HPC Project

## Project Overview
This repository contains our group project for the High Performance Computing course.
We are developing a 3D heat diffusion application that simulates temperature spread over a volume using finite difference stencil updates.

The main goal is to study how different HPC techniques affect performance, scalability, and resource usage on the SciTech HPC cluster.

## Group Members and Responsibilities
| Member | Main responsibilities |
| --- | --- |
| [Alesia Dako](https://github.com/dakoalesia1-boop) | Extended-step OpenMP experiments, reproducibility, documentation, report assembly and final video integration |
| [Andrés Befeler Mizrahi](https://github.com/Toby2200) | Profiling, performance bottleneck analysis and CPU optimization |
| [Kohana Rakipi](https://github.com/krakipii) | GPU acceleration, OpenACC experiments and optimization analysis |
| [Jose Miguel Reyes Alegria](https://github.com/JoseReyes999) | Multi-node MPI experiments, scalability analysis and EuroHPC scale-up plan |
| [Viktoriia Stepanenko](https://github.com/viktoriiastepp) | Core implementation, baseline experiments, performance analysis and integration |
| [Alejandro Zapata Pinto](https://github.com/TheAleZap) | PETSc implementation, performance evaluation and technology comparison |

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
| PETSc | Structured-grid parallel computation using DMDA | Implemented and validated; controlled MPI comparison script merged |
| OpenACC | GPU acceleration using naive and persistent data-region implementations | Implemented, validated and benchmarked in development job 42286 |
| Cache-blocked OpenMP | CPU cache locality and parallel first-touch optimization | Implemented, merged and experimentally evaluated |
| Multi-node MPI | Distributed-memory strong and weak scaling across compute nodes | Controlled same-job comparison merged (PR #23, job 42570) |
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
- [x] Shared computational core and Makefile.
- [x] Serial reference implementation.
- [x] OpenMP implementation.
- [x] MPI implementation with slab decomposition and halo exchange.
- [x] PETSc implementation using DMDA.
- [x] Naive and optimized OpenACC implementations merged.
- [x] Controlled multi-node MPI strong- and weak-scaling experiment merged (PR #23, job 42570).
- [x] Multi-node network investigation and performance visualization.
- [x] Extended-step plotting filter to separate different workload lengths.
- [x] Serial, OpenMP and MPI correctness validation on SciTech.
- [x] PETSc correctness validation against serial.
- [x] Serial baseline and single-node scaling experiments.
- [x] Problem-size and OpenMP binding experiments.
- [x] Initial profiling experiments.
- [x] Extended-step OpenMP scaling experiment.
- [x] Result collection and plotting infrastructure.
- [x] Final report structure and section allocation.

### In progress

- [x] Development CPU optimization experiments completed.
- [ ] Controlled frozen-revision CPU optimization comparison.
- [x] Updated OpenACC correctness validation, performance measurements and profiling (job 42286, PR #24).
- [ ] Frozen-revision GPU measurements and validation.
- [x] Integration of cache-blocked and native OpenMP optimizations (PR #19).
- [x] Controlled baseline benchmark script implemented and tested (job 43539).
- [x] PETSc diagnostic experiment completed (job 43540).
- [x] Controlled PETSc versus MPI comparison script tested at 64^3 (job 43544).
- [x] Job-specific performance plotting implemented.
- [x] EuroHPC scale-up plan merged (PR #33).
- [x] Final report PDF generation infrastructure merged (PR #30).
- [ ] Frozen-revision multi-node MPI measurements.
- [ ] Final reproducibility documentation.
- [ ] Final frozen-revision experiments.
- [ ] Fresh-clone reproducibility verification.
- [ ] Final report assembly and EuroHPC plan review.
- [ ] Final presentation and video.

### Resource-constrained experiments

The planned full-node experiments exceeding 64 allocated logical CPUs could not be performed because of the student QoS restriction.

On 7 December 2026, the course professor confirmed that the team should proceed with the available results and explicitly document the 64 Slurm CPU limit. A full-node allocation was not confirmed.

The extended-step OpenMP experiment was completed within the permitted allocation, and the resource limitation is documented in `results/alesia_fullnode.md`.

## Correctness Verification

All parallel implementations are evaluated against the serial reference temperature field.

| Validation | Job ID | Result |
| --- | --- | --- |
| Serial, OpenMP and MPI | [41133](results/logs/validate_41133.log) | All versions match serial |
| PETSc with one and four MPI ranks | [41141](results/logs/validate_petsc_41141.log) | Both configurations match serial |
| Development blocked OpenMP validation | [41703](results/logs/validate_41703.log) | Matches serial |
| Updated CPU validation including blocked OpenMP | [43537](results/logs/validate_43537.log) | All versions match serial |
| Naive and optimized OpenACC | [42286](results/logs/gpu_measure_42286.log) | Both PASS; maximum absolute difference 2.132e-14 |

These are development-stage validation results. Final validation will be repeated at the frozen revision.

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

Final headline performance results will be updated after the frozen-revision experiments.

## Cluster Resource Limitations

During the extended-step OpenMP experiments, the student QoS restricted the account to 64 allocated CPUs per user.

The extended-step experiment completed successfully using 64 allocated CPUs on the julia node (job 41136).

A larger 256-CPU submission was blocked by the QoS limit and cancelled (job 41135). The professor confirmed on 7 December 2026 that the team should proceed with the available results under the existing 64 Slurm CPU limit.

A Slurm CPU represents a logical hardware thread on this cluster and must not automatically be interpreted as a distinct physical core.

Multi-node MPI experiments involving haskell encountered UCX failures in jobs 41359 and 41363. These failures were reported to the professor, who is escalating them to the cluster administrators. The exact cause remains unconfirmed. Three-node scaling is therefore excluded from the final performance comparison. The revised multi-node experiments use fortran and julia, for which network diagnostics reported TCP and no RDMA transport (job 42003).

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

Wait for PETSc validation to finish and confirm that both configurations match serial before running performance experiments.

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

Development evidence: [job 42286](results/logs/gpu_measure_42286.log).
Final measurements will be repeated at the frozen revision.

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

Development test evidence: job 43539. This is not a final baseline measurement.

### Controlled PETSc versus MPI comparison

```bash
sbatch slurm/run_petsc_vs_mpi.sh
```

The script alternates hand-written MPI and PETSc measurements for each
rank count and repetition within the same Slurm allocation.

The default workload is 256^3, 100 time steps and three repetitions,
using up to 64 MPI ranks.

Development test evidence: job 43544, using a 64^3 grid.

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
~/plotenv/bin/python scripts/plot.py --jobs JOBID --n 256
```

Replace JOBID with the actual baseline experiment job ID.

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

The default configuration measures strong scaling at 256^3
and weak scaling at 256 x 256 x (32 * ranks), using 100 time
steps and five repetitions per configuration.

At 16 ranks, the development experiment compares the same
number of physical cores within the same job, rather than
identical CPU IDs across nodes (job 42570).

To regenerate the development figure:

```bash
~/plotenv/bin/python scripts/plot_multinode.py results/logs/j3fix_42570.log
```

The figure is saved to `results/plots/multinode_scaling.png`.
Replace the log argument with the frozen-revision job log
when generating the final figure.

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
| `slurm/run_petsc_vs_mpi.sh` | Controlled PETSc versus MPI comparison |
| `slurm/test_petsc_diag.sh` | PETSc process-grid and timing diagnostics |
| `scripts/collect.py` | Extraction of experimental results into CSV files |
| `scripts/plot.py` | Performance analysis and plot generation |
| `scripts/plot_multinode.py` | Multi-node MPI strong- and weak-scaling visualization from raw logs |

## Final Report and Presentation

The report structure and individual section responsibilities are documented in [docs/report/README.md](docs/report/README.md). The [EuroHPC scale-up plan](docs/eurohpc_plan.md) and shared PDF generation infrastructure are also available.

The final deliverables will include:

- Experimental methodology and correctness verification.
- Performance and scalability analysis.
- Profiling and optimization findings.
- Comparison of HPC technologies.
- Reproducibility instructions.
- EuroHPC scale-up plan.
- Individual contributions.
- Final presentation and recorded video.

Final experimental results will be associated with the frozen Git revision and corresponding Slurm job IDs.

## Notes
This project focuses on experimentation and performance analysis, not just final runtime.
We will compare serial and parallel versions, test scalability, and explain bottlenecks and optimization results.
