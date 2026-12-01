#!/bin/bash
# PETSc strong scaling on one node (same ranks pattern as run_mpi.sh).
# Submit from repo root:  sbatch slurm/run_petsc.sh
#SBATCH --job-name=petsc
#SBATCH --output=results/logs/%x_%j.log
#SBATCH --partition=cpu
#SBATCH --time=00:30:00
#SBATCH --nodes=1
#SBATCH --ntasks=16
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G

cd "$SLURM_SUBMIT_DIR"
source slurm/env.sh
module load PETSc/3.22.5-foss-2023b
export LD_LIBRARY_PATH="${EBROOTPETSC}/lib:${LD_LIBRARY_PATH}"
make petsc

N=${N:-256}
STEPS=${STEPS:-100}
REPS=${REPS:-3}
MAXP=${SLURM_NTASKS:-4}

RANKS=${RANKS:-}
if [ -z "$RANKS" ]; then
  p=1; while [ $p -lt $MAXP ]; do RANKS="$RANKS $p"; p=$((p * 2)); done
  RANKS="$RANKS $MAXP"
fi

for P in $RANKS; do
  for r in $(seq $REPS); do
    echo "--- petsc N=$N ranks=$P rep=$r"
    $MPIRUN -np $P ./bin/heat_petsc $N $N $N $STEPS
  done
done
