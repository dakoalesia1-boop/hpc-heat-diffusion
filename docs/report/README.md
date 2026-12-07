Every number is followed by its job ID.

# Final Report — 3D Heat Diffusion

## Report guidelines

- Main report: approximately 6 pages (within the 5–7 page limit).
- EuroHPC scale-up plan: an additional 1–2 pages.
- Technology matrix and appendices as required.
- Use consistent units, terminology and figure numbering.
- Final performance results must come from the frozen commit.
- Reference the corresponding SLURM job ID for every measured result.
- Place detailed raw tables in the appendix.

## Section ownership and page budget

| Section | Owner(s) | Pages |
| --- | --- | ---: |
| 1. Problem and application | Viktoriia | 0.5 |
| 2. HPC implementation | Viktoriia, Kohana, Alejandro | 1.0 |
| 3. Experimental methodology | Alesia | 0.5 |
| 4. Performance results | Viktoriia, Alesia, Jose Miguel | 1.5 |
| 5. Profiling and optimization | Andrés, Kohana | 1.0 |
| 6. Technology comparison | Viktoriia, Alejandro | 0.75 |
| 7. Reproducibility | Alesia | 0.25 |
| 8. EuroHPC scale-up plan | Jose Miguel | 1–2 additional |
| 9. Conclusions | Everyone | 0.5 |
| **Main report total** | | **6.0** |

## 1. Problem and application

**Owner:** Viktoriia
**Page budget:** 0.5

- Problem definition and objectives.
- Application architecture.
- Computational approach and heat diffusion workload.

TODO: Add final section text.

## 2. HPC implementation

**Owners:** Viktoriia, Kohana, Alejandro
**Page budget:** 1.0

- Technologies and programming models.
- Parallelization strategies.
- Implementation architecture.
- SLURM execution and resource allocation.

TODO: Add final section text.

## 3. Experimental methodology

**Owner:** Alesia
**Page budget:** 0.5

Experiments were conducted on the SciTech HPC cluster using Slurm, GCC 13.2.0 and OpenMPI 4.1.6 through foss/2023b (job 41136). PETSc 3.22.5 was loaded separately (job 42284). OpenACC experiments used NVIDIA nvc 25.7-0 and an RTX 6000 Ada GPU on haskell (job 42286).

The standard workload uses cubic grids of 128^3, 256^3 and 512^3 cells over 100 time steps, with a deterministic central hot cube initialized to 100 and zero elsewhere. No external dataset is required.

Strong scaling varies threads or ranks at fixed workload. Benchmarks use three repetitions and median execution times, with speedup S(p) = T_ref/T(p) and efficiency E(p) = S(p)/p. Reference timings are identified explicitly for each experiment. Weak scaling varies the workload with the number of MPI ranks.

Controlled baseline experiments measure STREAM Copy and Triad bandwidth alongside solver performance within the same Slurm allocation (functional test job 43539). The 16-byte-per-update bandwidth model is a lower-bound traffic estimate, not a universal performance ceiling.

Extended OpenMP scaling uses a 128^3 grid, 1,000 steps and up to 64 threads with spread binding (development job 41136). The controlled CPU optimization and PETSc comparisons will use matched allocations at the frozen revision.

Correctness is checked against serial with an absolute tolerance of 10^-10. Updated CPU validation passed all three comparisons with zero maximum absolute difference (job 43537). Both OpenACC implementations passed with a maximum absolute difference of 2.132e-14 (job 42286). PETSc development validation also passed (job 41141).

### Experimental limitations

The student QoS restricts allocations to 64 Slurm CPUs per user, as confirmed by the course professor on 7 December 2026. Consequently, full-node experiments and two-node experiments requesting 64 CPUs per node were excluded. The attempted 256-CPU allocation was cancelled after encountering QOSMaxCpuPerUserLimit (job 41135).

A Slurm CPU corresponds to a logical hardware thread on the observed allocations, not necessarily a distinct physical core. The 64-CPU allocation in job 41136 corresponds to 32 physical cores with simultaneous multithreading. Scaling results must therefore distinguish logical workers from physical cores.

