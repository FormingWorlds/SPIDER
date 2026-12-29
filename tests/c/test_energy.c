/* Supply a known residual in W/m^2 without solving for a mantle profile. */
#include "energy.h"

static PetscErrorCode flux_residual(SNES snes, Vec x, Vec r, void *ctx)
{
  return VecCopy(x, r);
}

int main(int argc, char **argv)
{
  Ctx ctx;
  SNES snes;
  Vec x, r;
  PetscReal limit = 0.0;
  PetscErrorCode inside, outside;

  PetscCall(PetscInitialize(&argc, &argv, NULL, NULL));
  PetscCall(SetupCtx(&ctx));
  PetscCall(PetscOptionsGetReal(NULL, NULL, "-probe_limit", &limit, NULL));
  PetscCall(SNESCreate(PETSC_COMM_SELF, &snes));
  PetscCall(SNESSetTolerances(snes, 1.0, 1e-9, PETSC_DEFAULT, PETSC_DEFAULT, PETSC_DEFAULT));
  PetscCall(VecCreateSeq(PETSC_COMM_SELF, 1, &x));
  PetscCall(VecDuplicate(x, &r));
  PetscCall(SNESSetFunction(snes, r, flux_residual, NULL));

  /* A negative residual just outside the limit also tests the absolute value. */
  PetscCall(PetscPushErrorHandler(PetscReturnErrorHandler, NULL));
  PetscCall(VecSet(x, limit - 1e-6));
  inside = check_prescribed_surface_flux(&ctx, snes, x, r);
  PetscCall(VecSet(x, -limit - 1e-6));
  outside = check_prescribed_surface_flux(&ctx, snes, x, r);
  PetscCall(PetscPopErrorHandler());

  PetscCall(SNESDestroy(&snes));
  PetscCall(VecDestroy(&r));
  PetscCall(VecDestroy(&x));
  PetscCall(DestroyCtx(&ctx));
  PetscCall(PetscPrintf(PETSC_COMM_WORLD, "{\"accepted\":%d,\"rejected\":%d}\n",
                        inside == 0, outside == PETSC_ERR_CONV_FAILED));
  return (int)PetscFinalize();
}
