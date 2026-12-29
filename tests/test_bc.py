"""Tests for bc.c (surface and core-mantle boundary conditions).

Driven through short cached blackbody50 runs of the spider binary.
Invariants exercised: the prescribed-flux surface boundary condition
(SURFACE_BC 4) echoing its SI value to the output with the emissivity
derived by inverting the grey-body law, the entropy bound for either
flux direction on two grids, dispatch discrimination against
the grey-body branch, temperature ordering between the surface and the
core-mantle boundary on the default grey-body run, the parameterised
ultrathin boundary layer placing the reported surface temperature below
the top basic node, and the zero-pressure limit at the surface node.
See docs/How-to/build_tests.md for the tier system.
"""

from __future__ import annotations

import json

import numpy as np
import pytest

from tests._json_utils import atmosphere_si, data_si, field_si, read_output

pytestmark = [pytest.mark.smoke, pytest.mark.timeout(120)]

# Stefan-Boltzmann constant as hard-coded in constants.c.
SIGMA = 5.670367e-08  # W m^-2 K^-4
TEQM = 273.0  # K, blackbody50 planetary equilibrium temperature
PRESCRIBED_FLUX = 1.0e5  # W/m2, SI value passed via -surface_bc_value


@pytest.mark.physics_invariant
@pytest.mark.reference_pinned
def test_prescribed_flux_bc_echoes_value_and_inverts_emissivity(
    cached_spider_run, validation_plot
):
    """SURFACE_BC 4 fixes the outgoing flux at the prescribed SI value.

    Anchor: analytical identity. The prescribed flux must appear
    unchanged in the output, and bc.c/atmosphere.c derive the effective
    emissivity by inverting the grey-body law,
    emissivity = Fatm / (sigma * (T_surf^4 - teqm^4)).
    """
    outdir = cached_spider_run(
        overrides=('-nstepsmacro', '1', '-SURFACE_BC', '4', '-surface_bc_value', '1.0e5'),
        name='bc_prescribed_flux',
    )
    doc = read_output(outdir, 100)
    fatm = atmosphere_si(doc, 'Fatm')  # W/m2
    t_surf = atmosphere_si(doc, 'temperature_surface')  # K
    emissivity = atmosphere_si(doc, 'emissivity')

    # rel=1e-9: the option value is stored and re-emitted, not
    # recomputed, so only scaling round-trip error can enter.
    assert fatm == pytest.approx(PRESCRIBED_FLUX, rel=1e-9)

    # Wrong-path guard: the grey-body branch at this run's own surface
    # temperature would give ~8.4e5 W/m2, more than a factor of eight
    # above the prescribed value, so the pin discriminates the
    # SURFACE_BC dispatch and not a coincidental grey-body agreement.
    def grey_law(t):
        return SIGMA * (t**4 - TEQM**4)

    grey = grey_law(t_surf)
    assert abs(PRESCRIBED_FLUX - grey) > 0.1 * grey
    # Emissivity inversion pin: ~0.12 here, clearly away from the
    # configured emissivity0 = 1.0 of the grey-body branch.
    assert emissivity == pytest.approx(PRESCRIBED_FLUX / grey, rel=1e-6)
    assert abs(emissivity - 1.0) > 0.5
    # Sign and scale guards: outward flux in the magma-ocean range; a
    # nondimensional leak would sit near unity.
    assert fatm > 0
    assert 1e2 < fatm < 1e9

    def figure():
        import matplotlib.pyplot as plt

        t = np.linspace(1000.0, 3000.0, 41)
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.plot(t, grey_law(t), label='Grey body, emissivity 1')
        ax.plot(
            t,
            emissivity * grey_law(t),
            '--',
            label=f'Grey body, reported emissivity {emissivity:.3f}',
        )
        ax.axhline(PRESCRIBED_FLUX, ls=':', label='Prescribed flux 1e5 W m$^{-2}$')
        ax.plot([t_surf], [fatm], 'o', zorder=3, label='Reported Fatm')
        ax.set_yscale('log')
        ax.set_xlabel('Surface temperature [K]')
        ax.set_ylabel('Surface flux [W m$^{-2}$]')
        ax.legend(fontsize=8)
        fig.tight_layout()
        return fig

    validation_plot(figure, 'bc_prescribed_flux')


