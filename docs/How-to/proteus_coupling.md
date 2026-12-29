# Coupling to PROTEUS

SPIDER is the C, PETSc-based interior module of the [PROTEUS](https://proteus-framework.org/PROTEUS) framework. PROTEUS does not link SPIDER as a library: it runs the compiled `spider` binary as a subprocess once per interior sub-step and exchanges data through the command-line options it passes in and the JSON files SPIDER writes out. The whole contract is therefore the runtime options (documented on the [options reference](../Reference/options.md)) and the JSON output layout described below. Keeping that contract stable is what lets PROTEUS pin a specific SPIDER commit and evolve the two codes independently.

The PROTEUS side lives in `src/proteus/interior_energetics/spider.py`.

## How PROTEUS invokes SPIDER

Each interior step, `RunSPIDER` assembles an argument list and calls `spider` with `subprocess.run`. The binary is located at `<spider_checkout>/spider`; output is written to the run's `output/data/` directory. The options set on every call include:

| Option | Source | Meaning |
|---|---|---|
| `-outputDirectory` | run directory | where SPIDER writes its per-step JSON files |
| `-IC_INTERIOR` | `1` fresh, `2` restart | fresh start, or continue from the previous step's JSON |
| `-surface_bc_value` | atmosphere module | surface heat flux `F_atm` (the upper boundary condition) |
| `-teqm` | orbit / star | equilibrium temperature |
| `-OXYGEN_FUGACITY_offset` | config | fO<sub>2</sub> shift relative to the buffer, for the redox reactions |
| `-n`, `-nstepsmacro`, `-dtmacro` | config | mesh resolution and the macro-step schedule for this sub-step |
| `-radius`, `-gravity`, `-coresize`, `-grain` | structure | planet geometry and grain size |
| `-tsurf_poststep_change` | config tolerance | stop the sub-step once the surface temperature has moved by this much |

On a restart (`-IC_INTERIOR 2`) PROTEUS additionally passes `-ic_interior_filename` (the most recent JSON), `-activate_poststep`, and `-activate_rollback` so SPIDER resumes from the archived state and can roll a failed macro step back.

### The retry ladder

A single interior sub-step can fail if the solver cannot make progress at the requested tolerance and step size. `RunSPIDER` retries up to eight times, shrinking the step-size factor (times 0.3) and loosening the absolute tolerance (times 5) on each attempt, and only raises an error once every attempt is exhausted. A non-zero binary exit code, a timeout, or an unreadable output file each count as a failed attempt.

## The JSON output contract

SPIDER writes one JSON file per macro step to `<outputDirectory>/<time_years>.json`. Physical fields are stored as *dimensionalisable* objects carrying three keys:

- `values`: the non-dimensional number(s);
- `scaling`: the multiplier that returns SI units;
- `units`: the SI unit string.

PROTEUS reconstructs the SI value by multiplying `values` by `scaling`; the same convention is used by the test suite's SI reconstruction helpers. Node-centred arrays follow SPIDER's staggered mesh: fields suffixed `_b` live on the basic (cell-boundary) nodes and fields suffixed `_s` on the staggered (cell-centre) nodes.

At the end of a sub-step, `ReadSPIDER` loads the last JSON file and takes:

- the full-precision `time_years` (not the rounded filename, which would lose sub-year precision and desynchronise the coupled clock);
- scalars: liquid, solid, mantle, and core masses; the surface temperature; the global melt fraction and rheological-front depth; and the interior heat flux `Fatm`;
- arrays for the radiogenic and tidal heating integrals (`Hradio_s`, `Htidal_s`, `mass_s`, `area_b`) and for the interior profiles PROTEUS carries forward (`phi_s`, `rho_s`, `radius_b`, `visc_b`, `temp_s`, `pressure_s`, `S_s`, `volume_s`).

Any change to these field names, their units, or their scalings is a breaking change for the coupling and warrants a SPIDER release (see [Releasing](releasing.md)).

### Surface entropy and restart data

With `-SURFACE_BC 4`, the surface entropy `S_b[0]` cannot exceed the top cell entropy `S_s[0]` (J/kg/K).
Their difference can be zero even when the gradient is positive.
A restart that reconstructs the gradient from this difference loses the slope.
On a fixed mesh, use the first value in `solution["subdomain data"][0]["values"]`.
Multiply by the `scaling` of that field to get the gradient in J/kg/K/m.
The field `data.dSdxi_b` reports the gradient for diagnostics.
When PROTEUS remaps the entropy to a new mesh, it reconstructs the surface gradient from the first interior gradient instead.

A positive `-ic_surface_entropy` (J/kg/K) sets the initial gradient even on a restart.
For a prescribed flux the entropy limit applies before SPIDER sets the initial volatile inventories.
PROTEUS passes -1 to leave the gradient from the initial profile or restart intact.

PROTEUS reads `temperature_surface` (K) as `T_magma`, after any thin boundary layer correction to `temp_b[0]`.
The surface properties can also change the individual fluxes `Jconv_b` and `Jcond_b` (W/m²) that PROTEUS uses to estimate `T_pot`.
With the default `-SURFACE_BC_ACC 0` and a prescribed flux, `Jtot_b[0]` equals `surface_bc_value` (W/m²), positive outwards.

PROTEUS leaves `-SURFACE_BC_ACC` at its default.
For a standalone run, prefer the direct prescription.
With `-SURFACE_BC_ACC 1`, SPIDER varies the gradient to balance the fluxes.
Either the interior or the surface solve can fail to converge.
With `-SURFACE_BC 4`, the entropy limit still applies.
SPIDER rejects a final surface flux error above $\max(1,10^{-9}|F|)$ in W/m², where $F$ is the prescribed flux in W/m².
For a small inward flux the absolute tolerance can admit an outward flux.
Even a small residual does not establish that the interior entropies are physical.
The optional solve can change the surface temperature after SPIDER sets the initial volatile inventories.
Check the volatile masses in the first output against their initial values.
See [surface entropy](../Explanations/boundary_conditions.md#surface-entropy-for-a-prescribed-flux) and [the example](../Tutorials/first_run.md#check-a-prescribed-flux).

## External structural mesh

By default SPIDER builds its own mesh from the Adams-Williamson equation of state. When PROTEUS runs the [Zalmoxis](https://proteus-framework.org/Zalmoxis/) structure solver, it instead supplies a precomputed radial mesh and passes `-MESH_SOURCE 1 -mesh_external_filename <path>`. PROTEUS derives the core size from the mesh itself, and, when the structure is recomputed mid-run, blends successive meshes and remaps the entropy field onto the new nodes so the restart stays consistent. The mesh file format is described on the [external mesh input](external_mesh_input.md) page.

## Version pinning

PROTEUS pins SPIDER by commit, not by release tag. The pin lives in the PROTEUS `pyproject.toml`:

```toml
[tool.proteus.modules.spider]
url = "https://github.com/FormingWorlds/SPIDER.git"
ref = "<commit sha>"
```

`tools/get_spider.sh` in PROTEUS clones and builds that commit. To adopt a new SPIDER version on the PROTEUS side, cut a SPIDER release, then open a PROTEUS pull request that bumps `ref` and run the PROTEUS interior smoke tests against it. Because the exchange is entirely through the command-line options and the JSON contract above, a pin bump is safe whenever those are unchanged.
