# Installation with quadruple precision

**An unmodified PETSc cannot build SPIDER in quadruple precision.** Use the [standard installation](installation.md), which is in double precision.

SPIDER steps in time with SUNDIALS, through the interface of PETSc. In PETSc commit `63b725033a` and in the releases 3.19.0 and 3.19.6, this interface accepts double precision only. A configure step with `--with-precision=__float128` and SUNDIALS therefore stops.

A build in quadruple precision needs all of these parts:

- a GCC compiler with `quadmath.h` (on macOS, `gcc` is often Apple Clang, which does not have it);
- a SUNDIALS library in quadruple precision. The modified version for SPIDER, `psanan/sundials-quad` on Bitbucket, is not public;
- a PETSc version with a SUNDIALS interface that accepts this library. SPIDER does not provide one.

The C code of SPIDER keeps its support for this precision. Two limits hold: the [external mesh](external_mesh_input.md) stops with an error, and SPIDER has no test in quadruple precision.