def _entropy_figure(x, reference, result, xlabel, ylabel, label, *, markers=False):
    """Compare two surface estimates without covering any data with labels."""
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.plot(x, reference, 's' if markers else '--', ms=10, mfc='none', label=label)
    ax.plot(x, result, 'o' if markers else 'o-', label='SPIDER')
    ax.set(xlabel=xlabel, ylabel=ylabel)
    legend = ax.legend(loc='lower center', bbox_to_anchor=(0.5, 1), ncol=2)
    fig.tight_layout()
    fig.canvas.draw()
    labels = [
        legend,
        ax.xaxis.label,
        ax.yaxis.label,
        *ax.get_xticklabels(),
        *ax.get_yticklabels(),
    ]
    for text in (legend, ax.xaxis.label, ax.yaxis.label):
        box = text.get_window_extent()
        assert fig.bbox.contains(box.x0, box.y0) and fig.bbox.contains(box.x1, box.y1)
    for line in ax.lines:
        points = line.get_transform().transform(line.get_xydata())
        for text in labels:
            assert not any(text.get_window_extent().contains(*point) for point in points)
    return fig


def _check_top_cell_power(doc, flux):
    """Check prescribed flux [W/m²] and the first shell heat balance [W]."""
    assert atmosphere_si(doc, 'Fatm') == pytest.approx(flux, rel=1e-10)
    assert data_si(doc, 'Jtot_b')[0] == pytest.approx(flux, rel=1e-10)
    power = data_si(doc, 'Etot_b')
    assert power[0] == pytest.approx(data_si(doc, 'area_b')[0] * flux, rel=1e-10)
    # First cell in rhs.c, without its internal heat source, in W.
    rate = data_si(doc, 'dSdt_s')[0] - data_si(doc, 'Htot_s')[0] / data_si(doc, 'temp_s')[0]
    net = data_si(doc, 'capacitance_s')[0] * rate
    assert net == pytest.approx(power[1] - power[0], rel=1e-10)


def _surface_excess(cached_spider_run, nodes, flux):
    """Compare initial states with the same gradient and no thin boundary layer.

    Returns
    -------
    tuple of float
        Cell width in xi (m) and the linear and limited surface entropy
        excesses above the cell value (J/kg/K).
    """
    gradient = 1e-5  # J kg^-1 K^-1 m^-1, opposite to the blackbody50 gradient
    common = f'-nstepsmacro 0 -n {nodes} -ic_dsdr {gradient} -PARAM_UTBL 0'
    options = f'{common} -SURFACE_BC 4 -surface_bc_value {flux}'
    doc = read_output(cached_spider_run(overrides=options.split(), name='bound'), 0)
    # The grey body uses the linear estimate at the same initial cell entropies.
    control = f'{common} -SURFACE_BC 1'
    ref = read_output(cached_spider_run(overrides=control.split(), name='linear'), 0)
    assert doc['solution'] == ref['solution']
    _check_top_cell_power(doc, flux)
    xi = data_si(doc, 'xi_b')  # m
    cells = data_si(doc, 'S_s')  # J kg^-1 K^-1
    surface = data_si(doc, 'S_b')[0]
    slope = data_si(doc, 'dSdxi_b')[0]
    assert len(xi) == nodes
    assert cells[0] > cells[1]
    # SI conversion and the JSON round trip account for the tolerance.
    assert cells[0] == pytest.approx(2600, rel=1e-10)
    assert slope * data_si(doc, 'dxidr_b')[0] == pytest.approx(gradient, rel=1e-10)
    linear = data_si(ref, 'S_b')[0]
    assert linear == pytest.approx(cells[0] + 0.5 * (xi[0] - xi[1]) * slope, abs=1e-10)
    assert linear > cells[0] + 0.1  # J kg^-1 K^-1, even on the finer grid
    np.testing.assert_equal(surface, cells[0])
    for state in (doc, ref):
        assert atmosphere_si(state, 'temperature_surface') == pytest.approx(
            data_si(state, 'temp_b')[0], rel=1e-12
        )
    gap = data_si(ref, 'temp_b')[0] - data_si(doc, 'temp_b')[0]
    # Compare at the precision of the temperatures quoted in the guide [K].
    assert gap == pytest.approx({40: 0.58, 80: 0.29}[nodes], abs=0.005)
    return xi[0] - xi[1], linear - cells[0], surface - cells[0]


