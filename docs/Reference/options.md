# Runtime options

SPIDER is configured through PETSc-style options: one `-name value`
pair per line in an options file passed as
`spider -options_file <file.opts>`, with further pairs on the command
line overriding the file. SPIDER reads the options of the table below in
`parameters.c`. The EOS routines read the properties and table paths of
each phase, and the solvers read the options in the last section.
`tools/generate_options_reference.py` generates this page from
`parameters.c`. All values are SI unless the description notes
otherwise: the step `-dtmacro` and the start time `-t0` are in years, the
time scale `-time0` is in seconds.

The annotated example configurations under `tests/opts/` show working
combinations: `blackbody50.opts` is the minimal grey-body cooling setup
and `reaction.opts` adds volatiles, reactions, and the coupled
atmosphere.

## Options

| Option | Type | Default | Description |
|---|---|---|---|
| `-entropy0` | positive scalar | `1.0E3` | J/kg/K |
| `-radius0` | positive scalar | `1.0E6` | m |
| `-time0` | positive scalar | `3.154E7` | s |
| `-pressure0` | positive scalar | `1.0E7` | Pa |
| `-volatile0` | positive scalar | `1.0E-10` |  |
| `-nstepsmacro` | integer |  |  |
| `-stepmacro` | integer |  |  |
| `-dtmacro` | scalar |  | Macro step in years, default 100. |
| `-n` | positive integer | `200` | Number of basic nodes, at least 2. The staggered mesh has one node fewer. |
| `-MASS_COORDINATES` | flag |  |  |
| `-MESH_SOURCE` | integer |  |  |
| `-mesh_external_filename` | string |  |  |
| `-activate_rollback` | flag |  |  |
| `-activate_poststep` | flag |  |  |
| `-outputDirectory` | string |  |  |
| `-radius` | positive scalar | `6371000.0` | m |
| `-coresize` | positive scalar | `0.55` | Core radius divided by the outer radius of the SPIDER domain. |
| `-mixing_length` | positive integer | `1` |  |
| `-mixing_length_peak_location` | positive scalar | `0.5` |  |
| `-mixing_length_peak_amplitude` | positive scalar | `0.5` |  |
| `-layer_interface_radius` | positive scalar | `P->coresize` |  |
| `-Mg_Si0` | scalar |  | Read but not used. The phase options `_visc_comp` and `_visc_ref_comp` set the Mg/Si term of the viscosity. |
| `-Mg_Si1` | scalar |  | Read but not used, like `-Mg_Si0`. |
| `-IC_INTERIOR` | positive integer | `1` |  |
| `-ic_interior_filename` | string |  |  |
| `-t0` | scalar |  | Start time in years, default 0. With `-IC_INTERIOR 2` the time in the restart file replaces it. |
| `-ic_melt_pressure` | scalar |  | Read with `-IC_INTERIOR 3` but not used. The initial entropy follows the phase boundary of the first phase, capped at `-ic_adiabat_entropy`. |
| `-ic_adiabat_entropy` | scalar |  |  |
| `-ic_dsdr` | scalar |  |  |
| `-ic_steady_state_energy` | flag |  |  |
| `-ic_surface_entropy` | scalar |  |  |
| `-ic_core_entropy` | scalar |  |  |
| `-grain` | scalar |  |  |
| `-HTIDAL` | integer |  |  |
| `-htidal_value` | scalar |  |  |
| `-htidal_filename` | string |  |  |
| `-JGRAV_BOTTOM_UP` | flag |  |  |
| `-CORE_BC` | integer |  |  |
| `-core_bc_value` | scalar |  |  |
| `-gravity` | scalar |  |  |
| `-phi_critical` | scalar |  |  |
| `-phi_width` | scalar |  |  |
| `-rho_core` | scalar |  |  |
| `-cp_core` | scalar |  |  |
| `-log10visc_min` | scalar |  |  |
| `-log10visc_max` | scalar |  |  |
| `-eddy_diffusivity_thermal` | scalar |  |  |
| `-eddy_diffusivity_chemical` | scalar |  |  |
| `-VISCOUS_LID` | integer |  |  |
| `-lid_log10visc` | scalar |  |  |
| `-lid_thickness` | scalar |  |  |
| `-CONDUCTION` | flag |  |  |
| `-CONVECTION` | flag |  |  |
| `-MIXING` | flag |  |  |
| `-SEPARATION` | integer |  |  |
| `-IC_ATMOSPHERE` | integer |  |  |
| `-ic_atmosphere_filename` | string |  |  |
| `-SURFACE_BC_ACC` | flag |  |  |
| `-SURFACE_BC` | integer |  |  |
| `-surface_bc_value` | scalar |  |  |
| `-PSEUDO_VOLATILES` | flag |  |  |
| `-emissivity0` | scalar |  |  |
| `-THERMAL_ESCAPE` | flag |  |  |
| `-CONSTANT_ESCAPE` | flag |  |  |
| `-ZAHNLE_ESCAPE` | flag |  |  |
| `-solar_xuv_factor` | scalar |  |  |
| `-teqm` | scalar |  |  |
| `-tsurf_poststep_change` | scalar |  |  |
| `-PARAM_UTBL` | flag |  |  |
| `-param_utbl_const` | scalar |  |  |
| `-P0` | scalar |  |  |
| `-reaction_ammonia1` | flag |  |  |
| `-reaction_carbondioxide_IVTANTHERMO` | flag |  |  |
| `-reaction_carbondioxide_JANAF` | flag |  |  |
| `-reaction_methane_IVTANTHERMO` | flag |  |  |
| `-reaction_water_IVTANTHERMO` | flag |  |  |
| `-reaction_water_JANAF` | flag |  |  |
| `-OXYGEN_FUGACITY` | integer |  |  |
| `-OXYGEN_FUGACITY_offset` | scalar |  |  |

