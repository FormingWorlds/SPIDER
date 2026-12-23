# matprop.c: Blended material properties

## What this page checks

This page checks 2 things that `matprop.c` computes: the material properties throughout the mantle, and the factor that turns the heat flow into a cell into a change of its entropy.
`matprop.c` blends melt and solid properties over the melting interval to determine local viscosity and conductivities. It also sets the capacity of each cell, which is the mass of the cell times its temperature.
Validation means that we check the blended viscosity against configured end-member values in pure phases, and the cooling of a simple mantle against a law that can be solved by hand.
If material property blending is wrong, mantle convective heat transport and viscosity structures are wrong. If the capacity is wrong, the mantle cools at a wrong rate.
The text below details each check, its tolerance, and its test command.

## Viscosity recovers configured end members

**Why this check exists.** Rheological blending functions can swap the melt and solid limits. A bug in property blending causes the convection solver to use wrong viscosities.

**What it tests.** The test evaluates the analytical limit where blended viscosity recovers configured end-members away from the rheological transition (melt_log10visc = 2, solid_log10visc = 21). It checks two extreme states: the hot initial state of the blackbody50 run (the standard 50-node test run, `tests/opts/blackbody50.opts`) at t = 0 ( where all 50 nodes are molten), and a cold 0-step run started from a 1600 J/kg/K adiabat (where at least 5 nodes are solid). The recovered end-members must differ by more than 10 decades, guarding against swapped phases. Sibling test `test_material_properties_positive_and_conductivity_constant` asserts positive values for density, heat capacity and thermal expansion, and a constant conductivity, alongside configured 4.0 W/m/K conductivity.

**How we know the right answer.** Away from the partial-melting interval, blended material properties must approach pure-phase limits asymptotically. Viscosity matches configured values to abs 0.01 on log10(viscosity) at molten nodes and abs 0.05 at solid nodes.

**Why it matters.** Mantle viscosity governs convective heat transport. PROTEUS reads the viscosity array `visc_b` from SPIDER.

**Known limit.** The main test samples only nearly pure nodes, so a wrong weighting inside the melting interval is not caught there. The companion test `test_viscosity_rises_monotonically_across_rheological_transition` checks that the viscosity rises steadily across the transition, by more than 3 decades, but not its shape.

