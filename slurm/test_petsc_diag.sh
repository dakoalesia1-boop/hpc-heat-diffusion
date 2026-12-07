#!/bin/bash
# Z1: short diagnostic test — 64^3, 4 ranks.
# - Process grid: printed by heat_petsc via DMDAGetInfo (always).
# - Timing breakdown: PETSC_OPTIONS=-log_view (never on argv — clashes with heat_parse_args).
# Submit:  sbatch slurm/test_petsc_diag.sh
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

echo "=== branch: $(git rev-parse --abbrev-ref HEAD) commit: $(git rev-parse --short HEAD)"
echo "=== which mpirun: $(which mpirun)"
ldd bin/heat_petsc | grep -Ei 'mpi|petsc' || true

# Plain run: must show === DMDA process grid and RESULT
echo "--- petsc_diag plain N=$N ranks=4"
$MPIRUN -np 4 ./bin/heat_petsc $N $N $N $STEPS

# -log_view via env only; -options_left 0 so unused options do not abort Finalize
echo "--- petsc_diag log_view N=$N ranks=4"
PETSC_OPTIONS="-log_view -options_left 0" \
  $MPIRUN -x PETSC_OPTIONS -np 4 ./bin/heat_petsc $N $N $N $STEPS

# Optional DM view the same way (grid line already printed above)
echo "--- petsc_diag dm_view N=$N ranks=4"
PETSC_OPTIONS="-dm_view -options_left 0" \
  $MPIRUN -x PETSC_OPTIONS -np 4 ./bin/heat_petsc $N $N $N $STEPS

echo "=== petsc_diag done"