## Prefixed option families

The options below are registered with runtime-composed names, so they
appear once per phase, radionuclide, or volatile rather than as fixed
strings.

### Internal mesh

With `-MESH_SOURCE 0` (the default) SPIDER computes density and pressure
from the Adams-Williamson equation of state. Its prefix is always
`adams_williamson`:

| Option | Unit | Default | Description |
|---|---|---|---|
| `-adams_williamson_rhos` | kg/m$^3$ | `4078.95095544` | density at the surface |
| `-adams_williamson_beta` | 1/m | `1.1115348931000002e-07` | rate at which ln(density) increases with depth |

These options do not take the name of a phase: SPIDER does not read
`-melt_rhos` or `-melt_beta`.

### Per-phase equation of state

`-phase_names <melt,solid>` declares the phases. Each phase `<p>` uses a
lookup table and reads its own EOS configuration: `-<p>_TYPE` (1 = lookup,
the default and the only accepted value), the table files
`-<p>_alpha_filename`, `-<p>_cp_filename`, `-<p>_dTdPs_filename`,
`-<p>_rho_filename`, `-<p>_temp_filename` and `-<p>_phase_boundary_filename`
(each also available with an `_rel_to_src` suffix to resolve relative to
the source tree), the transport constants `-<p>_log10visc`
and `-<p>_cond`, and the viscosity law parameters `-<p>_activation_energy`,
`-<p>_activation_volume`, `-<p>_activation_volume_pressure_scale`,
`-<p>_visc_ref_temp`, `-<p>_visc_ref_pressure`, `-<p>_visc_comp` and
`-<p>_visc_ref_comp`. The last two are the molar Mg/Si ratios of the phase
and of its reference viscosity;
[Material properties](../Explanations/material_properties.md#compositionally-dependent-viscosity)
gives the law. The fixed options `-Mg_Si0` and `-Mg_Si1` do not change the
viscosity.

With two phases, `-matprop_smooth_width` (in units of melt fraction,
default 0) sets the width over which the properties of the mixture blend
into those of the pure phase at the solidus and at the liquidus.

### Per-radionuclide heating

`-radionuclide_names <name,...>` declares the heat sources; each
radionuclide `<r>` reads `-<r>_t0` (years), `-<r>_abundance`
(fractional), `-<r>_concentration` (ppmw), `-<r>_heat_production`
(W/kg), and `-<r>_half_life` (years).

### Per-volatile and per-reaction chemistry

`-volatile_names <name,...>` declares the volatiles. Each volatile `<v>`
reads its solubility, molar mass, opacity, initial content and escape
parameters under its own name. `-<v>_molar_mass` (kg/mol) has no
default, and a run stops without it. With `-PSEUDO_VOLATILES` off,
`-IC_ATMOSPHERE` selects the input that sets the initial content:

| `-IC_ATMOSPHERE` | Input | Unit |
|---|---|---|
| `1` (default) | `-<v>_initial_total_abundance`, the total in the mantle and the atmosphere | ppm by mass, relative to the mantle mass |
| `2` | the restart file `-ic_atmosphere_filename` | |
| `3` | `-<v>_initial_atmos_pressure`, the partial pressure at the surface | Pa |
| `4` | `-<v>_initial_ocean_moles`, the total in the mantle and the atmosphere | moles of H$_2$O in the present ocean (7.69e22 mol) |

For a total of 100 ppm of water, set `-IC_ATMOSPHERE 1` and
`-H2O_initial_total_abundance 100`. The output file reports this
abundance as `initial_ppmw`; no option has that name, and
`-H2O_initial_ppmw 100` leaves the total at its default of 0.

The flags `-reaction_<name>` in the table of options switch the reactions
on. A run stops with an error when `-volatile_names` lacks a volatile of a
reaction. The configuration `tests/opts/reaction.opts` uses mode 3 with
4 volatiles and 2 reactions.

### Solvers

`-ts_sundials_atol` and `-ts_sundials_rtol` set the absolute and relative
tolerance of the time stepper (default 1e-6), both without a unit. With
volatiles and with `-PSEUDO_VOLATILES` off, SPIDER also uses them to
solve for the rates of change of the partial pressures and the reaction
masses. Set both in such a run, because this solve has no default.

These flags print the iterations of one nonlinear solve each:

| Option | Solve |
|---|---|
| `-atmosic_snes_verbose_monitor` | partial pressures and reaction masses at the start |
| `-atmosts_snes_verbose_monitor` | rates of change of the partial pressures and reaction masses |
| `-mass_coord_snes_verbose_monitor` | radius of each mesh node from its mass coordinate |
| `-steadyint_snes_verbose_monitor` | entropy gradient of a steady state |
| `-surfrad_snes_verbose_monitor` | balance of the fluxes at the surface |

For the solves `<s>` = `atmosic`, `mass_coord`, `steadyint` and `surfrad`,
SPIDER sets `-<s>_snes_atol`, `-<s>_snes_rtol` and `-<s>_snes_stol` itself
and replaces a value from the command line or the options file.
