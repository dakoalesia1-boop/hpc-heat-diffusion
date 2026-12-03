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
- `bin/heat_mpi`
- `bin/compare_fields`

The default compiler flags are `-O3 -std=c11 -Wall -Wextra`, with `-fopenmp` added for OpenMP. MPI is compiled using `mpicc`.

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

To avoid compiling architecture-specific instructions for the wrong CPU, the native OpenMP executable is built directly on the julia compute node.

Submit the native build:

```bash
sbatch slurm/build_native.sh
```

The build job executes:

```bash
make BIN=bin_native ARCH=-march=native omp
```

| Resource | Configuration |
| --- | --- |
| Partition | cpu |
| Node | julia |
| Tasks | 1 |
| CPUs per task | 4 |
| Memory | 2G |
| Time limit | 5 minutes |

The resulting executable is `bin_native/heat_omp`.

The standard executable remains available in `bin/heat_omp`, allowing comparison between the default and architecture-specific builds.

Development evidence: native build job 41416 and native benchmark job 41417.

These instructions depend on the native build script and executable override being integrated into the main branch.

### Cache-blocked OpenMP build

The cache-blocked implementation is maintained in `src/heat_omp_blocked.c`.

After the cache-blocked implementation is merged into the main branch, build it using:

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

The blocked implementation is included in the default `make` target on the optimization branch.

Integration status: the implementation and build target are currently available on the `andres-optimization` branch. These instructions must be verified against the final merged Makefile.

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

The GPU executables are compiled inside the GPU allocation by `slurm/run_gpu.sh`, using:

```bash
module load nvhpc/25.7
make -B acc
```

The compiler is `nvc`, with the following flags:

```text
-O3 -acc -Minfo=accel
```

The naive implementation additionally uses `-DACC_NAIVE`.

The GPU job records the NVIDIA compiler version, GPU model, GPU memory capacity and accelerator compilation diagnostics in its Slurm output log.

Submit the GPU build and validation job from the repository root:

```bash
sbatch slurm/run_gpu.sh
```

Do not run the GPU executables directly on the login node.

The exact NVIDIA compiler version and GPU hardware details will be confirmed from the completed GPU job logs.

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

### Serial, OpenMP and MPI validation

```bash
sbatch slurm/validate.sh
```

The validation uses a 64^3 grid, 200 time steps and alpha=0.1. The OpenMP and MPI temperature fields are compared against the serial reference using an absolute tolerance of 1e-10.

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

These are development-stage validation results.

The PETSc validation log records a Git revision that predates the PETSc implementation commit. Therefore, the log demonstrates numerical agreement but does not establish reproducibility from that recorded revision alone.

All final implementations must be validated again at the frozen Git revision before collecting final performance results.

### Cache-blocked OpenMP correctness validation

The updated CPU validation script on the optimization branch includes the cache-blocked OpenMP implementation.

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

Development validation job 41703 reported a maximum absolute difference of zero between the blocked OpenMP and serial implementations.

The validation must be repeated after integration at the frozen Git revision.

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
| Time limit | 15 minutes |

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

The current GPU script performs compilation and correctness validation. GPU performance benchmarking instructions and verified job IDs will be added when the corresponding experiments are available.


## 6. Experiments through Slurm

| Experiment | Submission command | Default configuration |
| --- | --- | --- |
| Hardware information | `sbatch slurm/hardware.sh` | Cluster environment |
| Serial baseline | `sbatch slurm/run_serial.sh` | 128^3, 256^3, 512^3 |
| OpenMP scaling | `sbatch slurm/run_openmp.sh` | 256^3, 1–16 threads |
| MPI scaling | `sbatch slurm/run_mpi.sh` | 256^3, 1–16 ranks |
| PETSc scaling | `sbatch slurm/run_petsc.sh` | 256^3, 1–16 ranks |
| Native OpenMP build | `sbatch slurm/build_native.sh` | Architecture-specific build on julia |
| Multi-node MPI strong scaling | `sbatch slurm/run_mpi_multinode.sh` | 256^3, 2 nodes, 2–32 ranks |
| Multi-node MPI weak scaling | `PLANES=32 RANKS="16 32" sbatch slurm/run_mpi_multinode.sh` | 256 x 256 x (32 * ranks), 2 nodes |
| Multi-node availability | `sbatch slurm/check_multinode.sh` | Two-node check |
| GPU availability | `sbatch slurm/check_gpu.sh` | GPU and compiler check |
| NVIDIA compiler verification | `sbatch slurm/check_nvhpc.sh` | GPU and NVIDIA HPC SDK verification |
| OpenACC build and validation | `sbatch slurm/run_gpu.sh` | 64^3, 200 steps, 1 GPU |
| Cache-blocked OpenMP | `EXE=./bin/heat_omp_blocked sbatch slurm/run_openmp.sh` | 256^3, 1–16 threads, BY=16 |

The native build and cache-blocked OpenMP implementations are pending integration into the main branch.

The multi-node MPI strong- and weak-scaling implementations and development evidence have been merged through PR #9 and PR #14.

The OpenACC implementation and its build and validation script have been merged. Successful GPU validation and performance measurements remain pending experimental evidence.

The default benchmark configuration uses 100 time steps and three repetitions.

### Default benchmark resource requests

