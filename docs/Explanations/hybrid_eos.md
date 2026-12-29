---
tags:
  - equation of state
  - EOS
  - thermodynamic consistency
---

# SPIDER: model overview

Here you can find a detailed overview of the SPIDER formulation.

!!! note 
    This model overview is taken from the [notes](https://github.com/FormingWorlds/SPIDER/tree/main/notes/) and contains an extended description of the equations and derivations related to the SPIDER code. It is still **work in progress.** 

## Hybrid equation of state from multiple data sources

We construct a pseudo self-consistent thermodynamic model using data from different sources. Typically data is expressed as functions of pressure $P$ only: $\rho(P)$, $\alpha(P)$, $c_p(P)$ for solid and melt phases, with constant $k$ and $\eta$. We also require liquidus and solidus curves and reference entropy of fusion $\Delta S_{\rm fus}$.

## General outline of approach

### Reference liquid adiabat

At reference pressure $P_0$, determine the liquidus temperature. Compute a reference liquid adiabat by integrating:

$$\left( \frac{dT}{dP} \right)_S = \frac{\alpha T}{c_p \rho}$$

where $S=S_0$ by definition. This is our reference liquid adiabat.

### Liquidus to entropy space

Map the liquidus from temperature to entropy space by measuring departure from the reference adiabat:

$$dS = \left( \frac{c_P}{T} \right) dT$$

$$\Delta S = \int_{T_1}^{T_{2}} \frac{c_P}{T} dT$$

where $T_1$ is temperature along reference adiabat and $T_2$ is liquidus temperature.

### Solidus curve

Repeat above steps for the solidus to obtain a solidus curve as entropy perturbation from a solid reference adiabat.

### Entropy of fusion

The entropy difference between liquidus and solidus is constrained by entropy of melting. For MgSiO3, entropy of melting is constant to within ~3% across Earth's mantle pressure range (Stixrude et al. (2009)[^cite-stixrude2009]).

Approaches:

1. Modeler prescribes $\Delta S_{\rm fus}$ directly at $P_0$
2. Modeler provides enthalpy $\Delta h$ at $P_0$: $\Delta S_{\rm fus} = \Delta h / T_0$
3. Integrate heat capacity in mixed phase region (complex, requires feedback from $\Delta S_{\rm fus}$)

### Mixed phase properties

Pin the entropy difference between liquidus and solidus at the reference pressure and assume that it is nearly constant with pressure. The entropy $S$ then gives the melt fraction $\phi = (S-S_s)/\Delta S_{\rm fus}$, where $\Delta S_{\rm fus} = S_l - S_s$. The subscripts $s$ and $l$ mark values on the solidus and on the liquidus at the same pressure. `eos_composite.c` computes the mixture for $0 \leq \phi \leq 1$ as:

$$T = (1-\phi) \, T_s + \phi \, T_l$$

$$\rho = \frac{1}{(1-\phi)/\rho_s + \phi/\rho_l}$$

$$C_P = \frac{S_l - S_s}{T_l - T_s} \, \frac{T_s + T_l}{2}$$

$$\alpha = \frac{\rho_s - \rho_l}{\rho \, (T_l - T_s)}$$

$$\left( \frac{dT}{dP} \right)_S = \frac{\alpha T}{C_P \rho}$$

$C_P$ is in J/(kg K) and $\alpha$ in 1/K. Both come from the change across the melting interval, not from the heat capacity or the expansivity of the two phases. The expression for $\alpha$ is the one that SPIDER evaluates. The exact $-(\partial \ln \rho / \partial T)_P$ of this mixture has $\rho/(\rho_s \rho_l)$ in place of $1/\rho$. It is larger than the SPIDER value by the factor $\rho_s/\rho_l$ at the solidus and smaller by the same factor at the liquidus. With the tables in `lookup_data/1TPa-dK09-elec-free`, this factor is 1.53 at 0 GPa, 1.17 at 20 GPa and 1.03 at 135 GPa. These are the values before smoothing: `-matprop_smooth_width` (in units of melt fraction, default 0) blends them with the values of the pure phase near the solidus and the liquidus.

### Thermodynamic consistency

**Important issue**: Liquidus and solidus computed independently may not maintain constant entropy of fusion across pressure ranges. Liquidus can drop below solidus, which is nonsensical.

To enforce thermodynamic consistency, we must "tweak something":

1. **Adjust material properties** to get reasonable entropy of fusion while keeping liquidus/solidus fixed in temperature space
2. **Adjust melting curves** in entropy space while keeping material properties fixed, accepting mismatch to original temperature curves
3. **Combine both approaches** with systematic inversion

**Recommendation**: Request user specify only one melting curve bound (liquidus OR solidus) plus entropy of melting and temperature change at reference pressure. Calculate the other curve fully self-consistently.

### Temperature from entropy

For final use, our code requires temperature as function of entropy:

$$T(P) = T_{\rm ad}(P) \exp{ \left( \frac{\Delta S(P)}{c_P(P)} \right) }$$

where $T_{\rm ad}$ is reference adiabat temperature and $\Delta S$ is entropy perturbation from adiabat.

[^cite-stixrude2009]: L. Stixrude, N. de Koker, N. Sun, M. Mookherjee, B. B. Karki, *[Thermodynamics of silicate liquids in the deep Earth](https://doi.org/10.1016/j.epsl.2008.12.006)*, Earth and Planetary Science Letters, 278, 226-232, 2009. [SciX](https://scixplorer.org/abs/2009E%26PSL.278..226S/abstract).
