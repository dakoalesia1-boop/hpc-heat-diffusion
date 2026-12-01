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

| Step | Command | What it produces |
| --- | --- | --- |
| Hardware info | `sbatch slurm/hardware.sh` | `env/lscpu.txt`, `env/sinfo.txt`, `env/modules.txt`, ... |
| Correctness | `sbatch slurm/validate.sh` | Log says `ALL VERSIONS MATCH SERIAL` |
| Serial baseline | `sbatch slurm/run_serial.sh` | 128^3, 256^3, 512^3, 3 repetitions each |
| OpenMP scaling | `sbatch slurm/run_openmp.sh` | 1, 2, 4, ... threads up to all cores, 256^3 |
| MPI scaling (1 node) | `sbatch slurm/run_mpi.sh` | 1, 2, 4, 8, 16 ranks, 256^3 |
| Multi-node check | `sbatch slurm/check_multinode.sh` | Whether MPI can span 2 nodes on SciTech |
| GPU check | `sbatch slurm/check_gpu.sh` | `nvidia-smi` output and available GPU compilers |

MPI programs are started with `mpirun --mca plm ^slurm --bind-to none ...` (variable `MPIRUN` in
`slurm/env.sh`), the same launch settings as the course's SciTech jobs: the compute nodes do not
expose `srun` to MPI, and `--bind-to core` fails under the cluster's CPU limits.

More CPUs or ranks: `sbatch --cpus-per-task=32 slurm/run_openmp.sh`, `sbatch --ntasks=32 slurm/run_mpi.sh`
(check the CPUs per node with `sinfo -N -o "%N %P %c %m"` first).

Variables change a run without editing the script, for example
`N=512 BIND=spread sbatch slurm/run_openmp.sh` or `RANKS="1 4 16" sbatch slurm/run_mpi.sh`.

Logs go to `results/logs/<jobname>_<jobid>.log`. Each log starts with the job ID, node, git commit and modules.

## 6. Experiments through Slurm

| Experiment | Submission command | Default configuration |
| --- | --- | --- |
| Hardware information | `sbatch slurm/hardware.sh` | Cluster environment |
| Serial baseline | `sbatch slurm/run_serial.sh` | 128^3, 256^3, 512^3 |
| OpenMP scaling | `sbatch slurm/run_openmp.sh` | 256^3, 1–16 threads |
| MPI scaling | `sbatch slurm/run_mpi.sh` | 256^3, 1–16 ranks |
| PETSc scaling | `sbatch slurm/run_petsc.sh` | 256^3, 1–16 ranks |
| Multi-node availability | `sbatch slurm/check_multinode.sh` | Two-node check |
| GPU availability | `sbatch slurm/check_gpu.sh` | GPU and compiler check |

The default benchmark configuration uses 100 time steps and three repetitions.

### Default benchmark resource requests

| Experiment | Nodes | Tasks | CPUs per task | Memory | Time limit |
| --- | --- | --- | --- | --- | --- |
| Serial | 1 | 1 | 1 | 6G | 30 min |
| OpenMP | 1 | 1 | 16 | 4G | 30 min |
| MPI | 1 | 16 | 1 | 8G | 30 min |
| PETSc | 1 | 16 | 1 | 8G | 30 min |

These defaults can be overridden using Slurm submission arguments, subject to cluster allocation limits.

### MPI launcher

The single-node MPI and PETSc scripts use the `MPIRUN` variable defined in `slurm/env.sh`:

```bash
mpirun --mca plm ^slurm --bind-to none --mca pml ob1 --mca btl self,vader,tcp
```

These settings follow the course's SciTech configuration. The Slurm launcher is disabled because the compute nodes do not expose `srun` to MPI. Core binding is disabled to avoid the binding errors observed under the cluster's CPU restrictions.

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

The OpenMP script sets `OMP_NUM_THREADS` for each thread configuration.

Examples:

```bash
N=512 BIND=spread sbatch slurm/run_openmp.sh

RANKS="1 4 16" sbatch slurm/run_mpi.sh

N=256 sbatch --ntasks=32 slurm/run_petsc.sh
```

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