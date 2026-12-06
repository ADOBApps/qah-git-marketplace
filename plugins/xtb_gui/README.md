# xTB GUI

Run, monitor and analyse **xTB** calculations inside Quantum Analysis Helper.
The plugin bundles xTB 6.7.1 and exposes the full command-line surface, so no
separate installation or Binary Injector is needed.

## What it does

* **Run** — GFN0/1/2-xTB, GFN-FF, PTB and the tblite backend; charge, unpaired
  electrons, spin polarisation, SCF accuracy, electronic temperature.
* **Tasks** — single point, geometry optimisation (crude to extreme), Hessian,
  optimise+Hessian, biased Hessian, molecular dynamics (NVT/NVE), MD on an
  optimised geometry, meta-dynamics, meta-opt, path search, mode following,
  gradient.
* **Solvation** — ALPB, GBSA, ddCOSMO, TM-COSMO, CPCM-X, with the Gsolv
  reference state.
* **Properties** — Mulliken population, Wiberg bond orders, Molden, dipole,
  polarisability, ESP, STM, Raman, localised orbitals, FOD, CEH charges,
  `xtbout.json`, and the GFN1-only VIP/VEA/Fukui/electrophilicity analyses.
* **Run control** — OMP threads, `--parallel`, namespace, xcontrol input,
  restart/copy switches, verbosity, `--ceasefiles`, `--strict`, `--define`,
  plus a free-form extra-flags field that is actually passed to the process.
* **Results** — 3D structure, charges and bond orders, energy analysis,
  **real molecular-orbital levels parsed from the output** (no synthetic
  diagrams), raw output/log.

## Install

* From the QAH marketplace: *Plugins → Marketplace → xTB GUI → Install*.
* From a zip: *Plugins → Import Plugin…* and select `xtb_gui-<version>.qplugin.zip`.

Requirements: `numpy`, `matplotlib`; `ase` is used when available (the parser
falls back without it). All are part of the QAH bundle.

## Notes

* The bundled binary is **xTB 6.7.1** (Linux and Windows builds ship in the
  package). If the platform binary is missing, the plugin falls back to `xtb`
  on `PATH`.
* The orbital diagram needs the population analysis (`--pop`); without it the
  tab says so explicitly instead of drawing invented levels.
* Runs write `xtb.out` (captured stdout) plus xTB's own files in the chosen
  output directory.

## Development

```
python3 -m unittest discover -s tests -v
```

Layout: `widgets/` (Qt), `utils/xtb_options.py` (the only place that spells
flags), `utils/xtb_worker.py` (one process, cancel-safe), `utils/xtb_parser.py`
(output → dataclasses).

License: see `LICENSE.md`. Author: Acxel Orozco.