@pytest.mark.physics_invariant
@pytest.mark.reference_pinned
def test_prescribed_flux_bounds_surface_entropy(cached_spider_run, validation_plot):
    """Linear excess h G / 2 scales with width. A mixed cell has zero excess.

    The same radial gradient at the same surface gives the same G in
    the mass coordinate. Test both flux signs before the profile evolves.
    """
    profiles = [
        [_surface_excess(cached_spider_run, n, flux) for n in (80, 40)]
        for flux in (PRESCRIBED_FLUX, -PRESCRIBED_FLUX)
    ]
    np.testing.assert_equal(profiles[0], profiles[1])
    width, linear, bounded = np.array(profiles[0]).T
    assert width[0] < width[1]
    assert linear[0] / linear[1] == pytest.approx(width[0] / width[1], rel=1e-10)

    def figure():
        return _entropy_figure(
            width / 1000,
            linear,
            bounded,
            'Cell width in the mesh coordinate [km]',
            'Surface excess [J kg$^{-1}$ K$^{-1}$]',
            'Linear extrapolation',
        )

    validation_plot(figure, 'bc_entropy_width')


@pytest.mark.physics_invariant
@pytest.mark.parametrize(
    ('mode', 'requested', 'surface'),
    [(4, 2550, 2550), (4, 2600, 2600), (4, 2700, 2600), (3, 2700, 2700)],
)
def test_initial_surface_entropy_and_co2_inventory(run_spider, mode, requested, surface):
    """The atmosphere and the first output must use the same surface temperature.

    The requested entropy sets the initial gradient even above the cell value.
    Before any reaction, all of the initial CO2 must be in physical reservoirs.
    """
    options = (
        f'-nstepsmacro 0 -n 40 -SURFACE_BC {mode} -surface_bc_value 1000 '
        f'-ic_surface_entropy {requested} -CO2_initial_atmos_pressure 1e8'
    )
    folder = run_spider('reaction.opts', overrides=options.split(), name='initial_surface')
    doc = read_output(folder, 0)
    cell = data_si(doc, 'S_s')[0]
    half_width = -np.diff(data_si(doc, 'xi_b'))[0] / 2
    assert cell == pytest.approx(2600, abs=1e-10)
    assert data_si(doc, 'S_b')[0] == pytest.approx(surface, abs=1e-10)
    assert cell + half_width * data_si(doc, 'dSdxi_b')[0] == pytest.approx(requested, abs=1e-10)
    co2 = doc['atmosphere']['CO2']
    initial = field_si(co2['initial_kg'])[0]
    assert initial > 0
    assert field_si(co2['physical_kg'])[0] == pytest.approx(initial, rel=1e-10)
    log = (folder / 'spider_stdout.log').read_text()
    assert ('-ic_surface_entropy exceeds the top cell entropy' in log) == (requested > surface)


