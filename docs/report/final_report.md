<!--
Group 05 — Part 2 final report.
WORKING DRAFT: frozen-revision evidence pending.
Individual source files are preserved separately.
-->

# Problem and application

We simulate heat diffusion through a three-dimensional
block of material, governed by the heat equation

$$
\frac{\partial u}{\partial t}=D\nabla^2u.
$$

The domain is discretised on a regular grid using an
explicit forward-Euler finite-difference scheme.
Each time step applies a seven-point Jacobi stencil
to every interior cell:

$$
u_{i,j,k}^{t+1}=u_{i,j,k}^{t}
+\alpha\left(\sum_{q\in N_6}u_q^t-6u_{i,j,k}^t\right),
$$

where $N_6$ denotes the six neighbouring cells and
$\alpha=D\Delta t/\Delta x^2=0.1$, satisfying the
stability condition $\alpha\leq1/6$.

The initial temperature is 100 inside a central cube
of side $n/4$ and zero elsewhere. The outer faces
remain at zero through Dirichlet boundary conditions.
All implementations generate the same initial field,
requiring no external dataset.

The objectives are to implement and validate serial,
OpenMP, MPI, PETSc and OpenACC solvers; evaluate their
performance and scalability on SciTech; and develop
a proposal for larger-scale EuroHPC experiments.

Each stencil update performs approximately nine
floating-point operations. Assuming ideal cache reuse,
the minimum modelled memory traffic is 16 bytes per
update, giving an arithmetic intensity of approximately
0.56 FLOP/byte. This motivates investigating memory
bandwidth and locality as potential performance
bottlenecks.

# HPC implementation

## Shared architecture

The implementations share a C11 core containing the
grid representation, initialisation, stencil,
timing and machine-readable result output.
The grid uses contiguous storage with the x coordinate
varying fastest. Two arrays hold the old and new
temperature fields and are swapped after each step.

CPU implementations are compiled using GCC 13.2.0
and OpenMPI 4.1.6 through the foss/2023b toolchain,
with optimisation level -O3 (job 41136).

## OpenMP

The shared-memory implementation distributes the
z and y loops using
`collapse(2) schedule(static)` and vectorises the
inner x loop using `omp simd`.
Parallel first-touch initialisation supports NUMA
memory placement.

Thread placement is controlled through
`OMP_PLACES=cores` and `OMP_PROC_BIND=close` or
`spread`. Additional implementations investigate
architecture-specific compilation and cache-aware
loop blocking.

## MPI

The distributed-memory implementation decomposes
the domain into contiguous slabs along the z axis.
Each rank stores its local planes and two ghost
planes. Halo exchanges use `MPI_Sendrecv` before
each stencil update.

For a 256 by 256 plane, each halo message contains
512 KiB of double-precision data.

Computation and halo exchange are timed separately
using `MPI_Wtime`. The communication measurement
includes waiting for neighbouring ranks and is
reported as **comm + wait (slowest rank)**.
Compute and communication maxima may originate
from different ranks and are therefore not additive.

Single-node experiments use `mpirun`, while
multi-node experiments use `srun`.

## PETSc

**PENDING:** Integrate Alejandro's implementation
section, including DMDA decomposition and its
comparison with hand-written MPI.

## OpenACC

**PENDING:** Integrate Kohana's implementation
section, explaining the naive and persistent GPU
data-region approaches.

# Experimental methodology

Experiments use Slurm batch jobs on SciTech.
CPU benchmarks run on julia and fortran; GPU
experiments use an NVIDIA RTX 6000 Ada on haskell
(development job 42286).

The standard workload comprises cubic grids of
$128^3$, $256^3$ and $512^3$ cells over 100 time
steps. Strong scaling varies worker count at fixed
workload, while weak scaling increases the workload
with the number of MPI ranks.

Configurations are generally repeated three times
and summarised using median execution times.
The controlled multi-node experiment uses five
repetitions (development job 42570).

Speedup and parallel efficiency are defined as

