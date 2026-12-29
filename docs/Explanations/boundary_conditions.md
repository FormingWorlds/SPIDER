---
tags:
  - boundary conditions
  - surface flux
  - core-mantle boundary
---

# Boundary conditions

The surface boundary sets the heat transfer between the mantle and the atmosphere.
The boundary at the base of the mantle sets how the core cools.

Together these boundaries control the rate at which the interior loses heat.
The [model notes](https://github.com/FormingWorlds/SPIDER/tree/main/notes/) give the derivations.

## Surface entropy for a prescribed flux

How does SPIDER get the surface temperature when the atmosphere supplies a heat flux?

**Short answer.** With `-SURFACE_BC 4`, SPIDER limits the surface entropy to the entropy of the top cell.
The limit leaves the stored gradient and the prescribed flux unchanged.
The equation of state gives the temperature at surface pressure before any [thin boundary layer correction](#ultra-thin-thermal-boundary-layer-parameterisation).

The surface lies half a cell above the top cell centre.
Let $h$ be the cell width in the mesh coordinate $\xi$ (m), which increases outwards.
SPIDER stores the surface gradient $G = \partial S/\partial \xi$ (J/kg/K/m).
A straight line from the centre to the surface changes the specific entropy by $D=hG/2$ (J/kg/K).
With top cell entropy $S_c$, the surface entropy $S_0$ (J/kg/K) is

$$S_0 = S_c + \min(D,0).$$

### A molten cell above solid rock

On a uniform grid, take a molten top cell at 2600 J/kg/K and a solid cell below at 1100 J/kg/K.
Suppose the stored gradient $G$ equals the slope between the two centres.
Then $D=(2600-1100)/2=750$ J/kg/K.
SPIDER evolves $G$ at the rate of the gradient at the next node, so a restart can carry a different slope.
The lower cell could then cool and raise the surface temperature even if the top cell stayed at the same entropy.
SPIDER uses 2600 J/kg/K at the surface.

### Limits of the approximation

This rule treats the upper half of the cell as mixed where $D>0$, for either sign of the heat flux.
It is an assumption about the unresolved profile.
With the default mixing length law, a positive surface entropy gradient gives zero local thermal eddy diffusivity.
A positive `-eddy_diffusivity_thermal` scales this value.
A negative input sets a constant diffusivity equal to its magnitude in m²/s, independent of the gradient.
The reported convective flux at the surface uses the diffusivity of the next node and can still be nonzero.
With a directly prescribed flux, the sum of the reported components can differ from the prescribed total.

- At $D>0$, the surface entropy changes at the rate of the top cell.
- At $D<0$ on a fixed mesh, its rate also includes $h/2$ times the rate of change of $G$.
- At $D=0$ the surface entropy is continuous. Its slope with respect to $G$ changes from $h/2$ to zero.
- A nonfinite linear estimate stops the calculation.

With inward heat, a real conductive profile can rise towards the surface, so the estimate can be too cold.
At a fixed positive gradient, halving the cell width halves the omitted entropy change.
With inward heat the gradient can steepen enough for the difference to grow on a finer grid.

**Where this is checked.** [The last molten cell](../Validation/bc.md#the-last-molten-cell), [the gradient](../Validation/bc.md#the-surface-gradient) and [the two grids](../Validation/bc.md#cell-width-and-heat-balance).

## Surface radiative-interior flux balance

### Algebraic approach (preferred, implemented)

From energy balance, we balance the interior and geothermal heat flux at the surface:

$$J_{rad} = \epsilon \sigma (T_0^4 - T_{eqm}^4) = J_{tot} = J_{conv} + J_{cond}$$

where $T_0$ is surface temperature determined from surface entropy $S_0$.

The surface energy balance becomes:

$$\epsilon \sigma (T_0^4 - T_{eqm}^4) = -\rho_1 \kappa_{h1} T_0 \left. \left( \frac{\partial S}{\partial r} \right|_0 \right)$$

At each time step, we construct the entropy profile using the current solution and solve iteratively to determine the surface entropy gradient and surface entropy satisfying this boundary condition. This approach allows $J_{rad}$ to be imposed through any arbitrary relation since we do not require derivatives.

### Ultra-thin thermal boundary layer parameterisation

The thermal boundary layer at a magma ocean surface is expected to be very thin with large temperature drops. High resolution mesh is impractical for 2-D models. Therefore, we parameterise the temperature drop across the ultra-thin boundary layer.

From mixing length theory, heat flux is:

$$J_q = \rho c_p \kappa_{\rm h} \left[ \frac{\partial T}{\partial z}-\left( \frac{\partial T}{\partial z} \right)_s \right] + \rho c_p \kappa \frac{\partial T}{\partial z}$$

The viscous case follows Abe (1993)[^cite-abe1993].

$$\kappa_h = \frac{\alpha g l^4}{18 \nu} \left[ \frac{\partial T}{\partial z}-\left( \frac{\partial T}{\partial z} \right)_s \right]$$

We can rearrange to solve for $\partial T / \partial z$ with a root-finding algorithm:

$$\frac{J_q}{\rho c_p} - \kappa \frac{\partial T}{\partial z} - \kappa_h \left[ \frac{\partial T}{\partial z} - \left( \frac{\partial T}{\partial z} \right)_s \right] = 0$$

Integrating from a surface temperature downward gives the temperature profile. Plotting $\Delta T$ (temperature drop) versus $F_{\rm top}$ (surface heat flux) in log-log space yields a straight line:

$$\log(\Delta T) = A \log( F_{\rm top} ) + B$$

with $A \approx 3/4$. This gives:

$$\Delta T = c T_s^3$$

with constant $c=8.05154344{\rm E-08}$, providing a temperature drop estimate as a function of surface temperature.

### Lid formation

In 1-D, a high viscosity lid can form at the surface with thickness comparable to smallest mesh spacing. Since surface temperature falls through mixed phase region before interior regions, a thin impermeable lid develops that insulates the magma ocean. This behavior is unphysical and computationally expensive.

**Solution**: Use a constant mixing length (rather than distance-to-boundary definition) to allow more transport near surface, mitigating thin viscous lid formation.

### Foundering upper boundary layer

As magma ocean cools through the mixed phase, the rheological transition creates an insulating blanket at the surface. This introduces unphysical oscillations in total heat content as the stiff upper boundary layer alternately locks up, releases, and locks up again.

Standard mixing length theory successfully captures continuous foundering of cool material at the upper boundary. However, it fails for a solidified crust where phase contrast and rheological difference with underlying mantle create coherent structures that persist and remelt at depth.

## Core-mantle boundary

### Universal boundary condition

The core energy balance is:

$$\frac{dQ_c}{dt} = m_c c_c \frac{dT_{core}}{dt} = -A_{cmb} J_{cmb} + E_{in}$$

where $E_{in}$ is heat flux from core (including internal heating):

$$E_{in} = H_c m_c = J_{in} A_{cmb}$$

The time update for entropy gradient at CMB:

$$\frac{\Delta r}{2} \frac{d}{dt} \left( \left. \frac{dS}{dr} \right |_{cmb} \right) = (-E_{cmb}+E_{in}) \left( \frac{c_{cmb}}{c_c} \right) \left( \frac{1}{m_c \hat{T}_{core} T_{cmb}} \right) - \frac{dS_{-1}}{dt}$$

This enables three boundary conditions via choice of $E_{in}$:

1. **$E_{in}=0$**: CMB cools entirely by flux removed by magma ocean
2. **$E_{in}=\text{constant}$**: Constant heat flux from core buffers CMB cooling
3. **$E_{in}=E_{cmb}$**: Isothermal boundary condition (flux from core balances ocean cooling)

[^cite-abe1993]: Y. Abe, *[Thermal Evolution and Chemical Differentiation of the Terrestrial Magma Ocean](https://doi.org/10.1029/GM074p0041)*, Evolution of the Earth and Planets, Geophysical Monograph Series, 74, 41-54, 1993. [SciX](https://scixplorer.org/abs/1993GMS....74...41A/abstract).
