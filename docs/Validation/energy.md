# energy.c: Energy fluxes

## What this page checks

This page checks energy flux assembly and internal heating routines in `energy.c`, which control mantle energy transport.
The energy module calculates 4 heat fluxes, alongside radiogenic and tidal heating. Jcond is conduction, and Jconv is convection, driven by the entropy gradient. Jmix is mixing of melt and solid, active only where both phases exist. Jgrav is the separation of melt from solid under gravity.
Validation means that we test flux assembly against analytical superposition limits, decay laws, and the balance of the steady-state initial condition (IC).
If flux calculation or source terms are wrong, mantle cooling rates and core heat extraction are wrong.
The sections below detail three validation cases, their tolerances, and their test commands.

## Disabled transport mechanisms carry zero flux

**Why this check exists.** Runtime configuration flags can fail to disconnect disabled flux routines, or leak residual values into total energy balances. A failure in flux superposition produces incorrect thermal gradients without raising an error.

**What it tests.** The test evaluates the flux superposition architecture when specific transport terms are switched off. A disabled transport mechanism must hold zero flux at every basic node (cell boundary), within abs 1e-20 W/m^2, which is at least 17 decades below the observed active fluxes. With conduction off, convection gives 9e8 to 2e9 W/m^2 (observed; the test asserts more than 1e3). In a conduction-only run, conduction gives 1.9e-3 to 1.3e-2 W/m^2 (observed). Total flux equals conductive flux to rel 1e-12 at every interior node. The surface node differs by more than 1e3 W/m^2.

**How we know the right answer.** Superposition of disjoint flux mechanisms is an analytical identity: an inactive transport term must vanish to rounding precision, and in the conduction-only run the total flux must equal the conductive flux. The magnitude of the convective flux is not compared with a reference.

**Why it matters.** SPIDER models mantle cooling by summing the transport terms, so a leaking term changes every flux of the run.

**Known limit.** For the conduction-only test, the identity holds at interior nodes only, because the surface node transmits the grey-body boundary flux.