$$
S(p)=\frac{T_{\mathrm{ref}}}{T(p)},
\qquad
E(p)=\frac{S(p)}{p}.
$$

The reference implementation is identified for
each experiment. Controlled baseline jobs measure
STREAM Copy and Triad bandwidth alongside solver
performance within the same allocation.

Correctness is checked against the serial solution
using an absolute tolerance of $10^{-10}$.
Development CPU validation passed with zero
maximum difference (job 43537); both OpenACC
variants passed with a maximum difference of
$2.132\times10^{-14}$ (job 42286).
PETSc development validation also passed
(job 41141).

## Experimental limitations

The student QoS restricts allocations to 64 Slurm
CPUs per user, confirmed by the instructor on
7 December 2026. Full-node experiments were
therefore excluded (cancelled job 41135).
Recorded affinity in job 41136 is consistent
with 32 physical cores and their SMT siblings.

Multi-node experiments involving haskell
encountered UCX failures (jobs 41359 and 41363).
The revised experiments use fortran and julia.
Network diagnostics reported heterogeneous
transport capabilities (job 42003), but the
precise cause of the failures remains unconfirmed.

Shared-node workloads and CPU placement remain
potential sources of timing variability.

**PENDING:** Frozen-revision validation IDs and
final experimental configuration verification.

# Performance results

**Development results:** The measurements in this
section establish the initial performance trends.
Final comparisons will use frozen-revision runs
and their corresponding Slurm job IDs.

## Single-node scaling

At $256^3$ cells and 100 steps, the November serial
reference was 1.593 s (job 32288). OpenMP spread
binding achieved 4.66x speedup at 16 threads
(job 32290), while MPI achieved 4.38x at 16 ranks
(job 32291).

Later OpenMP experiments on fortran reached
approximately 9.8x speedup using a separately
measured serial reference (jobs 42272 and 42285).
This demonstrates why STREAM bandwidth measured
in another allocation cannot establish a universal
performance ceiling.

MPI performance declined beyond 16 ranks.
The median communication-plus-wait ratio increased
from 59% at 16 ranks to 94% at 64 ranks
(job 32291). This ratio is not an exclusive
breakdown of total execution time.

**PENDING:** Replace with controlled per-node
baseline measurements, STREAM results and
final scaling figures.

## Problem-size sensitivity

The November OpenMP spread experiments showed
different scaling behaviour across grid sizes.

| Grid | Two-array memory | Best speedup | Job |
|---|---:|---:|---:|
| $128^3$ | 32 MiB | 25.2x | 32321 |
| $256^3$ | 256 MiB | 4.66x | 32290 |
| $512^3$ | 2 GiB | 3.55x | 32322 |

The smaller grid may benefit from greater cache
reuse, whereas larger grids increase pressure
on main-memory bandwidth. These explanations
require consideration of CPU placement and
shared-node variability.

**PENDING:** Replace with final same-job
measurements and problem-size comparisons.

## Extended-step OpenMP scaling

The extended experiment used $128^3$ cells,
1,000 steps, spread binding and three repetitions
on julia (job 41136).

Median execution time decreased from 1.719539 s
with one thread to 0.065345 s with 64 threads,
giving 26.31x speedup and 41.12% parallel
efficiency relative to the one-thread OpenMP
baseline.

At 16 threads, efficiency was 98.83%.
Increasing from 32 to 64 threads reduced
execution time by only 2.07%. Superlinear
speedup at two, four and eight threads may
reflect cache effects, although this mechanism
was not independently verified (job 41136).

Detailed measurements are provided in Appendix B.

**PENDING:** Frozen-revision rerun of job 41136.

## Multi-node MPI scaling

Controlled strong and weak scaling experiments
used fortran and julia within one two-node
Slurm allocation, with five repetitions per
configuration (job 42570).

| Nodes | Ranks | Strong (s) | Weak (s) |
|---:|---:|---:|---:|
| 1 | 1 | 2.468 | 0.215 |
| 1 | 16 | 1.206 | 2.298 |
| 2 | 16 | 1.318 | 1.186 |
| 2 | 32 | 0.644 | 2.296 |

