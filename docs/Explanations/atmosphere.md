---
tags:
  - volatiles
  - outgassing
  - atmospheric escape
---

# SPIDER: model overview

Here you can find a detailed overview of the SPIDER formulation.

!!! note 
    This model overview is taken from the [notes](https://github.com/FormingWorlds/SPIDER/tree/main/notes/) and contains an extended description of the equations and derivations related to the SPIDER code. It is still **work in progress.** 

## Volatile Mass Balance

The mass balance of a given volatile in the interior (Lebrun et al. (2013)[^cite-lebrun2013]) is:

$$X_v^s M^s + X_v^l M^l + X_v^g M^g + m_v^e + m_v^o + m_v^r = X_v^{\rm init} M^m$$

where $X_v$ is the mass fraction of the volatile $v$, $m_v$ its mass (kg), and $M$ the mass of a reservoir (kg). The superscripts $s$, $l$, $g$, $e$, $o$, $r$ denote solid, liquid (melt), gas, escaped, ocean, and reaction. $M^m$ is the mass of the mantle, and $X_v^{\rm init}$ is the total initial mass of the volatile divided by $M^m$. Below, $X_v$ without a superscript is the mass fraction in the melt. **Only solid, liquid, and atmosphere are physical reservoirs.**

The partition coefficient relates volatile concentrations:

$$k_v = \frac{X_v^s}{X_v}$$

### Atmospheric mass

The total atmospheric mass of $q$ species composes as:

$$m_t^g = \frac{4 \pi R_p^2}{g} P_s$$

where $R_p$ is planetary radius and $P_s$ is surface pressure.

The mass of a given volatile species is:

$$m_v^g = 4 \pi R_p^2 \left( \frac{\mu_v^g}{\bar{\mu}} \right) \frac{p_v}{g}$$

Partial pressure follows a modified (power-law) Henry's law:

$$p_v ( X_v ) = \left( \frac{X_v}{\alpha_v} \right)^{\beta_v}$$

In SPIDER we use scaled mass (omitting the $4 \pi$ factor). For the initial condition, the solid, dissolved and atmospheric masses and the reaction mass add up to the initial inventory:

$$X_v (k_v M^s + M^l) + \frac{R_p^2}{g} \left( \frac{\mu_v^g}{\bar{\mu}} \right) p_v + m_v^r = X_v^{\rm init} M^m$$

The reaction mass $m_v^r$ has a sign: it is positive for a species that the reactions consume and negative for one that they produce, so the sum gives the inventory before the reactions. SPIDER has no separate ocean reservoir, and nothing has escaped at the start. "Ocean" in an option name or in the output is a unit for an inventory.

With `-IC_ATMOSPHERE 1` (initial total abundance), SPIDER solves these equations for the partial pressures $p_v$ and the reaction masses together. The solubility law then gives the dissolved mass fraction $X_v$ at each pressure, and $k_v$ gives the fraction in the solid.

## Non-dimensionalisation

### Mass

Masses are non-dimensionalised as:

$$M = \rho_0 R_0^3 \hat{M}$$

### Volatile Concentration

Volatile concentration is expressed as scaled mass fraction:

$$X_v = V_0 \hat{X}_v$$

where $V_0=10^{-6}$ gives parts-per-million (ppm), $V_0=10^{-2}$ gives weight percent (wt%), and $V_0=1$ gives mass fraction.

### Power Law Solubility

Non-dimensional partial pressure:

$$\hat{p}_v ( \hat{X}_v ) = \left( \frac{\hat{X}_v}{\hat{\alpha}_v} \right)^{\beta_v}$$

where:

$$\hat{\alpha}_v = \frac{\alpha_v^{{\rm ppm/Pa}^{1/\beta_v}}}{10^6} \frac{P_0^\frac{1}{\beta_v}}{V_0}$$

## Solubility laws

`-<v>_SOLUBILITY` selects the law of the volatile `<v>`:

- `1` (default): the modified Henry's law above, with $\alpha_v$ from `-<v>_henry` in ppm/Pa$^{1/\beta_v}$ and $\beta_v$ from `-<v>_henry_pow`.
- `3`: CO$_2$ in basalt, after Dixon et al. (1995)[^cite-dixon1995]. It uses the surface temperature and takes no coefficient.

SPIDER refuses every other value.

For H$_2$O, `tests/opts/reaction.opts` uses the modified Henry's law with $\beta_v = 2$ and 1.689 ppm/Pa$^{1/2}$, which is 534 ppm/bar$^{1/2}$.

### Water solubility with dissolved H$_2$

The notes also contain a relation with a second term for dissolved H$_2$. SPIDER does not implement this second term:

$$X_v = A{f_{H_2O}}^\frac{1}{2}+B G f_{H_2O}$$

Here $f_{H_2O}$ is the fugacity of H$_2$O in bar, $A=534$ ppm/bar$^{0.5}$ and $B=723$ ppm per bar of H$_2$. $G = f_{H_2}/f_{H_2O}$ follows from the oxygen fugacity and the equilibrium constant of the water reaction (Schaefer & Fegley (2017)[^cite-schaefer2017]).

## Initial Volatile Concentration

With `-IC_ATMOSPHERE 1` we prescribe the total volatile concentration and solve the mass balance to obtain initial partial pressures that are consistent with chemical equilibrium. The other modes are on the [options page](../Reference/options.md#per-volatile-and-per-reaction-chemistry).

## Chemical Reactions

Reactions transfer mass between volatile species. For example:

$$[\rm{H}_2O]\leftrightarrow \frac{1}{2} [\rm{O}_2] + [\rm{H}_2]$$

with equilibrium constant:

$$K=\frac{p_{\rm H_2} f_{\rm O_2}^{1/2}}{p_{\rm H_2\rm O}}$$

Mass is conserved through stoichiometry:

$$m_{H_2O} = m_{O2} + m_{H_2}$$

## Atmospheric Escape

### Jeans escape

$$\frac{d m_v^e}{dt} = \left( \frac{d m_{\rm v}^{\rm g}}{dt} \right) \mathcal{R} (1 + \lambda_s) \exp(-\lambda_s) + \frac{\Phi}{4 \pi}$$

where Jeans parameter:

$$\lambda_s = \frac{g R_p \mu_{\rm v}}{k_b T_s N_A}$$

### Zahnle escape model

For H$_2$, Zahnle et al. (2019)[^cite-zahnle2019]:

$$\phi_{H_2} \approx \Gamma \frac{(1 \times 10^{12}) f_{H_2} S}{\sqrt{1+0.006S^2}}$$

where $S$ is non-dimensional and $\Gamma$ is a scaling constant.

## Grey atmosphere model

### Optical depth

$$\tau^\ast = \frac{3 \kappa^\prime p(\tau^\ast)}{2g}$$

### Effective emissivity

Optical depths for each volatile are combined:

$$\epsilon = \frac{2}{\sum_j \tau_j^\ast +2}$$

### Atmosphere temperature structure

Temperature as a function of optical depth (Abe & Matsui (1985)[^cite-abe1985]):

$$T(\tau^\ast) = \left( T_0^4 \frac{(\tau^\ast+1)}{2} +T_\infty^4 \right)^\frac{1}{4}$$

where:

$$T_0 = \left( \frac{F_{atm}}{\sigma} \right)^\frac{1}{4}$$

### Stellar flux

$$F_{sun} = \sigma T_{eqm}^4 = (1-\alpha) \frac{F_0^\prime}{D^2}$$

where $\alpha$ is bolometric albedo, $F_0'$ is averaged solar constant, and $D$ is planet-star distance.

[^cite-lebrun2013]: T. Lebrun, H. Massol, E. Chassefière, A. Davaille, E. Marcq, P. Sarda, F. Leblanc, G. Brandeis, *[Thermal evolution of an early magma ocean in interaction with the atmosphere](https://doi.org/10.1002/jgre.20068)*, Journal of Geophysical Research: Planets, 118, 1155-1176, 2013. [SciX](https://scixplorer.org/abs/2013JGRE..118.1155L/abstract).
[^cite-schaefer2017]: L. Schaefer, B. Fegley Jr., *[Redox States of Initial Atmospheres Outgassed on Rocky Planets and Planetesimals](https://doi.org/10.3847/1538-4357/aa784f)*, The Astrophysical Journal, 843, 120, 2017. [SciX](https://scixplorer.org/abs/2017ApJ...843..120S/abstract).
[^cite-zahnle2019]: K. J. Zahnle, M. Gacesa, D. C. Catling, *[Strange messenger: A new history of hydrogen on Earth, as told by Xenon](https://doi.org/10.1016/j.gca.2018.09.017)*, Geochimica et Cosmochimica Acta, 244, 56-85, 2019. [SciX](https://scixplorer.org/abs/2019GeCoA.244...56Z/abstract).
[^cite-abe1985]: Y. Abe, T. Matsui, *[The formation of an impact-generated H$_2$O atmosphere and its implications for the early thermal history of the Earth](https://doi.org/10.1029/jb090is02p0c545)*, Journal of Geophysical Research: Solid Earth, 90, C545-C559, 1985. [SciX](https://scixplorer.org/abs/1985JGR....90C.545A/abstract).
[^cite-dixon1995]: J. E. Dixon, E. M. Stolper, J. R. Holloway, *[An experimental study of water and carbon dioxide solubilities in mid-ocean ridge basaltic liquids. Part I: Calibration and solubility models](https://doi.org/10.1093/oxfordjournals.petrology.a037267)*, Journal of Petrology, 36, 1607-1631, 1995. [SciX](https://scixplorer.org/abs/1995JPet...36.1607D/abstract).