@pytest.mark.physics_invariant
@pytest.mark.parametrize('flux', [-1000, 1000], ids=['inward', 'outward'])
def test_limited_surface_follows_top_cell(cached_spider_run, flux):
    """The surface tracks the cell as the gradient grows or decays over one year."""
    options = (
        f'-nstepsmacro 1 -dtmacro 1 -n 40 -SURFACE_BC 4 -surface_bc_value {flux} '
        '-ic_dsdr 1e-5 -PARAM_UTBL 0'
    )
    folder = cached_spider_run(overrides=options.split(), name='surface_rate')
    docs = [read_output(folder, t) for t in (0, 1)]
    assert docs[1]['step'] == 1
    assert float(docs[1]['time_years']) == pytest.approx(1)
    cells = [data_si(doc, 'S_s')[0] for doc in docs]
    surface = [data_si(doc, 'S_b')[0] for doc in docs]
    slopes = [data_si(doc, 'dSdxi_b')[0] for doc in docs]
    assert min(slopes) > 0
    assert (slopes[1] - slopes[0]) * flux < 0
    assert (cells[1] - cells[0]) * flux < 0
    np.testing.assert_equal(surface, cells)
    for doc in docs:
        _check_top_cell_power(doc, flux)
        rates = doc['rhs']['subdomain data'][0]['values']
        assert float(rates[0]) == float(rates[1])
        assert float(rates[0]) * flux < 0


@pytest.mark.physics_invariant
@pytest.mark.parametrize(
    ('flux', 'gradient', 'step'),
    [(-1000, 1e-5, 50), (100000, 1e-6, 25)],
    ids=['inward', 'outward'],
)
def test_flux_restart_preserves_gradient(
    cached_spider_run, run_spider, tmp_path, flux, gradient, step
):
    """Restart with the surface limit active or after the gradient changes sign."""
    options = (
        f'-nstepsmacro 2 -dtmacro {step} -n 40 -SURFACE_BC 4 -surface_bc_value {flux} '
        f'-ic_dsdr {gradient} -PARAM_UTBL 0'
    )
    direct = cached_spider_run(overrides=options.split(), name='gradient')
    start = read_output(direct, 0)
    initial = data_si(start, 'dSdxi_b')[0]
    assert initial > 0
    assert data_si(start, 'S_b')[0] == data_si(start, 'S_s')[0]
    path = tmp_path / 'surface gradient.json'
    path.write_bytes((direct / f'{step}.json').read_bytes())
    resumed = run_spider(
        overrides=(*options.split(), '-IC_INTERIOR', 2, '-ic_interior_filename', path),
        name='gradient_restart',
    )
    for year in (step, 2 * step):
        doc = read_output(resumed, year)
        ref = read_output(direct, year)
        assert doc['step'] == ref['step'] == year // step
        assert float(doc['time_years']) == pytest.approx(year)
        surface = data_si(doc, 'S_b')[0]
        cell = data_si(doc, 'S_s')[0]
        slope = data_si(doc, 'dSdxi_b')[0]
        if flux < 0:
            assert slope > initial
            assert surface == cell
        else:
            assert slope < 0
            assert surface < cell
            half_width = -np.diff(data_si(doc, 'xi_b'))[0] / 2
            assert surface == pytest.approx(cell + half_width * slope, rel=0, abs=1e-10)
        _check_top_cell_power(doc, flux)
        # Compare the cell and surface states to the native mesh regression tolerance.
        for key in ('S_s', 'dSdxi_b', 'temp_b'):
            np.testing.assert_allclose(
                data_si(doc, key), data_si(ref, key), rtol=1e-5, atol=1e-12
            )


