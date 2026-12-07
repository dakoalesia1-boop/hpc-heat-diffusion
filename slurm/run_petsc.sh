#!/bin/bash
# PETSc strong scaling on one node — same ranks/node as run_mpi.sh / job 32291.
# Submit from repo root:  sbatch slurm/run_petsc.sh
#SBATCH --job-name=petsc
#SBATCH --output=results/logs/%x_%j.log
#SBATCH --partition=cpu
#SBATCH --nodelist=julia
#SBATCH --time=01:00:00
#SBATCH --nodes=1
#SBATCH --ntasks=64
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G

cd "$SLURM_SUBMIT_DIR"
source slurm/env.sh
module load PETSc/3.22.5-foss-2023b
export LD_LIBRARY_PATH="${EBROOTPETSC}/lib:${LD_LIBRARY_PATH}"
make petsc

# Z2 review check: PETSc binary must link the same Open MPI as $MPIRUN
echo "=== which mpirun: $(which mpirun)"
echo "=== MPIRUN=$MPIRUN"
echo "=== ldd bin/heat_petsc (MPI / PETSc libs):"
ldd bin/heat_petsc | grep -Ei 'mpi|petsc' || true

N=${N:-256}
STEPS=${STEPS:-100}
REPS=${REPS:-3}
MAXP=${SLURM_NTASKS:-4}

RANKS=${RANKS:-}
if [ -z "$RANKS" ]; then
  p=1; while [ $p -lt $MAXP ]; do RANKS="$RANKS $p"; p=$((p * 2)); done
  RANKS="$RANKS $MAXP"
fi

# Diagnostics via PETSC_OPTIONS (not argv): heat_parse_args would otherwise
# treat -dm_view/-log_view as nx or alpha (job 42284). -x forwards the env to ranks.
echo "--- petsc N=$N ranks=4 dm_view (PETSC_OPTIONS)"
PETSC_OPTIONS="-dm_view" $MPIRUN -x PETSC_OPTIONS -np 4 ./bin/heat_petsc $N $N $N $STEPS

echo "--- petsc N=$N ranks=4 log_view (PETSC_OPTIONS)"
PETSC_OPTIONS="-log_view" $MPIRUN -x PETSC_OPTIONS -np 4 ./bin/heat_petsc $N $N $N $STEPS

for P in $RANKS; do
  for r in $(seq $REPS); do
    echo "--- petsc N=$N ranks=$P rep=$r"
    $MPIRUN -np $P ./bin/heat_petsc $N $N $N $STEPS
  done
done
