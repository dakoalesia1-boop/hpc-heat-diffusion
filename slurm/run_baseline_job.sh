#!/bin/bash
# Final baseline (V4): every baseline number and its memory-bandwidth limit from ONE job,
# so they share the same CPUs, the same node and the same moment.
#   1. STREAM (Copy and Triad), 1..64 threads        -> the bandwidth limit for this node
#   2. serial x REPS at 128^3, 256^3, 512^3            -> the speedup reference
#   3. OpenMP close and spread, 1..64 threads at 256^3 (spread also at 128^3 and 512^3)
#   4. MPI 1..64 ranks at 256^3 with $MPIRUN
# Build first (from the repository root):  source slurm/env.sh && make && make stream
# Run once per node, at the freeze:        sbatch -w julia slurm/run_baseline_job.sh
#                                           sbatch -w fortran slurm/run_baseline_job.sh
# Quick test (about a minute):             N_TEST=64 REPS=1 sbatch slurm/run_baseline_job.sh
#
# --ntasks=64 --cpus-per-task=1 (not --cpus-per-task=64): mpirun counts one slot per Slurm task,
# so with a single task "mpirun -np 64" stops with "not enough slots". The batch script itself
# may use all 64 allocated CPUs, so the OpenMP and STREAM runs still get 64 threads.
# 64 Slurm CPUs is the per-user limit on SciTech (job 41135); a Slurm CPU is one hardware thread.
#SBATCH --job-name=baseline
#SBATCH --output=results/logs/%x_%j.log
#SBATCH --partition=cpu
#SBATCH --time=00:40:00
#SBATCH --nodes=1
#SBATCH --ntasks=64
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G

cd "$SLURM_SUBMIT_DIR"
source slurm/env.sh

missing=0
for b in bin/stream bin/heat_serial bin/heat_omp bin/heat_mpi; do
  if [ ! -x "$b" ]; then echo "MISSING PROGRAM: $b"; missing=1; fi
done
if [ $missing -ne 0 ]; then
  echo "run 'make && make stream' first, then resubmit - nothing was measured"
  exit 1
fi

STEPS=${STEPS:-100}
REPS=${REPS:-3}
MAXW=${MAXW:-$(nproc)}          # CPUs this job may use (64 under the QoS limit)
if [ -n "$N_TEST" ]; then       # test mode: every grid size replaced by N_TEST
  SIZES="$N_TEST"; N_MAIN=$N_TEST
else
  SIZES="128 256 512"; N_MAIN=256
fi

# 1 2 4 8 ... up to MAXW, always ending with MAXW
WORKERS=""; w=1
while [ $w -lt $MAXW ]; do WORKERS="$WORKERS $w"; w=$((w * 2)); done
WORKERS="$WORKERS $MAXW"
echo "=== baseline: workers:$WORKERS  sizes: $SIZES  main size: $N_MAIN  steps: $STEPS  reps: $REPS"

# 1. STREAM: the bandwidth limit, measured on these CPUs, in this job
export OMP_PLACES=cores OMP_PROC_BIND=spread
echo "=== section stream  OMP_PLACES=$OMP_PLACES OMP_PROC_BIND=$OMP_PROC_BIND"
for T in $WORKERS; do
  echo "--- stream threads=$T"
  OMP_NUM_THREADS=$T ./bin/stream | grep -E "^(Copy|Triad):|Solution Validates|Failed"
done

# 2. Serial reference
echo "=== section serial  OMP_PROC_BIND=none"
for N in $SIZES; do
  for r in $(seq $REPS); do
    echo "--- serial N=$N steps=$STEPS rep=$r"
    ./bin/heat_serial $N $N $N $STEPS
  done
done

# 3. OpenMP: close and spread at the main size, spread also at the other sizes
omp_scan() {   # omp_scan BIND N
  export OMP_PLACES=cores OMP_PROC_BIND=$1
  echo "=== section openmp  OMP_PLACES=$OMP_PLACES OMP_PROC_BIND=$OMP_PROC_BIND  N=$2"
  for T in $WORKERS; do
    for r in $(seq $REPS); do
      echo "--- openmp N=$2 threads=$T rep=$r"
      OMP_NUM_THREADS=$T ./bin/heat_omp $2 $2 $2 $STEPS
    done
  done
}
omp_scan close $N_MAIN
for N in $SIZES; do omp_scan spread $N; done

# 4. MPI at the main size (ranks are not pinned: $MPIRUN uses --bind-to none)
unset OMP_PLACES
export OMP_PROC_BIND=false OMP_NUM_THREADS=1
echo "=== section mpi  OMP_PROC_BIND=none  MPIRUN=$MPIRUN"
for P in $WORKERS; do
  for r in $(seq $REPS); do
    echo "--- mpi N=$N_MAIN ranks=$P rep=$r"
    $MPIRUN -np $P ./bin/heat_mpi $N_MAIN $N_MAIN $N_MAIN $STEPS
  done
done

echo "=== baseline done"