Multi-node MPI experiments involving haskell encountered UCX failures (jobs 41359 and 41363). These failures were reported to the instructor, who is escalating them to the cluster administrators. The final multi-node experiments use fortran and julia. Network diagnostics reported heterogeneous transport capabilities (job 42003), but do not establish the precise cause of the failures.

Shared-node workloads may introduce timing variability. Startup workload snapshots, CPU affinity records and repeated measurements support interpretation but do not provide continuous resource-utilization measurements.

TODO before final assembly: insert frozen-revision validation and benchmark job IDs, controlled comparison results and revised multi-node measurements. Condense this section to the allocated page budget during report assembly.

## 4. Performance results

**Owners:** Viktoriia, Alesia, Jose Miguel
**Page budget:** 1.5

- Execution times, speedup and parallel efficiency.
- Single-node scaling.
- Full-node scaling and resource limitations.
- Multi-node scaling.
- CPU versus GPU comparison.
- Problem-size sensitivity.
- Extended-step experiments.
- Scaling graphs and supporting SLURM job IDs.

TODO: Insert final measurements and figures from the frozen commit.

### Extended-step OpenMP scaling — Alesia

To investigate scaling over a longer computational workload, an additional experiment was performed on julia using a 128^3 grid, 1,000 time steps and up to 64 OpenMP threads, with spread binding and three repetitions per configuration (job 41136).

The median execution time decreased from 1.719539 s with one thread to 0.065345 s with 64 threads, achieving a speedup of 26.31x and parallel efficiency of 41.12% relative to the one-thread OpenMP baseline (job 41136).

Superlinear speedup was observed at two, four and eight threads, potentially reflecting improved cache utilization. However, this explanation has not been independently confirmed through profiling. Increasing the thread count from 32 to 64 reduced execution time by only 2.07%, indicating diminishing returns at higher thread counts (job 41136).

The planned full-node experiments could not be completed because of the 64-Slurm-CPU restriction confirmed by the instructor on 7 December 2026. The attempted 256-CPU allocation was cancelled (job 41135). The extended-step experiment therefore measures scaling within the permitted allocation, not full-node scaling.

Detailed measurements are provided in Appendix B. These development-stage results must be replaced or confirmed using the frozen revision before final submission.

## 5. Profiling and optimization

**Owners:** Andrés, Kohana
**Page budget:** 1.0

- Profiling methodology.
- Identified bottlenecks and supporting evidence.
- Optimization strategies.
- Before-and-after measurements.
- Successful and unsuccessful optimizations.

TODO: Add final section text and evidence.

## 6. Technology comparison

**Owners:** Viktoriia, Alejandro
**Page budget:** 0.75

- Technology comparison matrix.
- Performance and scalability trade-offs.
- Implementation complexity and portability.
- Unsuccessful or blocked experiments, including perf and PAPI.

TODO: Add final comparison and technology matrix.

## 7. Reproducibility

**Owner:** Alesia
**Page budget:** 0.25

Repository: https://github.com/dakoalesia1-boop/hpc-heat-diffusion

REPRODUCE.md and env/ document software versions, compiler flags, build commands, Slurm resources, runtime variables, validation and benchmark procedures. Input fields are generated deterministically without external datasets.

Raw job logs and processed CSV files provide traceability through job IDs, Git revisions, node placement, CPU allocations and software environments. Successful updated CPU validation is recorded in job 43537. Job headers also record neighbouring workloads at startup, although this is not continuous resource monitoring.

TODO before final submission: insert the frozen experimental commit SHA, final submission tag and commit SHA, and successful fresh-clone verification job IDs after completing L5.

## 8. EuroHPC scale-up plan

**Owner:** Jose Miguel
**Page budget:** 1–2 additional pages

TODO: Add the EuroHPC scale-up plan separately from the main report page budget.

## 9. Conclusions

**Owners:** Everyone
**Page budget:** 0.5

- Main experimental findings.
- Comparison of parallel approaches.
- Limitations.
- Lessons learned.

