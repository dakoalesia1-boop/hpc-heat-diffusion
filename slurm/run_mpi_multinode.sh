#!/bin/bash
# MPI strong scaling across nodes (J2). Based on run_mpi.sh, launched with srun.
# Submit from the repository root (after `make`):
#   N=256 sbatch slurm/run_mpi_multinode.sh                                   (2 nodes)
#   N=256 RANKS="3 6 12 24 48" sbatch --nodes=3 slurm/run_mpi_multinode.sh    (3 nodes)
#   N=256 RANKS="2 4 8 16" sbatch --nodes=1 slurm/run_mpi_multinode.sh       (1 node, same launcher)
# CPUs: --cpus-per-task=1 as in run_mpi.sh (job 32291), so runs compare rank for rank.
# SciTech counts hyperthreads, so two ranks can share one physical core (see "allowed cpus").
# Total ranks must stay <= 64 (QoS MaxTRESPU cpu=64), otherwise the job stays pending.
#SBATCH --job-name=mpi_multinode
#SBATCH --output=results/logs/%x_%j.log
#SBATCH --partition=cpu
#SBATCH --time=00:30:00
#SBATCH --nodes=2
#SBATCH --ntasks-per-node=16
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G

cd "$SLURM_SUBMIT_DIR"
source slurm/env.sh

# Launcher: srun. Slurm's default MPI plugin here is pmix (MpiDefault = pmix), and srun
# started heat_mpi as one 4-rank job across 2 nodes in job 41329. $MPIRUN from env.sh
# cannot cross nodes (--mca plm ^slurm keeps all ranks on one node), and mpirun with a
# hostfile over ssh fails ("no route found", job 41287 test 3).
# --cpu-bind=none matches the --bind-to none of $MPIRUN used for the 1-node baseline (job 32291).
N=${N:-256}
STEPS=${STEPS:-100}
REPS=${REPS:-3}
NN=${SLURM_NNODES:-2}
RANKS=${RANKS:-"2 4 8 16 32"}
PLANES=${PLANES:-} # weak scaling: planes per rank, nz = PLANES * ranks (empty = N^3 cube, as in J2)


echo "--- nodes: $SLURM_JOB_NODELIST ($NN nodes), launcher: srun --cpu-bind=none"

for P in $RANKS; do
  if [ $((P % NN)) -ne 0 ]; then
    echo "--- skip ranks=$P (not divisible by $NN nodes)"
    continue
  fi
  PPN=$((P / NN))
  if [ -n "$PLANES" ]; then NZ=$((PLANES * P)); else NZ=$N; fi
  # The same number of ranks on every node. Otherwise runs with few ranks could all
  # land on the first node and never cross the network.
  LAUNCH="srun -n $P --ntasks-per-node=$PPN --cpu-bind=none"
  echo "--- placement ranks=$P ($PPN per node):"
  $LAUNCH bash -c 'echo "rank $SLURM_PROCID on $(hostname)"' | sort -k2 -n
  for r in $(seq $REPS); do
    echo "--- mpi-multinode N=$N NZ=$NZ ranks=$P nodes=$NN rep=$r"
    $LAUNCH ./bin/heat_mpi $N $N $NZ $STEPS
  done
done
