# Tutorial: first SPIDER run

This page walks you through a minimal SPIDER run, from compile to quick visualization.

!!! info "Prerequisites"
    - You have installed PETSc and SPIDER by going through the [installation guide](../How-to/installation.md). 
    - You have a working C compiler. 
    - Preferably: you are in a Conda environment with python version 3.12.

## 1. Run a known example

Use one of the provided options files:

```bash
./spider -options_file tests/opts/blackbody50.opts
```

This writes model output to the default output directory (typically `output/`).

!!! info "Runtime" 
    A first run on a laptop/workstation typically finishes in seconds to a few minutes, depending on CPU and PETSc settings.

To quickly verify output structure:

```bash
ls output
```
You should see text files with radial profiles and time-series data.

Expected signs of success:

- `output` exists and is non-empty.
- Multiple text files are produced (for example, interior profile and time-series outputs).
- No PETSc crash/solver error is printed to terminal.

## 2. Make a quick plot

```bash
python py/plot_spider_lite.py -h
python py/plot_spider_lite.py -d output
```

The plotting script generates a basic figure of interior profiles from your run output inside the directory `plots/`. 

## Check a prescribed flux

Run this example from the SPIDER directory with a positive outward entropy gradient and an inward heat flux.
Use a fresh output directory to keep the result separate from the first example.

```bash
out=$(mktemp -d)
./spider -options_file tests/opts/blackbody50.opts -outputDirectory "$out" \
    -nstepsmacro 0 -n 40 -SURFACE_BC 4 -surface_bc_value -1000 -ic_dsdr 1e-5
python - "$out/0.json" <<'PYTHON'
import json
import sys

with open(sys.argv[1]) as stream:
    data = json.load(stream)["data"]

def first(key):
    """Read the first value in SI units."""
    field = data[key]
    return float(field["values"][0]) * float(field["scaling"])

assert first("dSdxi_b") > 0
assert first("S_b") == first("S_s")
print(f"Surface entropy {first('S_b'):.1f} J/kg/K")
print(f"Outward flux {first('Jtot_b'):.1f} W/m²")
PYTHON
```

The initial surface entropy is 2600.0 J/kg/K and the outward flux is -1000.0 W/m².
The positive gradient remains in the output.
The [surface rule](../Explanations/boundary_conditions.md#surface-entropy-for-a-prescribed-flux) affects the entropy at the surface, while the prescribed flux sets the heat transfer.
See the [grid comparison](../Validation/bc.md#cell-width-and-heat-balance).

## 3. Next steps

- Try a different options file in `tests/opts/`.
- Compare your run output against files in `tests/expected_output/`.

## Common first-run issues

- `PETSC_DIR` or `PETSC_ARCH` not set:
  Re-export them in your shell and rebuild.
- `./spider` not found:
  Build failed or you are not in the project root.
- Plot script fails:
  Install Python dependencies from `py/requirements.txt`.