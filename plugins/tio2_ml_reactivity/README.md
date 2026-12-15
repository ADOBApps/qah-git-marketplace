# TiO2 Raman / Reactivity Workbench

A QAH plugin that connects **ADOBMD**, **Wannier90**, **Raman analysis**,
**machine learning** and **ONNX inference** for TiO2 surface work.

This is the workbench layer of the proposal; ADOBMD remains the dynamics
engine and is not modified.

## Quantum ESPRESSO production route

The production DFT exporter is **Quantum ESPRESSO 6.5** on the MX cluster:
`pw.x` SCF/NSCF, then `pw2wannier90.x` writes `.mmn`, `.amn` and `.eig`.
Wannier90 3.1.0 runs from the Spack environment `wannier90-sandybridge`
(`~mpi ~shared`, gcc 4.8.5, target sandybridge). The UPF files come from
`/share/Tools/QE/pseudopot`. CP2K is not used for this production route.

## Neural-network baseline

`nn/` contains a PyTorch MLP that predicts the six independent polarizability
components from the 108-value global descriptor:

```text
108 -> 256 -> 256 -> 128 -> (6 mean, 6 log-variance)
```

The ONNX contract is:

```text
input   features        (batch, 108)
output  polarizability  (batch, 6)   # xx, yy, zz, xy, xz, yz
output  log_variance    (batch, 6)
```

Synthetic smoke test:

```bash
cd ~/QAH/plugin_projects          # Windows: %USERPROFILE%\QAH\plugin_projects
PYTHONPATH=$PWD python3 -m tio2_ml_reactivity.nn.train --data synthetic --epochs 20 \
    --out /tmp/tio2_nn_smoke
```

Real labels use an `.npz` with `X` `(N, 108)` and `Y` `(N, 6)`:

```bash
python3 -m tio2_ml_reactivity.nn.train --data labels.npz \
    --epochs 300 --out runs/nn_v1
```

The synthetic target validates the pipeline only, not the physics.  The model
already loads through the plugin's `OnnxPredictor`.

## Offline analysis modules

The online ADOBMD bridge is an observer (one-way, `needs_forces=0`, frame
detection by call counter), so the scientific path is offline.  These modules
implement it and need only NumPy:

```text
trajectory.py   multi-frame XYZ reader (Lattice=/cell: comments, stride)
queue.py        uncertainty / farthest / hybrid frame selection + manifest.json
provenance.py   model card: SHA-256, descriptor version, contract, domain flags
cv.py           grouped cross-validation (no trajectory leakage), per-group MAE
mf.py           multi-fidelity delta learning, 108 -> 114 input contract
tests/test_extras.py   smoke tests for all five
```

Selection writes the frames that are worth the DFT:

```python
from tio2_ml_reactivity.queue import candidates_from_predictions, select, write_manifest
cands = candidates_from_predictions(frames, predictions, features)
chosen = select(cands, budget=100, method="hybrid")
write_manifest("queue/slab36", chosen, case="slab36_pristine", model_card=card)
```

```text
queue/slab36/manifest.json
queue/slab36/frames/frame_000017.xyz
```

Every reported accuracy must come from `cv.grouped_kfold`, never a random split.
`mf.py` exists because the xTB / PBE0 cluster data already in hand is a
low-fidelity rung; `baseline_mae` is the number the delta model has to beat.

Run the tests:

```bash
cd ~/QAH/plugin_projects          # Windows: %USERPROFILE%\QAH\plugin_projects
PYTHONPATH=$PWD python3 tio2_ml_reactivity/tests/test_extras.py
```


## Command-line interface

```bash
cd ~/QAH/plugins/python_plugins   # Windows: %USERPROFILE%\QAH\plugins\python_plugins
PYTHONPATH=$PWD python3 -m tio2_ml_reactivity.cli info
PYTHONPATH=$PWD python3 -m tio2_ml_reactivity.cli selftest      # 12 checks
PYTHONPATH=$PWD python3 -m tio2_ml_reactivity.cli describe structure.xyz
PYTHONPATH=$PWD python3 -m tio2_ml_reactivity.cli predict  structure.xyz
PYTHONPATH=$PWD python3 -m tio2_ml_reactivity.cli trajectory run.xyz --stride 10
PYTHONPATH=$PWD python3 -m tio2_ml_reactivity.cli queue run.xyz --budget 5 --out queue/
PYTHONPATH=$PWD python3 -m tio2_ml_reactivity.cli card
```