: Median execution times, job 42570. Strong scaling
uses $256^3$ cells; weak scaling uses 32 planes
per rank. Both use 100 steps.

At 16 ranks, distributing the weak-scaling
workload across two nodes reduced median
execution time by 48.4%. In contrast, the
strong-scaling runtime increased by 9.3%.

The two-node strong-scaling configurations
reported median communication-plus-wait ratios
of 87% and 83% at 16 and 32 ranks, respectively.
Substantial variability was observed, particularly
for the two-node, 16-rank strong-scaling case
(0.612--4.387 s). Additional memory resources,
network communication and neighbouring workloads
may all influence these results (job 42570).

**PENDING:** Final J3-fix rerun and scaling figure.

## GPU performance

The persistent OpenACC data region substantially
improved performance compared with the naive
implementation on an RTX 6000 Ada GPU
(job 42286).

| Grid | Naive (s) | Persistent (s) | Improvement |
|---|---:|---:|---:|
| $128^3$ | 0.2552 | 0.00702 | 36.3x |
| $256^3$ | 2.0308 | 0.06032 | 33.7x |
| $512^3$ | 16.4963 | 0.46269 | 35.7x |

: Median GPU execution times, 100 steps,
three repetitions per configuration (job 42286).

At $256^3$ and 1,000 steps, the persistent
implementation reached 44,355 million lattice
updates per second (MLUPS), compared with
27,167 MLUPS at 100 steps. This is consistent
with amortising the initial and final data
transfers over more iterations (job 42286).

**PENDING:** Final GPU results and comparison
against the final CPU baselines.

## PETSc performance

**PENDING:** Integrate Alejandro's controlled
PETSc versus hand-written MPI experiment.
Earlier measurements used separate allocations
(jobs 42284 and 32291) and are not treated as
a controlled comparison.

# Profiling and optimisation

## Identifying the computational bottleneck

Serial profiling with gprof attributed 91.62%
of sampled execution time to `heat_step_planes`
at $256^3$ cells and 100 steps (job 43990).
This identified the stencil update as the
primary optimisation target. Hardware-counter
profiling was restricted by the cluster's
`perf_event_paranoid=4` configuration, motivating
the use of Cachegrind simulation.

## CPU compilation and cache blocking

Architecture-specific compilation with
`-march=native` improved single-thread
performance by approximately 1.21x at $256^3$
and 1.23x at $512^3$ in development experiments
(jobs 42272--42276).

The blocked implementation divides the y
dimension into smaller regions to improve
data locality. The revised experiment alternates
plain, native and blocked OpenMP within one
allocation, using 64 y-blocks to provide
sufficient work for up to 64 threads.

| Version | Threads | Time (s) | Speedup |
|---|---:|---:|---:|
| Serial | 1 | 1.6583 | 1.00x |
| OpenMP | 32 | 0.2019 | 8.21x |
| Native | 16 | 0.1957 | 8.47x |
| Blocked | 64 | 0.1250 | 13.27x |

: Best median execution times at $256^3$,
100 steps, on fortran (development job 43989).

Blocking reduced the best OpenMP execution
time by 38.1%. The same allocation recorded
peak STREAM Copy and Triad bandwidths of
185.1 and 143.2 GB/s, respectively (job 43989).
These provide allocation-specific bandwidth
references rather than universal speedup limits.

## Cache simulation

The initial Cachegrind experiment at $256^3$
with a simulated 32 MiB last-level cache showed
no improvement from blocking (job 42279).

A revised single-thread simulation at $512^3$,
three steps and a 2 MiB last-level cache reduced
read misses from 166.8 million to 79.5 million
and total misses from 250.3 million to
163.2 million using BY=8 (job 43990).
This supports the locality hypothesis under
the simulated cache configuration but does
not establish actual hardware miss rates.

## GPU data movement

The naive OpenACC implementation repeatedly
transfers temperature arrays between host
and device. A persistent data region retains
these arrays on the GPU across time steps.