@pytest.mark.physics_invariant
@pytest.mark.parametrize(('nodes', 'gap_k'), [(40, 2.44), (80, 4.23)])
def test_inward_flux_temperature_after_50_years(
    cached_spider_run, run_spider, tmp_path, nodes, gap_k
):
    """Compare two surface estimates on the same profile after 50 years of inward heat."""
    options = (
        f'-nstepsmacro 1 -dtmacro 50 -n {nodes} -SURFACE_BC 4 -surface_bc_value -1000 '
        '-ic_dsdr 1e-5 -PARAM_UTBL 0'
    )
    folder = cached_spider_run(overrides=options.split(), name='inward_heat')
    doc = read_output(folder, 50)
    _check_top_cell_power(doc, -1000)
    assert data_si(doc, 'S_b')[0] == data_si(doc, 'S_s')[0]

    # Reconstruct the linear surface on the saved state without advancing time.
    path = tmp_path / 'inward.json'
    path.write_bytes((folder / '50.json').read_bytes())
    restart = f'-nstepsmacro 0 -dtmacro 50 -n {nodes} -SURFACE_BC 1 -PARAM_UTBL 0'
    linear = run_spider(
        overrides=(*restart.split(), '-IC_INTERIOR', 2, '-ic_interior_filename', path),
        name='linear_surface',
    )
    ref = read_output(linear, 50)
    assert doc['step'] == ref['step'] == 1
    assert float(doc['time_years']) == pytest.approx(50)
    assert doc['solution'] == ref['solution']
    gap = data_si(ref, 'temp_b')[0] - data_si(doc, 'temp_b')[0]
    # Half the last decimal place in the reported temperature difference [K].
    assert gap == pytest.approx(gap_k, rel=0, abs=0.005)


def _surface_restart(
    run_spider, tmp_path, initial, top, below, *, mode=4, offset=0.0, output=None
):
    """Restart at two prescribed cell entropies and a surface gradient offset.

    Parameters
    ----------
    top, below : float
        Entropy of the first and all deeper cells, respectively [J/kg/K].
    offset : float
        Extra gradient at the surface only [J/kg/K/m].
    output : Path, optional
        Directory to inspect after a rejected restart.
    """
    doc = read_output(initial, 0)
    gradient, entropy = doc['solution']['subdomain data']
    assert gradient['description'] == 'dS/dxi'
    spacing = -np.diff(data_si(doc, 'xi_s'))[0]
    slope = (top - below) / spacing
    scale = float(gradient['scaling'])
    gradient['values'] = ['0'] * len(gradient['values'])
    gradient['values'][:2] = [str((slope + offset) / scale), str(slope / scale)]
    entropy['values'] = [str(top / float(entropy['scaling']))]
    path = tmp_path / 'restart.json'
    path.write_text(json.dumps(doc))
    options = f'-nstepsmacro 0 -SURFACE_BC {mode} -surface_bc_value 0 -PARAM_UTBL 0'
    target = ('-outputDirectory', output) if output is not None else ()
    out = run_spider(
        overrides=('-IC_INTERIOR', 2, '-ic_interior_filename', path, *options.split(), *target),
        name='surface_restart',
    )
    return read_output(out, 0)


@pytest.mark.physics_invariant
@pytest.mark.reference_pinned
def test_last_molten_cell(run_spider, tmp_path, blackbody_short, validation_plot):
    """Compare both orders with the half step limited by the top cell.

    The Aragog top_node_entropy source linked in docs/Validation/bc.md
    takes the lower cell first. For spacing ratio 1 and no table edges,
    a linear rise of 750 J/kg/K vanishes and a fall of 750 remains.
    """
    expected = [350, 2600]  # J/kg/K for a solid and a molten top cell
    results = []
    for top, below in [(1100, 2600), (2600, 1100)]:
        doc = _surface_restart(run_spider, tmp_path, blackbody_short, top, below)
        np.testing.assert_allclose(data_si(doc, 'S_s')[:2], [top, below], rtol=1e-12)
        np.testing.assert_allclose(
            data_si(doc, 'phi_s')[:2], [top > below, below > top], atol=1e-12
        )
        assert data_si(doc, 'Jtot_b')[0] == 0
        assert data_si(doc, 'Etot_b')[0] == 0
        assert atmosphere_si(doc, 'temperature_surface') == pytest.approx(
            data_si(doc, 'temp_b')[0], rel=1e-12
        )
        results.append(data_si(doc, 'S_b')[0])
    np.testing.assert_allclose(results, expected, rtol=0, atol=1e-10)
    assert 3350 - results[1] > 700  # unlimited half step on the molten side

    def figure():
        return _entropy_figure(
            [1100, 2600],
            expected,
            results,
            'Top cell entropy [J kg$^{-1}$ K$^{-1}$]',
            'Surface entropy [J kg$^{-1}$ K$^{-1}$]',
            'Bounded half step',
            markers=True,
        )

    validation_plot(figure, 'bc_entropy_order')


