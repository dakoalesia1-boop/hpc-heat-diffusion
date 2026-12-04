#!/bin/bash
# OpenACC GPU version - owner: Kohana. Builds inside the job and validates v1 and v2 against serial.
# Submit from the repository root:  sbatch slurm/run_gpu.sh
#SBATCH --job-name=gpu_acc
#SBATCH --output=results/logs/%x_%j.log
#SBATCH --partition=gpu
#SBATCH --gpus=1
#SBATCH --nodelist=haskell
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:10:00

cd "$SLURM_SUBMIT_DIR"
source slurm/env.sh
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || echo "nvidia-smi not available"
module load nvhpc/25.7 || { module purge; module load nvhpc/25.7; }
nvc --version
which nsys || echo "nsys not found"

echo "--- build (make -B acc, -Minfo=accel output below):"
make -B acc

echo "--- validation: 64^3, 200 steps, against the gcc-built serial binary"
mkdir -p results/validation
./bin/heat_serial    64 64 64 200 0.1 results/validation/serial.raw
./bin/heat_acc_naive 64 64 64 200 0.1 results/validation/acc_naive.raw
./bin/heat_acc       64 64 64 200 0.1 results/validation/acc.raw
./bin/compare_fields results/validation/serial.raw results/validation/acc_naive.raw
./bin/compare_fields results/validation/serial.raw results/validation/acc.raw