Nsight Systems profiling showed that transfers
accounted for 98.6% of profiled GPU time in
the naive implementation and 44.7% in the
persistent implementation (job 42286).
These percentages describe profiled GPU
activity rather than total application
wall-clock time.

The corresponding $256^3$ benchmark achieved
a 33.7x improvement over the naive GPU
implementation (job 42286).

**PENDING:** Integrate frozen-revision CPU
and GPU optimisation results. The development
log for job 43989 contains only the $256^3$
controlled comparison; the $512^3$ comparison
remains to be completed.

# Technology comparison

The implementations represent different
approaches to parallelism, portability,
implementation complexity and scalability.

| Technology | Main advantage | Main limitation |
|---|---|---|
| Serial | Simple correctness reference | No parallel execution |
| OpenMP | Low implementation complexity | Shared-memory bandwidth |
| Optimised OpenMP | Improved CPU locality | Hardware-dependent tuning |
| MPI | Distributed-memory scalability | Halo exchange and waiting |
| PETSc | Reusable distributed-grid abstractions | Additional implementation overhead |
| OpenACC | Directive-based GPU acceleration | Host-device data movement |

OpenMP provides an accessible approach to
single-node parallelism. Architecture-specific
compilation and cache blocking improve its
performance, although their benefits depend
on workload and hardware configuration
(jobs 43989 and 43990).

MPI supports distributed-memory execution,
but halo exchange, waiting and network
conditions influence its scalability
(jobs 32291 and 42570).

PETSc provides higher-level abstractions for
distributed grids and communication.
Its performance must be evaluated against
hand-written MPI using the controlled
same-allocation experiment rather than
the earlier separate-job comparison
(jobs 42284 and 32291).

OpenACC offers substantial acceleration when
data remains resident on the GPU. However,
the current implementation uses a single
GPU, and distributed multi-GPU execution
remains future work (job 42286).

No implementation is universally optimal.
The appropriate technology depends on
problem size, available hardware,
communication requirements and development
complexity.

**PENDING:** Final controlled PETSc comparison,
CPU-to-GPU performance comparison and
completed technology matrix in Appendix B.

# Reproducibility

The project repository is available at
<https://github.com/dakoalesia1-boop/hpc-heat-diffusion>.

The REPRODUCE.md and env/ documentation describe
software versions, compiler flags, build commands,
Slurm resources and experimental procedures.
Raw logs and processed CSV files provide traceability
through job IDs, Git revisions and recorded
execution environments.

**PENDING:** Frozen experimental revision,
submission tag and successful fresh-clone
verification job IDs.

# EuroHPC scale-up plan

## Motivation and target system

The 64-Slurm-CPU student limit and the network
limitations encountered on SciTech restrict
the scale of the current experiments.

We propose extending the solver to the JUPITER
Booster system, whose NVIDIA GH200 architecture
provides high-bandwidth GPU memory and
inter-node communication suitable for
distributed stencil computations.

Each Booster node contains four GH200
superchips, providing four GPUs with 96 GB
of HBM3 memory each. The proposed campaign
would investigate configurations ranging
from one to sixteen nodes.

## Proposed workload

The target production workload consists of
a $2048^3$ grid and 100,000 time steps.

Two double-precision temperature arrays
require approximately

$$
2 \times 2048^3 \times 8
= 137.4\ \mathrm{GB}.
$$

This excludes ghost regions, communication
buffers and other runtime allocations.

The workload motivates distributed GPU
execution because the two arrays exceed
the memory capacity of an individual
96 GB GPU.

## Implementation and validation

The existing MPI domain decomposition
would be combined with persistent OpenACC
device data regions.

Each MPI rank would manage a GPU-resident
subdomain. Halo exchange would require
explicit coordination between GPU
computation and inter-rank communication.

GPU-aware MPI and asynchronous communication
would be investigated to reduce unnecessary
host-device transfers and overlap
communication with interior computation.

The combined MPI and OpenACC implementation
has not yet been developed. Compatibility
with the Grace Arm CPU architecture and
the target software environment must
also be verified.

