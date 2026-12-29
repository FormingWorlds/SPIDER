# bc.c: Boundary conditions

## What this page checks

The boundary conditions (BCs) in `bc.c` set how the mantle exchanges heat with the atmosphere and the core.
The options `SURFACE_BC` and `CORE_BC` select the conditions at the surface and at the core-mantle boundary (CMB).
We compare SPIDER with prescribed inputs, analytical results and a heat balance.
For the last molten cell, we also compare the analytical values separately with Aragog.
An error here can change the temperature PROTEUS passes to the atmosphere or the power that leaves the mantle.
Each of the five cases explains the expected result and the plot, with the tolerance and command under **Test details**.

## Constant-entropy BC pins the initial surface

**Why this check exists.** Fixed boundary values can be overwritten by initial rebalancing steps, or by stencil operations. If the surface boundary assignment fails, the mantle profile starts from an uncalibrated thermodynamic state.

**What it tests.** The test evaluates the constant-entropy boundary option, which writes `ic_surface_entropy` (2550 J/kg/K) onto the surface basic node (the outermost cell boundary). This value is preserved through the steady-state energy solve into the initial output. The test discriminates this setting against the default configuration surface value (2599.7 J/kg/K from the adiabat, the constant-entropy profile, at 2600), which sits about 50 J/kg/K away. Sibling test `test_prescribed_core_flux_slows_cmb_cooling` checks CORE_BC dispatch, CMB entropy difference, and doubled CMB heat flux.

**How we know the right answer.** Preserving a specified boundary value is an exact identity. Because the value is assigned directly, it matches to rel 1e-10.

**Why it matters.** Setting fixed surface or core entropies allows controlled numerical experiments and comparisons with simplified interior profiles.

**Known limit.** For constant-entropy boundary conditions, the surface value is assigned directly rather than determined by a physical flux balance.

