"""Tests for rheologicalfront.c (rheological front location and tracking).

Driven through the cached blackbody50 runs of 12 macro steps, in which the
front is still at the CMB, and of 16 macro steps, which forms a detached
front by 1400 years. Invariants exercised:
self-consistency between the reported front location and the melt
fraction profile in the same output, the front rising from the
core-mantle boundary as the mantle solidifies bottom-up, monotone decay
and boundedness of the global melt fraction, integer-valued mesh
indices, and the documented convention for the un-formed front at the
fully molten initial condition (the limit-input contract). See
docs/How-to/build_tests.md for the tier system.
"""

from __future__ import annotations

import numpy as np
import pytest

from tests._json_utils import data_si, field_si, read_output
from tests._plot_utils import shown

pytestmark = [pytest.mark.smoke, pytest.mark.timeout(120)]

PHI_CRITICAL = 0.4  # blackbody50 -phi_critical
# blackbody50 geometry: radius 6371000 m, coresize 0.55.
MANTLE_DEPTH = 2866950.0  # m
N_BASIC = 50  # blackbody50 -n (basic nodes; 49 staggered nodes)


def _front_scalars(doc: dict) -> dict:
    """SI scalars of the melt-fraction rheological front block."""
    front = doc['rheological_front_phi']
    keys = ('mesh_index', 'depth', 'pressure', 'temperature', 'phi_global')
    return {k: float(field_si(front[k])[0]) for k in keys}


@pytest.mark.physics_invariant
@pytest.mark.reference_pinned
def test_front_location_is_consistent_with_melt_fraction_profile(
    blackbody_solidifying, validation_plot
):
    """The reported front sits where phi_s crosses phi_critical.

    Anchor: analytical self-consistency with the melt-fraction profile
    in the same output document. The detector scans the staggered melt
    fraction downward from below the surface and stops at the first
    node with phi_s < phi_critical (0.4); depth and pressure are then
    read off the basic-node arrays at that index, with depth measured
    from the planetary surface.
    """
    doc = read_output(blackbody_solidifying, 1600)
    phi_s = data_si(doc, 'phi_s')  # dimensionless, surface first
    radius_b = data_si(doc, 'radius_b')  # m, surface first
    pressure_b = data_si(doc, 'pressure_b')  # Pa, surface first
    front = _front_scalars(doc)

    # Recompute the crossing: first staggered node below phi_critical,
    # scanning from node 1 because the detector skips the surface node.
    crossing = len(phi_s)
    for i in range(1, len(phi_s)):
        if phi_s[i] < PHI_CRITICAL:
            crossing = i
            break
    mesh_index = int(front['mesh_index'])
    assert front['mesh_index'] == pytest.approx(mesh_index, abs=1e-9)
    # +-1 node: a discrete-crossing re-derivation may land on the
    # first-below or the last-above node depending on convention.
    assert abs(mesh_index - crossing) <= 1

    # Depth is the planetary surface radius minus the basic-node radius
    # at the front index; radius_b[0] equals the configured planetary
    # radius, so the relation holds to machine precision (rel=1e-6
    # leaves headroom for the scaling round trip only).
    assert front['depth'] == pytest.approx(radius_b[0] - radius_b[mesh_index], rel=1e-6)
    assert front['pressure'] == pytest.approx(pressure_b[mesh_index], rel=1e-6)
    # Sign and scale guards: a detached front lies strictly inside the
    # mantle shell and its pressure inside the mantle pressure range.
    assert 0 < front['depth'] < MANTLE_DEPTH
    assert 0 < front['pressure'] < pressure_b.max()

    def figure():
        import matplotlib.pyplot as plt

        r_s = shown(data_si(doc, 'radius_s')[[crossing - 1, crossing]] / 1e3)
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.plot([0, 2], r_s, 's', mfc='none', ms=10, label='Staggered nodes')
        ax.plot(
            [1],
            [shown((radius_b[0] - front['depth']) / 1e3)],
            'o',
            zorder=3,
            label='Reported front radius',
        )
        ax.set_xticks(
            [0, 1, 2],
            ['Last node,\n$\\phi \\geq \\phi_c$', 'Front', 'First node,\n$\\phi < \\phi_c$'],
        )
        ax.set_xlim(-0.5, 2.5)
        ax.set_ylabel('Radius [km]')
        ax.legend(fontsize=8)
        fig.tight_layout()
        return fig

    validation_plot(figure, 'rheologicalfront_location')


