# 3D Heat Diffusion HPC Project

## Project Overview
This repository contains our group project for the High-Level Computing course.  
We are developing a 3D heat diffusion application that simulates temperature spread over a volume using finite difference stencil updates.

The main goal is to study how different HPC techniques affect performance, scalability, and resource usage on the SciTech HPC cluster.

## Group Members and Responsibilities
| Member | Main responsibilities |
| --- | --- |
| Alesia Dako | Extended-step OpenMP experiments, reproducibility, documentation, report assembly and final video integration |
| Andrés Befeler Mizrahi | Profiling, performance bottleneck analysis and CPU optimization |
| Kohana Rakipi | GPU acceleration, OpenACC experiments and optimization analysis |
| Jose Miguel Reyes Alegria | Multi-node MPI experiments, scalability analysis and EuroHPC scale-up plan |
| Viktoriia Stepanenko | Core implementation, baseline experiments, performance analysis and integration |
| Alejandro Zapata Pinto | PETSc implementation, performance evaluation and technology comparison |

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
| PETSc | Structured-grid parallel computation using DMDA | Implemented, validated and benchmarked |
| OpenACC | GPU acceleration using naive and persistent data-region implementations | Implemented; development validation passed, updated version awaiting revalidation |
| Cache-blocked OpenMP | CPU cache locality and parallel first-touch optimization | Implemented, merged and experimentally evaluated |
| Multi-node MPI | Distributed-memory strong and weak scaling across compute nodes | Implemented; development experiments merged |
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
- [x] Multi-node MPI strong- and weak-scaling experiments merged.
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

- [ ] Final CPU optimization experiments.
- [x] Development OpenACC correctness validation (job 41685).
- [ ] Revalidation after GPU initialization and compiler changes, performance measurements and profiling.
- [x] Integration of cache-blocked and native OpenMP optimizations (PR #19).
- [ ] Final reproducibility documentation.
- [ ] Final frozen-revision experiments.
- [ ] Fresh-clone reproducibility verification.
- [ ] Final report and EuroHPC scale-up plan.
- [ ] Final presentation and video.

### Resource-constrained experiments

The planned full-node experiments exceeding 64 allocated CPUs could not be performed because of the student QoS restriction.

The extended-step OpenMP experiment was completed within the permitted allocation, and the resource limitation is documented in `results/alesia_fullnode.md`.

## Correctness Verification

All parallel implementations are evaluated against the serial reference temperature field.

| Validation | Job ID | Result |
| --- | --- | --- |
| Serial, OpenMP and MPI | [41133](results/logs/validate_41133.log) | All versions match serial |
| PETSc with one and four MPI ranks | [41141](results/logs/validate_petsc_41141.log) | Both configurations match serial |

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

A larger 256-CPU submission was blocked by the QoS limit and cancelled (job 41135). Full-node experiments exceeding the authorized allocation require an increased CPU allowance.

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

### Build standard CPU implementations

```bash
source slurm/env.sh
make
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


### Run performance experiments

```bash
sbatch slurm/run_serial.sh
sbatch slurm/run_openmp.sh
sbatch slurm/run_mpi.sh
sbatch slurm/run_petsc.sh
sbatch slurm/run_mpi_multinode.sh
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
~/plotenv/bin/python scripts/plot.py 256
```

The plotting script uses `PLOT_STEPS=100` by default to prevent comparisons between different workload lengths.

For extended-step experiments, use:

```bash
PLOT_STEPS=1000 ~/plotenv/bin/python scripts/plot.py 128
```

Preserve existing plots before changing the time-step filter because plot filenames do not include the number of time steps.

### Multi-node MPI experiments

The multi-node MPI script supports both strong and weak scaling using the Slurm `srun` launcher.

For weak scaling across two nodes:

```bash
N=256 PLANES=32 RANKS="16 32" sbatch --nodes=2 --nodelist=fortran,julia slurm/run_mpi_multinode.sh
```

To regenerate the multi-node development figure:

```bash
~/plotenv/bin/python scripts/plot_multinode.py
```

The figure is saved to `results/plots/multinode_scaling.png`.

The plotting script reads the original experimental logs directly. See [REPRODUCE.md](REPRODUCE.md) for the complete experimental configurations, job IDs and network limitations.

For additional build instructions, resource requests, environment variables and experiment configurations, see [REPRODUCE.md](REPRODUCE.md).

## Code Layout

| File | Description |
| --- | --- |
| `src/heat3d.h` | Shared data structures and function declarations |
| `src/heat3d.c` | Grid initialization, stencil operations, timing and result reporting |
| `src/heat_serial.c` | Serial reference solver |
| `src/heat_omp.c` | OpenMP shared-memory solver |
| `src/heat_mpi.c` | MPI solver using slab decomposition and halo exchange |
| `src/heat_petsc.c` | PETSc solver using distributed structured grids |
| `src/heat_acc.c` | Naive and optimized OpenACC GPU implementations |
| `slurm/run_mpi_multinode.sh` | Multi-node MPI strong- and weak-scaling experiments |
| `slurm/run_gpu.sh` | GPU compilation and numerical correctness validation |
| `slurm/check_nvhpc.sh` | NVIDIA compiler and GPU environment verification |
| `tools/compare_fields.c` | Numerical comparison of temperature fields |
| `slurm/env.sh` | Common CPU software environment |
| `scripts/collect.py` | Extraction of experimental results into CSV files |
| `scripts/plot.py` | Performance analysis and plot generation |
| `scripts/plot_multinode.py` | Multi-node MPI strong- and weak-scaling visualization from raw logs |

## Final Report and Presentation

The report structure and individual section responsibilities are documented in [docs/report/README.md](docs/report/README.md).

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