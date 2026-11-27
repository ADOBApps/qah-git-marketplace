# Protonation Lab

Category: **Analysis**

Structure-based pH-dependent protonation and pKa analysis for proteins and
metalloproteins.

## Features

- PDB and mmCIF import.
- Residue templates for Asp, Glu, His, Lys, Cys, Tyr, Arg and chain termini.
- Histidine state selection (HID/HIE/HIP), disulfide detection.
- Metal/ion fixed charges, including Cu in multicopper oxidases.
- Solvent-accessible surface burial.
- Screened Coulomb electrostatics with distance-dependent dielectric and
  Debye-Hückel ionic screening.
- Mean-field pH titration and Monte Carlo protonation microstates.
- Per-site pKa, protonation, state, burial and warnings.
- Net charge, isoelectric point and titration curves.
- Structure viewer with Cα trace or all-heavy-atom display, coloured by
  protonation, apparent pKa, burial or site type, with metal markers.
- 2D projections or a **pure-Qt orthographic 3D view** (drag to rotate,
  right-drag to pan, wheel to zoom, double-click to reset); PNG export.
- **RDKit-enhanced 3D display** (v0.3.0): **Stick** and **Ball and stick**
  styles that draw covalent bonds, with accurate bond perception when RDKit is
  present.
- **Cartoon (helix/sheet/loop) display** (v0.4.0): secondary structure assigned
  by **MDAnalysis DSSP** (bundled with QAH) in a worker thread, with a
  HELIX/SHEET-record fallback. Helices are rose ribbons, sheets amber with
  arrowheads, loops slate tubes. Non-blocking on large proteins; no extra
  dependency and no RDKit needed for cartoon.
- **Experimental QM hints** (v0.5.0; v0.6.0 adds backend selection): electronic
  descriptors (Mulliken charges, HOMO/LUMO, gap, electrophilicity) for small
  model compounds of residue types, shown in a **QM** column and the report.
  Selectable **backends**: `pydft` (verified), `pyscf` (ddPCM solvent + ECP for
  metals), `tbmalt` (DFTB, scaffolded). These are hints for excluded/modified
  residues, **not** validated pKa values; transition metals need PySCF/ECP.
  All backends are pure-Python and installed with Wheel Plugin Manager.
- CSV, JSON and state-mapped PDB export.

## Optional features and injection (Wheel Plugin Manager)

Some features need extra Python packages that are **not bundled** and **not
required**: RDKit (accurate stick bonds) and a QM backend (experimental hints).
The cartoon uses **MDAnalysis**, which is already bundled, so it needs no
injection. Everything runs without these extras.

Install once from the QAH GUI:

1. Open **Plugins → Wheel Plugin Manager → Dependency injection**.
2. Set **Package** and **Target** (`global` recommended, or `protonation_lab` for
   a private set). All are pure-Python wheels:
   - **Stick / Ball and stick**: Package `rdkit`, No deps unchecked.
   - **QM backend `pydft`** (verified): Package `pydft pyqint pylebedev`, check
     **No deps** to reuse QAH's numpy/scipy/numba.
   - **QM backend `pyscf`** (ddPCM solvent, ECP for metals): Package `pyscf`.
   - **QM backend `tbmalt`** (DFTB): Package `tbmalt` (torch and ase are already
     bundled); it also needs DFTB Slater-Koster files (mio/3ob).
3. Click **Inject**, wait for “Dependency set ready”, then **Restart QAH**.

Choose the backend in **Protonation → Experimental QM → Backend**. Packages are
unpacked under `%USERPROFILE%\QAH\plugins\vendor\<target>\` and added to `sys.path`
at startup — no QAH rebuild. The **Help** tab repeats these steps; the plugin
degrades gracefully when a backend is absent (the QM button explains how to
inject it). Full guide: `qah_plugin_state/protonation_lab_rdkit_injection.md`.


## Use

1. Open **Plugins → Analysis → Protonation Lab**.
2. Load a PDB or mmCIF structure.
3. Set pH, ionic strength and temperature.
4. Press **Run protonation**.
5. Inspect sites, the **Viewer** and titration curves; export from **Report**.

## Model and limitations

This is v0.2 of the analytic continuum model. It uses an approximate
screened-Coulomb/distance-dependent dielectric representation, SASA burial,
Debye-Hückel screening, mean-field titration and Monte Carlo sampling. A
finite-difference Poisson-Boltzmann grid solver is the next planned refinement.

- Missing atoms/hydrogens are not rebuilt. The exported PDB preserves existing
  coordinates/hydrogens and adds state REMARKs and histidine state names.
- Histidine is represented by one neutral tautomer plus the cationic state;
  both neutral tautomers and side-chain rotamers are not fully sampled.
- Metals are fixed charges; protonation-redox coupling is not predicted. Sites
  within 3.5 Å of a metal are flagged as metal sites.
- Modified/oxidized residues such as OHI are reported and are not titrated.
- Glycans and other non-standard hetero groups are read but are not titrated.
- Buried sites, metal centres and residues near the target pH carry the largest
  uncertainty.
- The method is not a substitute for experimental pKa measurement or
  constant-pH MD.

## Validation status

v0.1.1 fixed multi-atom burial parsing (Asp/Glu/His/Arg) and calibrated the
burial term against the public PKAD-2 experimental pKa set. On 1,369 matched
wild-type residues the apparent-pKa MAE is 0.92 and RMSE is 1.26 pKa units.
Because the same public set was used to choose the burial scale, this is a
calibration result, not independent validation. Cysteine and some coupled or
metal-bound sites remain the largest error sources. v0.2.0 adds the structure
viewer and explicit metal/modified-residue reporting without changing the pKa
core. v0.2.1 wraps the Viewer controls into a compact grid for 700 px screens.
v0.2.2 adds a pure-Qt orthographic 3D view with mouse orbit, pan and zoom; the
pKa core is unchanged. v0.3.0 adds RDKit-optional 3D stick/ball-and-stick
rendering (bond perception via RDKit when injected, distance fallback otherwise);
the pKa core is unchanged. v0.4.0 adds a non-blocking cartoon (helix/sheet/loop)
representation using MDAnalysis DSSP assigned in a worker thread, with a
HELIX/SHEET-record fallback; the pKa core is unchanged. v0.5.0 adds a progress
bar, fast KD-tree bond perception for large proteins, metalloprotein-safe RDKit
atom handling (element casing), and optional experimental pydft QM hints
(Mulliken/HOMO-LUMO/electrophilicity) for residue model compounds; the pKa core
is unchanged. v0.6.0 adds selectable pure-Python QM backends (pydft verified,
PySCF with ddPCM/ECP, TBMaLT DFTB scaffold) injected via Wheel Plugin Manager.

## License

GPL-3.0-or-later.
