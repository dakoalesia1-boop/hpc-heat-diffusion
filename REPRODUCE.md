# REPRODUCE.md

How to reproduce our experiments on the SciTech cluster. Run every command from the repository root.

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

GPU jobs 42286 and 41671 confirm NVIDIA nvc 25.7-0, the nvhpc/25.7 module and the availability of Nsight Systems (nsys).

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

This compares the PETSc implementation using one and four MPI ranks against the serial reference.

Expected output:

```text
PETSC MATCHES SERIAL (np=1 and np=4)
```

Run the two validation jobs sequentially because both scripts write to the same serial reference file in `results/validation/`.

### Existing validation evidence

| Validation | Job ID | Maximum absolute difference | Result |
| --- | --- | --- | --- |
| OpenMP and MPI against serial | [41133](results/logs/validate_41133.log) | 0.000e+00 | PASS |
| PETSc, one MPI rank | [41141](results/logs/validate_petsc_41141.log) | 0.000e+00 | PASS |
| PETSc, four MPI ranks | [41141](results/logs/validate_petsc_41141.log) | 0.000e+00 | PASS |
| Cache-blocked OpenMP | [41703](results/logs/validate_41703.log) | 0.000e+00 | PASS |
| OpenMP, blocked OpenMP and MPI | [43537](results/logs/validate_43537.log) | 0.000e+00 for all three comparisons | PASS |

These are development-stage validation results.

The PETSc validation log records a Git revision that predates the PETSc implementation commit. Therefore, the log demonstrates numerical agreement but does not establish reproducibility from that recorded revision alone.

All final implementations must be validated again at the frozen Git revision before collecting final performance results.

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

The validation must be repeated after integration at the frozen Git revision.

### Verified GPU hardware and compiler environment

| Property | haskell | julia |
| --- | --- | --- |
| GPU | NVIDIA RTX 6000 Ada Generation | NVIDIA RTX PRO 6000 Blackwell Server Edition |
| Reported GPU memory | 49140 MiB | 97887 MiB |
| Compiler | nvc 25.7-0 | nvc 25.7-0 |
| Module | nvhpc/25.7 | nvhpc/25.7 |
| Nsight Systems | Available | Available |
| Evidence job | 42286 | 41671 |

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

The updated implementation was validated in job 42286,
at Git revision `6ca9e12`, before performance measurements.

| Implementation | Maximum absolute difference | Tolerance | Job |
| --- | --- | --- | --- |
| OpenACC naive | 2.132e-14 | 1.0e-10 | 42286 |
| OpenACC persistent data region | 2.132e-14 | 1.0e-10 | 42286 |

Both comparisons passed at 64^3 and 200 time steps.

These are development-stage results. Validation and performance
measurements must be repeated at the frozen revision.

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

