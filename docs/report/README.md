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

Experiments were conducted on the SciTech HPC cluster using Slurm, GCC 13.2.0 and OpenMPI 4.1.6 through foss/2023b (job 41136). PETSc 3.22.5 was loaded separately (job 42284). OpenACC development validation used NVIDIA nvc 25.7-0 and an RTX 6000 Ada GPU on haskell (job 41685).

The standard workload uses cubic grids of 128^3, 256^3 and 512^3 cells over 100 time steps, with a deterministic central hot cube initialized to 100 and zero elsewhere. No external dataset is required.

Strong scaling varies threads or ranks at fixed workload. CPU benchmarks use three repetitions and median execution times, with speedup S(p) = T_ref/T(p) and efficiency E(p) = S(p)/p. Weak scaling uses grids of 256 x 256 x (32p) over 100 steps across one or two nodes (jobs 42005 and 42006).

Extended OpenMP scaling uses a 128^3 grid, 1,000 steps and up to 64 threads with spread binding (job 41136). Standard, native and cache-blocked OpenMP were compared under matched CPU allocations on fortran (jobs 42272-42277), using a separate serial reference (job 42285).

Development correctness checks use an absolute tolerance of 10^-10 against serial (jobs 41133, 41141 and 41685). The student QoS limits allocations to 64 logical CPUs, preventing full-node experiments (job 41135). Shared-node workloads introduce timing variability; startup workload logging was demonstrated in job 42339.

TODO before final assembly: incorporate final GPU benchmark settings, updated OpenACC validation, revised multi-node measurements and frozen-revision job IDs.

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

The planned full-node experiments could not be completed because the student QoS restricts allocations to 64 logical CPUs per user. The attempted 256-CPU allocation remained pending with QOSMaxCpuPerUserLimit and was subsequently cancelled (job 41135). This is an experimental resource limitation rather than an implementation failure.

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

Raw job logs and processed CSV files provide traceability through job IDs, Git revisions, node placement, CPU allocations and software environments. The updated job header also records neighbouring workloads at startup (job 42339), although this is not continuous resource monitoring.

TODO before final submission: insert the final Git tag, full commit SHA and fresh-clone verification job IDs after completing L3.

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