@pytest.mark.physics_invariant
@pytest.mark.parametrize('mode', [1, 2, 3, 5], ids=['grey', 'steam', 'volatiles', 'entropy'])
def test_other_boundaries_keep_linear_surface(run_spider, tmp_path, blackbody_short, mode):
    """Only the prescribed flux limits the positive half step of 50 J/kg/K."""
    doc = _surface_restart(run_spider, tmp_path, blackbody_short, 2600, 2500, mode=mode)
    assert data_si(doc, 'S_b')[0] == pytest.approx(2650, abs=1e-10)
    assert data_si(doc, 'S_b')[0] > data_si(doc, 'S_s')[0]


@pytest.mark.physics_invariant
@pytest.mark.reference_pinned
def test_surface_entropy_response_to_gradient(
    run_spider, tmp_path, blackbody_short, validation_plot
):
    """The one-sided slopes with respect to the stored gradient are h/2 and 0.

    Equal cell entropies isolate the independent surface gradient. A
    gradient change alone must leave the entropy rates of the cells intact.
    """
    step = 1e-5  # J kg^-1 K^-1 m^-1
    gradients = step * np.array([-1, 0, 1])
    docs = [
        _surface_restart(run_spider, tmp_path, blackbody_short, 2600, 2600, offset=g)
        for g in gradients
    ]
    half_width = -np.diff(data_si(docs[1], 'xi_b'))[0] / 2
    surface = [data_si(doc, 'S_b')[0] for doc in docs]
    assert surface[1] == pytest.approx(2600, abs=1e-10)
    np.testing.assert_allclose(np.diff(surface) / step, [half_width, 0], rtol=1e-6, atol=0)
    for doc, g in zip(docs, gradients, strict=True):
        assert data_si(doc, 'dSdxi_b')[0] == pytest.approx(g, abs=1e-18)
        assert doc['rhs'] == docs[1]['rhs']

    def figure():
        delta = gradients * half_width
        return _entropy_figure(
            delta,
            delta,
            np.array(surface) - surface[1],
            'Linear half step [J kg$^{-1}$ K$^{-1}$]',
            'Entropy change [J kg$^{-1}$ K$^{-1}$]',
            'Linear extrapolation',
        )

    validation_plot(figure, 'bc_entropy_gradient')


@pytest.mark.parametrize('offset', [np.nan, np.inf, -np.inf])
def test_nonfinite_surface_gradient_is_rejected(run_spider, tmp_path, blackbody_short, offset):
    """A nonfinite restart gradient must not turn into a finite surface entropy."""
    output = tmp_path / 'rejected'
    output.mkdir()
    with pytest.raises(RuntimeError, match='Nonfinite surface entropy'):
        _surface_restart(
            run_spider, tmp_path, blackbody_short, 2600, 2600, offset=offset, output=output
        )
    assert not list(output.glob('*.json'))


@pytest.mark.parametrize('entropy', ['nan', 'inf', '-inf', '1e307'])
def test_invalid_initial_surface_entropy(run_spider, tmp_path, entropy):
    """Reject an invalid input or an overflowing gradient before the volatile inventory."""
    # Unit entropy scale makes the gradient from 1e307 J/kg/K overflow.
    options = f'-n 40 -nstepsmacro 0 -SURFACE_BC 4 -entropy0 1 -ic_surface_entropy {entropy}'
    with pytest.raises(RuntimeError, match='Nonfinite initial surface') as exc:
        run_spider(overrides=(*options.split(), '-outputDirectory', tmp_path))
    assert 'TSCustomMonitor' not in str(exc.value)
    assert not list(tmp_path.glob('*.json'))


