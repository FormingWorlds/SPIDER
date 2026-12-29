---
tags:
  - mixing length theory
  - heat transport
  - convection
---

# SPIDER: model overview

Here you can find a detailed overview of the SPIDER formulation.

!!! note 
    This model overview is taken from the [notes](https://github.com/FormingWorlds/SPIDER/tree/main/notes/) and contains an extended description of the equations and derivations related to the SPIDER code. It is still **work in progress.** 

## Mixing length theory

Heat (and mass) transport for both the viscous (solid-state) and inviscid regime is parameterised using **mixing length theory**. The sensible heat flux is expressed as:

$$J_q = -\rho C_p \kappa \frac{\partial T}{\partial r} - \rho C_p \kappa_{\rm h}\Delta (\delta_r T)_S$$

where $\kappa$ is thermal diffusivity (conduction), $\kappa_{\rm h}$ is eddy diffusivity (convection) and $\Delta (\delta_r T)_S$ is the temperature gradient minus the adiabatic gradient. Conduction acts in every regime; it is a separate term and does not limit $\kappa_{\rm h}$.

The eddy diffusivity depends on the superadiabatic buoyancy $G$, which is positive where the entropy decreases outwards:

$$G = -|g| \frac{T}{C_p} \frac{dS}{dr}$$

$G$ is in K/s$^2$. For a thermal expansivity $\alpha > 0$ (1/K), a mixing length $l$ (m) and a kinematic viscosity $\nu$ (m$^2$/s), SPIDER uses the following $\kappa_{\rm h}$ in m$^2$/s:

$$\kappa_{\rm h}= \begin{cases}
  0 & \text{if } G \le 0 \\
  \alpha G l^4/(18 \nu) & \text{if } 0 < G \le G_{\rm crit} \quad \text{(viscous)} \\
  l^2 \sqrt{\alpha G}/4  & \text{if } G > G_{\rm crit} \quad \text{(inviscid)}
\end{cases}
\qquad G_{\rm crit} = \frac{81 \nu^2}{4 \alpha l^4}$$

Both expressions give $\kappa_{\rm h} = 9\nu/8$ at $G_{\rm crit}$, so the eddy diffusivity is continuous there. In this formula, SPIDER uses 0 for a negative $\alpha$, which gives $\kappa_{\rm h} = 0$, and prints one warning per run. A positive `-eddy_diffusivity_thermal` (default 1) multiplies this value. A negative one replaces it by a constant: `-10` sets 10 m$^2$/s.

In either regime, the appropriate diffusivity is:

$$\kappa_{\rm conv} \sim v_{\rm conv} l$$

where $l$ is the convective mixing length.

To remain consistent with the entropy-pressure formulation, we rewrite in terms of entropy gradients:

$$\Delta (\delta_r T)_S = \frac{T}{C_p} \frac{dS}{dr}$$

$$\frac{\partial T}{\partial r} = \frac{T}{C_p} \frac{dS}{dr} + \left( \frac{\partial T}{\partial P}\right)_S \frac{dP}{dr}$$

$$J_q =-k \left[ \frac{T}{C_p} \frac{dS}{dr} + \left( \frac{\partial T}{\partial P}\right)_S \frac{dP}{dr} \right] - \rho \kappa_{\rm h} T \frac{dS}{dr}$$

where $k = \rho C_p \kappa$ is the thermal conductivity.

## Velocity scalings

Convective velocities are given by:

$$v_{\rm vis} = \frac{\alpha |g| l^3}{18\nu}  \Delta(\delta_z T)_S$$

$$v_{\rm invis} = \sqrt{\frac{\alpha |g| l^2}{16}  \Delta(\delta_z T)_S}$$

### Viscous scaling

For the viscous case, we balance the buoyancy force on each fluid parcel against the viscous drag:

$$U = \frac{\alpha g l^3}{18 \nu} \left( \frac{dT}{dz} - \left( \frac{dT}{dz} \right)_{\rm s} \right)$$

### Inviscid scaling

For the inviscid case, kinetic energy of a fluid element is balanced by the work done by the buoyancy force:

$$v(x) = \sqrt{\alpha g x^2 \left( \frac{dT}{dz} - \left( \frac{dT}{dz} \right)_s \right)}$$

The average velocity is:

$$v_{\rm invis} = \sqrt{\frac{\alpha g l^2}{16} \left( \frac{dT}{dz} - \left( \frac{dT}{dz} \right)_s \right)}$$

## Kamata and Wagner profile

According to Kamata (2018)[^cite-kamata2018] and Wagner et al. (2019)[^cite-wagner2019], the classical mixing length profile is not able to reproduce realistic results with deviations up to 60% from 3D simulations. The profile can be characterized by two parameters: depth $a$ and size $b$, for mantle thickness $D$.

### Kamata's results

Kamata (2018) finds that coefficients $a$ and $b$ depend on relative mantle size $f = R_{CMB}/R_{top}$ (about 0.55 for Earth) and viscosity contrast $\gamma = \ln (\eta_{top}/\eta_{bottom})$:

$$a,b = a_2,b_2 f^2 + a_1,b_1f + a_0,b_0$$

### Wagner et al.'s results

Wagner et al. (2019) use a different parametrization in terms of $\alpha$ and $\beta$:

$$\alpha = \left( a_0 - a_1 \log_{10} \Delta\eta - a_2 \log_{10} \text{Ra} \right) \tanh \left( a_3 \log_{10} (\text{Ra}/\text{Ra}_c) \right)$$

$$\beta = b_0 - b_1 \log_{10} \Delta\eta - b_2 \log_{10} \text{Ra}$$

Here $\Delta\eta = \eta_{top}/\eta_{bottom}$ is the viscosity contrast, so $\log_{10} \Delta\eta = \gamma/\ln 10$, Ra is the Rayleigh number and $\text{Ra}_c$ its critical value. The equation for $\beta$ holds for a stagnant lid; mobile and sluggish lids need a longer expression. Their Table 4 gives the coefficients for decimal logarithms.

SPIDER computes neither of these fits. With `-mixing_length 1` (the default), it reads $a$ and $b$ from `-mixing_length_peak_location` and `-mixing_length_peak_amplitude`, as fractions of the thickness $D$ (of each layer, if `-layer_interface_radius` divides the mantle into two). The mixing length is 0 at both boundaries and rises linearly to its peak $b D$ at the depth $a D$. The default of 0.5 for both gives the classical profile, the distance to the nearest boundary. With `-mixing_length 2`, the mixing length is $D/4$ at every depth.

[^cite-kamata2018]: S. Kamata, *[One-Dimensional Convective Thermal Evolution Calculation Using a Modified Mixing Length Theory: Application to Saturnian Icy Satellites](https://doi.org/10.1002/2017je005404)*, Journal of Geophysical Research: Planets, 123, 93-112, 2018. [SciX](https://scixplorer.org/abs/2018JGRE..123...93K/abstract).
[^cite-wagner2019]: F. W. Wagner, A.-C. Plesa, A. B. Rozel, *[Calibrating mixing-length theory for thermal convection in rocky planets](https://doi.org/10.1093/gji/ggy543)*, Geophysical Journal International, 217, 75-89, 2019. [SciX](https://scixplorer.org/abs/2019GeoJI.217...75W/abstract).