Correctness would first be established
on small grids against the existing
serial reference before proceeding to
larger distributed configurations.

## Experimental campaign

| Phase | Objective | Planned runs |
|---|---|---:|
| A | Strong scaling | 15 |
| B | Weak scaling | 15 |
| C | Production workload | 3 |

The scaling experiments would use 1,000
steps, while the production experiments
would use 100,000 steps.

Measurements would include execution time,
MLUPS, parallel efficiency, memory usage
and communication-plus-wait time.
Each configuration would be repeated
three times.

## Estimated computing resources

The preliminary resource estimate uses
the measured single-GPU throughput of
44,355 MLUPS for the extended $256^3$
workload on SciTech (job 42286).

Assuming 50% effective scaling efficiency,
the proposed four-node production
configuration with sixteen GPUs is
estimated to require approximately
0.67 hours per run.

The complete proposed measurement campaign,
including a contingency factor of 1.5,
requires approximately 17 node-hours,
equivalent to 68 GPU-hours.

These estimates are extrapolations from
SciTech measurements, not measured
JUPITER performance. Differences in
GPU architecture, communication costs
and workload size introduce uncertainty.

Additional development and debugging
resources are not included in this
benchmarking estimate.

## Access strategy and expected outcomes

Development Access would first support
porting, validation and initial multi-GPU
experiments. Benchmark Access would then
support the controlled scaling campaign.

The expected outcome is a validated
distributed GPU solver and a quantitative
assessment of its scalability, providing
evidence for a subsequent Regular Access
application if larger production
experiments are justified.

The complete proposal, resource calculations
and system references are available in
`docs/eurohpc_plan.md` in the project
repository (PR 33).

**PENDING:** Recalculate the resource estimate
if the frozen-revision GPU throughput changes.

# Conclusions

This project implemented and evaluated multiple
parallel approaches to three-dimensional heat
diffusion. Development validation demonstrated
numerical agreement with the serial reference
across the CPU and GPU implementations
(jobs 43537, 41141 and 42286).

OpenMP experiments demonstrated the importance
of thread placement, memory locality and
architecture-specific optimisation. Cache
blocking improved measured CPU performance,
while increasing the number of threads did
not always produce proportional improvements
(jobs 41136 and 43989).

MPI enabled distributed-memory execution,
although communication, waiting and cluster
network limitations affected scalability
(jobs 32291 and 42570).

Persistent OpenACC data regions substantially
improved GPU performance by reducing repeated
host-device transfers (job 42286).

The experimental process also demonstrated
the importance of controlled comparisons,
recorded CPU affinity, repeated measurements
and reproducible software environments.

Future work should investigate distributed
GPU execution, communication overlap and
larger workloads on EuroHPC infrastructure.

**PENDING:** Finalise these conclusions using
the frozen-revision results, including the
controlled PETSc comparison.

\newpage

# Appendix A — Individual contributions {.unnumbered}

## A.1 Viktoriia Stepanenko {.unnumbered}

**PENDING:** Individual contribution statement,
merged pull requests and experimental evidence.

## A.2 Andrés Befeler Mizrahi {.unnumbered}

**PENDING:** Individual contribution statement,
CPU optimisation, profiling and experimental
evidence.

## A.3 Kohana Rakipi {.unnumbered}

**PENDING:** Individual contribution statement,
OpenACC implementation, GPU validation,
benchmarking and profiling evidence.

## A.4 Jose Miguel Reyes Alegria {.unnumbered}

**PENDING:** Individual contribution statement,
multi-node MPI experiments, network diagnostics
and EuroHPC proposal.

## A.5 Alejandro Zapata Pinto {.unnumbered}

**PENDING:** Individual contribution statement,
PETSc implementation, diagnostics and
controlled MPI comparison.

## A.6 Alesia Dako {.unnumbered}

My contribution focused on experimental
scalability, reproducibility, repository
coordination and final report preparation.

I established repository access and supported
the collaborative branch and pull request
workflow. I validated the serial, OpenMP and
MPI implementations on SciTech (job 41133)
and conducted the extended-step OpenMP
scaling experiment using a $128^3$ grid,
1,000 steps and up to 64 threads (job 41136).