@pytest.mark.physics_invariant
def test_invalid_gradients_leave_surface_unchanged(c_test):
    """Reject both an overflowing initial slope and a nonfinite stored slope."""
    options = (
        '-options_file tests/opts/blackbody50.opts -n 40 -SURFACE_BC 4 '
        '-entropy0 1 -ic_surface_entropy 1e307'
    )
    result = c_test('test_bc', tuple(options.split()))
    assert result['initial_fp'] == 1
    assert result['stored_fp'] == 1
    assert result['unchanged'] == 1
    assert result['valid'] == pytest.approx(2, rel=0, abs=0)


@pytest.mark.physics_invariant
def test_mantle_cools_from_the_top_between_surface_and_cmb(blackbody_short):
    """Grey-body cooling keeps the CMB hotter than the surface node.

    On the default SURFACE_BC 1 run the mantle loses heat through the
    top, so the basic-node temperature profile (ordered surface first)
    must be hotter at the core-mantle boundary than at the surface. The
    parameterised ultrathin boundary layer in bc.c drops the reported
    surface temperature below the top basic node, so the two agree in
    scale but are not equal. The surface node is the zero-pressure
    limit of the Adams-Williamson profile.
    """
    doc = read_output(blackbody_short, 200)
    temp_b = data_si(doc, 'temp_b')  # K, surface first
    pressure_b = data_si(doc, 'pressure_b')  # Pa, surface first
    t_surf = atmosphere_si(doc, 'temperature_surface')  # K

    # Cooling from the top: CMB node hotter than the surface node,
    # every node at a physical (positive Kelvin) temperature.
    assert temp_b[-1] > temp_b[0]
    assert np.all(temp_b > 0)
    # The reported surface temperature sits BELOW the top basic node:
    # the boundary layer drops ~2500 K at the node to ~1860 K at the
    # surface (observed ratio ~0.74). Assert the ordering plus a factor
    # of two scale agreement instead of equality.
    assert 0 < t_surf < temp_b[0]
    assert t_surf > 0.5 * temp_b[0]
    # Edge case, surface basic node: the pressure is zero to rounding.
    # The output carries about -1e-3 Pa of roundoff against a 1.4e11 Pa
    # CMB pressure, so bound the magnitude rather than the sign.
    assert abs(pressure_b[0]) < 1.0  # Pa
    # Scale guard on the deep end: blackbody50 reaches ~1.38e11 Pa at
    # the CMB; a nondimensional leak would sit near unity.
    assert 1e10 < pressure_b[-1] < 1e12


@pytest.fixture(scope='module')
def core_flux_run(cached_spider_run):
    """Two-macro-step blackbody50 run with a prescribed core heat flux."""
    return cached_spider_run(
        overrides=('-nstepsmacro', '2', '-CORE_BC', '2', '-core_bc_value', '1.0e5'),
        name='core_flux',
    )


@pytest.mark.physics_invariant
def test_prescribed_core_flux_slows_cmb_cooling(core_flux_run, blackbody_short):
    """CORE_BC 2 injects heat at the CMB and slows the deep cooling.

    Against the default core-cooling run at identical initial
    conditions and output times, a prescribed 1e5 W/m^2 inflow keeps
    the deepest staggered node hotter after 200 years (observed 2515
    vs 2511 J/kg/K) and roughly doubles the total heat flux carried at
    the core-mantle boundary node.
    """
    flux_0 = data_si(read_output(core_flux_run, 0), 'S_s')  # J/kg/K
    cool_0 = data_si(read_output(blackbody_short, 0), 'S_s')  # J/kg/K
    # Edge case, identical IC: the boundary condition acts only during
    # integration, so t = 0 must agree between the two runs exactly.
    np.testing.assert_allclose(flux_0, cool_0, rtol=1e-12)

    flux_200 = data_si(read_output(core_flux_run, 200), 'S_s')
    cool_200 = data_si(read_output(blackbody_short, 200), 'S_s')
    # Direction discrimination: heating from below leaves the CMB node
    # hotter than core cooling does; the observed gap (3.9 J/kg/K) is
    # far above the CVODE tolerance floor.
    assert flux_200[-1] > cool_200[-1]
    assert flux_200[-1] - cool_200[-1] > 1.0  # J/kg/K

    # The prescribed inflow roughly doubles the CMB heat flux relative
    # to core cooling (observed 1.9e5 vs 9.2e4 W/m^2).
    jtot_flux = data_si(read_output(core_flux_run, 200), 'Jtot_b')  # W/m^2
    jtot_cool = data_si(read_output(blackbody_short, 200), 'Jtot_b')  # W/m^2
    assert jtot_flux[-1] > 1.5 * jtot_cool[-1]
    # Positivity: entropy stays physical under the modified BC.
    assert np.all(flux_200 > 0)


