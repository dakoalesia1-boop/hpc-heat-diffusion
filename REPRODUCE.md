# REPRODUCE.md

How to reproduce our experiments on the SciTech cluster. Run every command from the repository root.

The final job for every result in the report, with its commit, node and submit command, is listed in
[section 8](#8-final-results-and-reproducibility). Sections 3 to 7 explain each experiment;
development runs are kept as history and marked as such.

## 1. Connect and get the code

```bash
# from outside campus
ssh -J <username>@ssh.iesci.tech <username>@10.205.20.10

# from the campus network
ssh <username>@10.205.20.10

git clone https://github.com/dakoalesia1-boop/hpc-heat-diffusion.git
cd hpc-heat-diffusion
```

Record the exact revision used for the experiments:

```bash
git rev-parse HEAD
```

## 2. Environment

All Slurm jobs load the same modules from `slurm/env.sh` (currently `foss/2023b`: GCC + OpenMPI)
and run on the `cpu` partition (GPU checks on `gpu`). Load the same modules before compiling:

```bash
source slurm/env.sh
```
Verified CPU software environment:

| Component | Version |
| --- | --- |
| GCC | 13.2.0 |
| OpenMPI | 4.1.6 |
| CPU toolchain | foss/2023b |
| PETSc | 3.22.5 |
| PETSc module | PETSc/3.22.5-foss-2023b |

Additional environment information is recorded in `env/`.

## 3. Build

### Standard CPU implementations

```bash
source slurm/env.sh
make
```

This builds:

- `bin/heat_serial`
- `bin/heat_omp`
- `bin/heat_omp_blocked`
- `bin/heat_mpi`
- `bin/compare_fields`

The default compiler flags are `-O3 -std=c11 -Wall -Wextra`, with `-fopenmp` added for OpenMP. MPI is compiled using `mpicc`.

### STREAM memory-bandwidth benchmark

Build STREAM separately from the standard CPU executables:

```bash
source slurm/env.sh
make stream
```

The resulting executable is `bin/stream`.

The Makefile uses the following compiler flags:

```text
-O3 -fopenmp -mcmodel=medium -DSTREAM_ARRAY_SIZE=200000000 -DNTIMES=20
```

STREAM uses three arrays of 200 million double-precision
elements, approximately 4.8 GB in total.

For controlled comparisons, measure STREAM bandwidth within
the same Slurm allocation as the solver benchmarks using
`slurm/run_baseline_job.sh`.

### PETSc implementation

```bash
source slurm/env.sh
module load PETSc/3.22.5-foss-2023b
export LD_LIBRARY_PATH="${EBROOTPETSC}/lib:${LD_LIBRARY_PATH}"
make petsc
```

This builds `bin/heat_petsc`. The Makefile uses the PETSc include and library directories provided by `EBROOTPETSC` and embeds the library path using rpath.

The PETSc Slurm scripts also load the required module and build the executable internally.

Compiler flags are recorded in `env/compiler_flags.txt`.

### Architecture-specific OpenMP build

The SciTech login node and compute nodes expose different CPU architectures. The login node (rust) exposes a QEMU virtual CPU, whereas the compute nodes use AMD EPYC 9745 processors.

To avoid compiling architecture-specific instructions for the wrong CPU, build the native OpenMP executable directly on a compute node. The script defaults to julia; the submission command below overrides this to fortran.

Submit the native build:

```bash
sbatch --nodelist=fortran slurm/build_native.sh
```

The build job executes:

```bash
make BIN=bin_native ARCH=-march=native omp
```

| Resource | Configuration |
| --- | --- |
| Partition | cpu |
| Node | julia by default; fortran with the override above |
| Tasks | 1 |
| CPUs per task | 4 |
| Memory | 2G |
| Time limit | 5 minutes |

The resulting executable is `bin_native/heat_omp`.

The standard executable remains available in `bin/heat_omp`, allowing comparison between the default and architecture-specific builds.

Development evidence: native build job 41416 and native benchmark job 41417.

The native build script and executable override are integrated into the main branch (PR #19).

### Cache-blocked OpenMP build

The cache-blocked implementation is maintained in `src/heat_omp_blocked.c`.

Build the cache-blocked implementation using:

```bash
source slurm/env.sh
make blocked
```

The generated executable is `bin/heat_omp_blocked`.

The implementation uses the standard GCC optimization flags and OpenMP support:

```text
-O3 -std=c11 -Wall -Wextra -fopenmp
```

The implementation divides the Y dimension into blocks and uses parallel first-touch initialization with the same static work distribution as the stencil computation.

The environment variable `BY` controls the number of Y rows per block. Its default value is 16.

The blocked implementation is included in the default `make` target.

Integration status: the implementation and build target are merged into main through PR #19.

### OpenACC GPU build

The OpenACC implementation is maintained in `src/heat_acc.c` and provides two executable variants:

- `bin/heat_acc_naive`: naive OpenACC implementation with data transfers at each time step.
- `bin/heat_acc`: optimized OpenACC implementation using a persistent data region.

The OpenACC executables require the NVIDIA HPC SDK module `nvhpc/25.7` and are not included in the default `make` target.

First, build the CPU reference implementation and comparison tool:

```bash
source slurm/env.sh
make
```

The GPU executables are compiled inside the GPU allocation by `slurm/run_gpu.sh` or `slurm/run_gpu_measure.sh`, using:

```bash
module load nvhpc/25.7
make -B acc
```

The compiler is `nvc`, with the following flags:

```text
-O3 -acc -gpu=cc89 -Minfo=accel
```

The naive implementation additionally uses `-DACC_NAIVE`.

The GPU job records the NVIDIA compiler version, GPU model, GPU memory capacity and accelerator compilation diagnostics in its Slurm output log.

Submit the GPU build and validation job from the repository root:

```bash
sbatch slurm/run_gpu.sh
```

Do not run the GPU executables directly on the login node.

GPU jobs 45105 (final), 42286 and 41671 confirm NVIDIA nvc 25.7-0, the nvhpc/25.7 module and the availability of Nsight Systems (nsys).

## 4. Command line (same for every version)

```
./bin/heat_<version> nx ny nz steps [alpha] [dumpfile]
```

- `nx ny nz`: grid size including the fixed boundary layer (default 128 128 128)
- `steps`: number of time steps (default 100)
- `alpha`: diffusion number, must be <= 1/6 (default 0.1)
- `dumpfile`: optional; writes the final field as raw doubles plus `<dumpfile>.vtk` for ParaView (small grids only)

Every run prints one line that the scripts collect:

```
RESULT,version,nx,ny,nz,steps,nodes,ranks,threads,gpus,total_s,compute_s,comm_s,checksum,center,mlups
```

`total_s` times only the time-step loop. `mlups` = million cell updates per second.
There is no randomness; results are deterministic.

## 5. Correctness validation

Build the standard CPU executables before submitting validation jobs.

### Serial, OpenMP, blocked OpenMP and MPI validation

```bash
sbatch slurm/validate.sh
```

The validation uses a 64^3 grid, 200 time steps and alpha=0.1. The OpenMP, cache-blocked OpenMP and MPI temperature fields
are compared against the serial reference using an absolute
tolerance of 1e-10.

The validation script checks that all required CPU executables
and the comparison tool exist before running. If an executable
is missing, rebuild with `make` before resubmitting.

Expected output:

```text
ALL VERSIONS MATCH SERIAL
```

Wait for this job to complete successfully before submitting the PETSc validation.

### PETSc validation

```bash
sbatch slurm/validate_petsc.sh
```

This compares the PETSc implementation using one, four and eight MPI ranks against the serial reference. With eight ranks, PETSc splits the grid in all three directions (2 x 2 x 2).

Expected output:

```text
PETSC MATCHES SERIAL (np=1, 4 and 8)
```

Run the two validation jobs sequentially because both scripts write to the same serial reference file in `results/validation/`.

### Validation evidence

Final validation at the frozen code:

| Validation | Job ID | Commit | Maximum absolute difference | Result |
| --- | --- | --- | --- | --- |
| OpenMP, blocked OpenMP and MPI | [44314](results/logs/validate_44314.log) | 867d3a3 | 0.000e+00 for all three comparisons | PASS |
| PETSc, 1, 4 and 8 MPI ranks | [44117](results/logs/validate_petsc_44117.log) | 2373d4b | 0.000e+00 for all three comparisons | PASS |
| OpenACC v1 (naive) and v2 (data region) | [45105](results/logs/gpu_measure_45105.log) | 3e68b90 | 2.132e-14 | PASS |

Development validation, kept as history:

| Validation | Job ID | Maximum absolute difference | Result |
| --- | --- | --- | --- |
| OpenMP and MPI against serial | [41133](results/logs/validate_41133.log) | 0.000e+00 | PASS |
| PETSc, one and four MPI ranks | [41141](results/logs/validate_petsc_41141.log) | 0.000e+00 | PASS |
| Cache-blocked OpenMP | [41703](results/logs/validate_41703.log) | 0.000e+00 | PASS |
| OpenMP, blocked OpenMP and MPI | [43537](results/logs/validate_43537.log) | 0.000e+00 for all three comparisons | PASS |

The development PETSc log (41141) records a Git revision that predates the PETSc implementation commit. The final PETSc validation (44117) records commit 2373d4b, which contains the PETSc implementation.

### Cache-blocked OpenMP correctness validation

The merged CPU validation script includes the cache-blocked OpenMP implementation.

After integration, build the CPU executables and submit:

```bash
source slurm/env.sh
make
sbatch slurm/validate.sh
```

The validation uses a 64^3 grid, 200 time steps, alpha = 0.1 and four OpenMP threads.

The additional validation field is:

```text
results/validation/blocked.raw
```

The blocked temperature field is compared against the serial reference using `bin/compare_fields`.

Development validation job 41703 reported a maximum absolute
difference of zero between the blocked OpenMP and serial
implementations.

Updated validation job 43537 also passed all three comparisons
(OpenMP, blocked OpenMP and MPI) with zero maximum absolute
difference.

Final validation at the frozen code: job 44314, all three
comparisons PASS with zero maximum absolute difference.

### Verified GPU hardware and compiler environment

| Property | haskell | julia |
| --- | --- | --- |
| GPU | NVIDIA RTX 6000 Ada Generation | NVIDIA RTX PRO 6000 Blackwell Server Edition |
| Reported GPU memory | 49140 MiB | 97887 MiB |
| Compiler | nvc 25.7-0 | nvc 25.7-0 |
| Module | nvhpc/25.7 | nvhpc/25.7 |
| Nsight Systems | Available | Available |
| Evidence job | 45105 (final), 42286 | 41671 |

The course CUDA container provides CUDA 12.8 but did not provide the nvc OpenACC compiler in job 41671. Use the NVIDIA HPC SDK module for OpenACC compilation.

The current OpenACC compiler flags are:

```text
-O3 -acc -gpu=cc89 -Minfo=accel
```

The naive executable additionally uses -DACC_NAIVE.

The cc89 target is appropriate for the Ada GPU on haskell. Verify GPU architecture compatibility and adjust the target if moving experiments to a different GPU architecture.

The current implementation initializes the NVIDIA accelerator before starting the timer. Host-device data transfers remain included in the measured execution time.

Development validation job 41685 preceded the GPU initialization
and explicit architecture-target changes merged through PR #16.

The updated implementation was validated in development job
42286 (Git revision `6ca9e12`) and again at the frozen code in
job 45105 (commit `3e68b90`), each time before the performance
measurements of the same job.

| Implementation | Maximum absolute difference | Tolerance | Final job | Development job |
| --- | --- | --- | --- | --- |
| OpenACC naive | 2.132e-14 | 1.0e-10 | 45105 | 42286 |
| OpenACC persistent data region | 2.132e-14 | 1.0e-10 | 45105 | 42286 |

Both comparisons passed at 64^3 and 200 time steps.

### OpenACC correctness validation

After building the standard CPU executables, submit:

```bash
sbatch slurm/run_gpu.sh
```

The job requests the following resources:

| Resource | Value |
| --- | --- |
| Partition | gpu |
| Compute node | haskell |
| GPUs | 1 |
| Tasks | 1 |
| CPUs per task | 2 |
| Memory | 4 GB |
| Time limit | 10 minutes |

The script builds both OpenACC variants and validates them against the GCC-built serial reference using:

- Grid: 64^3
- Time steps: 200
- Alpha: 0.1

The generated validation fields are:

- `results/validation/serial.raw`
- `results/validation/acc_naive.raw`
- `results/validation/acc.raw`

The script compares both GPU-generated fields against the serial reference using `bin/compare_fields`.

Inspect the completed GPU log:

```bash
cat results/logs/gpu_acc_JOBID.log
```

Replace `JOBID` with the submitted Slurm job ID.

Both field comparisons must pass. A successful Slurm job exit status alone is not sufficient to establish that both comparisons succeeded.

Run CPU, PETSc and OpenACC validation jobs sequentially because they share the serial reference output path.

The `run_gpu.sh` script performs compilation and correctness
validation. Use the separate measurement script for performance
experiments and profiling.

### OpenACC performance measurements and profiling

Build the standard CPU executables before submitting:

```bash
source slurm/env.sh
make
sbatch slurm/run_gpu_measure.sh
```

The measurement script requests:

| Resource | Value |
| --- | --- |
| Partition | gpu |
| Compute node | haskell |
| GPUs | 1 |
| Tasks | 1 |
| CPUs per task | 2 |
| Memory | 8G |
| Time limit | 20 minutes |

The script builds both GPU variants and validates them against
the serial reference at 64^3, 200 time steps and alpha 0.1.

Both comparisons must pass before measurements begin.

The benchmark configuration is:

- 128^3, 256^3 and 512^3 with 100 time steps.
- 256^3 with 1000 time steps.
- Three repetitions for each implementation and workload.
- Nsight Systems profiling at 256^3 and 100 time steps.

Inspect the completed benchmark log:

```bash
cat results/logs/gpu_measure_JOBID.log
```

Replace JOBID with the submitted Slurm job ID.

Profiling summaries are written to:

- `results/profiling/acc_naive_256_stats.txt`
- `results/profiling/acc_256_stats.txt`

Preserve existing profiling evidence before rerunning the script,
because it overwrites the profiling files.

Final evidence at the frozen code: `results/logs/gpu_measure_45105.log`
(PR #42); all medians are within 1% of the development run
`results/logs/gpu_measure_42286.log` (PR #24). Analysis:
`results/kohana_gpu.md`.

CPU-versus-GPU comparisons use the final single-node CPU
baseline on fortran (job 44119).

Run validation and measurement jobs sequentially when they
share the serial reference output path.


## 6. Experiments through Slurm

| Experiment | Submission command | Default configuration |
| --- | --- | --- |
| Hardware information | `sbatch slurm/hardware.sh` | Cluster environment |
| Serial baseline | `sbatch slurm/run_serial.sh` | 128^3, 256^3, 512^3 |
| OpenMP scaling | `sbatch slurm/run_openmp.sh` | 256^3, 1–16 threads |
| MPI scaling | `sbatch slurm/run_mpi.sh` | 256^3, 1–16 ranks |
| PETSc scaling | `sbatch slurm/run_petsc.sh` | 256^3, 1–64 ranks |
| Native OpenMP build | `sbatch --nodelist=fortran slurm/build_native.sh` | Architecture-specific build on fortran; script defaults to julia |
| Controlled baseline | `sbatch -w julia slurm/run_baseline_job.sh` | STREAM, serial, OpenMP and MPI in one allocation |
| Controlled PETSc versus MPI | `sbatch slurm/run_petsc_vs_mpi.sh` | 256^3, 1–64 ranks, alternating implementations |
| PETSc diagnostics | `sbatch slurm/test_petsc_diag.sh` | 64^3, four MPI ranks |
| Controlled multi-node MPI | `sbatch -w julia,fortran slurm/run_j3fix.sh` | Strong and weak scaling within one two-node job, five repetitions |
| Multi-node availability | `sbatch slurm/check_multinode.sh` | Two-node check |
| GPU availability | `sbatch slurm/check_gpu.sh` | GPU and compiler check |
| NVIDIA compiler verification | `sbatch slurm/check_nvhpc.sh` | GPU and NVIDIA HPC SDK verification |
| OpenACC build and validation | `sbatch slurm/run_gpu.sh` | 64^3, 200 steps, 1 GPU |
| OpenACC performance and profiling | `sbatch slurm/run_gpu_measure.sh` | Three grid sizes, extended-step experiment, 1 GPU |
| Cache-blocked OpenMP | `EXE=./bin/heat_omp_blocked sbatch slurm/run_openmp.sh` | 256^3, 1–16 threads, BY=16 |
| Controlled CPU optimisation comparison | `sbatch -w fortran slurm/run_compare_blocked.sh` | STREAM, serial, plain, `-march=native` and blocked OpenMP in one allocation; 256^3 and 512^3, 1–64 threads, BY = N/64 |
| CPU profiling | `sbatch slurm/profile.sh` | gprof and Cachegrind, 256^3; Cachegrind simulation at 512^3 |

The native build and cache-blocked OpenMP implementations are integrated into the main branch (PR #19).

The initial multi-node experiments were merged through PR #9 and PR #14. The revised controlled comparison was merged through PR #23 and supersedes the earlier multi-node performance comparison; its final run at the frozen code is job 44313 (PR #40).

The OpenACC implementation, validation script and performance measurement script have been merged. Development measurements: job 42286 (PR #24). Final measurements and profiles at the frozen code: job 45105 (PR #42).

The standard benchmark configuration uses 100 time steps and three repetitions. The controlled multi-node J3-fix experiment uses five repetitions per configuration.

### Default benchmark resource requests

| Experiment | Nodes | Total tasks | CPUs per task | Memory per node | Time limit |
| --- | --- | --- | --- | --- | --- |
| Serial | 1 | 1 | 1 | 6G | 30 min |
| OpenMP | 1 | 1 | 16 | 4G | 30 min |
| MPI | 1 | 16 | 1 | 8G | 30 min |
| PETSc | 1 | 64 | 1 | 8G | 60 min |
| Controlled baseline | 1 | 64 | 1 | 8G | 40 min |
| Controlled PETSc versus MPI | 1 | 64 | 1 | 8G | 90 min |
| PETSc diagnostics | 1 | 4 | 1 | 2G | 10 min |
| Native OpenMP build | 1 | 1 | 4 | 2G | 5 min |
| Controlled multi-node MPI (J3-fix) | 2 | 32 | 1 | 8G | 30 min |
| Cache-blocked OpenMP | 1 | 1 | 16 | 4G | 30 min |
| Controlled CPU optimisation comparison | 1 | 1 | 64 | 8G | 45 min |
| CPU profiling | 1 | 1 | 2 | 8G | 30 min |
| NVIDIA compiler verification | 1 | 1 | 2 | 4G | 5 min |
| OpenACC build and validation | 1 | 1 | 2 | 4G | 10 min |
| OpenACC performance and profiling | 1 | 1 | 2 | 8G | 20 min |

The NVIDIA compiler verification, OpenACC validation and OpenACC measurement jobs additionally request one GPU each. These scripts currently default to haskell. Development hardware-check job 41671 ran on julia.

These defaults can be overridden using Slurm submission arguments, subject to cluster allocation limits.

### Controlled baseline experiments

Build the required CPU and STREAM executables:

```bash
source slurm/env.sh
make
make stream
```

Submit the controlled baseline on julia:

```bash
sbatch -w julia slurm/run_baseline_job.sh
```

After completion, repeat on fortran:

```bash
sbatch -w fortran slurm/run_baseline_job.sh
```

Each job requests 64 Slurm CPUs on one node and records:

- STREAM Copy and Triad bandwidth across worker counts.
- Serial measurements at 128^3, 256^3 and 512^3.
- OpenMP close and spread binding at 256^3.
- OpenMP spread binding at 128^3 and 512^3.
- MPI scaling at 256^3.

Solver measurements use 100 time steps and three repetitions
by default. The OpenMP and MPI binding policies differ:
OpenMP uses explicit placement, while the MPI launcher
disables CPU binding.

A short functional test is available:

```bash
N_TEST=64 REPS=1 sbatch slurm/run_baseline_job.sh
```

Final baselines at the frozen code (commit `3e68b90`):

- Job 44119 on fortran: used for every single-node result in the report.
- Job 44118 on julia: not used. The job header lists 62 CPUs of other
  users' jobs on julia at start; STREAM Copy reached 120.1 GB/s against
  238.8 GB/s on fortran, and one-thread OpenMP was slower than serial.

Functional test of the script: job 43539.

### MPI launcher

The single-node MPI and PETSc scripts use the `MPIRUN` variable defined in `slurm/env.sh`:

```bash
mpirun --mca plm ^slurm --bind-to none --mca pml ob1 --mca btl self,vader,tcp
```

These settings follow the course's original single-node MPI configuration. OpenMPI's Slurm process launcher is disabled for these experiments, and CPU binding is disabled to avoid previously observed binding errors.

Subsequent multi-node experiments demonstrated that direct execution through `srun` with PMIx is supported on SciTech (job 41329). The single-node and multi-node scripts therefore use different launcher configurations, as documented below.

### Experiment parameters

| Variable | Default | Purpose |
| --- | --- | --- |
| `N` | 256 | Grid dimension for parallel scaling |
| `STEPS` | 100 | Number of time steps |
| `REPS` | 3 (5 for J3-fix) | Repetitions per configuration |
| `SIZES` | 128 256 512 | Serial benchmark grid dimensions |
| `RANKS` | Automatic powers of two up to the allocated task count, including the maximum | MPI and PETSc rank configurations |
| `PLACES` | cores | Sets `OMP_PLACES` |
| `BIND` | close | Sets `OMP_PROC_BIND` |
| `EXE` | `./bin/heat_omp` | Selects the standard, native or alternative OpenMP executable |
| `RANKS` (historical multi-node script) | 2 4 8 16 32 | Historical rank configurations; J3-fix defines its cases internally |
| `PLANES` | 32 for J3-fix | Z planes per MPI rank in weak scaling; unset by default in the historical script |
| `BY` | 16 | Number of Y rows per cache block in the blocked OpenMP implementation |
| `PLOT_STEPS` | 100 | Time-step filter used when generating performance plots |

The OpenMP script sets `OMP_NUM_THREADS` for each thread configuration.

Examples:

```bash
N=512 BIND=spread sbatch slurm/run_openmp.sh

RANKS="1 4 16" sbatch slurm/run_mpi.sh

N=256 sbatch --ntasks=32 slurm/run_petsc.sh
```
### Shared-node workloads and timing variability

PR #20 extends the common Slurm job header in slurm/env.sh to record other jobs visible on the executing node at job start.

The header now records:

- Slurm job ID, job name, hostname and start timestamp.
- Git revision.
- Partition, allocated nodes, tasks and CPUs per task.
- Allowed CPU identifiers.
- Other jobs visible on the executing node at startup, including usernames and CPU counts.
- GCC version and loaded modules.

The final CPU correctness evidence is validation job 44314
(all three comparisons PASS at the frozen code).

Always rebuild the required executables after updating the repository and before submitting validation or performance jobs.

The neighbouring-job information is a startup snapshot. It does not measure actual resource utilization, memory bandwidth contention or workload changes during execution. For multi-node jobs, the common header only describes the node executing the batch script.

Use these records together with allowed CPU identifiers, node placement and repeated measurements when interpreting timing variability.

### PETSc performance and technology comparison

The PETSc implementation and comparison against hand-written MPI are integrated into main through PR #17.

Submit the PETSc scaling benchmark from the repository root:

```bash
N=256 STEPS=100 REPS=3 RANKS="1 2 4 8 16 32 64" sbatch slurm/run_petsc.sh
```

The script requests:

- CPU partition, node julia.
- One node and 64 MPI tasks.
- One CPU per task.
- 8G memory and a one-hour time limit.
- Three repetitions per rank configuration.

The script loads PETSc/3.22.5-foss-2023b, configures the runtime library path and builds the PETSc executable.

It also records the MPI launcher and linked MPI/PETSc libraries using which and ldd. Development job 42284 confirmed that the PETSc executable links against the same OpenMPI 4.1.6 installation used by the MPI launcher.

#### PETSc diagnostics

Submit the dedicated diagnostic job:

```bash
sbatch slurm/test_petsc_diag.sh
```

The diagnostic script uses four MPI ranks and reports the
DMDA process grid and PETSc timing information.

PETSc options are passed through the PETSC_OPTIONS environment
variable rather than inserted into the solver's positional
grid arguments.

Inside the appropriate Slurm allocation, with PETSc loaded
and the executable built, the diagnostic commands are:

```bash
PETSC_OPTIONS="-dm_view -options_left 0" $MPIRUN -x PETSC_OPTIONS -np 4 ./bin/heat_petsc 64 64 64 100

PETSC_OPTIONS="-log_view -options_left 0" $MPIRUN -x PETSC_OPTIONS -np 4 ./bin/heat_petsc 64 64 64 100
```

Successful diagnostic evidence is available in job 43540.

Diagnostic runs must be excluded from timed scaling statistics.

#### Controlled PETSc versus MPI comparison

Submit the controlled comparison:

```bash
sbatch slurm/run_petsc_vs_mpi.sh
```

The script requests 64 Slurm CPUs (julia by default) and first
measures serial at the same grid size, then alternates
hand-written MPI and PETSc measurements for each rank count
and repetition within the same allocation. The final run uses
fortran, like the single-node baseline:

```bash
sbatch --nodelist=fortran slurm/run_petsc_vs_mpi.sh
```

The default configuration is a 256^3 grid, 100 time steps,
three repetitions and rank counts from 1 to 64 in powers
of two.

A short functional test is available:

```bash
N=64 REPS=1 sbatch slurm/run_petsc_vs_mpi.sh
```

Functional tests at 64^3: job 43544 (development) and job
44116 (frozen code, with the serial reference in the same job).
Final 256^3 comparison: job 45413 (fortran, commit `6d2c5d8`).

#### Development comparison evidence

| Experiment | Job | Evidence |
| --- | --- | --- |
| PETSc correctness | 41141 | results/logs/validate_petsc_41141.log |
| PETSc strong scaling | 42284 | results/logs/petsc_42284.log |
| Hand-written MPI scaling | 32291 | results/logs/mpi_32291.log |

The development comparison uses a 256^3 grid, 100 time steps and a reported serial reference of 1.593 seconds.

The PETSc and MPI timings originate from separate jobs. Although the MPI library and launcher are consistent, differences in CPU allocation and neighbouring workloads may affect the comparison.

A controlled comparison under equivalent allocation conditions is preferable for final conclusions.

Detailed results are recorded in [results/petsc_vs_mpi_42284.md](results/petsc_vs_mpi_42284.md).

#### Reproduce the PETSc comparison figure

With matplotlib installed in the plotting environment:

```bash
~/plotenv/bin/python scripts/plot_petsc_vs_mpi.py results/logs/petsc_vs_mpi_45413.log
```

This generates results/plots/petsc_vs_mpi_<N>_job<ID>.png and prints a Markdown table.

The script reads one log of `slurm/run_petsc_vs_mpi.sh`, takes the serial reference, MPI and PETSc runs from that same job, and computes the median execution time and the median comm + wait ratio per rank count. For a log without serial runs, add `--serial-from <another log>`; the figure then names the job the reference comes from.

The reported communication metric includes communication
and waiting time on the slowest rank. It is not a direct
measurement of network-transfer time alone.

Compute and communication times are separate maxima across
ranks and need not sum to the reported total execution time.
Any communication-plus-wait ratio must therefore be interpreted
with this limitation.


### Native and cache-blocked OpenMP performance experiments

The native and cache-blocked OpenMP implementations are integrated into main through PR #19.

Build the standard CPU executables:

```bash
source slurm/env.sh
make
```

Build the native executable inside a compute-node allocation:

```bash
sbatch --nodelist=fortran slurm/build_native.sh
```

Wait for the native build job to complete successfully before submitting benchmarks.

#### Final controlled comparison

The final comparison runs everything in one allocation on fortran:
STREAM, serial, then plain, `-march=native` and cache-blocked OpenMP
taking turns for each thread count and repetition (same CPUs, same moment).
The script builds the standard, STREAM and native executables itself.

```bash
sbatch -w fortran slurm/run_compare_blocked.sh
```

| Setting | Value |
| --- | --- |
| Grids | 256^3 and 512^3 (`SIZES`), 100 steps |
| Threads | 1, 2, 4, 8, 16, 32, 64 (`THREADS`) |
| Repetitions | 3 (`REPS`) |
| Placement | `OMP_PLACES=cores`, `OMP_PROC_BIND=spread` |
| Block size | BY = N/64, so 64 y-blocks: BY=4 at 256^3, BY=8 at 512^3 |

The native executable prints the version `openmp`; the script renames its
RESULT lines to `openmp-native`.

Final evidence: job 44127 (commit `867d3a3`). Analysis: [results/andres_optimization.md](results/andres_optimization.md).

#### Development experiments (history)

The N4 development experiments compared standard, native and cache-blocked OpenMP on fortran in separate jobs, using the same allowed CPUs, spread binding and three repetitions per configuration.

The following commands reproduce those development settings. Submit and complete the jobs sequentially to avoid exceeding the student CPU allocation limit.

#### 256^3 experiments

```bash
N=256 STEPS=100 REPS=3 PLACES=cores BIND=spread EXE=./bin/heat_omp sbatch --nodelist=fortran --cpus-per-task=64 slurm/run_openmp.sh

N=256 STEPS=100 REPS=3 PLACES=cores BIND=spread EXE=./bin_native/heat_omp sbatch --nodelist=fortran --cpus-per-task=64 slurm/run_openmp.sh

N=256 STEPS=100 REPS=3 PLACES=cores BIND=spread BY=16 EXE=./bin/heat_omp_blocked sbatch --nodelist=fortran --cpus-per-task=64 slurm/run_openmp.sh
```

#### 512^3 experiments

```bash
N=512 STEPS=100 REPS=3 PLACES=cores BIND=spread EXE=./bin/heat_omp sbatch --nodelist=fortran --cpus-per-task=64 slurm/run_openmp.sh

N=512 STEPS=100 REPS=3 PLACES=cores BIND=spread EXE=./bin_native/heat_omp sbatch --nodelist=fortran --cpus-per-task=64 slurm/run_openmp.sh

N=512 STEPS=100 REPS=3 PLACES=cores BIND=spread BY=16 EXE=./bin/heat_omp_blocked sbatch --nodelist=fortran --cpus-per-task=64 slurm/run_openmp.sh
```

Before running the native executable on another node, verify CPU compatibility with the node on which it was compiled.

#### Serial reference

```bash
SIZES="128 256 512" STEPS=100 REPS=3 sbatch --nodelist=fortran slurm/run_serial.sh
```

Development evidence:

| Grid | Standard OpenMP | Native OpenMP | Blocked OpenMP |
| --- | --- | --- | --- |
| 256^3 | 42272 | 42273 | 42274 |
| 512^3 | 42275 | 42276 | 42277 |

Serial reference: job 42285.

Detailed results are recorded in [results/andres_optimization.md](results/andres_optimization.md).

These commands reproduce the documented settings, but Slurm may assign different CPU identifiers or neighbouring workloads. Inspect the job headers before comparing timings.

#### Cache-blocking parameter

The environment variable BY controls the number of Y rows per block. Its default value is 16.

The development experiments evaluated BY values of 8, 16, 32 and 64 on a 512^3 grid.

| BY | Number of Y-blocks |
| ---: | ---: |
| 8 | 64 |
| 16 | 32 |
| 32 | 16 |
| 64 | 8 |

When the number of OpenMP threads exceeds the number of available Y-blocks, some threads remain idle.

The implementation prints the block size, number of blocks and thread count in the job log. BY is not included in the structured RESULT line, so preserve the original logs and record the block size when comparing benchmarks.

Development evidence:

- Job 41703: numerical correctness validation.
- Job 41708: reference benchmark.
- Jobs 41709-41712: BY parameter sweep.
- Jobs 42274 and 42277: N4 development comparisons using BY=16.

The final comparison (job 44127) uses BY = N/64 instead, so that 64 threads all get work.

### CPU profiling

Build the standard CPU executables before submitting the profiling job:

```bash
source slurm/env.sh
make
sbatch slurm/profile.sh
```

The profiling script performs:

- gprof analysis of the serial solver on a 256^3 grid over 100 steps.
- Cachegrind analysis of the serial solver on a 256^3 grid over 5 steps.
- Cachegrind analysis of standard OpenMP with one thread.
- Cachegrind analysis of blocked OpenMP with one thread and BY=16.
- Cachegrind simulation at 512^3 (3 steps, one thread) with a 2 MiB last-level cache, about one core's share of the L3: standard OpenMP against blocked OpenMP with BY=8.

The script loads Valgrind/3.23.0-gompi-2023b and simulates a 32 MiB last-level cache (2 MiB for the 512^3 simulation) with 16-way associativity and 64-byte cache lines.

Hardware performance counters are restricted on SciTech (`perf_event_paranoid=4`). Cachegrind provides simulated cache statistics rather than direct hardware measurements.

Final profiling evidence: job 44128 (commit `867d3a3`). Development: jobs 32297, 42279 and 43990.

With the 32 MiB cache at 256^3, blocking did not reduce last-level misses: the three planes the stencil needs already fit. With the 2 MiB cache at 512^3, where they do not fit, blocking reduced last-level read misses from 166.8 million to 79.5 million (job 44128). This supports the locality explanation, but it is a simulation of one thread, not a hardware measurement.

Profiling outputs are written to results/profiling/. Preserve the profiling job log and do not include profiling runs in the performance benchmark dataset.

### Extended-step OpenMP experiment

To reproduce the extended-step OpenMP experiment (development job 41136;
rerun at the frozen code: job 44134, commit `867d3a3`):

```bash
N=128 STEPS=1000 BIND=spread sbatch --nodelist=julia --cpus-per-task=64 slurm/run_openmp.sh
```

This uses:

- Grid size: 128^3.
- Time steps: 1000.
- Repetitions: 3.
- Thread counts: 1, 2, 4, 8, 16, 32 and 64.
- `OMP_PLACES=cores`.
- `OMP_PROC_BIND=spread`.
- Node: julia.

Supporting evidence:

- [Frozen-code rerun log](results/logs/openmp_44134.log)
- [Raw experiment log](results/logs/openmp_41136.log)
- [Processed CSV](results/csv/alesia_openmp_128_1000.csv)
- [Experimental findings and limitations](results/alesia_fullnode.md)

### Multi-node MPI experiments

The recommended reproduction procedure is
`slurm/run_j3fix.sh`, merged through PR #23.

The revised experiment executes single-node and two-node
cases as sequential Slurm steps within one two-node allocation,
reducing differences associated with separate batch jobs.

The historical `slurm/run_mpi_multinode.sh` script and its
logs remain available for provenance but are not the
recommended final comparison.

#### Build and submit

From the repository root:

```bash
source slurm/env.sh
make
sbatch -w julia,fortran slurm/run_j3fix.sh
```

#### Default resource configuration

| Resource | Configuration |
| --- | --- |
| Partition | cpu |
| Compute nodes | julia and fortran |
| Nodes | 2 |
| Tasks per node | 16 |
| Total allocated Slurm CPUs | 32 |
| CPUs per task | 1 |
| Memory per node | 8G |
| Time limit | 30 minutes |
| N | 256 |
| STEPS | 100 |
| REPS | 5 |
| PLANES | 32 |

Five repetitions are used because shared-node timing
variability was observed during development (job 42544).

#### Strong and weak scaling configurations

The strong-scaling workload remains fixed at N x N x N.
For weak scaling, the Z dimension is PLANES multiplied by
the number of MPI ranks.

| Nodes used | MPI ranks | Strong-scaling grid | Weak-scaling grid |
| --- | ---: | --- | --- |
| 1 | 1 | 256 x 256 x 256 | 256 x 256 x 32 |
| 1 | 16 | 256 x 256 x 256 | 256 x 256 x 512 |
| 2 | 16 | 256 x 256 x 256 | 256 x 256 x 512 |
| 2 | 32 | 256 x 256 x 256 | 256 x 256 x 1024 |

The script also repeats both single-node 16-rank cases
using the ob1/vader MPI settings.

All configurations use the Slurm srun launcher with ranks
distributed evenly across the participating nodes and
CPU binding disabled.

The 16-rank comparison (final job 44313; development job
42570) uses the same number of physical cores within the
same job. The recorded CPU
affinities are consistent with eight physical cores and
their SMT siblings, distributed differently between the
one-node and two-node cases.

This does not mean that identical physical CPUs are used,
or that competing workloads remain constant throughout
the experiment.

#### MPI transport settings and timing interpretation

The additional single-node comparison uses:

```bash
OMPI_MCA_pml=ob1
OMPI_MCA_btl=self,vader,tcp
```

These are the corresponding transport settings from
the MPIRUN configuration. On one node, vader provides
shared-memory communication; this is not a test of the
inter-node TCP network.

The reported communication metric is
**comm + wait (slowest rank)**, not pure network transfer time.

Compute and communication measurements can be maxima
from different ranks and must not be interpreted as
additive components of total execution time.

Reported timing ratios use the median of the individual
per-run ratios.

#### Final evidence

Job 44313 (commit `867d3a3`, fortran and julia), validated by
job 44314 at the same commit. The figure
`results/plots/multinode_scaling.png` is drawn from this job.

Slurm reports job 44313 as COMPLETED, but one of the five runs
in each two-node case crashed inside UCX on julia. The plotting
script and the report use the four valid runs per two-node case;
every single-node case has five.

#### Development evidence (history)

| Job ID | Experiment |
| --- | --- |
| 42544 | Initial controlled comparison and timing variability investigation |
| 42570 | Revised strong and weak scaling, five repetitions per configuration (commit `578978c`) |
| 42003 | Network transport and RDMA device investigation |
| 41359, 41363 | Multi-node configurations with UCX failures |

Raw evidence:
[results/logs/j3fix_42570.log](results/logs/j3fix_42570.log).

Earlier strong-scaling jobs 41335, 41339 and 41359,
and weak-scaling jobs 42005 and 42006, are retained as
historical evidence. They are superseded by the controlled
same-job comparison.

#### Network configuration and limitations

Network diagnostics in job 42003 reported heterogeneous
transport capabilities:

| Node | Reported network transport capabilities |
| --- | --- |
| fortran | TCP; no RDMA transport reported |
| julia | TCP; no RDMA transport reported |
| haskell | TCP and ud_verbs; RDMA devices irdma0 through irdma3 |

The diagnostic also recorded exit code 2 for the julia
task when checking the unavailable `/sys/class/infiniband`
path.

The revised multi-node experiment therefore uses fortran
and julia, whose reported inter-node transport is TCP.
The diagnostic does not establish the precise cause of
the earlier UCX failures.

Three-node experiments involving haskell encountered
UCX failures (jobs 41359 and 41363), and one run in five
per two-node case crashed on julia in the final job 44313.
After our final runs, the instructor and cluster support
traced the crashes to UCX and suggested a workaround, which
ran 25 times without a crash in their test. For any new
multi-node run, add these two lines to the Slurm script
before the first `srun`:

```bash
export OMPI_MCA_pml=ob1
export OMPI_MCA_btl=self,vader,tcp
```

`slurm/run_j3fix.sh` sets them only for its final
single-node ob1/vader cases, so its two-node cases in job
44313 used UCX. Check every log for crashes, even when
Slurm reports the job as completed.

Three-node scaling is excluded from the final performance
comparison. Failed or incomplete configurations must not
be presented as successful performance measurements.

See [network diagnostics](results/logs/netcheck_42003.log)
for the original output.

Shared-node workloads and differences in CPU placement
remain potential sources of timing variability.

### Cluster resource restrictions

Check available resources and account limits before submitting larger experiments:

```bash
sinfo -N -o "%N %P %c %m"

sacctmgr show assoc where user=$USER format=User,Account,Partition,QOS,MaxTRES,GrpTRES

sacctmgr show qos format=Name,MaxTRESPU,MaxTRESPJ,GrpTRES
```

The student QoS limits the account to 64 allocated Slurm CPUs per user.

On 7 December 2026, the course professor confirmed that the team should proceed with the available results and explicitly document this restriction. A full-node allocation was not confirmed.

A 256-CPU OpenMP submission, job 41135, was blocked by `QOSMaxCpuPerUserLimit` and subsequently cancelled.

Final experiments must remain within the 64-CPU limit. Full-node experiments and two-node experiments requesting 64 CPUs per node are outside the permitted allocation.

Allocated logical CPUs must not automatically be interpreted as distinct physical cores. The CPU affinity recorded in each job log should be considered when interpreting scaling results.

### Job monitoring and logs

Check the status of submitted jobs:

```bash
squeue -u "$USER"
```

Inspect completed job information, replacing `JOBID` with the actual job ID:

```bash
sacct -j JOBID --format=JobID,State,Elapsed,AllocCPUS,NodeList,ExitCode
```

Wait for the submitted jobs to finish before collecting their results.

Logs are stored in:

```text
results/logs/<jobname>_<jobid>.log
```

The common environment script records the job ID, node, Git revision, partition, CPU allocation, CPU affinity, GCC version and initially loaded modules.

## 7. Results and plots

### Collect benchmark results

```bash
python3 scripts/collect.py
```

This extracts RESULT records into `results/csv/results.csv`.
STREAM measurements are collected separately into
`results/csv/stream.csv`.

Retain the original Slurm logs as the primary experimental
evidence. Generated CSV files and figures must remain
traceable to their source job IDs.

To collect a specific experiment separately:

```bash
python3 scripts/collect.py 'results/logs/openmp_41136.log' results/csv/alesia_openmp_128_1000.csv
```

### Install plotting dependencies

The collection script uses the Python standard library. The plotting script additionally requires matplotlib.

If matplotlib is unavailable on the SciTech login node, create a Python virtual environment:

```bash
python3 -m venv ~/plotenv
~/plotenv/bin/pip install matplotlib
```

### Generate plots

Collect the benchmark records before generating figures:

```bash
python3 scripts/collect.py
```

The plotting script requires explicit benchmark job IDs
to prevent unrelated experimental allocations from being
combined accidentally.

Final figures from the controlled baseline on fortran
(job 44119), one call per grid size:

```bash
~/plotenv/bin/python scripts/plot.py --jobs 44119 --n 256
~/plotenv/bin/python scripts/plot.py --jobs 44119 --n 128
~/plotenv/bin/python scripts/plot.py --jobs 44119 --n 512
```

This writes the OpenMP, MPI and speedup-versus-STREAM figures
with `_job44119` in their names. The historical 256^3 OpenMP
development figure comes from
`~/plotenv/bin/python scripts/plot.py --jobs 32290 --n 256`.

The speedup and efficiency table is produced with
`python3 scripts/efficiency.py --jobs 44118 44119 44127 44134`
(`results/csv/efficiency.csv`).

Generate separate figures for each compute node. Do not
combine results from different nodes into a single
scaling series.

The script filters records by grid size and time-step
count and calculates median performance values.

Plots are written to `results/plots/`. Filenames include
the grid size and selected job IDs.

The `--all-jobs` option is intended for exploratory
analysis, not controlled final performance comparisons.

Alternatively, copy the collected CSV files to a local
computer with Python and matplotlib installed.

### Generate multi-node MPI plots

The dedicated plotting script reads one controlled
J3-fix experiment log directly rather than using the
collected CSV.

To reproduce the final figure (job 44313):

```bash
~/plotenv/bin/python scripts/plot_multinode.py results/logs/j3fix_44313.log
```

The development figure came from `results/logs/j3fix_42570.log`.

The output is:

`results/plots/multinode_scaling.png`

The figure contains two panels:

- Strong scaling: 256^3 grid, 100 time steps, one and two nodes.
- Weak scaling: 256 x 256 x (32 * ranks), 100 time steps, one and two nodes.

Both panels report median total execution time and
comm + wait (slowest rank), including the single-node
ob1/vader comparison. The script also prints every median
it plots, with the number of valid runs.

The current plotting script labels the default grid
dimensions and time-step count explicitly. Use the
default experiment configuration to avoid incorrect
figure labels.

The output filename is fixed. Preserve existing figures
before generating a replacement.

The PLOT_STEPS variable applies to scripts/plot.py,
not to scripts/plot_multinode.py.

### Time-step filtering and interpretation of speedup

The plotting script filters experimental records using
the `PLOT_STEPS` environment variable.

By default, only experiments with 100 time steps are
included.

To reproduce the extended-step OpenMP development
experiment from job 41136:

```bash
PLOT_STEPS=1000 ~/plotenv/bin/python scripts/plot.py --jobs 41136 --n 128
```

This prevents validation runs and extended-step experiments
from being mixed with standard performance measurements.

When a matching serial reference is available in the
selected records, speedup is calculated relative to that
serial reference.

Otherwise, the corresponding implementation's one-worker
measurement is used as the reference and must be identified
as such.

For job 41136, speedup is relative to the one-thread
OpenMP median, not the serial implementation.

Plot filenames include job IDs and grid size but do not
include the number of time steps. Preserve existing
figures before plotting another time-step configuration
from the same job.

MPI communication timings include waiting time and must
be described as communication plus wait on the slowest
rank, rather than pure network communication.

### Measured speedup and memory-bandwidth model

Memory bandwidth must be measured on each compute node within
the same Slurm job as the corresponding solver benchmarks
using the controlled baseline experiment (V4).

The baseline script records STREAM Copy and Triad bandwidth
alongside serial, OpenMP and MPI performance measurements.

The plotting script uses the measured STREAM Copy bandwidth
from the selected benchmark job or jobs.

A lower-bound memory traffic model assumes 16 bytes per
interior cell update: one double-precision read and one
double-precision write under ideal data reuse.

Actual memory traffic may be higher. Write allocation can
increase the estimated traffic to approximately 24 bytes
per update.

Effective bandwidth calculated using 16 bytes per update
is therefore a model-based estimate, not a direct hardware
measurement.

Any bandwidth-derived speedup reference is specific to the
selected workload, node and measurement conditions. It must
not be interpreted as a universal performance ceiling.

Final values (job 44119, fortran): STREAM Copy 238.8 GB/s and
Triad 213.7 GB/s; at 16 bytes per update this allows at most
12.47x the serial speed at 256^3, and the best OpenMP run
reaches 9.45x (76% of that limit).

## 8. Final results and reproducibility

### Frozen code

All final experiments ran at one of four commits: `3e68b90`, `867d3a3`, `2373d4b` and `6d2c5d8`.
The code is identical at all four, and at the submission revision:

```bash
git diff --stat 3e68b90 867d3a3 -- src tools Makefile slurm/env.sh   # prints nothing
git diff --stat 3e68b90 2373d4b -- src tools Makefile slurm/env.sh   # prints nothing
git diff --stat 3e68b90 6d2c5d8 -- src tools Makefile slurm/env.sh   # prints nothing
```

The later commits only add logs, results and documentation.

### Final jobs

Each log records its job ID, commit, node, allowed CPUs, other users' jobs at start and loaded modules.
Resource records from `sacct` are in `results/sacct/<job ID>.txt`.

| Experiment | Job | Commit | Node | Submit command | Log |
| --- | --- | --- | --- | --- | --- |
| CPU validation (OpenMP, blocked OpenMP, MPI) | 44314 | 867d3a3 | fortran | `sbatch slurm/validate.sh` | [validate_44314](results/logs/validate_44314.log) |
| PETSc validation (1, 4, 8 ranks) | 44117 | 2373d4b | julia | `sbatch slurm/validate_petsc.sh` | [validate_petsc_44117](results/logs/validate_petsc_44117.log) |
| Single-node baseline: STREAM, serial, OpenMP, MPI (used in the report) | 44119 | 3e68b90 | fortran | `sbatch -w fortran slurm/run_baseline_job.sh` | [baseline_44119](results/logs/baseline_44119.log) |
| Same baseline on julia (not used: node shared with other jobs) | 44118 | 3e68b90 | julia | `sbatch -w julia slurm/run_baseline_job.sh` | [baseline_44118](results/logs/baseline_44118.log) |
| CPU optimisation: plain, `-march=native`, blocked OpenMP | 44127 | 867d3a3 | fortran | `sbatch -w fortran slurm/run_compare_blocked.sh` | [compare_blocked_44127](results/logs/compare_blocked_44127.log) |
| Profiling: gprof and Cachegrind | 44128 | 867d3a3 | julia | `sbatch slurm/profile.sh` | [profile_44128](results/logs/profile_44128.log) |
| Extended-step OpenMP, 128^3, 1,000 steps | 44134 | 867d3a3 | julia | `N=128 STEPS=1000 BIND=spread sbatch --nodelist=julia --cpus-per-task=64 slurm/run_openmp.sh` | [openmp_44134](results/logs/openmp_44134.log) |
| Multi-node MPI, strong and weak scaling | 44313 | 867d3a3 | fortran, julia | `sbatch -w julia,fortran slurm/run_j3fix.sh` | [j3fix_44313](results/logs/j3fix_44313.log) |
| PETSc vs MPI test, 64^3 | 44116 | 2373d4b | julia | `N=64 REPS=1 sbatch slurm/run_petsc_vs_mpi.sh` | [petsc_vs_mpi_44116](results/logs/petsc_vs_mpi_44116.log) |
| PETSc vs MPI, 256^3 | 45413 | 6d2c5d8 | fortran | `sbatch --nodelist=fortran slurm/run_petsc_vs_mpi.sh` | [petsc_vs_mpi_45413](results/logs/petsc_vs_mpi_45413.log) |
| OpenACC validation, measurements and Nsight Systems | 45105 | 3e68b90 | haskell | `sbatch slurm/run_gpu_measure.sh` | [gpu_measure_45105](results/logs/gpu_measure_45105.log) |

Run the validation jobs one after another: they write the same serial reference file.
Job 44313 is reported as COMPLETED by Slurm, but one run per two-node case crashed inside UCX;
the report uses the four valid runs per case (see section 6, Multi-node MPI experiments).

### Figures and tables from the final jobs

```bash
python3 scripts/collect.py
python3 scripts/efficiency.py --jobs 44118 44119 44127 44134          # results/csv/efficiency.csv
for n in 128 256 512; do ~/plotenv/bin/python scripts/plot.py --jobs 44119 --n $n; done
~/plotenv/bin/python scripts/plot_multinode.py results/logs/j3fix_44313.log
bash scripts/sacct_records.sh 44116 44117 44118 44119 44127 44128 44134 44313 44314 45105
```

### Fresh-clone verification

From a new clone of the submission revision: build, then run both validation jobs in order.

```bash
git clone https://github.com/dakoalesia1-boop/hpc-heat-diffusion.git fresh && cd fresh
source slurm/env.sh && make && make stream
J=$(sbatch --parsable slurm/validate.sh)
sbatch --dependency=afterany:$J slurm/validate_petsc.sh
```

Fresh-clone jobs at commit `6d2c5d8`: CPU validation 45411 (ALL VERSIONS MATCH SERIAL) and PETSc validation 45412 (PETSC MATCHES SERIAL, np=1, 4 and 8); logs in `results/logs/`.

### Submission

The final submission is identified by the Git tag `v1.1-final` (`v1.0-final` marks the first submission build, before the final consistency pass). The submission revision may include documentation, experimental logs and report updates committed after the experimental freeze.

Final experiments must record:

- Git revision and release tag.
- Compiler versions and compilation flags.
- Library and module versions.
- Slurm resource requests and job IDs.
- Grid dimensions, time steps and repetitions.
- Input data generation and initial conditions.
- Exact submission commands and environment variables.
- Raw logs, processed CSV files and corresponding plots.

Historical development experiments are retained as supporting evidence but must be distinguished from final frozen-revision results.

Every reported experimental number should be traceable to its corresponding job ID.

## 9. Rebuilding the report and slides

No cluster access is needed for this step; it uses only the logs in `results/logs/`.

```bash
python3 scripts/verify_report_numbers.py      # recomputes every number quoted in the report; must print "0 failed"
python3 scripts/plot_petsc_vs_mpi.py results/logs/petsc_vs_mpi_45413.log   # PETSc vs MPI figure (needs matplotlib)
python3 scripts/plot_summary.py               # summary figure (needs matplotlib)
bash scripts/build_report_latex.sh            # docs/submission/Group05_Part2_Final_Report.pdf and docs/submission/Group05_Final_Slides.pdf (XeLaTeX)
```