![Largest flux of each transport term in the conduction-off and the conduction-only runs](../assets/validation/energy_disabled_transport.svg#only-light){ width="80%" }
![Largest flux of each transport term in the conduction-off and the conduction-only runs](../assets/validation/energy_disabled_transport_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The first 2 circles are fluxes that are off: Jcond with conduction off, and the largest of Jconv, Jmix and Jgrav in the conduction-only run. The third circle, with the label `Off: Jconv`, is Jconv with conduction off, so it is an active flux. These 3 are the largest absolute value over the basic nodes. The last circle is the absolute difference of Jtot and Jcond at the surface node of the conduction-only run. The axis is symmetric log, linear between $-10^{-3}$ and $10^{-3}$. Jcond, Jconv, Jmix and Jgrav are the conductive, convective, mixing and separation fluxes, and Jtot is their sum. Values are shown to 2 significant digits, because the run output moves by up to a few 1e-6 between builds of the PETSc library. A pass means that the first 2 circles sit at 0 (1e-20 W/m$^2$) and the last 2 above the dashed line at $10^3$ W/m$^2$.

??? info "Test details"
    - Reference: Analytical limit: a disabled transport mechanism carries zero flux, and with only conduction enabled the total flux equals the conductive flux at every node except the surface node, which carries the grey-body boundary flux.
    - Tolerance: abs 1e-20 W/m^2 on the disabled fluxes, at least 17 decades below the observed active fluxes (observed: convection 9e8 to 2e9 W/m^2 with conduction off, conduction 1.9e-3 to 1.3e-2 W/m^2 in the conduction-only run); rel 1e-12 on the conduction-only identity, and the surface node differs by more than 1e3 W/m^2.
    - Test id: `tests/test_energy.py::test_disabled_transport_mechanisms_carry_zero_flux`
    - Command: `make`, then `pytest -o addopts= tests/test_energy.py::test_disabled_transport_mechanisms_carry_zero_flux` (add `--validation-plots` to write the plot pair)
    - Companion test: `tests/test_energy.py::test_total_flux_assembles_from_transport_components` verifies that total flux equals the sum of transport components at interior basic nodes.

## Radiogenic heating pins two isotope decay

**Why this check exists.** Radioactive decay models can apply incorrect decay constants, confuse isotope abundances, or miscalculate exponential time evolution. A bug in heating terms leads to wrong internal heat production over geological timescales.

**What it tests.** The test evaluates radiogenic heating as the sum of concentration times abundance times heat production over isotopes, decaying as 2^(-(t - t0)/half_life), with t0 the start time of each isotope (0 here). A two-isotope test configuration with 100-year and 200-year half-lives pins the sum at t = 0, and checks the weighted decay factor 0.2506 after 200 years. A dropped isotope shifts the initial sum by 2.4e-3 relative. The two-isotope factor is discriminated from the single-isotope values: 0.25 for al26 alone (2 half-lives in 200 years) and 0.5 for k40 alone (1 half-life). It also differs from the no-decay value 1.0.

**How we know the right answer.** Radioactive decay follows the analytical exponential decay law. The initial sum is checked to rel 1e-6, and the combined decay factor matches to rel 1e-4.

**Why it matters.** Radiogenic decay supplies essential internal heating that delays mantle freezing. PROTEUS uses it in the energy budget of the planet: `ReadSPIDER` in `spider.py` multiplies `Hradio_s` (W/kg) by the density and the volume of each shell and adds the shells up to the power `Q_radio_W` (W). This power divided by the surface area is `F_radio` (W/m$^2$).

**Known limit.** This test pins decay mechanics for synthetic isotopes, but does not benchmark geological isotope concentrations.

![Radiogenic heating of the 2-isotope run against time](../assets/validation/energy_radiogenic_decay.svg#only-light){ width="80%" }
![Radiogenic heating of the 2-isotope run against time](../assets/validation/energy_radiogenic_decay_dark.svg#only-dark){ width="80%" }

**How to read the plot.** The x-axis is the time in yr and the y-axis the specific radiogenic heating in W/kg on a log scale. The wide pale line is the closed-form sum of the 2 isotopes. The dashed and dotted lines are the isotopes `al26` and `k40` alone, with test half-lives of 100 and 200 yr (context). The dashed line runs inside the wide line, because `al26` gives more than 99 % of the heating. The circles are the asserted Hradio at 0 and 200 yr: the value at 0 to relative 1e-6, and their ratio, about 0.2506, to 1e-4. A pass means that both circles lie on the wide line.

??? info "Test details"
    - Reference: Analytical limit: radiogenic heating is the sum over isotopes of concentration times abundance times heat production, decaying as 2^(-(t - t0)/half_life). A two-isotope configuration with 100-year and 200-year half-lives pins the sum at t = 0 and the weighted decay factor 0.2506 after 200 years.
    - Tolerance: rel 1e-6 on the initial sum, rel 1e-4 on the decay factor.
    - Test id: `tests/test_energy.py::test_radiogenic_heating_pins_two_isotope_decay`
    - Command: `make`, then `pytest -o addopts= tests/test_energy.py::test_radiogenic_heating_pins_two_isotope_decay` (add `--validation-plots` to write the plot pair)
    - Companion test: `tests/test_energy.py::test_prescribed_tidal_heating_is_uniform_and_steady` verifies uniform spatial distribution of tidal heating.

## Steady-state IC balances interior and surface

**Why this check exists.** Steady-state solvers can terminate at false equilibria, or fail to balance heat flow across layers. An uncalibrated initial profile introduces unphysical thermal transients at the start of a simulation.

**What it tests.** The test evaluates the steady-state initial condition of the blackbody50 run, which has no internal heating. It equalises the energy flow Etot (W) through every basic node, and closes the surface radiation balance $\sigma(T_\mathrm{surf}^4 - T_\mathrm{eqm}^4)$. Here $\sigma$ is the Stefan-Boltzmann constant of constants.c and $T_\mathrm{eqm}$ = 273 K the equilibrium temperature. A $T^3$ exponent slip changes the surface flux by a factor equal to the surface temperature in kelvin, about 2000 here (about 1960 K).

**How we know the right answer.** In this configuration without internal heating, conservation of energy in steady state requires equal energy flow through every mantle shell, and balanced radiation at the surface. Energy-flow relative spread remains below 1e-8 (observed 2e-11), and the grey-body balance matches to rel 1e-5.

**Why it matters.** The steady-state initial condition starts a run from a profile in energy balance.

**Known limit.** The test uses its own copy of the Stefan-Boltzmann constant in `constants.c`, so a value that is wrong in both places does not fail it; a change in the code larger than the tolerance does.

![Energy flow against radius and surface flux on the grey-body law for the steady-state initial condition](../assets/validation/energy_steady_state_ic.svg#only-light){ width="80%" }
![Energy flow against radius and surface flux on the grey-body law for the steady-state initial condition](../assets/validation/energy_steady_state_ic_dark.svg#only-dark){ width="80%" }

**How to read the plot.** Left: the asserted energy flow Etot at every basic node of the steady-state initial condition, against radius. A pass means a flat line, with a relative spread below 1e-8. Right: the solid line is the grey-body law $\sigma(T^4 - 273^4)$. Here $\sigma$ is the Stefan-Boltzmann constant and 273 K the equilibrium temperature. The dashed line is the rejected $T^3$ form. The circle is the asserted surface flux Fatm at the reported surface temperature, which must lie on the solid line (relative 1e-5).

??? info "Test details"
    - Reference: Analytical limit: the steady-state initial condition equalises the energy flow through every basic node and closes the surface radiation balance sigma (T_surf^4 - teqm^4) with the Stefan-Boltzmann constant of constants.c.
    - Tolerance: Relative energy-flow spread below 1e-8 (observed 2e-11); grey-body pin at rel 1e-5.
    - Test id: `tests/test_energy.py::test_steady_state_ic_balances_interior_and_surface`
    - Command: `make`, then `pytest -o addopts= tests/test_energy.py::test_steady_state_ic_balances_interior_and_surface` (add `--validation-plots` to write the plot pair)
    - Companion test: `tests/test_energy.py::test_surface_node_flux_is_the_grey_body_atmospheric_flux` verifies that surface node flux equals the atmospheric grey-body value.

## Related code

- `energy.c`: `set_Etot`, `append_Jcond`, `append_Jconv`, `append_Hradio`, `solve_for_steady_state_energy_interior`.
- `tests/test_energy.py`: `test_disabled_transport_mechanisms_carry_zero_flux`, `test_radiogenic_heating_pins_two_isotope_decay`, `test_steady_state_ic_balances_interior_and_surface`.