@pytest.fixture(scope='module')
def entropy_bc_run(cached_spider_run):
    """One-step run with constant-entropy boundaries and a steady IC.

    The prescribed boundary entropies (2550 and 2650 J/kg/K) bracket
    the 2600 J/kg/K adiabat; the steady-state energy solve keeps the
    perturbed initial condition integrable within one macro step.
    """
    return cached_spider_run(
        overrides=(
            '-nstepsmacro',
            '1',
            '-dtmacro',
            '10',
            '-ic_surface_entropy',
            '2550',
            '-ic_core_entropy',
            '2650',
            '-ic_steady_state_energy',
        ),
        name='entropy_bc_steady',
    )


@pytest.mark.physics_invariant
@pytest.mark.reference_pinned
def test_constant_entropy_bc_pins_the_initial_surface(
    entropy_bc_run, blackbody_short, validation_plot
):
    """ic_surface_entropy fixes the surface basic node exactly.

    Anchor: analytical identity. The constant-entropy boundary writes
    the option value (2550 J/kg/K) onto the surface basic node, and the
    subsequent steady-state solve preserves it, so the initial output
    carries the prescribed value exactly. The default run's surface
    (2599.7 J/kg/K, from the 2600 adiabat and the ic_dsdr gradient)
    discriminates the option not being applied.
    """
    s_b = data_si(read_output(entropy_bc_run, 0), 'S_b')  # J/kg/K

    # rel=1e-10: the value is assigned, not solved for.
    s_surface = 2550.0
    assert s_b[0] == pytest.approx(s_surface, rel=1e-10)

    # Discrimination guard: the default IC surface value differs by
    # ~50 J/kg/K, five orders above the pin tolerance.
    s_b_default = data_si(read_output(blackbody_short, 0), 'S_b')
    assert abs(s_b_default[0] - s_surface) > 40.0  # J/kg/K

    # The core-side prescription seeds the deep profile before the
    # steady-state solve rebalances it; the result must stay physical
    # and within the entropy range of the loaded tables.
    assert np.all(s_b > 0)
    assert 2400.0 < s_b[-1] < 2700.0  # J/kg/K

    def figure():
        import matplotlib.pyplot as plt

        r_km = data_si(read_output(entropy_bc_run, 0), 'radius_b') / 1e3
        r_def = data_si(read_output(blackbody_short, 0), 'radius_b') / 1e3
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.plot(r_km, s_b, label='Constant-entropy boundary, $t$ = 0')
        ax.plot(r_def, s_b_default, '--', label='Default boundary, $t$ = 0')
        ax.plot(
            [r_km[0]], [s_surface], 's', mfc='none', ms=10, label='ic_surface_entropy = 2550'
        )
        ax.plot([r_km[0]], [s_b[0]], 'o', zorder=3, label='Surface node')
        ax.set_xlabel('Radius [km]')
        ax.set_ylabel('Entropy [J kg$^{-1}$ K$^{-1}$]')
        ax.legend(fontsize=8)
        fig.tight_layout()
        return fig

    validation_plot(figure, 'bc_constant_entropy_surface')