| Experiment | Nodes | Total tasks | CPUs per task | Memory per node | Time limit |
| --- | --- | --- | --- | --- | --- |
| Serial | 1 | 1 | 1 | 6G | 30 min |
| OpenMP | 1 | 1 | 16 | 4G | 30 min |
| MPI | 1 | 16 | 1 | 8G | 30 min |
| PETSc | 1 | 16 | 1 | 8G | 30 min |
| Native OpenMP build | 1 | 1 | 4 | 2G | 5 min |
| Multi-node MPI | 2 | 32 | 1 | 8G | 30 min |
| Cache-blocked OpenMP | 1 | 1 | 16 | 4G | 30 min |
| NVIDIA compiler verification | 1 | 1 | 2 | 4G | 5 min |
| OpenACC build and validation | 1 | 1 | 2 | 4G | 15 min |

The NVIDIA compiler verification and OpenACC validation jobs additionally request one GPU each. The compiler verification script targets julia, while the OpenACC validation script targets haskell.

These defaults can be overridden using Slurm submission arguments, subject to cluster allocation limits.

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
### Native OpenMP performance experiments

After the native build job completes successfully, select the native executable using the `EXE` submission variable.

For example, compare the standard and native executables using the same grid size, thread allocation, node and binding policy:

```bash
N=256 BIND=spread EXE=./bin/heat_omp sbatch --nodelist=julia --cpus-per-task=64 slurm/run_openmp.sh
```

```bash
N=256 BIND=spread EXE=./bin_native/heat_omp sbatch --nodelist=julia --cpus-per-task=64 slurm/run_openmp.sh
```

| Variable | Value |
| --- | --- |
| `EXE` (default) | `./bin/heat_omp` |
| `EXE` (native) | `./bin_native/heat_omp` |
| `OMP_PLACES` | cores |
| `OMP_PROC_BIND` | spread |
| `STEPS` | 100 |
| `REPS` | 3 |

The standard and native binaries must be compared under equivalent experimental conditions.

Development benchmark evidence:

- Job 41413: standard OpenMP, 256^3.
- Job 41414: standard OpenMP, 512^3.
- Job 41417: native OpenMP, 256^3.

Final optimization results must be verified against the frozen revision.

### Cache-blocked OpenMP performance experiments

The cache-blocked executable can be selected using the `EXE` override in `slurm/run_openmp.sh`.

After the optimization branch is integrated, an example benchmark can be submitted using:

```bash
N=512 STEPS=100 BIND=spread BY=16 EXE=./bin/heat_omp_blocked sbatch --nodelist=haskell --cpus-per-task=64 slurm/run_openmp.sh
```

The block size is controlled by the environment variable `BY`. The default is 16 rows.

The development experiments evaluated BY values of 8, 16, 32 and 64 on a 512^3 grid.

| BY | Number of Y-blocks |
| ---: | ---: |
| 8 | 64 |
| 16 | 32 |
| 32 | 16 |
| 64 | 8 |

When the number of OpenMP threads exceeds the number of available Y-blocks, some threads remain idle. Consequently, the block size affects both cache locality and available parallelism.

The implementation prints the selected block size, number of blocks and thread count in the job log.

The block size is not included in the structured RESULT line. Preserve the original logs and record the BY value alongside each benchmark when comparing different block sizes.

Development evidence:

- Job 41703: numerical correctness validation.
- Job 41708: reference benchmark.
- Jobs 41709–41712: BY parameter sweep.

The benchmark command above is a reproduction example, not a claim that the original experiments used identical resource requests.

The final selected block size and performance comparison will be documented after the optimization results are finalized and merged.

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

During the extended-step experiments, the student QoS limited the account to 64 allocated CPUs per user.

A 256-CPU OpenMP submission, job 41135, was blocked by `QOSMaxCpuPerUserLimit` and subsequently cancelled. Experiments exceeding this limit require an authorized allocation increase.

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

```bash
~/plotenv/bin/python scripts/plot.py 256
```

Plots are written to `results/plots/`.

Alternatively, copy the collected CSV to a local computer with Python and matplotlib installed.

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

The plotting script filters experimental records using the `PLOT_STEPS` environment variable.

By default, only experiments with 100 time steps are included:

```bash
PLOT_STEPS=100 ~/plotenv/bin/python scripts/plot.py 256
```

This prevents validation runs and extended-step experiments from being mixed with standard performance measurements.

To generate plots for the extended-step workload:

```bash
PLOT_STEPS=1000 ~/plotenv/bin/python scripts/plot.py 128
```

Plot filenames do not include the number of time steps. Preserve existing figures before generating plots for a different workload.

The plotting correction was introduced in commit `800801a` and merged through PR #12.

Independent verification of the development dataset confirmed:

- 114 records with 100 time steps.
- 9 records with 200 time steps.
- 21 records with 1,000 time steps.

These record counts describe the development dataset at revision `12176e6` and will change as additional experiments are collected.

### Measured speedup and memory-bandwidth ceiling

Measured speedup must be distinguished from the estimated memory-bandwidth ceiling.

For the development-stage 256^3 workload:

- Serial baseline: 1.592622 seconds.
- Best measured speedup: 4.66x, using 16 OpenMP threads with spread binding (job 32290).
- STREAM Triad bandwidth: 89.5 GB/s (job 32293).
- Estimated memory traffic: 16 bytes per cell update.
- Estimated memory-bandwidth speedup ceiling: 5.44x.

The measured speedup achieves approximately 86% of the estimated ceiling, supporting the interpretation that memory bandwidth limits further scaling.

The 5.44x value is a model-based estimate, not an experimentally achieved speedup.

These development-stage values must be confirmed or updated using the final frozen-revision results.

## 8. Final results and reproducibility

The final report will use the frozen revision identified by Git tag `v1.0-final`, once created by the team.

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