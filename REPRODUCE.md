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


## 6. Experiments through Slurm

| Experiment | Submission command | Default configuration |
| --- | --- | --- |
| Hardware information | `sbatch slurm/hardware.sh` | Cluster environment |
| Serial baseline | `sbatch slurm/run_serial.sh` | 128^3, 256^3, 512^3 |
| OpenMP scaling | `sbatch slurm/run_openmp.sh` | 256^3, 1–16 threads |
| MPI scaling | `sbatch slurm/run_mpi.sh` | 256^3, 1–16 ranks |
| PETSc scaling | `sbatch slurm/run_petsc.sh` | 256^3, 1–16 ranks |
| Native OpenMP build | `sbatch slurm/build_native.sh` | Architecture-specific build on julia |
| Multi-node MPI scaling | `sbatch slurm/run_mpi_multinode.sh` | 256^3, 2 nodes, 2–32 ranks |
| Multi-node availability | `sbatch slurm/check_multinode.sh` | Two-node check |
| GPU availability | `sbatch slurm/check_gpu.sh` | GPU and compiler check |

The native build and multi-node scaling scripts are pending integration into the main branch.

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

Some multi-node configurations involving the haskell node experienced UCX failures. Comparable rank configurations completed on one node, suggesting a possible cluster communication or runtime issue. The exact cause has not been conclusively established.

Incomplete or failed configurations must not be presented as successful performance measurements.

These instructions depend on the multi-node experiment script being integrated into the main branch.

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