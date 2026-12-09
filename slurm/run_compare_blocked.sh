#!/bin/bash
#SBATCH --job-name=compare_blocked
#SBATCH --output=results/logs/%x_%j.log
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=64
#SBATCH --mem=8G
#SBATCH --time=00:45:00
# One job, one CPU set (printed in the header by env.sh):
#   STREAM first, then serial, then plain OpenMP, -march=native OpenMP and y-blocked
#   OpenMP taking turns (same N, same threads, same repetition).
# BY = N/64 -> 64 y-blocks, enough for 64 threads (256^3: BY=4, 512^3: BY=8).
# The native binary prints version "openmp" like the plain one; its RESULT lines are
# renamed to "openmp-native" here so collect.py keeps them apart.
cd "$SLURM_SUBMIT_DIR"
source slurm/env.sh

make && make stream && make BIN=bin_native ARCH=-march=native omp || exit 1

export OMP_PLACES=${PLACES:-cores}
export OMP_PROC_BIND=${BIND:-spread}
THREADS=${THREADS:-1 2 4 8 16 32 64}
STEPS=${STEPS:-100}
REPS=${REPS:-3}

for T in $THREADS; do
  echo "--- stream threads=$T"
  OMP_NUM_THREADS=$T ./bin/stream | grep -E "Copy|Triad"
done

for N in ${SIZES:-256 512}; do
  BY=$((N / 64))
  for r in $(seq $REPS); do
    echo "--- serial N=$N rep=$r"
    ./bin/heat_serial $N $N $N $STEPS
  done
  for T in $THREADS; do
    for r in $(seq $REPS); do
      echo "--- openmp N=$N threads=$T rep=$r"
      OMP_NUM_THREADS=$T ./bin/heat_omp $N $N $N $STEPS
      echo "--- openmp-native N=$N threads=$T rep=$r"
      OMP_NUM_THREADS=$T ./bin_native/heat_omp $N $N $N $STEPS | sed 's/^RESULT,openmp,/RESULT,openmp-native,/'
      echo "--- openmp-blocked N=$N BY=$BY threads=$T rep=$r"
      OMP_NUM_THREADS=$T BY=$BY ./bin/heat_omp_blocked $N $N $N $STEPS
    done
  done
done
