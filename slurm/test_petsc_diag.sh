#!/bin/bash
# Z1: short diagnostic test — 64^3, 4 ranks, -dm_view and -log_view via PETSC_OPTIONS.
# Submit from repo root:  sbatch slurm/test_petsc_diag.sh
#SBATCH --job-name=petsc_diag
#SBATCH --output=results/logs/%x_%j.log
#SBATCH --partition=cpu
#SBATCH --nodelist=julia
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

N=${N:-64}
STEPS=${STEPS:-100}

echo "=== which mpirun: $(which mpirun)"
echo "=== ldd (mpi/petsc):"
ldd bin/heat_petsc | grep -Ei 'mpi|petsc' || true

echo "--- petsc_diag N=$N ranks=4 dm_view"
PETSC_OPTIONS="-dm_view" $MPIRUN -x PETSC_OPTIONS -np 4 ./bin/heat_petsc $N $N $N $STEPS

echo "--- petsc_diag N=$N ranks=4 log_view"
PETSC_OPTIONS="-log_view" $MPIRUN -x PETSC_OPTIONS -np 4 ./bin/heat_petsc $N $N $N $STEPS

echo "=== petsc_diag done"
