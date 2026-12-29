/* Check the PETSc errors before the main program can abort on a failed call. */
#include <math.h>
#include "bc.h"

int main(int argc, char **argv)
{
  Ctx ctx;
  PetscErrorCode initial, stored;
  PetscScalar after_initial, after_stored, valid;
  const PetscInt top = 0;

  PetscCall(PetscInitialize(&argc, &argv, NULL, NULL));
  PetscCall(SetupCtx(&ctx));
  PetscCall(VecSet(ctx.solution.S_s, 2.0));
  PetscCall(VecSet(ctx.solution.S, 7.0));

  PetscCall(PetscPushErrorHandler(PetscReturnErrorHandler, NULL));
  initial = set_surface_entropy_constant(&ctx);
  PetscCall(VecGetValues(ctx.solution.S, 1, &top, &after_initial));
  PetscCall(VecSet(ctx.solution.dSdxi, NAN));
  stored = set_surface_entropy_from_surface_gradient(&ctx);
  PetscCall(VecGetValues(ctx.solution.S, 1, &top, &after_stored));
  PetscCall(PetscPopErrorHandler());

  PetscCall(VecSet(ctx.solution.dSdxi, 0.0));
  PetscCall(set_surface_entropy_from_surface_gradient(&ctx));
  PetscCall(VecGetValues(ctx.solution.S, 1, &top, &valid));
  PetscCall(DestroyCtx(&ctx));
  PetscCall(PetscPrintf(PETSC_COMM_WORLD,
      "{\"initial_fp\":%d,\"stored_fp\":%d,\"unchanged\":%d,\"valid\":%.17e}\n",
      initial == PETSC_ERR_FP, stored == PETSC_ERR_FP,
      after_initial == 7.0 && after_stored == 7.0, (double)valid));
  return (int)PetscFinalize();
}
