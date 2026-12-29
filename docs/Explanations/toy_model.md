---
tags:
  - numerical methods
  - finite element
  - well-balanced schemes
---

# SPIDER: model overview

Here you can find a detailed overview of the SPIDER formulation.

!!! note 
    This model overview is taken from the [notes](https://github.com/FormingWorlds/SPIDER/tree/main/notes/) and contains an extended description of the equations and derivations related to the SPIDER code. It is still **work in progress.** 

## Finite element method representation of toy model

### Analytical form

Following Bower et al. (2018)[^cite-bower2018], we write the toy model in weak form. Energy conservation is:

$$- \nabla \cdot \vec{F} = 0$$

Flux is:

$$\vec{F} = - \kappa_h (2 \nabla S - \nabla S_{\rm liq})$$

where $\nabla S_{\rm liq}$ is the gradient of the melting curve (liquidus). The eddy diffusivity for 1-D geometry is:

$$\kappa_h= \begin{cases}
  \frac{1}{64}\sqrt{-\nabla S \cdot \hat{r}} & \text{for } \nabla S \cdot \hat{r}<0 \\
  0 & \text{for } \nabla S \cdot \hat{r} \ge 0
\end{cases}$$

Objective: determine $S$ (or $\nabla S$) for prescribed non-zero $F$.

### Weak form

Write the energy equation with a source term, $- \nabla \cdot \vec{F} = f$ (here $f=0$). Multiply by a test function $v$ and integrate over the domain $\Omega$ with the outward normal $\hat{n}$:

$$\int_\Omega \vec{F} \cdot \nabla v dx = \int_\Omega f v dx + \int_{\partial \Omega} \vec{F} \cdot \hat{n} v ds$$

With the unknown $\tilde{S} = 2 S - S_{\rm liq}$, the flux is $\vec{F} = -\kappa_h \nabla \tilde{S}$, and the weak form becomes:

$$\int_\Omega \left( -\kappa_h \nabla \tilde{S} \right) \cdot \nabla v dx = \int_\Omega f v dx - \int_{\Gamma_N} g v ds$$

where $\Gamma_N$ is the part of the boundary $\partial \Omega$ with the Neumann condition, and $v = 0$ on the rest. The prescribed flux into the domain is $g$:

$$\kappa_h \nabla \tilde{S} \cdot \hat{n} = g$$

Standard form $a(u,v)=L(v)$ with $u = \tilde{S}$:

$$a(u,v) = \int_\Omega -\kappa_h \nabla u \cdot \nabla v dx$$

$$L(v) = \int_\Omega f v dx - \int_{\Gamma_N} g v ds$$

## Variable substitution approach

The convective and mixing fluxes often nearly cancel. Define adjusted variable:

$$S = (1/2)S^{\rm liq} + \bar S + C$$

where $C$ is chosen to shift entropy closer to liquidus. By construction:

$$2S_r - S^{\rm liq}_r = 2\bar S_r$$

Then:

$$F = - 2 \, \kappa_h\!\left(\tfrac{1}{2}S^{\rm liq}_r + \bar S_r\right) \bar S_r$$

where the parenthesis is the argument of $\kappa_h$: the full entropy gradient $S_r$. This eliminates the obvious cancellation. Additionally:

$$\frac{\partial S}{\partial t} = \frac{\partial \bar S}{\partial t}$$

However, this approach requires $\frac{d S_{liq}}{dr} = \frac{d S_{sol}}{dr}$ in the full model, which may be overly restrictive.

## Well-balanced scheme approach

A well-balanced scheme defines an equilibrium state that is exactly recovered to machine precision. Define and solve for equilibrium entropy profile that gives constant heat flux from surface boundary condition:

$$F_{eqm} = F(S_{eqm}(r)) = F_{top}$$

Decompose entropy into equilibrium plus perturbation:

$$S(r,t) = S_{eqm}(r) + \delta S(r,t)$$

By construction, when $\delta S=0$:

$$F(r,t) = F(S_{eqm}(r)) = F_{top}$$

The evolution equation for the toy model (Bower et al. (2018)):

$$\frac{\partial S}{\partial t} = - \frac{\partial F}{\partial r}$$

becomes:

$$\frac{\partial (\delta S)}{\partial t} = - \frac{\partial (\delta F)}{\partial r}$$

where flux perturbation is:

$$\delta F(S(r,t)) = F(S(r,t)) - F(S_{eqm}(r))$$

By construction, $-\partial F(S_{eqm})/\partial r = 0$, simplifying to:

$$\frac{\partial (\delta S)}{\partial t} = -\frac{\partial (\delta F)}{\partial r}$$

### Key features of well-balanced approach

- **Equilibrium state**: Entropy profile giving constant flux is exactly recovered to machine precision when perturbations vanish
- **Flexibility**: Can remesh equilibrium state periodically as surface flux decays with time
- **Nonlinearity retained**: RHS preserves full nonlinear flux form; equilibrium only ensures gradient is zero
- **Recovery**: Total entropy $S$ and flux $F$ trivially recovered by addition

### Comparison: variable substitution vs well-balanced

**Variable substitution**: 

- Simpler conceptually but requires $dS_{liq}/dr = dS_{sol}/dr$ (restrictive)
- Implicitly includes mixing flux always

**Well-balanced scheme**:

- More complex but more flexible
- No restrictive conditions on melting curves
- Emphasis on perturbations may improve numerical stability

[^cite-bower2018]: D. J. Bower, P. Sanan, A. S. Wolf, *[Numerical solution of a non-linear conservation law applicable to the interior dynamics of partially molten planets](https://doi.org/10.1016/j.pepi.2017.11.004)*, Physics of the Earth and Planetary Interiors, 274, 49-62, 2018. [SciX](https://scixplorer.org/abs/2018PEPI..274...49B/abstract).