The shipped model is `models/alpha_x_12atom.onnx` (59 frames, ridge, leave-one-out
R^2 0.82, MAE 0.80 e^2 A^2/eV).  It predicts the xx component only; the other five
carry log-variance 12 and are reported as "not modelled".  A structure needs its
cell (XYZ `Lattice=` or CP2K/QE input) - without it the descriptor is non-periodic
and the predication differs by ~5 e^2 A^2/eV.

Formal guide: `documentation/user_guide.pdf` (7 pages); methods manual:
`documentation/technical_methods.pdf` (14 pages).

## Status

Version **1.1.7** — functional skeleton.

Implemented:

- ADOBMD ↔ QAH **TCP JSON-lines bridge** (`BridgeServer`).
- **Wannier90 adapter**: `.win` template generation, seed-file checks,
  `wannier90.x` / `postw90.x` execution, `.wout` parsing.
- **Raman spectra** from a polarizability trajectory, with isotropic/anisotropic
  invariants, optional harmonic correction and Lorentzian broadening.
- **Dataset store**: SQLite metadata + NumPy arrays.
- **Local descriptors**: 54-value atom-centered baseline (species, shells,
  distance moments).
- **ONNX predictor**: CPU inference, model-card support, structure → output.
- **Baseline training**: random forest / MLP via scikit-learn, optional ONNX
  export via `skl2onnx`.
- **PyTorch polarizability MLP** (`nn/`): 108-value descriptor, six tensor
  components + log-variance, Gaussian NLL, ONNX export and ONNX Runtime check.
- QAH tabs: Dashboard, Bridge, Wannier90, Spectra, Dataset, Train / ONNX,
  Predict, Report.

Not implemented yet:

- full QE/xTB job submission and parsing;
- MLWF construction itself (Wannier90 needs the DFT seed files);
- production equivariant NN / MACE training;
- on-the-fly Wannier90 inside ADOBMD (deliberately excluded).

## Installation

Copy this folder to:

- Windows: `%USERPROFILE%\QAH\plugins\python_plugins\tio2_ml_reactivity\`
- Linux: `~/QAH/plugins/python_plugins/tio2_ml_reactivity/`

or import the `.qplugin.zip` through **Plugins → Import** in QAH.

Restart QAH and open **Plugins → TiO2 Raman / Reactivity Workbench**.

## Workspace

The plugin resolves `Path.home()` at runtime, so the same code runs on
Linux, macOS and Windows.  By default it writes to:

```text
Linux/macOS: ~/QAH/plugin_files/tio2_ml_reactivity/
Windows:     %USERPROFILE%\QAH\plugin_files\tio2_ml_reactivity\
  dataset/dataset.sqlite        SQLite frame store
  dataset/arrays.npz            frame descriptors / arrays
  model.onnx                    Train / ONNX default output
  wannier/                      Wannier90 default work directory
  dataset.csv, labels.csv, session.json, raman.csv (default export names)
```

## Quick start

### 1. Import a structure

Dataset tab → **Import XYZ** (the legacy CP2K input reader is also available).

### 2. Compute a Raman spectrum

Spectra tab → select a polarizability file (`.npy`, `.npz` or CSV) → set
`dt`, temperature, broadening → **Compute spectrum**.  Click **Demo
trajectory** to load the shipped illustrative file, or run the same complete
spectrum generation headless:

```bash
cd ~/QAH/plugins/python_plugins   # Windows: %USERPROFILE%\QAH\plugins\python_plugins
PYTHONPATH=$PWD python3 -m tio2_ml_reactivity.cli spectrum \
  tio2_ml_reactivity/documentation/demo_polarizability_trajectory.npz \
  --temperature 300 --broadening 10 --out raman_example.csv
