#!/bin/bash
#SBATCH --job-name=profile
#SBATCH --partition=cpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --time=00:30:00
#SBATCH --mem=8G
#SBATCH --output=results/logs/profile_%j.log
# Profiling of the serial solver: gprof (where the time goes) and Valgrind cachegrind (cache behaviour).
# Hardware counters (perf, PAPI) are blocked on SciTech: perf_event_paranoid = 4.
source slurm/env.sh
echo "=== perf_event_paranoid: $(cat /proc/sys/kernel/perf_event_paranoid)"
OUT=results/profiling
mkdir -p $OUT

echo "--- gprof: 256^3, 100 steps"
gcc -O3 -fno-inline -pg -std=c11 -o bin/heat_serial_pg src/heat_serial.c src/heat3d.c -lm
./bin/heat_serial_pg 256 256 256 100 0.1
gprof -b -p bin/heat_serial_pg gmon.out > $OUT/gprof_serial_256.txt
head -15 $OUT/gprof_serial_256.txt
rm -f gmon.out

echo "--- cachegrind: 256^3, 5 steps, last-level cache 32 MB"
module load Valgrind/3.23.0-gompi-2023b
valgrind --tool=cachegrind --cache-sim=yes --LL=33554432,16,64 \
  --cachegrind-out-file=$OUT/cachegrind_serial_256.out \
  ./bin/heat_serial 256 256 256 5 0.1 2>&1 | grep -E "RESULT|refs|misses|miss rate"

echo "--- cachegrind: openmp (no blocking), 1 thread, 256^3, 5 steps, last-level cache 32 MB"
OMP_NUM_THREADS=1 valgrind --tool=cachegrind --cache-sim=yes --LL=33554432,16,64 \
  --cachegrind-out-file=$OUT/cachegrind_omp_256.out \
  ./bin/heat_omp 256 256 256 5 0.1 2>&1 | grep -E "RESULT|refs|misses|miss rate"

echo "--- cachegrind: openmp-blocked BY=16, 1 thread, 256^3, 5 steps, last-level cache 32 MB"
OMP_NUM_THREADS=1 BY=16 valgrind --tool=cachegrind --cache-sim=yes --LL=33554432,16,64 \
  --cachegrind-out-file=$OUT/cachegrind_blocked_256.out \
  ./bin/heat_omp_blocked 256 256 256 5 0.1 2>&1 | grep -E "openmp-blocked|RESULT|refs|misses|miss rate"

# SIMULATION (not a measurement): last-level cache of 2 MiB = one core's share of a 32 MiB L3
# shared by 16 cores (2 x 128 cores, 16 L3 instances of 32 MiB). 512^3: one plane = 2 MiB,
# so planes z-1, z, z+1 do not fit without blocking. 1 thread, 3 steps.
echo "--- cachegrind SIMULATION: openmp (no blocking), 1 thread, 512^3, 3 steps, last-level cache 2 MiB"
OMP_NUM_THREADS=1 valgrind --tool=cachegrind --cache-sim=yes --LL=2097152,16,64 \
  --cachegrind-out-file=$OUT/cachegrind_omp_512_LL2M.out \
  ./bin/heat_omp 512 512 512 3 0.1 2>&1 | grep -E "RESULT|refs|misses|miss rate"

echo "--- cachegrind SIMULATION: openmp-blocked BY=8, 1 thread, 512^3, 3 steps, last-level cache 2 MiB"
OMP_NUM_THREADS=1 BY=8 valgrind --tool=cachegrind --cache-sim=yes --LL=2097152,16,64 \
  --cachegrind-out-file=$OUT/cachegrind_blocked_512_LL2M.out \
  ./bin/heat_omp_blocked 512 512 512 3 0.1 2>&1 | grep -E "openmp-blocked|RESULT|refs|misses|miss rate"
