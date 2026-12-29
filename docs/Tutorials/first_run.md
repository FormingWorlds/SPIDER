# Tutorial: first SPIDER run

Run a short SPIDER example and plot the result. A second run shows how a prescribed heat flux affects the surface.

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
Look for JSON files such as `0.json` and `100.json`.
Each file gives the interior profiles at the time in its name, in years.
Check the terminal for solver errors before you use the output.

## 2. Make a quick plot

```bash
python py/plot_spider_lite.py -h
python py/plot_spider_lite.py -d output
```

The plotting script generates a basic figure of interior profiles from your run output inside the directory `plots/`. 

## 3. Check a prescribed flux { #check-a-prescribed-flux }

Check that the surface can have the same entropy as the top cell even with a positive gradient.
Run the command from the SPIDER directory.
The option `-ic_dsdr 1e-5` sets the initial outward entropy gradient to $10^{-5}$ J/kg/K/m.
The negative flux supplies heat to the mantle.
With `-nstepsmacro 0`, SPIDER writes the initial state and stops.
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
assert abs(first('Jtot_b') + 1000) < 1e-7
print(f"Outward flux {first('Jtot_b'):.1f} W/m²")
PYTHON
```

The initial surface entropy is 2600.0 J/kg/K and the outward flux is -1000.0 W/m².
The positive gradient remains in the output.
The [surface rule](../Explanations/boundary_conditions.md#surface-entropy-for-a-prescribed-flux) affects the entropy at the surface, while the prescribed flux sets the heat transfer.
See the [grid comparison](../Validation/bc.md#cell-width-and-heat-balance).

## 4. Next steps

- Try a different options file in `tests/opts/`.
- Compare your run output against files in `tests/expected_output/`.

## Common first-run issues

- `PETSC_DIR` or `PETSC_ARCH` not set:
  Re-export them in your shell and rebuild.
- `./spider` not found:
  Build failed or you are not in the project root.
- Plot script fails:
  Install Python dependencies from `py/requirements.txt`.