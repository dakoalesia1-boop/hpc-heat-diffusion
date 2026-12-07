#!/bin/bash
# K3 - OpenACC measurements + profile on haskell (owner: Kohana).
# Build, validate, and only if both comparisons PASS: measure v1/v2 and profile them.
# Submit from the repository root:  sbatch slurm/run_gpu_measure.sh
#SBATCH --job-name=gpu_measure
#SBATCH --output=results/logs/%x_%j.log
#SBATCH --partition=gpu
#SBATCH --gpus=1
#SBATCH --nodelist=haskell
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
#SBATCH --time=00:20:00

cd "$SLURM_SUBMIT_DIR"
source slurm/env.sh
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || echo "nvidia-smi not available"
module load nvhpc/25.7 || { module purge; module load nvhpc/25.7; }
nvc --version

echo "--- build (make -B acc):"
make -B acc || exit 1

echo "--- validation: 64^3, 200 steps (must PASS before any measurement)"
mkdir -p results/validation
./bin/heat_serial    64 64 64 200 0.1 results/validation/serial.raw
./bin/heat_acc_naive 64 64 64 200 0.1 results/validation/acc_naive.raw
./bin/heat_acc       64 64 64 200 0.1 results/validation/acc.raw
./bin/compare_fields results/validation/serial.raw results/validation/acc_naive.raw || exit 1
./bin/compare_fields results/validation/serial.raw results/validation/acc.raw       || exit 1

echo "--- measurements: 100 steps, 3 repetitions, v1 (naive) and v2"
for rep in 1 2 3; do
  for n in 128 256 512; do
    ./bin/heat_acc_naive $n $n $n 100
    ./bin/heat_acc       $n $n $n 100
  done
done

echo "--- 256^3, 1000 steps, 3 repetitions (one-time copy of v2 amortised)"
for rep in 1 2 3; do
  ./bin/heat_acc_naive 256 256 256 1000
  ./bin/heat_acc       256 256 256 1000
done

echo "--- nsys profiles at 256^3, 100 steps (written to results/profiling/, kept out of this log)"
mkdir -p results/profiling
rm -f results/profiling/acc_naive_256.* results/profiling/acc_256.*
nsys profile -o results/profiling/acc_naive_256 --stats=true ./bin/heat_acc_naive 256 256 256 100 > results/profiling/acc_naive_256_stats.txt 2>&1
nsys profile -o results/profiling/acc_256       --stats=true ./bin/heat_acc       256 256 256 100 > results/profiling/acc_256_stats.txt 2>&1
ls -l results/profiling/
echo "=== done"
