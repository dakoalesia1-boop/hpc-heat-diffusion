/*
 * heat_omp_blocked.c - shared-memory version, cache-blocked in y (one node, many threads).
 *
 * Parallelization: y is split into blocks of BY rows (env var BY, default 16);
 * each thread walks all z planes of its blocks, so planes z-1, z, z+1 of its
 * band most likely stay in cache. The x loop stays contiguous (simd).
 * Arrays are initialized in parallel with the same schedule ("first touch"),
 * so each thread's part of memory sits on the socket that later uses it.
 *
 * Thread count: OMP_NUM_THREADS. Pinning: OMP_PLACES / OMP_PROC_BIND (set in the Slurm script).
 */
#include "heat3d.h"

#include <omp.h>
#include <stdio.h>
#include <stdlib.h>

/* Rows of y per block: env var BY (default 16). Read once, printed once (outside the RESULT line). */
static int block_rows(int ny) {
    static int by = 0;
    if (by == 0) {
        const char *s = getenv("BY");
        by = (s && atoi(s) > 0) ? atoi(s) : 16;
        int nblocks = (ny + by - 1) / by;
        printf("openmp-blocked: BY=%d, %d y-blocks, %d threads\n", by, nblocks, omp_get_max_threads());
        if (nblocks < omp_get_max_threads())
            printf("WARNING: fewer y-blocks (%d) than threads (%d): some threads stay idle\n",
                   nblocks, omp_get_max_threads());
    }
    return by;
}

/* First touch with the SAME split as the stencil: block b -> same thread in both loops. */
static void init_parallel(double *u, const heat_params *p) {
    const int by = block_rows(p->ny);
    const int nblocks = (p->ny + by - 1) / by;
    #pragma omp parallel for schedule(static)
    for (int b = 0; b < nblocks; ++b) {
        const int y0 = b * by;
        const int y1 = (y0 + by < p->ny) ? y0 + by : p->ny;
        for (int z = 0; z < p->nz; ++z)
            for (int y = y0; y < y1; ++y)
                for (int x = 0; x < p->nx; ++x) {
                    double v = 0.0;
                    if (z > 0 && z < p->nz - 1 && y > 0 && y < p->ny - 1 && x > 0 && x < p->nx - 1)
                        v = heat_initial_value(x, y, z, p->nx, p->ny, p->nz);
                    u[heat_idx(x, y, z, p->nx, p->ny)] = v;
                }
    }
}

/* Each thread takes whole y-blocks and walks all z planes for its block. */
static void step_parallel(const double *restrict in, double *restrict out, int nx, int ny, int nz, double alpha) {
    const size_t sy = (size_t)nx, sz = (size_t)nx * (size_t)ny;
    const int by = block_rows(ny);
    const int nblocks = (ny + by - 1) / by;
    #pragma omp parallel for schedule(static)
    for (int b = 0; b < nblocks; ++b) {
        const int ylo = (b * by > 1) ? b * by : 1;
        const int yhi = ((b + 1) * by < ny - 1) ? (b + 1) * by : ny - 1;
        for (int z = 1; z < nz - 1; ++z)
            for (int y = ylo; y < yhi; ++y) {
                size_t row = heat_idx(0, y, z, nx, ny);
                #pragma omp simd
                for (int x = 1; x < nx - 1; ++x) {
                    size_t q = row + (size_t)x;
                    double c = in[q];
                    double nb = in[q - 1] + in[q + 1] + in[q - sy] + in[q + sy] + in[q - sz] + in[q + sz];
                    out[q] = c + alpha * (nb - 6.0 * c);
                }
            }
    }
}

int main(int argc, char **argv) {
    heat_params p;
    if (heat_parse_args(argc, argv, &p)) return EXIT_FAILURE;

    size_t n = (size_t)p.nx * p.ny * p.nz;
    double *a = malloc(n * sizeof(double));
    double *b = malloc(n * sizeof(double));
    if (!a || !b) { fprintf(stderr, "Cannot allocate %zu cells\n", n); return EXIT_FAILURE; }

    init_parallel(a, &p);
    init_parallel(b, &p);

    double t0 = omp_get_wtime();
    for (int s = 0; s < p.steps; ++s) {
        step_parallel(a, b, p.nx, p.ny, p.nz, p.alpha);
        double *t = a; a = b; b = t;
    }
    double t1 = omp_get_wtime();

    double sum = 0.0;
    #pragma omp parallel for reduction(+:sum) schedule(static)
    for (size_t i = 0; i < n; ++i) sum += a[i];

    double center = a[heat_idx(p.nx / 2, p.ny / 2, p.nz / 2, p.nx, p.ny)];
    heat_print_result("openmp-blocked", &p, heat_slurm_nodes(), 1, omp_get_max_threads(), 0,
                      t1 - t0, t1 - t0, 0.0, sum, center);

    if (p.dump && heat_write_field(p.dump, a, p.nx, p.ny, p.nz)) return EXIT_FAILURE;
    free(a);
    free(b);
    return EXIT_SUCCESS;
}