```

Polarizability array shapes:

- `(nframes, 3, 3)`, or
- `(nframes, 6)` with order `xx, yy, zz, xy, xz, yz`.

The shipped ONNX model is `models/alpha_x_12atom.onnx` (plus `.json` model card
and `_weights.npz` fallback).  It was trained on 59 finite-field `alpha_xx`
labels (`documentation/alpha_xx_campaign_labels.csv`; LOO MAE 0.80, R^2 0.82);
only `xx` is calibrated.

The shipped spectrum example (`documentation/demo_polarizability_trajectory.npz`)
is now a **real full-tensor trajectory**: 512 frames (dt = 2 fs) from a 300 K
ADOBMD NVT MD run with the Pedone (2006) TiO2 potential, with the full
polarizability tensor evaluated per frame by the GFN2-xTB/PTB numerical
finite-field method.  The tensor is uniformly scaled so its mean alpha_xx
matches the PBE finite-field campaign mean; the normalized Raman line shape is
invariant to that scalar.  The underlying MD inputs and frames are in
`documentation/reference_md_pedone_slab12/`.  GFN2-xTB/PTB is semiempirical
(R = 0.20 against the PBE alpha_xx labels), so this example demonstrates the
complete spectrum pipeline with real calculated data, not quantitative PBE
Raman intensities; replace it with DFT/DFPT full-tensor data for production
science.

Wannier90 is **optional**: `Predict`, `Train / ONNX` and `Spectra` do not use
Wannier90 at all.  The Wannier90 tab is only for users who want Wannier
functions/bands/centres; see `documentation/MODEL_DECISION.md` for the
six-component training decision.

### 3. Wannier90

Wannier90 tab → choose a work directory and structure → set `num_wann`,
`num_bands`, `mp_grid` → **Generate .win**.

Running `wannier90.x` requires the DFT seed files:

```text
<seed>.mmn
<seed>.amn
<seed>.eig
```

The adapter reports missing files instead of pretending to run.

### 4. ADOBMD bridge

Bridge tab → **Start bridge**. The address is shown, e.g.
`127.0.0.1:34567`. Configure the ADOBMD `qah_bridge` plugin with that
host/port.  Its source, builds and tests live in the ADOBMD plugin repository
(`/media/adob/ExtraData/DEV/ADOBMD-Plugins/qah_bridge/`, ABI 3).

Protocol: one JSON object per line.

```json
{"type":"frame","source":"adobmd","frame":12,"step":12000,"time_ps":12.0,
 "natoms":72,"species":["O","Ti"],"positions":[[0,0,0],[1,1,1]],
 "cell":[[7.6128,0,0],[0,10.4289,0],[0,0,25.0531]],
 "energy_eV":-1234.5}
```

The bridge is non-blocking: if QAH is not listening, ADOBMD should continue.

### 5. Train / ONNX

Train / ONNX tab → **Train baseline** (requires labelled frames in the dataset)
→ **Export ONNX** (requires `skl2onnx`) → **Load ONNX**.

Predict tab → select a structure or dataset frame → **Predict**.

## Optional dependencies

| Package | Purpose |
|---|---|
| `scikit-learn` | baseline RF/MLP |
| `skl2onnx` | export sklearn model to ONNX |
| `onnxruntime` | load and run ONNX models |
| PyTorch | external training of the production model |

The UI degrades gracefully when these are missing.

## Scientific notes

- Raman intensity uses \(45\bar\alpha^2 + 7\gamma^2\) invariant weighting.
- The harmonic detailed-balance correction is optional; the default is the
  classical correlation.
- The descriptor is a baseline, not the final model. Replace it with SOAP/ACE or
  an equivariant network without changing the ONNX I/O contract.
- Wannier90 is run on selected frames by QAH; it is never inside the ADOBMD force
  loop.
- ADOBMD's plugin ABI is an energy/force potential interface. It has no observer
  callback, and `adobmd_plugin_forces` is not called by the current force path.
  See `COUPLING_ARCHITECTURE.md`.

## Documentation

- `PROPOSAL_V3_PLAN.md` — revised scientific/technical plan.
- `COUPLING_ARCHITECTURE.md` — ADOBMD ↔ QAH ↔ Wannier90 ↔ ONNX design.
- `documentation/technical_methods.tex` — full methods manual (LaTeX/PDF).

## Tests

```bash
python -m py_compile *.py
python - <<'PY'
from structure_io import read_xyz
from descriptors import describe
s = read_xyz('tests/water.xyz')
print(s.natoms, describe(s).shape)
PY
```
