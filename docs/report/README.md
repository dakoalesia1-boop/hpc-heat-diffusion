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

- SciTech hardware and software environment.
- Experimental configurations and problem sizes.
- Initial conditions and generated datasets.
- Measurement procedures and repetitions.
- Correctness validation.
- Resource allocation and experimental limitations.

TODO: Add final section text.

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

- Repository URL and final Git tag.
- Source code and configuration.
- Compiler, libraries and module versions.
- SLURM scripts and execution commands.
- Reference to REPRODUCE.md.
- Fresh-clone verification and corresponding job IDs.

TODO: Add final reproducibility evidence.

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

TODO: Individual contribution.

## Appendix B — Supporting experimental evidence

- Detailed benchmark tables.
- Additional scaling figures.
- Validation evidence.
- References to raw logs and CSV files.

TODO: Add supporting evidence after the final experiments.