@pytest.mark.physics_invariant
def test_front_rises_from_the_cmb_as_the_mantle_solidifies(blackbody_solidifying):
    """Bottom-up solidification moves the front toward the surface.

    The blackbody50 mantle crystallises from the core-mantle boundary
    upward, so the front depth is non-increasing in time: it stays
    pinned at the CMB (2866950 m) in the outputs in which even the
    deepest node is above phi_critical, and has risen to 1151308 m by
    1600 years. The global melt fraction decays monotonically from the fully
    molten value of one and stays inside [0, 1]; mesh indices are
    integer-valued node counters within the mesh.
    """
    docs = [read_output(blackbody_solidifying, t) for t in range(0, 1601, 100)]
    fronts = [_front_scalars(doc) for doc in docs]
    depths = np.array([f['depth'] for f in fronts])
    phis = np.array([f['phi_global'] for f in fronts])

    # The front stays at the CMB until the deepest cells solidify, then rises.
    # The detector skips the surface cell.
    below = [np.flatnonzero(data_si(doc, 'phi_s')[1:] < PHI_CRITICAL) + 1 for doc in docs]
    any_below = np.array([cells.size > 0 for cells in below])
    assert any_below[-1] and not any_below[0]
    np.testing.assert_allclose(depths[~any_below], depths[0], rtol=1e-12)
    assert np.all(depths[any_below] < depths[0])
    assert np.all(np.diff(depths) <= 0)
    # Secular cooling: strictly decreasing global melt fraction from
    # the fully molten edge value of one.
    assert phis[0] == pytest.approx(1.0, abs=1e-12)
    assert np.all(np.diff(phis) < 0)
    for phi in phis:
        # abs=1e-12 headroom on the closed upper bound: the mass
        # average of phi_s = 1 everywhere reproduces one to rounding.
        assert 0.0 <= phi <= 1.0 + 1e-12
    # The front is the face above the first cell below phi_critical, or the CMB.
    for doc, front, cells in zip(docs, fronts, below):
        index = cells[0] if cells.size else N_BASIC - 1
        radius_b = data_si(doc, 'radius_b')  # m
        assert front['mesh_index'] == index
        assert front['depth'] == pytest.approx(radius_b[0] - radius_b[index], rel=1e-9)


@pytest.mark.physics_invariant
def test_the_front_of_a_solid_mantle_is_below_the_surface_cell(run_spider):
    """The detector skips the surface cell, so a mantle that starts solid has its front one
    cell below the surface."""
    outdir = run_spider(
        overrides=('-ic_adiabat_entropy', 1200, '-nstepsmacro', 0), name='solid_start'
    )
    doc = read_output(outdir, 0)
    front, radius_b = _front_scalars(doc), data_si(doc, 'radius_b')
    assert np.all(data_si(doc, 'phi_s') < PHI_CRITICAL)
    assert front['mesh_index'] == 1
    assert front['depth'] == pytest.approx(radius_b[0] - radius_b[1], rel=1e-9)


@pytest.mark.physics_invariant
def test_unformed_front_reports_the_cmb_at_the_fully_molten_start(blackbody_full):
    """With no phi crossing the detector reports the CMB node.

    Limit-input contract: at t = 0 every staggered node is fully molten
    (phi_s = 1 everywhere), no node sits below phi_critical, and the
    detector returns the staggered node count (49), which is also the
    CMB basic-node index. Depth and pressure therefore land on the CMB:
    the full mantle depth and the maximum mantle pressure.
    """
    doc = read_output(blackbody_full, 0)
    phi_s = data_si(doc, 'phi_s')
    pressure_b = data_si(doc, 'pressure_b')
    front = _front_scalars(doc)

    # Precondition: the fully molten initial condition admits no
    # crossing, phi_s pinned at the upper boundary of [0, 1].
    assert np.all(phi_s >= PHI_CRITICAL)
    assert phi_s.min() == pytest.approx(1.0, abs=1e-12)
    # Un-formed-front convention: mesh_index = 49 = number of staggered
    # nodes = CMB basic-node index for the 50-node mesh.
    assert front['mesh_index'] == pytest.approx(N_BASIC - 1, abs=1e-9)
    # rel=1e-9: the CMB radius is a configuration constant, so only
    # scaling round-trip error separates depth from the mantle depth.
    assert front['depth'] == pytest.approx(MANTLE_DEPTH, rel=1e-9)
    assert front['pressure'] == pytest.approx(pressure_b.max(), rel=1e-9)