![log10 viscosity against radius for the hot molten and the cold initial condition](../assets/validation/matprop_viscosity_end_members.svg#only-light){ width="80%" }
![log10 viscosity against radius for the hot molten and the cold initial condition](../assets/validation/matprop_viscosity_end_members_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The x-axis is the radius and the y-axis the log10 viscosity in Pa s at the basic nodes (the cell boundaries of the mesh). The solid line is the hot initial condition, with all 50 nodes molten. It is asserted at the melt end member, the configured melt viscosity of $10^2$ Pa s (dashed, to 0.01 in log10). The dash-dotted line is the cold initial condition at 1600 J kg$^{-1}$ K$^{-1}$. Its circles are the asserted nodes with a melt fraction below $10^{-3}$, at the solid end member $10^{21}$ Pa s (dotted, to 0.05). A pass means that the solid line lies on the dashed line and the circles on the dotted line.

??? info "Test details"
    - Reference: Analytical limit: away from the rheological transition the blended viscosity recovers the configured end-members (melt_log10visc = 2, solid_log10visc = 21).
    - Tolerance: abs 0.01 on log10(viscosity) at the strongly molten nodes and abs 0.05 at the strongly solid nodes.
    - Test id: `tests/test_matprop.py::test_viscosity_recovers_configured_end_members`
    - Command: `make`, then `pytest -o addopts= tests/test_matprop.py::test_viscosity_recovers_configured_end_members` (add `--validation-plots` to write the plot pair)
    - Companion test: `tests/test_matprop.py::test_material_properties_positive_and_conductivity_constant` asserts positive values for density, heat capacity and thermal expansion, and a constant conductivity; the main test asserts a positive viscosity.

## A column of one temperature cools at the radiation law

**Why this check exists.** A cell has 2 densities in SPIDER. The mesh has the density of the structure, which gives the mass of the cell. The lookup tables have a density that depends on the entropy of the cell. If the capacity used the table density, each cell would hold a mass that the planet does not have, and it would cool at a wrong rate.

**What it tests.** A mantle of the size of the Earth's starts at 3000 K. A very large conductivity keeps its temperature the same at every depth, to 0.5 K. Its surface radiates as a black body into a black sky. The core has a density of 1 kg/m$^3$, so it gives less than $10^{-4}$ of the heat, and the law leaves it out. The density in the mesh file is 4320 kg/m$^3$ and the density in the tables is 4500 kg/m$^3$, 4.2 % higher. In 450 years the mantle cools to about 1500 K. The time to reach each of 10 temperatures must follow the law with the mass of the mesh. The companion test `test_cell_capacity_is_structure_mass_times_temperature` reads the capacity of each cell in the blackbody50 run and compares it with mass times temperature. The test `test_internal_heat_enters_a_cell_with_the_mass_of_the_mesh` checks that radiogenic and tidal heat enter a cell with the same mass.

**How we know the right answer.** The energy balance $M c\,dT/dt = -4\pi R^2\sigma T^4$ has the exact solution

$$t = \frac{M c}{12 \pi R^2 \sigma}\left(T^{-3} - T_0^{-3}\right)$$

Here $M$ is the mantle mass, $c = 1200$ J/(kg K) the specific heat, $R$ the planet radius, $\sigma$ the Stefan-Boltzmann constant and $T_0$ the starting temperature.

**Why it matters.** The time for a magma ocean to freeze is a main result of SPIDER, and it depends on the heat that the mantle stores. In this column the cooling time is proportional to the mantle mass, so an error of the mass becomes the same error of the time.

**Known limit.** The column has 1 phase and 1 temperature. The case does not test how convection or melting move the heat between the cells.

![Temperature against time for a cooling column, with the radiation law](../assets/validation/matprop_cooling_law.svg#only-light){ width="80%" }
![Temperature against time for a cooling column, with the radiation law](../assets/validation/matprop_cooling_law_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The upper panel shows the temperature of the mantle in K against the time in years. The circles are the 10 outputs of SPIDER. The solid line is the law with the mass of the mesh, and the red dashed line is the law with the mass of the table density. The lower panel shows the time at which SPIDER reaches a temperature, divided by the time of the law. The circles must lie on 1, to 0.005. A capacity with the table density would put them at 1.042. The measured differences are too small to see.

??? info "Test details"
    - Reference: Analytical limit: the solution of the radiation law above.
    - Tolerance: 0.5 % of the time to each of the 10 temperatures. The measured difference is at most 0.0064 %. The law with the table density must miss each time by more than 3 %.
    - Test id: `tests/test_matprop.py::test_a_column_of_one_temperature_cools_at_the_radiation_law`
    - Command: `make`, then `pytest -o addopts= tests/test_matprop.py::test_a_column_of_one_temperature_cools_at_the_radiation_law` (add `--validation-plots` to write the plot pair)
    - Companion test: `tests/test_matprop.py::test_cell_capacity_is_structure_mass_times_temperature` compares the capacity with mass times temperature to relative 1e-12, and the entropy change of each cell with the heat that flows through its faces to relative 1e-9.
    - Companion test: `tests/test_energy.py::test_internal_heat_enters_a_cell_with_the_mass_of_the_mesh` compares the heat that a cell stores, less the heat that flows in through its faces, with mass times specific heating to relative 1e-6.
    - Companion test: `tests/test_mesh.py::test_external_mesh_with_an_unphysical_cell_mass_is_refused` gives a mesh file with a zero, negative or non-finite density, which SPIDER must refuse.

## Related code

- `matprop.c`: `set_capacitance_staggered`, `set_matprop_basic`.
- `tests/test_matprop.py`: `test_viscosity_recovers_configured_end_members`, `test_material_properties_positive_and_conductivity_constant`, `test_cell_capacity_is_structure_mass_times_temperature`, `test_a_column_of_one_temperature_cools_at_the_radiation_law`.