TODO: Consolidate conclusions after final experiments.

## Appendix A — Individual contributions

Each member should describe their contribution, supporting evidence,
relevant commits or pull requests, and experimental job IDs where applicable.
These contributions must also be covered in the final video.

### A.1 Viktoriia

TODO: Individual contribution.

### A.2 Andrés

TODO: Individual contribution.

### A.3 Kohana

TODO: Individual contribution.

### A.4 Jose Miguel

TODO: Individual contribution.

### A.5 Alejandro

TODO: Individual contribution.

### A.6 Alesia

My contribution focused on experimental scalability, reproducibility, repository coordination and final report preparation.

Completed contributions:

- Established GitHub repository access for the team and supported the collaborative branch and pull request workflow.
- Built and validated the standard CPU implementations on SciTech, confirming numerical agreement between the serial, OpenMP and MPI implementations (job 41133).
- Conducted the extended-step OpenMP scaling experiment using a 128^3 grid and 1,000 time steps, with thread counts ranging from 1 to 64 (job 41136).
- Investigated the cluster's CPU allocation restrictions and documented why the planned full-node experiments could not be executed under the student QoS limit (job 41135).
- Processed benchmark logs into CSV format, calculated median execution times, speedup and parallel efficiency, and documented the observed scaling behaviour.
- Created the final report skeleton, including section ownership, page budgets, evidence requirements and individual contribution sections.
- Removed the obsolete serial implementation prototype and updated the repository documentation accordingly.

Merged repository contributions:

| Pull request | Contribution |
| --- | --- |
| [PR #7](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/7) | Extended-step OpenMP measurements, validation evidence and full-node resource limitations |
| [PR #11](https://github.com/dakoalesia1-boop/hpc-heat-diffusion/pull/11) | Final report skeleton and obsolete source removal |

Additional contributions in progress:

- Updating README.md, REPRODUCE.md and software environment documentation.
- Preparing the experimental methodology, performance results and reproducibility sections.
- Coordinating the assembly of the final report and presentation.

Remaining responsibilities:

- Frozen-revision benchmark rerun.
- Fresh-clone reproducibility verification.
- Final report and presentation assembly.
- Recording my individual contribution and editing the combined team video.

TODO before final submission: update this contribution with the remaining completed tasks, merged pull requests and final experimental job IDs.

## Appendix B — Supporting experimental evidence

- Detailed benchmark tables.
- Additional scaling figures.
- Validation evidence.
- References to raw logs and CSV files.

TODO: Add supporting evidence after the final experiments.

### B.1 Extended-step OpenMP benchmark — Alesia

Development experiment: job 41136.

- Git revision: `69d1a85`
- Compute node: julia
- Grid: 128^3
- Time steps: 1,000
- Repetitions per configuration: 3
- Allocated logical CPUs: 64
- OMP_PLACES: cores
- OMP_PROC_BIND: spread
- Speedup baseline: one-thread OpenMP median

| Threads | Median time (s) | Speedup | Efficiency (%) | Job ID |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 1.719539 | 1.00 | 100.00 | 41136 |
| 2 | 0.778026 | 2.21 | 110.51 | 41136 |
| 4 | 0.393117 | 4.37 | 109.35 | 41136 |
| 8 | 0.200110 | 8.59 | 107.41 | 41136 |
| 16 | 0.108747 | 15.81 | 98.83 | 41136 |
| 32 | 0.066725 | 25.77 | 80.53 | 41136 |
| 64 | 0.065345 | 26.31 | 41.12 | 41136 |

All 21 benchmark executions produced the same checksum and centre temperature (job 41136).

Supporting repository files:

- [Experimental analysis](../../results/alesia_fullnode.md)
- [Raw benchmark log](../../results/logs/openmp_41136.log)
- [Benchmark CSV](../../results/csv/alesia_openmp_128_1000.csv)
- [Correctness validation log](../../results/logs/validate_41133.log)

The full-node allocation restriction is documented in the experimental analysis. Final measurements and job IDs will be added after the frozen-revision rerun.
