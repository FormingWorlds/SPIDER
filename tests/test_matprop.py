"""Tests for matprop.c (two-phase material property blending).

Invariants exercised: recovery of the configured viscosity end members
in the fully molten and fully solid limits of the rheological blend,
positivity of density, heat capacity, thermal expansivity, and
viscosity at every node, constancy of the blended conductivity when
both phases share one value, monotonicity of the viscosity across the
rheological transition in a part-solidified mantle, and a cell capacity
that holds the mass of the structure, also when the density of the
lookup tables differs from it. See docs/How-to/build_tests.md for the
tier system.
"""

from __future__ import annotations

import numpy as np
import pytest

from tests._json_utils import data_si, read_output
from tests._plot_utils import shown
from tests._table_utils import write_2d_table

pytestmark = [pytest.mark.smoke, pytest.mark.timeout(120)]

# Viscosity end members configured in tests/opts/blackbody50.opts.
MELT_LOG10_VISC = 2.0  # log10(Pa s)
SOLID_LOG10_VISC = 21.0  # log10(Pa s)

# A column of one temperature under a black surface and a black sky.
STEFAN_BOLTZMANN = 5.670367e-08  # W/m^2/K^4, the value of constants.c
SECONDS_PER_YEAR = 31557600.0
CP, T_START, S_START = 1200.0, 3000.0, 3000.0  # J/kg/K, K, J/kg/K
RHO_TABLE, RHO_STRUCTURE = 4500.0, 4320.0  # kg/m^3, 4 % apart
R_CORE, R_SURFACE = 3.480e6, 6.371e6  # m


@pytest.mark.physics_invariant
@pytest.mark.reference_pinned
def test_viscosity_recovers_configured_end_members(
    blackbody_short, cached_spider_run, validation_plot
):
    """The phase-blended viscosity reaches both configured end members.

    Analytical anchor: in the single-phase limits the two-phase blend
    must return the pure-phase viscosities, melt_log10visc = 2.0 and
    solid_log10visc = 21.0 from blackbody50.opts. The hot initial
    condition (adiabat entropy 2600 J/kg/K) is fully molten at every
    node; a cold restart of the same configuration at 1600 J/kg/K puts
    the deep mantle below the solidus, providing the solid limit.
    """
    # Melt limit: phi = 1 at all 50 basic nodes of the standard IC.
    doc_hot = read_output(blackbody_short, 0)
    phi_hot = data_si(doc_hot, 'phi_b')
    visc_hot = data_si(doc_hot, 'visc_b')  # Pa s
    molten = phi_hot > 0.99
    # The selection must not be vacuous; the hot IC melts every node.
    assert molten.sum() == 50
    # abs=0.01 in log10 space: the smooth rheological step saturates at
    # phi = 1 and the observed deviation is only 3e-6 decades, so the
    # tolerance carries three decades of headroom while staying 1900x
    # tighter than the 19-decade melt-to-solid contrast.
    np.testing.assert_allclose(np.log10(visc_hot[molten]), MELT_LOG10_VISC, atol=0.01)

    # Solid limit: a 0-step run with a cold adiabat; the IC alone
    # exercises the blend, so no time integration is needed.
    outdir = cached_spider_run(
        overrides=('-nstepsmacro', '0', '-ic_adiabat_entropy', '1600'),
        name='cold_solid_ic',
    )
    doc_cold = read_output(outdir, 0)
    phi_cold = data_si(doc_cold, 'phi_b')
    visc_cold = data_si(doc_cold, 'visc_b')  # Pa s
    # Threshold 1e-3 rather than 1e-2: just below phi = 0.01 the smooth
    # step (phi_critical 0.4, phi_width 0.15) still carries ~0.5% melt
    # weight and log10(visc) sits at 20.91; below 1e-3 the residual
    # stays under 0.033 decades. Eleven deep nodes qualify.
    solid = phi_cold < 1e-3
    assert solid.sum() >= 5
    # abs=0.05 covers the observed 0.033-decade residual of the smooth
    # step at exactly phi = 0 while remaining 380x smaller than the
    # end-member contrast.
    np.testing.assert_allclose(np.log10(visc_cold[solid]), SOLID_LOG10_VISC, atol=0.05)

    # Swapped-phase guard: the recovered limits must span far more than
    # any blending artefact; 19 decades separate the configured end
    # members, so a melt/solid swap fails by more than 10 decades.
    log10_gap = np.log10(visc_cold[solid]).min() - np.log10(visc_hot[molten]).max()
    assert log10_gap > 10.0
    # Positivity: the blend must never produce a non-positive viscosity.
    assert np.all(visc_hot > 0)
    assert np.all(visc_cold > 0)

    def figure():
        import matplotlib.pyplot as plt

        r_hot = data_si(doc_hot, 'radius_b') / 1e3
        r_cold = data_si(doc_cold, 'radius_b') / 1e3
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.axhline(MELT_LOG10_VISC, ls='--', label='melt_log10visc = 2')
        ax.axhline(SOLID_LOG10_VISC, ls=':', label='solid_log10visc = 21')
        ax.plot(r_hot, np.log10(visc_hot), label='Hot IC, all molten')
        ax.plot(r_cold, np.log10(visc_cold), '-.', label='Cold IC, 1600 J kg$^{-1}$ K$^{-1}$')
        ax.plot(
            r_cold[solid],
            np.log10(visc_cold[solid]),
            'o',
            zorder=3,
            label='Nodes with $\\phi < 10^{-3}$',
        )
        ax.set_xlabel('Radius [km]')
        ax.set_ylabel('log$_{10}$ viscosity [Pa s]')
        ax.legend(fontsize=8)
        fig.tight_layout()
        return fig

    validation_plot(figure, 'matprop_viscosity_end_members')


