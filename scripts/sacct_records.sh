#!/bin/bash
# Resource record for every job cited in the report (V5): results/sacct/<job ID>.txt
# Run on the SciTech login node, from the repository root, after the jobs have finished:
#   bash scripts/sacct_records.sh 43001 43002 43003 ...
# Each file holds the allocation (nodes, CPUs), elapsed time, CPU time, peak memory and state.
set -e
if [ $# -eq 0 ]; then
  echo "usage: bash scripts/sacct_records.sh JOBID [JOBID ...]" >&2
  exit 1
fi
mkdir -p results/sacct
for id in "$@"; do
  sacct -j "$id" --format=JobID,JobName,Partition,NodeList,AllocCPUS,Elapsed,TotalCPU,MaxRSS,State \
    > "results/sacct/$id.txt"
  if [ "$(wc -l < "results/sacct/$id.txt")" -le 2 ]; then
    echo "WARNING: sacct has no record for job $id (check the ID)" >&2
  else
    echo "results/sacct/$id.txt"
  fi
done
