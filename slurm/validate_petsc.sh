#!/bin/bash
#SBATCH --job-name=validate_petsc
#SBATCH --output=results/logs/%x_%j.log
#SBATCH --partition=cpu
#SBATCH --time=00:10:00
#SBATCH --nodes=1
#SBATCH --ntasks=4
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G

cd "$SLURM_SUBMIT_DIR"
source slurm/env.sh
module load PETSc/3.22.5-foss-2023b
export LD_LIBRARY_PATH="${EBROOTPETSC}/lib:${LD_LIBRARY_PATH}"
make petsc

N=64; STEPS=200; ALPHA=0.1
OUT=results/validation; mkdir -p $OUT

./bin/heat_serial $N $N $N $STEPS $ALPHA $OUT/serial.raw
$MPIRUN -np 1 ./bin/heat_petsc $N $N $N $STEPS $ALPHA $OUT/petsc_np1.raw
$MPIRUN -np 4 ./bin/heat_petsc $N $N $N $STEPS $ALPHA $OUT/petsc_np4.raw

status=0
./bin/compare_fields $OUT/serial.raw $OUT/petsc_np1.raw || status=1
./bin/compare_fields $OUT/serial.raw $OUT/petsc_np4.raw || status=1
[ $status -eq 0 ] && echo "PETSC MATCHES SERIAL (np=1 and np=4)" || echo "PETSC MISMATCH"
exit $status