@pytest.mark.physics_invariant
def test_material_properties_positive_and_conductivity_constant(blackbody_full):
    """Blended material properties stay positive; equal-phase conductivity is exact.

    In the part-solidified 1200-year state the blend is evaluated across
    the whole melt-fraction range reached by the run, including the
    surface and core-mantle boundary nodes as the geometric edge cases.
    """
    doc = read_output(blackbody_full, 1200)
    rho_b = data_si(doc, 'rho_b')  # kg/m^3
    cp_b = data_si(doc, 'cp_b')  # J/kg/K
    cond_b = data_si(doc, 'cond_b')  # W/m/K
    alpha_b = data_si(doc, 'alpha_b')  # 1/K

    # Positivity at every node, surface (index 0) through CMB (index -1).
    assert np.all(rho_b > 0)
    assert np.all(cp_b > 0)
    assert np.all(alpha_b > 0)

    # Both phases are configured with conductivity 4.0 W/m/K, so the
    # blend must return the common value at ANY melt fraction; a
    # weighting defect that leaks the melt fraction into the result
    # would break the constancy. rel=1e-10 against the observed 2e-16
    # round-off leaves six decades of headroom.
    np.testing.assert_allclose(cond_b, 4.0, rtol=1e-10)
    # Scale guard: silicate conductivities are of order 1 W/m/K; a
    # nondimensional leak or unit slip would move the value far from 4.
    assert 1.0 < cond_b.mean() < 10.0  # W/m/K


@pytest.mark.physics_invariant
def test_viscosity_rises_monotonically_across_rheological_transition(blackbody_solidifying):
    """Viscosity grows monotonically as the melt fraction falls with depth.

    In the part-solidified 1400-year state the melt fraction decreases
    strictly from the surface (phi = 0.73) to the CMB (phi = 0.36),
    crossing the configured transition midpoint phi_critical = 0.4, so
    the node sequence sweeps the steep flank of the rheological step.
    """
    doc = read_output(blackbody_solidifying, 1400)
    phi_b = data_si(doc, 'phi_b')
    visc_b = data_si(doc, 'visc_b')  # Pa s
    log10_visc = np.log10(visc_b)

    # Boundedness: melt fraction is a mass fraction in [0, 1].
    assert np.all(phi_b >= 0)
    assert np.all(phi_b <= 1)
    # The run must actually straddle the transition midpoint, otherwise
    # the monotonicity below would only probe the flat end members.
    assert phi_b.min() < 0.4 < phi_b.max()

    # phi falls strictly with depth in this state (surface first), and
    # log10(visc) rises strictly with it; the smallest observed step is
    # 0.10 decades, so strict inequality holds with real margin rather
    # than numerical wiggle.
    assert np.all(np.diff(phi_b) < 0)
    assert np.all(np.diff(log10_visc) > 0)
    # Discrimination: the traversal spans > 3 decades (observed 11.6),
    # so a frozen or phase-swapped blend cannot pass.
    assert log10_visc[-1] - log10_visc[0] > 3.0


@pytest.mark.physics_invariant
def test_cell_capacity_is_structure_mass_times_temperature(blackbody_short):
    """Without a heat source, mesh mass times T dS/dt is the net heat flow into a cell."""
    doc = read_output(blackbody_short, 200)
    mass, temp = data_si(doc, 'mass_s'), data_si(doc, 'temp_s')  # kg, K
    capacity = mass * temp  # kg K
    np.testing.assert_allclose(data_si(doc, 'capacitance_s'), capacity, rtol=1e-12)
    gain = np.diff(data_si(doc, 'Etot_b'))  # W
    np.testing.assert_allclose(capacity * data_si(doc, 'dSdt_s'), gain, rtol=1e-9)
    # The density of the tables would give another mass.
    table = data_si(doc, 'rho_s') * data_si(doc, 'volume_s')
    assert np.max(np.abs(table / mass - 1.0)) > 0.01


