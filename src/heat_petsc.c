/*
 * heat_petsc.c - library version: same 7-point Jacobi stencil via PETSc DMDA.
 * Domain decomposition and ghost exchange come from DMDA; the update formula
 * matches heat_step_planes (neighbour order: x-1, x+1, y-1, y+1, z-1, z+1).
 */
#include "heat3d.h"

#include <petscdm.h>
#include <petscdmda.h>
#include <petscvec.h>

#include <mpi.h>
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv) {
    PetscCall(PetscInitialize(&argc, &argv, NULL, NULL));

    heat_params p;
    if (heat_parse_args(argc, argv, &p)) {
        PetscFinalize();
        return EXIT_FAILURE;
    }

    DM da;
    PetscCall(DMDACreate3d(PETSC_COMM_WORLD,
                           DM_BOUNDARY_NONE, DM_BOUNDARY_NONE, DM_BOUNDARY_NONE,
                           DMDA_STENCIL_STAR,
                           p.nx, p.ny, p.nz,
                           PETSC_DECIDE, PETSC_DECIDE, PETSC_DECIDE,
                           1, 1, NULL, NULL, NULL, &da));
    PetscCall(DMSetFromOptions(da));
    PetscCall(DMSetUp(da));

    /* Always print the DMDA process grid (fallback if -dm_view is silent). */
    {
        PetscInt dim, M, N, P, m, n, p, dof, s;
        DMBoundaryType bx, by, bz;
        DMDAStencilType st;
        int r0 = 0;
        MPI_Comm_rank(PETSC_COMM_WORLD, &r0);
        PetscCall(DMDAGetInfo(da, &dim, &M, &N, &P, &m, &n, &p, &dof, &s, &bx, &by, &bz, &st));
        if (r0 == 0)
            printf("=== DMDA process grid: %d x %d x %d ranks over global %d x %d x %d\n",
                   (int)m, (int)n, (int)p, (int)M, (int)N, (int)P);
    }

    Vec u, unew, ul;
    PetscCall(DMCreateGlobalVector(da, &u));
    PetscCall(VecDuplicate(u, &unew));
    PetscCall(DMCreateLocalVector(da, &ul));

    PetscInt xs, ys, zs, xm, ym, zm;
    PetscCall(DMDAGetCorners(da, &xs, &ys, &zs, &xm, &ym, &zm));

    {
        PetscScalar ***au;
        PetscCall(DMDAVecGetArray(da, u, &au));
        for (PetscInt k = zs; k < zs + zm; ++k)
            for (PetscInt j = ys; j < ys + ym; ++j)
                for (PetscInt i = xs; i < xs + xm; ++i)
                    au[k][j][i] = (PetscScalar)heat_initial_value((int)i, (int)j, (int)k,
                                                                  p.nx, p.ny, p.nz);
        PetscCall(DMDAVecRestoreArray(da, u, &au));
    }
    PetscCall(VecCopy(u, unew));

    int rank = 0, size = 1;
    MPI_Comm_rank(PETSC_COMM_WORLD, &rank);
    MPI_Comm_size(PETSC_COMM_WORLD, &size);

    MPI_Barrier(PETSC_COMM_WORLD);
    double t0 = MPI_Wtime(), tcomm = 0.0;

    for (int s = 0; s < p.steps; ++s) {
        double c0 = MPI_Wtime();
        PetscCall(DMGlobalToLocalBegin(da, u, INSERT_VALUES, ul));
        PetscCall(DMGlobalToLocalEnd(da, u, INSERT_VALUES, ul));
        tcomm += MPI_Wtime() - c0;

        const PetscScalar ***alin;
        PetscScalar ***aout;
        PetscCall(DMDAVecGetArrayRead(da, ul, &alin));
        PetscCall(DMDAVecGetArray(da, unew, &aout));

        for (PetscInt k = zs; k < zs + zm; ++k) {
            for (PetscInt j = ys; j < ys + ym; ++j) {
                for (PetscInt i = xs; i < xs + xm; ++i) {
                    if (i == 0 || i == p.nx - 1 || j == 0 || j == p.ny - 1 ||
                        k == 0 || k == p.nz - 1) {
                        aout[k][j][i] = 0.0;
                        continue;
                    }
                    double c = (double)alin[k][j][i];
                    double nb = (double)alin[k][j][i - 1] + (double)alin[k][j][i + 1]
                              + (double)alin[k][j - 1][i] + (double)alin[k][j + 1][i]
                              + (double)alin[k - 1][j][i] + (double)alin[k + 1][j][i];
                    aout[k][j][i] = (PetscScalar)(c + p.alpha * (nb - 6.0 * c));
                }
            }
        }

        PetscCall(DMDAVecRestoreArrayRead(da, ul, &alin));
        PetscCall(DMDAVecRestoreArray(da, unew, &aout));
        PetscCall(VecSwap(u, unew));
    }

    double ttotal = MPI_Wtime() - t0;
    double tcompute = ttotal - tcomm;

    PetscScalar vsum = 0.0;
    PetscCall(VecSum(u, &vsum));

    double lcen = 0.0;
    {
        PetscInt cx = p.nx / 2, cy = p.ny / 2, cz = p.nz / 2;
        if (cx >= xs && cx < xs + xm && cy >= ys && cy < ys + ym &&
            cz >= zs && cz < zs + zm) {
            const PetscScalar ***a;
            PetscCall(DMDAVecGetArrayRead(da, u, &a));
            lcen = (double)a[cz][cy][cx];
            PetscCall(DMDAVecRestoreArrayRead(da, u, &a));
        }
    }
    double gcen = 0.0;
    MPI_Reduce(&lcen, &gcen, 1, MPI_DOUBLE, MPI_SUM, 0, MPI_COMM_WORLD);

    double times[3] = {ttotal, tcompute, tcomm}, tmax[3];
    MPI_Reduce(times, tmax, 3, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);

    if (rank == 0)
        heat_print_result("petsc", &p, heat_slurm_nodes(), size, 1, 0,
                          tmax[0], tmax[1], tmax[2], (double)vsum, gcen);

    if (p.dump) {
        Vec natural, full = NULL;
        VecScatter scatter;
        PetscCall(DMDACreateNaturalVector(da, &natural));
        PetscCall(DMDAGlobalToNaturalBegin(da, u, INSERT_VALUES, natural));
        PetscCall(DMDAGlobalToNaturalEnd(da, u, INSERT_VALUES, natural));
        PetscCall(VecScatterCreateToZero(natural, &scatter, &full));
        PetscCall(VecScatterBegin(scatter, natural, full, INSERT_VALUES, SCATTER_FORWARD));
        PetscCall(VecScatterEnd(scatter, natural, full, INSERT_VALUES, SCATTER_FORWARD));
        if (rank == 0) {
            const PetscScalar *arr;
            PetscCall(VecGetArrayRead(full, &arr));
            size_t n = (size_t)p.nx * (size_t)p.ny * (size_t)p.nz;
            double *tmp = malloc(n * sizeof(double));
            if (!tmp) {
                fprintf(stderr, "dump allocation failed\n");
            } else {
                for (size_t i = 0; i < n; ++i) tmp[i] = (double)arr[i];
                heat_write_field(p.dump, tmp, p.nx, p.ny, p.nz);
                free(tmp);
            }
            PetscCall(VecRestoreArrayRead(full, &arr));
        }
        PetscCall(VecScatterDestroy(&scatter));
        PetscCall(VecDestroy(&natural));
        if (full) PetscCall(VecDestroy(&full));
    }

    PetscCall(VecDestroy(&ul));
    PetscCall(VecDestroy(&unew));
    PetscCall(VecDestroy(&u));
    PetscCall(DMDestroy(&da));
    PetscCall(PetscFinalize());
    return EXIT_SUCCESS;
}
