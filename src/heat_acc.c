/* heat_acc.c - OpenACC GPU version (owner: Kohana).
 * Same stencil, formula and data layout as heat_serial.c.
 *   default     : v2 "openacc"       - one data region keeps both fields on the GPU for all steps
 *   -DACC_NAIVE : v1 "openacc-naive" - the field crosses to the GPU and back on every step
 */
#include "heat3d.h"

#include <stdio.h>
#include <stdlib.h>
#include <openacc.h>

#ifdef ACC_NAIVE
#define ACC_VERSION "openacc-naive"
#else
#define ACC_VERSION "openacc"
#endif

/* One update of the interior cells, neighbour order as heat_step_planes: x-1, x+1, y-1, y+1, z-1, z+1. */
static void acc_step(const double *restrict in, double *restrict out,
                     int nx, int ny, int nz, double alpha, size_t n) {
    const size_t sy = (size_t)nx;
    const size_t sz = (size_t)nx * (size_t)ny;
#ifdef ACC_NAIVE
    /* copy(out), not copyout(out): only interior cells are written, so the zero boundary must come from the host */
    #pragma acc parallel loop collapse(3) copyin(in[0:n]) copy(out[0:n])
#else
    #pragma acc parallel loop collapse(3) present(in[0:n], out[0:n])
#endif
    for (int z = 1; z < nz - 1; ++z)
        for (int y = 1; y < ny - 1; ++y)
            for (int x = 1; x < nx - 1; ++x) {
                size_t p = ((size_t)z * (size_t)ny + (size_t)y) * (size_t)nx + (size_t)x;
                double c = in[p];
                double nb = in[p - 1] + in[p + 1] + in[p - sy] + in[p + sy] + in[p - sz] + in[p + sz];
                out[p] = c + alpha * (nb - 6.0 * c);
            }
}

int main(int argc, char **argv) {
    heat_params p;
    if (heat_parse_args(argc, argv, &p)) return EXIT_FAILURE;

    size_t n = (size_t)p.nx * p.ny * p.nz;
    double *a = malloc(n * sizeof(double));
    double *b = malloc(n * sizeof(double));
    if (!a || !b) { fprintf(stderr, "Cannot allocate %zu cells\n", n); return EXIT_FAILURE; }

    heat_init_planes(a, p.nx, p.ny, p.nz, 0, p.nz, 0);
    heat_init_planes(b, p.nx, p.ny, p.nz, 0, p.nz, 0);

    acc_init(acc_device_nvidia);  /* GPU start-up outside the timer */
    double t0 = heat_wtime();   /* the timer includes every host<->GPU copy */
#ifdef ACC_NAIVE
    for (int s = 0; s < p.steps; ++s) {
        acc_step(a, b, p.nx, p.ny, p.nz, p.alpha, n);
        double *t = a; a = b; b = t;
    }
#else
    #pragma acc data copy(a[0:n], b[0:n])
    {
        for (int s = 0; s < p.steps; ++s) {
            acc_step(a, b, p.nx, p.ny, p.nz, p.alpha, n);
            double *t = a; a = b; b = t;
        }
    }
#endif
    #pragma acc wait
    double t1 = heat_wtime();

    double sum = heat_sum_planes(a, p.nx, p.ny, 0, p.nz);
    double center = a[heat_idx(p.nx / 2, p.ny / 2, p.nz / 2, p.nx, p.ny)];
    heat_print_result(ACC_VERSION, &p, heat_slurm_nodes(), 1, 1, 1, t1 - t0, t1 - t0, 0.0, sum, center);

    if (p.dump && heat_write_field(p.dump, a, p.nx, p.ny, p.nz)) return EXIT_FAILURE;
    free(a);
    free(b);
    return EXIT_SUCCESS;
}
