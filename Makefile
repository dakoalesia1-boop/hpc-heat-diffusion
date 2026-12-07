# Build every version of the 3D heat diffusion solver.
#   make            -> serial, openmp, mpi, compare tool
#   make serial     -> bin/heat_serial
#   make omp        -> bin/heat_omp
#   make mpi        -> bin/heat_mpi      (needs mpicc: module load OpenMPI/...)
#   make petsc      -> bin/heat_petsc    (needs: module load PETSc/3.22.5-foss-2023b)
#   make stream     -> bin/stream        (STREAM memory-bandwidth benchmark, tools/stream.c)
#   make clean
#   make ARCH=-march=native   -> tune for the CPU that compiles (only if login and compute nodes have the same CPU)
# Record any flag change in env/compiler_flags.txt.

CC      = gcc
MPICC   = mpicc
ARCH    ?=
CFLAGS  ?= -O3 $(ARCH) -std=c11 -Wall -Wextra
OMPFLAG ?= -fopenmp
LDLIBS  = -lm

BIN  = bin
CORE = src/heat3d.c src/heat3d.h

.PHONY: all serial omp mpi petsc tools stream clean

all: serial omp blocked mpi tools

serial: $(BIN)/heat_serial
omp:    $(BIN)/heat_omp
blocked: $(BIN)/heat_omp_blocked
mpi:    $(BIN)/heat_mpi
petsc:  $(BIN)/heat_petsc
tools:  $(BIN)/compare_fields
stream: $(BIN)/stream

$(BIN):
	mkdir -p $(BIN)

$(BIN)/heat_serial: src/heat_serial.c $(CORE) | $(BIN)
	$(CC) $(CFLAGS) -o $@ src/heat_serial.c src/heat3d.c $(LDLIBS)

$(BIN)/heat_omp: src/heat_omp.c $(CORE) | $(BIN)
	$(CC) $(CFLAGS) $(OMPFLAG) -o $@ src/heat_omp.c src/heat3d.c $(LDLIBS)

$(BIN)/heat_omp_blocked: src/heat_omp_blocked.c $(CORE) | $(BIN)
	$(CC) $(CFLAGS) $(OMPFLAG) -o $@ src/heat_omp_blocked.c src/heat3d.c $(LDLIBS)

$(BIN)/heat_mpi: src/heat_mpi.c $(CORE) | $(BIN)
	$(MPICC) $(CFLAGS) -o $@ src/heat_mpi.c src/heat3d.c $(LDLIBS)

$(BIN)/heat_petsc: src/heat_petsc.c $(CORE) | $(BIN)
	$(MPICC) $(CFLAGS) -I$(EBROOTPETSC)/include -o $@ src/heat_petsc.c src/heat3d.c -L$(EBROOTPETSC)/lib -Wl,-rpath,$(EBROOTPETSC)/lib -lpetsc $(LDLIBS)

$(BIN)/compare_fields: tools/compare_fields.c | $(BIN)
	$(CC) $(CFLAGS) -o $@ tools/compare_fields.c $(LDLIBS)

# STREAM: 200M-element arrays (3 x 1.6 GB, far larger than any cache; the size that job 32293's timings imply).
# -mcmodel=medium is needed for static arrays above 2 GB. Best of 20 repetitions per kernel.
STREAMFLAGS = -O3 $(OMPFLAG) -mcmodel=medium -DSTREAM_ARRAY_SIZE=200000000 -DNTIMES=20

$(BIN)/stream: tools/stream.c | $(BIN)
	$(CC) $(STREAMFLAGS) -o $@ tools/stream.c

clean:
	rm -rf $(BIN)

# OpenACC GPU version (Kohana). Not in "all": needs module nvhpc/25.7, built inside the GPU job.
ACC      = nvc
ACCFLAGS = -O3 -acc -gpu=cc89 -Minfo=accel

.PHONY: acc
acc: $(BIN)/heat_acc $(BIN)/heat_acc_naive

$(BIN)/heat_acc: src/heat_acc.c $(CORE) | $(BIN)
	$(ACC) $(ACCFLAGS) -o $@ src/heat_acc.c src/heat3d.c $(LDLIBS)

$(BIN)/heat_acc_naive: src/heat_acc.c $(CORE) | $(BIN)
	$(ACC) $(ACCFLAGS) -DACC_NAIVE -o $@ src/heat_acc.c src/heat3d.c $(LDLIBS)