Development evidence is available in
`results/logs/gpu_measure_42286.log` and `results/kohana_gpu.md`
(PR #24).

The historical CPU comparisons in the development analysis are
provisional. Final CPU-versus-GPU comparisons must use the
updated controlled CPU baseline experiments.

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
| Multi-node MPI strong scaling | `sbatch slurm/run_mpi_multinode.sh` | 256^3, 2 nodes, 2–32 ranks |
| Multi-node MPI weak scaling | `PLANES=32 RANKS="16 32" sbatch slurm/run_mpi_multinode.sh` | 256 x 256 x (32 * ranks), 2 nodes |
| Multi-node availability | `sbatch slurm/check_multinode.sh` | Two-node check |
| GPU availability | `sbatch slurm/check_gpu.sh` | GPU and compiler check |
| NVIDIA compiler verification | `sbatch slurm/check_nvhpc.sh` | GPU and NVIDIA HPC SDK verification |
| OpenACC build and validation | `sbatch slurm/run_gpu.sh` | 64^3, 200 steps, 1 GPU |
| OpenACC performance and profiling | `sbatch slurm/run_gpu_measure.sh` | Three grid sizes, extended-step experiment, 1 GPU |
| Cache-blocked OpenMP | `EXE=./bin/heat_omp_blocked sbatch slurm/run_openmp.sh` | 256^3, 1–16 threads, BY=16 |

The native build and cache-blocked OpenMP implementations are integrated into the main branch (PR #19).

The multi-node MPI strong- and weak-scaling implementations and development evidence have been merged through PR #9 and PR #14.

The OpenACC implementation, validation script and performance measurement script have been merged. Updated development validation, measurements and profiling completed in job 42286 (PR #24). Frozen-revision measurements remain pending.

The default benchmark configuration uses 100 time steps and three repetitions.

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
| Multi-node MPI | 2 | 32 | 1 | 8G | 30 min |
| Cache-blocked OpenMP | 1 | 1 | 16 | 4G | 30 min |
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

Development job 43539 confirms that the controlled baseline
script was tested successfully. It is not a final performance
baseline.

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
| `REPS` | 3 | Repetitions per configuration |
| `SIZES` | 128 256 512 | Serial benchmark grid dimensions |
| `RANKS` | Automatic powers of two up to the allocated task count, including the maximum | MPI and PETSc rank configurations |
| `PLACES` | cores | Sets `OMP_PLACES` |
| `BIND` | close | Sets `OMP_PROC_BIND` |
| `EXE` | `./bin/heat_omp` | Selects the standard, native or alternative OpenMP executable |
| `RANKS` (multi-node) | 2 4 8 16 32 | MPI rank configurations for the multi-node script |
| `PLANES` | Unset | Enables weak scaling when set; Z dimension equals PLANES multiplied by total MPI ranks |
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

Updated development validation job 43537 passed all three
CPU numerical comparisons. Use this successful validation
as the current development correctness evidence.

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

The script requests 64 Slurm CPUs on julia and alternates
hand-written MPI and PETSc measurements for each rank count
and repetition within the same allocation.

The default configuration is a 256^3 grid, 100 time steps,
three repetitions and rank counts from 1 to 64 in powers
of two.

A short functional test is available:

```bash
N=64 REPS=1 sbatch slurm/run_petsc_vs_mpi.sh
```

Development job 43544 provides successful functional-test
evidence. The final 256^3 comparison will be performed at
the frozen revision.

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
~/plotenv/bin/python scripts/plot_petsc_vs_mpi.py
```

This generates results/plots/petsc_vs_mpi_256.png.

The script reads the two development logs directly, selects the last three results per rank configuration and computes median execution and communication times.

The reported communication metric includes communication
and waiting time on the slowest rank. It is not a direct
measurement of network-transfer time alone.

Compute and communication times are separate maxima across
ranks and need not sum to the reported total execution time.
Any communication-plus-wait ratio must therefore be interpreted
with this limitation.

The serial reference and input log paths are currently hardcoded. Update them when producing the final frozen-revision figure.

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

The N4 development experiments compared standard, native and cache-blocked OpenMP on fortran, using the same allowed CPUs, spread binding and three repetitions per configuration.

The following commands reproduce the documented benchmark settings. Submit and complete the jobs sequentially to avoid exceeding the student CPU allocation limit.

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
- Jobs 42274 and 42277: final N4 development comparisons using BY=16.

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

The script loads Valgrind/3.23.0-gompi-2023b and simulates a 32 MiB last-level cache with 16-way associativity and 64-byte cache lines.

Hardware performance counters are restricted on SciTech. Cachegrind provides simulated cache statistics rather than direct hardware measurements.

Profiling evidence: job 42279.

The one-thread Cachegrind experiment did not demonstrate a reduction in last-level cache misses from blocking. Therefore, the observed parallel performance improvement should not be attributed to reduced cache misses without further evidence.

Profiling outputs are written to results/profiling/. Preserve the profiling job log and do not include profiling runs in the performance benchmark dataset.

All development performance results remain subject to frozen-revision verification.

### Extended-step OpenMP experiment

To reproduce the extended-step OpenMP experiment from job 41136:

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

- [Raw experiment log](results/logs/openmp_41136.log)
- [Processed CSV](results/csv/alesia_openmp_128_1000.csv)
- [Experimental findings and limitations](results/alesia_fullnode.md)

### Multi-node MPI experiments

Multi-node MPI experiments use `slurm/run_mpi_multinode.sh` with the Slurm `srun` launcher.

The existing single-node MPI script uses `mpirun`, whereas the multi-node script uses Slurm's PMIx integration.

The multi-node launcher is constructed as:

```bash
srun -n "$P" --ntasks-per-node="$PPN" --cpu-bind=none
```

Here, `P` is the total number of MPI ranks and `PPN` is the number of ranks per node.

Ranks are distributed evenly across the allocated nodes. Rank configurations that are not divisible by the number of nodes are skipped.

#### Default resource configuration

| Resource | Configuration |
| --- | --- |
| Partition | cpu |
| Nodes | 2 |
| Tasks per node | 16 |
| CPUs per task | 1 |
| Memory per node | 8G |
| Time limit | 30 minutes |
| Grid size | 256^3 |
| Time steps | 100 |
| Repetitions | 3 |
| Default ranks | 2, 4, 8, 16, 32 |

#### Two-node strong scaling

```bash
N=256 sbatch slurm/run_mpi_multinode.sh
```

```bash
N=512 sbatch slurm/run_mpi_multinode.sh
```

#### Single-node baseline using the same launcher

```bash
N=256 RANKS="2 4 8 16" sbatch --nodes=1 slurm/run_mpi_multinode.sh
```

Using the same launcher for single-node and multi-node measurements helps separate the effects of distributed execution from launcher-related performance differences.

#### Three-node scaling

```bash
N=256 RANKS="3 6 12 24 48" sbatch --nodes=3 slurm/run_mpi_multinode.sh
```

All submissions must respect the account's CPU allocation limit.

#### Weak scaling

The `PLANES` environment variable enables weak scaling by increasing the Z dimension proportionally to the number of MPI ranks.

When `PLANES` is unset, the workload remains a fixed cubic grid of N x N x N cells.

When `PLANES` is set, the workload becomes:

- X dimension: N.
- Y dimension: N.
- Z dimension: PLANES multiplied by the number of MPI ranks.

The development weak-scaling experiments used N=256, PLANES=32, 100 time steps and three repetitions per configuration.

Single-node weak scaling, corresponding to job 42005:

```bash
N=256 PLANES=32 STEPS=100 REPS=3 RANKS="1 2 4 8 16" sbatch --nodes=1 --nodelist=julia slurm/run_mpi_multinode.sh
```

Two-node weak scaling, corresponding to job 42006:

```bash
N=256 PLANES=32 STEPS=100 REPS=3 RANKS="16 32" sbatch --nodes=2 --nodelist=fortran,julia slurm/run_mpi_multinode.sh
```

These commands reconstruct the configurations recorded in the development logs.

| MPI ranks | Grid dimensions |
| --- | --- |
| 1 | 256 x 256 x 32 |
| 2 | 256 x 256 x 64 |
| 4 | 256 x 256 x 128 |
| 8 | 256 x 256 x 256 |
| 16 | 256 x 256 x 512 |
| 32 | 256 x 256 x 1024 |

Each rank receives 32 Z planes, keeping the nominal grid volume per rank constant.

Ideal weak scaling would maintain approximately constant execution time as the total workload and number of MPI ranks increase proportionally.

The development logs show increasing execution times as rank counts increase.

Job 42005 records Git revision `600ba03`, which predates the committed weak-scaling script modification. Job 42006 records revision `31212ab`. Both experiments must therefore be treated as development-stage evidence rather than frozen-revision results.

#### Development evidence

| Job ID | Experiment |
| --- | --- |
| 41287 | Initial two-node MPI verification |
| 41329 | Two-node srun launcher verification |
| 41335 | Two-node scaling, 256^3 |
| 41338 | Two-node scaling, 512^3 |
| 41339 | Single-node baseline using srun |
| 41358 | Single-node mpirun comparison |
| 41359 | Multi-node experiment with observed UCX failures |
| 41363 | Multi-node experiment with observed UCX failures |
| 41376 | Single-node comparison for investigating the failures |
| 42003 | Network transport and RDMA device investigation |
| 42005 | Single-node weak scaling on julia |
| 42006 | Two-node weak scaling on fortran and julia |

Some multi-node configurations involving the haskell node experienced UCX failures. Comparable rank configurations completed on one node, suggesting a possible cluster communication or runtime issue. The exact cause has not been conclusively established.

#### Network configuration and limitations

The network investigation in job 42003 reported different communication capabilities across the compute nodes:

| Node | Reported network transport capabilities |
| --- | --- |
| fortran | TCP; no RDMA transport reported |
| julia | TCP; no RDMA transport reported |
| haskell | TCP and ud_verbs; RDMA devices irdma0 through irdma3 |

These observations indicate heterogeneous network capabilities across the cluster.

The network investigation also recorded an exit code of 2 for the julia task when checking the unavailable `/sys/class/infiniband` path.

The network configuration provides context for interpreting multi-node communication overhead and the observed UCX failures. However, the available evidence does not conclusively establish the exact cause of those failures.

See `results/logs/netcheck_42003.log` for the original diagnostic output.

Incomplete or failed configurations must not be presented as successful performance measurements.

The multi-node experiment script is integrated into the main branch. Final measurements must be repeated or confirmed at the frozen revision.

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

For example, reproduce the historical 256^3 OpenMP
development experiment:

```bash
~/plotenv/bin/python scripts/plot.py --jobs 32290 --n 256
```

For the final controlled baseline, replace the example
job ID with the corresponding frozen-revision job ID.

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

The dedicated multi-node plotting script reads the original experimental logs directly rather than using the collected CSV.

From the repository root, using the matplotlib environment:

```bash
~/plotenv/bin/python scripts/plot_multinode.py
```

The output figure is:

`results/plots/multinode_scaling.png`

The figure contains two panels:

- Strong scaling: 256^3 grid, 100 time steps, across one, two and three nodes.
- Weak scaling: 256 x 256 x (32 * ranks), 100 time steps, across one and two nodes.

Both panels show median total execution time and median communication time.

The development figure uses the following experimental logs:

| Experiment | Job IDs |
| --- | --- |
| Strong scaling | 41339, 41335, 41359 |
| Weak scaling | 42005, 42006 |

The three-node strong-scaling series is incomplete because some configurations failed.

The script uses explicitly listed log filenames. To generate final frozen-revision figures, these references must be updated to the corresponding final experimental logs.

The `PLOT_STEPS` variable applies to `scripts/plot.py`, not to `scripts/plot_multinode.py`.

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

Final bandwidth and speedup values will be obtained from
the frozen-revision controlled baseline experiments.

## 8. Final results and reproducibility

Final performance experiments must record the frozen experimental Git revision.

The final submission will additionally be identified by the Git tag `v1.0-final`, once created by the team. The submission revision may include documentation, experimental logs and report updates committed after the experimental freeze.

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
