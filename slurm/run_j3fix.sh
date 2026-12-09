#!/bin/bash
# J3-fix (review R-J3): the 1-node and 2-node MPI cases run as steps of ONE 2-node job,
# so every case uses the same CPUs at the same moment. Strong (N^3) and weak (PLANES per rank).
# Submit from the repository root (after `make`):  sbatch -w julia,fortran slurm/run_j3fix.sh
#SBATCH --job-name=j3fix
#SBATCH --output=results/logs/%x_%j.log
#SBATCH --partition=cpu
#SBATCH --time=00:30:00
#SBATCH --nodes=2
#SBATCH --ntasks-per-node=16
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G

cd "$SLURM_SUBMIT_DIR"
source slurm/env.sh

N=${N:-256}
STEPS=${STEPS:-100}
REPS=${REPS:-5}   # 5 instead of 3: the nodes are shared with other jobs, 3 runs spread up to 80% (42544)
PLANES=${PLANES:-32}

# run CASE NODES RANKS NZ: REPS srun steps, ranks spread evenly over the nodes
run() {
  local case=$1 nodes=$2 ranks=$3 nz=$4
  local ppn=$((ranks / nodes))
  echo "--- case=$case cpus: $(srun -N $nodes -n $ranks --ntasks-per-node=$ppn --cpu-bind=none bash -c 'echo "$(hostname):$(grep Cpus_allowed_list /proc/self/status | cut -f2)"' | sort -u | tr '\n' ' ')"  
  for r in $(seq $REPS); do
    echo "--- case=$case nodes=$nodes ranks=$ranks nz=$nz rep=$r"
    srun -N $nodes -n $ranks --ntasks-per-node=$ppn --cpu-bind=none ./bin/heat_mpi $N $N $nz $STEPS
  done
}

# Strong scaling: N x N x N for every rank count
run strong-1node 1 1  $N
run strong-1node 1 16 $N
run strong-2node 2 16 $N
run strong-2node 2 32 $N

# Weak scaling: nz = PLANES * ranks (fixed work per rank)
run weak-1node 1 1  $PLANES
run weak-1node 1 16 $((PLANES * 16))
run weak-2node 2 16 $((PLANES * 16))
run weak-2node 2 32 $((PLANES * 32))

# Transport-setting test: the same 1-node 16-rank cases with the MPI settings that $MPIRUN passes
# on its command line (pml ob1, btl self,vader,tcp) instead of Open MPI's default (UCX). On ONE node
# the ranks talk through shared memory (vader), so this does NOT test the network.
(
  export OMPI_MCA_pml=ob1 OMPI_MCA_btl=self,vader,tcp
  echo "--- MPI transport settings: $(env | grep '^OMPI_MCA_' | tr '\n' ' ')"
  run strong-1node-ob1 1 16 $N
  run weak-1node-ob1   1 16 $((PLANES * 16))
)