I investigated the cluster resource restrictions
(job 41135), processed benchmark measurements
into CSV format and calculated median execution
times, speedup and parallel efficiency.

I created the report structure, assigned
section page budgets, removed the obsolete
serial prototype and updated the experimental
methodology and reproducibility documentation.

I selected and tested Pandoc and Tectonic,
implemented the shared PDF generation
procedure and began assembling the consolidated
report and final presentation.

| Pull request | Contribution | Status |
|---|---|---|
| PR 7 | Extended OpenMP experiments | Merged |
| PR 11 | Report structure and source cleanup | Merged |
| PR 29 | Methodology and limitations | Merged |
| PR 30 | PDF generation infrastructure | Merged |
| PR 31 | Individual report contribution | Awaiting merge |
| PR 34 | Documentation and reproduction procedures | Awaiting merge |

**PENDING:** Frozen-revision benchmark,
fresh-clone verification, final report and
presentation assembly, individual recording
and combined team video.

\newpage

# Appendix B — Supporting experimental evidence {.unnumbered}

## B.1 Extended-step OpenMP benchmark {.unnumbered}

Development experiment: Slurm job 41136.

| Parameter | Configuration |
|---|---|
| Git revision | `69d1a85` |
| Compute node | julia |
| Grid | $128^3$ |
| Time steps | 1,000 |
| Repetitions | 3 |
| Allocated logical CPUs | 64 |
| OMP_PLACES | cores |
| OMP_PROC_BIND | spread |
| Speedup reference | One-thread OpenMP |

| Threads | Median time (s) | Speedup | Efficiency (%) |
|---:|---:|---:|---:|
| 1 | 1.719539 | 1.00 | 100.00 |
| 2 | 0.778026 | 2.21 | 110.51 |
| 4 | 0.393117 | 4.37 | 109.35 |
| 8 | 0.200110 | 8.59 | 107.41 |
| 16 | 0.108747 | 15.81 | 98.83 |
| 32 | 0.066725 | 25.77 | 80.53 |
| 64 | 0.065345 | 26.31 | 41.12 |

: Extended-step OpenMP development measurements
(job 41136).

All 21 benchmark executions produced the same
checksum and centre temperature.

Supporting repository files:

- [Experimental analysis](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/blob/main/results/alesia_fullnode.md)
- [Raw benchmark log](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/blob/main/results/logs/openmp_41136.log)
- [Benchmark CSV](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/blob/main/results/csv/alesia_openmp_128_1000.csv)

**PENDING:** Frozen-revision rerun.

## B.2 Correctness validation {.unnumbered}

| Implementation | Job | Development result |
|---|---:|---|
| OpenMP and MPI | 41133 | PASS |
| OpenMP, blocked OpenMP and MPI | 43537 | PASS |
| PETSc | 41141 | PASS |
| Naive and persistent OpenACC | 42286 | PASS |

**PENDING:** Final frozen-revision validation
logs and fresh-clone verification.

## B.3 Single-node CPU measurements {.unnumbered}

**PENDING:** Controlled baseline tables,
STREAM measurements and CPU affinity evidence.

## B.4 CPU optimisation measurements {.unnumbered}

**PENDING:** Controlled plain, native and
blocked OpenMP comparison tables.

## B.5 Multi-node MPI measurements {.unnumbered}

**PENDING:** Final strong and weak scaling
tables, variability and network evidence.

## B.6 PETSc comparison {.unnumbered}

**PENDING:** Controlled PETSc and hand-written
MPI measurements and diagnostic evidence.

## B.7 GPU measurements {.unnumbered}

**PENDING:** Final OpenACC performance tables
and Nsight Systems profiling evidence.

## B.8 Complete technology matrix {.unnumbered}

**PENDING:** Integrate the completed team
technology matrix.

## B.9 Experimental provenance {.unnumbered}

**PENDING:** Frozen experimental revision,
final submission revision, job identifiers
and supporting repository references.
