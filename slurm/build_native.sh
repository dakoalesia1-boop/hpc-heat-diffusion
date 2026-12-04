#!/bin/bash
#SBATCH --job-name=build_native
#SBATCH --output=results/logs/%x_%j.log
#SBATCH --partition=cpu
#SBATCH --nodelist=julia
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=2G
#SBATCH --time=00:05:00
cd "$SLURM_SUBMIT_DIR"
source slurm/env.sh
make BIN=bin_native ARCH=-march=native omp
