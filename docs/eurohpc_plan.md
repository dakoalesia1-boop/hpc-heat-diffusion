# EuroHPC scale-up plan: HEAT3D on JUPITER

Group 5 · Jose Miguel Reyes Alegria · final, 13 Dec 2026 (multi-node numbers from the frozen-code run, job 44313)

Science case: the same 7-point heat-diffusion stencil on a **2048³ grid for 100,000 steps** (double precision).

## 1. Why a larger system helps
- **CPU cap:** SciTech allows at most 64 Slurm CPUs per user, i.e. 32 physical cores (job 41135 stayed pending with `QOSMaxCpuPerUserLimit`; confirmed by our instructor on 7 Dec). No whole-node run was possible.
- **Network:** between nodes only TCP is available (job 42003: no InfiniBand/RoCE on fortran or julia). Across 2 nodes, comm + wait (slowest rank) was 73–88% of the run time at 16–32 ranks, and two nodes were at most 11% faster than one at 16 ranks (job 44313). Under `srun`, runs including haskell crashed inside UCX (jobs 41359, 41363), as did one run in five per two-node case on julia (job 44313); the course's cluster support traced this to UCX and gave a workaround after our final runs.
- **GPU memory:** our fastest version (OpenACC v2, 44,355 MLUPS at 256³ with 1,000 steps on one NVIDIA RTX 6000 Ada, job 42286) runs on a 48 GB GPU. A 2048³ field needs 137 GB, and SciTech student accounts may use one GPU at a time (cluster GPU rules, https://docs.iesci.tech:8085/hpc/gpus/).

## 2. Type of system
**JUPITER Booster** (Forschungszentrum Jülich), EuroHPC's exascale system, GPU-accelerated. Official configuration (https://www.fz-juelich.de/en/jsc/jupiter/tech): 5,884 nodes; each node has 4 NVIDIA GH200 superchips, i.e. 4 Hopper GPUs with 96 GB HBM3 at 4 TB/s each, and 4 Grace CPUs (288 Arm cores per node, 120 GB LPDDR5X at 500 GB/s per CPU); GPUs in a node are linked by NVLink at 150 GB/s per direction; 4 InfiniBand NDR HCAs of 200 Gbit/s per node, DragonFly+ topology.

## 3. CPU and GPU requirements
GPU nodes. The stencil is memory-bandwidth bound, so the 4 TB/s HBM per GPU is what matters (our RTX 6000 Ada: 960 GB/s per NVIDIA's datasheet, see `results/kohana_gpu.md`). CPUs only host one MPI rank per GPU. The code is plain C11 and must be rebuilt for Arm (aarch64).

## 4. Approximate number of nodes
- **Memory:** 2048³ fits in one node (137 GB of 384 GB HBM).
- **Halo vs compute (our estimate from the official link speeds, to be measured):** with slabs, each GPU exchanges 2 planes of 2048² × 8 B = 67 MB per step: about 0.45 ms over NVLink inside a node, about 2.7 ms over one 200 Gbit/s link between nodes, against about 48 ms of compute per GPU per step at our measured rate (2048³/4 cells ÷ 44,355 MLUPS).
- **Plan:** scaling tests on 1, 2, 4, 8 and 16 nodes; production on **4 nodes (16 GPUs)**, assuming at least 50% strong-scaling efficiency there, to be confirmed by test A. This is an assumption, not a measurement: it is conservative against the estimate above (2.7 ms of halo exchange against 48 ms of compute per step, about 95% on paper), but higher than the 17–28% strong-scaling efficiency we measured on two SciTech nodes (job 44313). That figure is per CPU rank and was already 25% on one node, so it mostly reflects shared memory bandwidth and two ranks per core, not the network.

## 5. Memory
2 arrays × 8 B × 2048³ = 137 GB in total: 34 GB per GPU on 1 node, 8.6 GB per GPU on 4 nodes, plus 67 MB of ghost planes per GPU. One saved field is 69 GB.

## 6. Run duration
Updates per run: 2048³ × 100,000 = 8.59 × 10¹⁴.
One node at 4 × 44,355 = 177,420 MLUPS (measured per-GPU rate, job 42286; assumes no loss inside the node): 8.59 × 10¹⁴ ÷ 1.7742 × 10¹¹ /s = 4,842 s = **1.35 h per run on 1 node**; on 4 nodes at 50% efficiency, 0.67 h wall time (2.69 node-hours).
If the rate scaled with memory bandwidth (4 TB/s ÷ 0.96 TB/s ≈ 4.2×, an assumption), runs would be about 4× shorter. The request below does not count on that.

## 7. Number of experiments
| Test | Grid, steps | Nodes | Reps | Runs |
|---|---|---|---|---|
| A strong scaling | 2048³, 1,000 | 1, 2, 4, 8, 16 | 3 | 15 |
| B weak scaling | 2048 × 2048 × (2048·k), 1,000 | k = 1, 2, 4, 8, 16 | 3 | 15 |
| C production | 2048³, 100,000 | 4 | 3 | 3 |

## 8. Software
C11; GCC and Open MPI (CPU/MPI version; `foss/2023b` at SciTech); NVIDIA HPC SDK with `nvc` for OpenACC (`nvhpc/25.7` at SciTech); CUDA-aware MPI for GPU-to-GPU halos; PETSc (library version; 3.22.5 at SciTech); Slurm; Nsight Systems for profiling. Versions as provided by JSC's module system.

## 9. Scaling challenges
- **comm + wait** grows with ranks: 73–88% across 2 nodes over TCP (job 44313). InfiniBand should help; not measured by us.
- **Slab decomposition** sends 2 full planes per rank per step regardless of the rank count; 3D blocks (as PETSc's DMDA does, see the PETSc section) send less.
- **Memory bandwidth per node:** weak scaling on one node went from 0.331 s (1 rank) to 1.291 s (16 ranks on 8 physical cores, 26% efficiency) (job 44313).
- **Host-device copies:** 98.6% of v1's GPU time was transfers (job 42286); the field must stay on the GPU and halos go GPU to GPU.
- **Multi-GPU code does not exist yet:** our OpenACC version uses one GPU.

## 10. Support needed
Porting to MPI + OpenACC with CUDA-aware MPI on GH200 (Arm), JSC user support for modules and Slurm, and help with Nsight profiling at scale. Storage is small (a few 69 GB fields).

## 11. Requested resources
Node-hours = updates ÷ (MLUPS per node × 10⁶) ÷ 3600 ÷ efficiency × runs. MLUPS per node = 177,420 (job 42286 × 4 GPUs); efficiency assumed 50% for every multi-node run.
- A 2048³ × 1,000-step run: 8.59 × 10¹² ÷ 1.7742 × 10¹¹ ÷ 3600 = 0.01345 node-hours at 100%, **0.0269 at 50%**.
- A: 15 × 0.0269 = **0.40**
- B: 3 × (1 + 2 + 4 + 8 + 16) × 0.0269 = **2.50**
- C: 3 × 1.345 ÷ 0.5 = **8.07**
- Sum 10.97 × 1.5 safety margin = 16.5 → **request 17 node-hours (68 GPU-hours) on the JUPITER Booster.**

**Access mode:** first **EuroHPC Development Access** (code development and optimisation, allocation period one year: https://eurohpc-ju.europa.eu/eurohpc-ju-call-proposals-development-access_en) to write and validate the MPI + OpenACC version; then **EuroHPC Benchmark Access** for tests A and B (scalability tests that feed a later Regular Access proposal, maximum three months: https://eurohpc-ju.europa.eu/eurohpc-ju-call-proposals-benchmark-access_en).

## Readiness and risks
- **Ready:** CPU MPI and OpenACC versions validated against serial (CPU versions: job 44314; GPU: max difference 2.132e-14 at the frozen code, job 45105); Slurm scripts and logging; build is portable C.
- **Not ready:** multi-GPU (MPI + OpenACC) version; Arm build untested.
- **Risks:** our rate comes from a different GPU (RTX 6000 Ada, not H100); multi-node efficiency below 50% would raise the cost (the 1.5 margin covers part of it); results on TCP do not predict InfiniBand.