![Initial entropy profiles with the constant-entropy boundary and with the default boundary](../assets/validation/bc_constant_entropy_surface.svg#only-light){ width="80%" }
![Initial entropy profiles with the constant-entropy boundary and with the default boundary](../assets/validation/bc_constant_entropy_surface_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The x-axis is the radius and the y-axis the entropy at the basic nodes (the cell boundaries of the mesh) at $t$ = 0. The solid line is the asserted profile of the run with a constant-entropy surface boundary. The dashed line is the default run (context); its surface entropy, 2599.7 J kg$^{-1}$ K$^{-1}$, must differ from 2550 by more than 40. The circle is the asserted surface node, and the hollow square the value 2550 J kg$^{-1}$ K$^{-1}$ of the option `ic_surface_entropy`. A pass means that the circle sits in the square (relative 1e-10) and the deep end of the solid line lies between 2400 and 2700.

??? info "Test details"
    - Reference: Analytical identity: the constant-entropy boundary writes ic_surface_entropy (2550 J/kg/K) onto the surface basic node, preserved through the steady-state energy solve into the initial output.
    - Tolerance: rel 1e-10 (assigned, not solved); the core-side entropy between 2400 and 2700 J/kg/K.
    - Test id: `tests/test_bc.py::test_constant_entropy_bc_pins_the_initial_surface`
    - Command: `make`, then `pytest -o addopts= tests/test_bc.py::test_constant_entropy_bc_pins_the_initial_surface` (add `--validation-plots` to write the plot pair)
    - Companion test: `tests/test_bc.py::test_prescribed_core_flux_slows_cmb_cooling` verifies that core heat flux slows cooling at the core-mantle boundary.

## Prescribed-flux BC echoes value and inverts emissivity

**Why this check exists.** With a prescribed surface flux, the reported flux must equal the prescribed value and the emissivity must be its grey-body inversion. A wrong boundary-condition (BC) branch or a wrong inversion gives a wrong reported flux or emissivity without an error message.

**What it tests.** The test evaluates boundary condition SURFACE_BC 4, where the surface flux equals the prescribed value. The reported emissivity must equal the grey-body inversion value. The test guards against wrong dispatch, confirming that the grey-body flux at the surface temperature differs from the prescribed value by more than 10 percent, and the emissivity differs from 1 by more than 0.5. The flux must be positive, and lie between 1e2 and 1e9 W/m^2. Sibling test `test_mantle_cools_from_the_top_between_surface_and_cmb` asserts temperature ordering across the mantle, and near-zero surface pressure.

**How we know the right answer.** Under SURFACE_BC 4, reproducing the prescribed flux is an analytical identity. The test checks the flux echo to rel 1e-9, and the inverted emissivity to rel 1e-6.

**Why it matters.** PROTEUS passes the atmospheric radiative flux into SPIDER using option `-SURFACE_BC 4` and `-surface_bc_value`, so SPIDER must echo this flux exactly.

**Known limit.** The test reads only the reported `Fatm` and emissivity; it does not check that the interior total flux at the surface (`Jtot_b` at node 0, set by `set_surface_flux_from_atmosphere` in `bc.c` at the request of `energy.c`) uses the prescribed value. `SURFACE_BC` is read in `atmosphere.c`, `bc.c` and `energy.c`.

![Reported surface flux of the prescribed-flux run against the grey-body law with emissivity 1 and with the reported emissivity](../assets/validation/bc_prescribed_flux.svg#only-light){ width="80%" }
![Reported surface flux of the prescribed-flux run against the grey-body law with emissivity 1 and with the reported emissivity](../assets/validation/bc_prescribed_flux_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The x-axis is the surface temperature and the y-axis the surface flux on a log scale. The dotted line is the prescribed flux, 1e5 W/m$^2$, and the circle the asserted surface flux Fatm (relative 1e-9) at the reported surface temperature. The solid line is the grey-body law with emissivity 1; the test requires it to be more than 10 % away at that temperature. The dashed line is the grey-body law with the inverted emissivity, about 0.12, asserted to relative 1e-6. A pass means that the circle sits on the dotted and the dashed line, far below the solid one.

??? info "Test details"
    - Reference: Analytical identity: with SURFACE_BC 4 the surface flux equals the prescribed value, and the reported emissivity is its grey-body inversion.
    - Tolerance: rel 1e-9 on the flux echo; rel 1e-6 on the emissivity inversion.
    - Test id: `tests/test_bc.py::test_prescribed_flux_bc_echoes_value_and_inverts_emissivity`
    - Command: `make`, then `pytest -o addopts= tests/test_bc.py::test_prescribed_flux_bc_echoes_value_and_inverts_emissivity` (add `--validation-plots` to write the plot pair)
    - Companion test: `tests/test_bc.py::test_mantle_cools_from_the_top_between_surface_and_cmb` verifies that the core-mantle boundary remains hotter than the surface.

## The last molten cell

**Why this check exists.** A molten cell can sit on solid rock. A line through the two centres can then give an artificially hot surface.

**What it tests.** Two restarts have zero surface flux. One puts a molten top cell at 2600 J/kg/K above solid rock at 1100 J/kg/K. The other reverses the order. Both set the stored surface gradient to the slope between the two cell centres. The test checks the melt fraction of each cell and the surface entropy.

**How we know the right answer.** The surface is half a cell beyond the top cell centre. On this uniform grid the line adds half the difference between the two cells, or 750 J/kg/K for the molten top cell. The [surface rule](../Explanations/boundary_conditions.md#surface-entropy-for-a-prescribed-flux) limits 3350 to 2600 J/kg/K. In the reverse case the line falls by 750 J/kg/K and the surface stays at 350 J/kg/K.

**Why it matters.** The atmosphere receives a temperature derived from this entropy.

**Known limit.** The reverse case checks only the entropy calculation. It does not establish the accuracy of the temperature at such a low entropy.

![Surface entropy against top cell entropy for both orders of the two cells](../assets/validation/bc_entropy_order.svg#only-light){ width="80%" }
![Surface entropy against top cell entropy for both orders of the two cells](../assets/validation/bc_entropy_order_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The horizontal axis gives the top cell entropy and the vertical axis the surface entropy. Both SPIDER circles must lie inside the squares for the bounded half step. The right pair represents the molten top cell. The tolerance of $10^{-10}$ J/kg/K is too small to see.

??? info "Test details"
    - Reference: Analytical half step and [Aragog `top_node_entropy`](https://github.com/FormingWorlds/aragog/blob/40cae880972e5f12439abc991c6843567bfe3d75/src/aragog/mesh/__init__.py#L171-L238) with spacing ratio 1 and no lower bound. Supply the lower cell first. The inputs `[1100, 2600]` and `[2600, 1100]` give 2600 and 350 J/kg/K. The test stores these two values and runs SPIDER alone. Aragog 26.12.22 gives 3350 J/kg/K for the molten top cell with unbounded tables.
    - Tolerance: Absolute error at most $10^{-10}$ J/kg/K for the surface entropy.
    - Test id: `tests/test_bc.py::test_last_molten_cell`
    - Command: `make`, then `pytest tests/test_bc.py::test_last_molten_cell --validation-plots`

## The surface gradient

**Why this check exists.** The [surface rule](../Explanations/boundary_conditions.md#surface-entropy-for-a-prescribed-flux) changes slope at zero gradient. A restart can carry a gradient even when the two cells agree.

**What it tests.** Three restarts hold both cells at 2600 J/kg/K and vary only the surface gradient. Companion tests follow the top cell for one year with each flux sign and compare restarts with uninterrupted runs. Inward heat steepens the positive gradient over 100 years. With outward heat the gradient changes sign before the restart at 25 years.

**How we know the right answer.** At fixed cell entropy, the linear half step changes by half the cell width times the change in gradient. A positive half step must give zero change in surface entropy.

**Why it matters.** A restart must preserve the gradient on a fixed mesh. Otherwise SPIDER can lose the response to a negative gradient even if the two cell entropies agree.

**Known limit.** The slope at zero has two one-sided values. A single centred difference would mix them.

![Change in surface entropy for negative, zero and positive linear half steps](../assets/validation/bc_entropy_gradient.svg#only-light){ width="80%" }
![Change in surface entropy for negative, zero and positive linear half steps](../assets/validation/bc_entropy_gradient_dark.svg#only-dark){ width="80%" }

**How to read the plot.** Both axes are in J/kg/K. The horizontal axis gives the linear half step. The vertical axis gives the surface entropy minus the cell entropy. The test checks the slope between each pair of circles. They follow the dashed line to zero and stay at zero to the right. The dashed line above zero shows the unrestricted estimate.

??? info "Test details"
    - Reference: Analytical one-sided slopes of the surface entropy with respect to the gradient, half the cell width and zero.
    - Tolerance: Relative error at most $10^{-6}$ for the negative side and exact zero for the positive side.
    - Test id: `tests/test_bc.py::test_surface_entropy_response_to_gradient`
    - Command: `make`, then `pytest tests/test_bc.py::test_surface_entropy_response_to_gradient --validation-plots`
    - Companion tests in `tests/test_bc.py` cover evolution (`test_limited_surface_follows_top_cell`), restart (`test_flux_restart_preserves_gradient`), the other boundaries (`test_other_boundaries_keep_linear_surface`) and invalid gradients (`test_nonfinite_surface_gradient_is_rejected`).

## Cell width and heat balance

**Why this check exists.** A positive gradient can put the surface above the top cell entropy and raise the surface temperature. Limiting that entropy must preserve the power that enters or leaves the mantle.

**What it tests.** Two grids with 40 and 80 basic nodes start with the same positive radial entropy gradient. Each grid receives both signs of a flux of 100,000 W/m² in separate runs. A grey body at the same initial cell entropies supplies the linear estimate.

**How we know the right answer.** Power equals area times flux. The power through the inner face minus that through the outer face equals the rate of heat gain after internal sources are subtracted. The linear entropy excess scales with cell width.

**Why it matters.** The entropy test checks the limit. The power check guards against a change to the prescribed heat transfer, which is independent of the surface entropy.

**Known limit.** At the initial gradient of $10^{-5}$ J/kg/K/m the surface is cooler than the linear estimate for either flux sign.
The initial difference is 0.58 K at 40 nodes and 0.29 K at 80 nodes.
Here `-PARAM_UTBL 0` makes `temperature_surface` equal to the node temperature `temp_b[0]`.

A separate test applies an inward flux of 1000 W/m² for 50 years.
It restarts the same interior with the grey body boundary to recover the linear estimate without a further time step.
The surface gradient steepens more on the finer grid.
The difference reaches 2.44 K at 40 nodes and 4.23 K at 80 nodes.
The equation of state reports pressure and entropy limits in these runs.
The comparison measures the effect of the surface rule on the stored state.
It cannot give the error relative to a resolved conductive profile.

![Surface entropy excess against cell width at both resolutions](../assets/validation/bc_entropy_width.svg#only-light){ width="80%" }
![Surface entropy excess against cell width at both resolutions](../assets/validation/bc_entropy_width_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The horizontal axis gives cell width in the mesh coordinate. The dashed line gives the linear excess above the top cell entropy. The test checks the ratio of the two ends of the dashed line. Both circles must lie at zero for either flux direction. The solid line joins the circles.

??? info "Test details"
    - Reference: First shell energy balance and linear half step across the top cell.
    - Tolerance: Relative error at most $10^{-10}$ in the power, net heat gain and ratio of linear excesses. The bounded excess must vanish exactly. The initial temperature differences must agree within 0.005 K, half the last digit shown.
    - Test id: `tests/test_bc.py::test_prescribed_flux_bounds_surface_entropy`
    - Command: `make`, then `pytest tests/test_bc.py::test_prescribed_flux_bounds_surface_entropy --validation-plots`
    - At 50 years, run `pytest tests/test_bc.py::test_inward_flux_temperature_after_50_years`. The two temperature differences must agree with the values above to 0.005 K.
    - For the optional surface solve, `tests/test_energy.py::test_prescribed_flux_error_limit` checks both sides of the absolute and relative limits. `tests/test_energy.py::test_surface_solve_rejects_excess_flux_error` checks the diagnostic when the final residual exceeds the limit.
    - Companion test: `tests/test_bc.py::test_initial_surface_entropy_and_co2_inventory` checks the initial CO₂ inventory for surface entropy inputs below, at and above the cell entropy.

## Related code

- `bc.c`: `set_surface_entropy_from_surface_gradient`, `set_surface_flux_from_atmosphere`, `set_surface_entropy_constant`, `set_cmb_entropy_constant`.
- `tests/test_bc.py`: `test_prescribed_flux_bc_echoes_value_and_inverts_emissivity`, `test_constant_entropy_bc_pins_the_initial_surface`, `test_last_molten_cell`, `test_surface_entropy_response_to_gradient`, `test_prescribed_flux_bounds_surface_entropy`.