def _write_column(folder):
    """Write tables of constant properties and a mesh of lower density; return the options."""
    P, S = np.linspace(0.0, 2.0e11, 5), np.linspace(100.0, 3600.0, 701)
    columns = {
        'temp': T_START * np.exp((S - S_START) / CP),
        'rho': RHO_TABLE,
        'cp': CP,
        'alpha': 0.0,
        'dTdPs': 0.0,
    }
    # This conductivity, W/m/K, keeps the temperature spread below 0.5 K.
    options = ['-phase_names', 'melt', '-melt_cond', '5.0e13']
    for name, values in columns.items():
        path = folder / f'{name}.dat'
        write_2d_table(path, P, S, np.broadcast_to(values, (P.size, S.size)))
        options += [f'-melt_{name}_filename', path]
    faces = np.linspace(R_SURFACE, R_CORE, 20)
    lines = [f'# {faces.size} {faces.size - 1}']
    for r in (*faces, *(0.5 * (faces[1:] + faces[:-1]))):
        pressure = RHO_STRUCTURE * 10.0 * (R_SURFACE - r)
        lines.append(f'{r:.17e} {pressure:.17e} {RHO_STRUCTURE:.17e} -10.0')
    (folder / 'mesh.dat').write_text('\n'.join(lines) + '\n')
    options += ['-MESH_SOURCE', 1, '-mesh_external_filename', folder / 'mesh.dat']
    options += ['-n', faces.size, '-coresize', R_CORE / R_SURFACE]
    options += ['-ic_adiabat_entropy', S_START, '-ic_dsdr', 0.0, '-teqm', 0.0]
    for switch in ('CONVECTION', 'MIXING', 'SEPARATION', 'PARAM_UTBL'):
        options += [f'-{switch}', 0]
    # At 1 kg/m^3 the core gives less than 1e-4 of the surface power, which the test checks.
    return options + ['-rho_core', 1.0]


def _cooling_time(T, density):
    """Time [yr] at which ``M c dT/dt = -4 pi R^2 sigma T^4`` reaches ``T`` [K] from T_START."""
    mass = density * (R_SURFACE**3 - R_CORE**3) / 3.0  # over 4 pi
    time = mass * CP * (T**-3 - T_START**-3) / (3.0 * R_SURFACE**2 * STEFAN_BOLTZMANN)
    return time / SECONDS_PER_YEAR


@pytest.mark.physics_invariant
@pytest.mark.reference_pinned
def test_a_column_of_one_temperature_cools_at_the_radiation_law(
    run_spider, tmp_path, validation_plot
):
    """A well-mixed column with the mass of the structure cools as a grey body.

    Analytical anchor: conduction holds the column at one temperature,
    the core gives less than 1e-4 of the heat, and the surface radiates
    to a black sky, so the time to a temperature follows from the
    integral of the radiation law. The tables hold a density 4.2 % above
    that of the mesh; a capacity with that density cools 4.2 % too slowly.
    """
    outdir = run_spider(
        overrides=(*_write_column(tmp_path), '-nstepsmacro', '10', '-dtmacro', '45'),
        name='one_temperature',
    )
    times, T = [], []
    for t in range(45, 451, 45):
        doc = read_output(outdir, t)
        temp, heat_flow = data_si(doc, 'temp_s'), data_si(doc, 'Etot_b')  # K, W
        assert np.ptp(temp) < 0.5
        assert 0.0 < heat_flow[-1] < 1.0e-4 * heat_flow[0]
        np.testing.assert_allclose(data_si(doc, 'rho_s'), RHO_TABLE, rtol=1e-9)
        density = data_si(doc, 'mass_s') / data_si(doc, 'volume_s')  # kg/m^3
        np.testing.assert_allclose(density, RHO_STRUCTURE, rtol=1e-9)
        times.append(doc['time_years'])
        T.append(temp[0])
    times, T = np.array(times), np.array(T)
    # The column must cool far enough to make the T^4 law visible.
    assert np.all(np.diff(T) < 0) and T[-1] < 0.6 * T_START
    law_time = _cooling_time(T, RHO_STRUCTURE)
    np.testing.assert_allclose(times, law_time, rtol=5.0e-3)
    assert np.all(np.abs(times / _cooling_time(T, RHO_TABLE) - 1.0) > 0.03)

    def figure():
        import matplotlib.pyplot as plt

        fine = np.linspace(T_START, 1500.0, 60)
        fig, (top, low) = plt.subplots(
            2, 1, figsize=(6, 5), sharex=True, height_ratios=(2, 1), layout='constrained'
        )
        mesh_law = _cooling_time(fine, RHO_STRUCTURE)
        for name, law, style in (
            ('structure', mesh_law, 'C0-'),
            ('table', _cooling_time(fine, RHO_TABLE), 'C1--'),
        ):
            top.plot(law, fine, style, label=f'Radiation law, {name} mass')
            low.plot(law[1:], law[1:] / mesh_law[1:], style)
        top.plot(times, shown(T), 'o', zorder=3, label='SPIDER')
        low.plot(times, shown(times / law_time), 'o', zorder=3)
        top.set_ylabel('Temperature [K]')
        low.set_ylabel('Time /\nlaw time')
        low.set_xlabel('Time [yr]')
        low.set_xlim(0.0, 480.0)
        low.set_ylim(0.99, 1.05)
        fig.legend(loc='outside lower center', ncols=3, fontsize=8)
        return fig

    validation_plot(figure, 'matprop_cooling_law')
