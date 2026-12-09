#!/bin/bash
# Z2: fair PETSc vs hand-written MPI — both take turns in ONE job on the same CPUs.
# Z3: the serial reference runs first in the same job, so every speedup uses a time
#     measured on the same node, CPUs and moment as the MPI and PETSc runs.
# Full run:  sbatch slurm/run_petsc_vs_mpi.sh
# Test:      N=64 REPS=1 sbatch slurm/run_petsc_vs_mpi.sh
#SBATCH --job-name=petsc_vs_mpi
#SBATCH --output=results/logs/%x_%j.log
#SBATCH --partition=cpu
#SBATCH --nodelist=julia
#SBATCH --time=01:30:00
#SBATCH --nodes=1
#SBATCH --ntasks=64
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G

cd "$SLURM_SUBMIT_DIR"
source slurm/env.sh
module load PETSc/3.22.5-foss-2023b
export LD_LIBRARY_PATH="${EBROOTPETSC}/lib:${LD_LIBRARY_PATH}"

make
make petsc

N=${N:-256}
STEPS=${STEPS:-100}
REPS=${REPS:-3}
RANKS=${RANKS:-"1 2 4 8 16 32 64"}

echo "=== which mpirun: $(which mpirun)"
echo "=== MPIRUN=$MPIRUN"
ldd bin/heat_petsc | grep -Ei 'mpi|petsc' || true

# Serial reference (Z3), same job
for r in $(seq $REPS); do
  echo "--- serial N=$N rep=$r"
  ./bin/heat_serial $N $N $N $STEPS
done

for P in $RANKS; do
  for r in $(seq $REPS); do
    echo "--- mpi N=$N ranks=$P rep=$r"
    $MPIRUN -np $P ./bin/heat_mpi $N $N $N $STEPS
    echo "--- petsc N=$N ranks=$P rep=$r"
    $MPIRUN -np $P ./bin/heat_petsc $N $N $N $STEPS
  done
done

echo "=== petsc_vs_mpi done"
