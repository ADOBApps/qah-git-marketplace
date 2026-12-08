# VAPS POSCAR Editor

Advanced POSCAR editor for VAPS with atom substitution, concentration control, and combinatorial replacement strategies.

## Features

- **Load and Edit POSCAR Files**: Support for both standard and extended POSCAR formats
- **Drag and drop**: drop a POSCAR file anywhere on the editor, or a folder
  that contains `POSCAR`/`CONTCAR` (the text editor no longer swallows the drop)
- **Atom Substitution**: Replace specific atom types with target elements
- **Multiple Concentration Units**:
  - Fractional (0-1)
  - Percent (0-100%)
  - Atomic percent (at%)
  - Weight percent (wt%)
  - Number of atoms
  - Site fraction
- **Substitution Strategies**:
  - Random (randomly select atoms)
  - First N atoms
  - Last N atoms
  - Periodic (evenly spaced)
  - Cluster (select atoms forming a cluster)
  - Surface (select atoms on the surface)
- **Batch Operations**: Generate multiple substitutions with concentration and strategy combinations
- **Permutation Generator**: Create all possible source-target element mappings
- **LuaJIT Acceleration**: Optional LuaJIT backend for faster operations
- **Dual View**: Text editor and structured table view
- **Real-time Updates**: See changes immediately in both views


## Loading a file

Use **Load POSCAR**, or drag the file from the file manager and drop it on the
editor window. Dropping a folder looks for `POSCAR`, `CONTCAR`, `POSCAR*` and
loads the first match. The status bar confirms the path that was loaded.

The **Fast Molecular Assembly** tab accepts drops too: the first structure
becomes the substrate, later drops add adsorbates (the *Load Substrate* button
remains the way to replace the surface). A folder drop picks `POSCAR`/`CONTCAR`
or the first `.xyz`/`.vasp` inside.

## Example

Load a graphene POSCAR with 32 carbon atoms, substitute 10% with nitrogen:

- Source: C
- Target: N
- Concentration: 10
- Unit: %
- Strategy: random

Result: 3-4 carbon atoms replaced with nitrogen.

## File Format Support

- Standard VASP POSCAR (5-line format)
- Extended POSCAR (6-line format with element names)
- Selective dynamics flags
- Direct and Cartesian coordinates

## Configuration

Edit the `manifest.json` file to change plugin settings:

```json
{
  "config": {
    "default_substitution_strategy": "random",
    "default_concentration_unit": "fractional",
    "support_luajit": true,
    "max_suggestions": 10
  }
}
```

## Installation
1. Download the plugin ZIP file
2. In Quantum Analyzer Helper, go to Plugins → Import Plugin...
3. Select the ZIP file
4. The plugin will appear in the Plugins menu

## Usage

1. Open the plugin from the Plugins menu
2. Click "Load POSCAR" to open a POSCAR file
3. Configure substitution parameters:
   - Source element (e.g., "C")
   - Target element (e.g., "N")
   - Concentration and unit
   - Substitution strategy
4. Click "Apply Substitution" to perform single substitution
5. Use "Batch Substitution" for multiple concentration/strategy combinations
6. Use "Permutation Generator" for all source-target combinations

## Configuration
Edit the `manifest.json` file to change plugin settings.

## Development
This plugin was created with the Plugin Maker tool.

### Key Changes
1. **Centralized Python Utilities**: All shared Python code moved to `plugins.libs.python_utils`
2. **Unified Plugin Management**: All plugin-related utilities in `plugins.libs`
3. **Better Separation**: Core libraries vs. individual plugins
4. **Easier Maintenance**: Shared code updates affect all plugins

## Plugin Structure

### Core Plugin Files in `plugins.libs/`

| File | Purpose |
|------|---------|
| `base_plugin.py` | Abstract base classes for all plugins |
| `plugin_manager.py` | Main plugin lifecycle management |
| `import_manager.py` | Plugin import/export functionality |
| `import_dialog.py` | UI for plugin import operations |
| `one_click_importer.py` | Simplified plugin installation |
| `debug_plugin_import.py` | Debug utilities for plugin loading |


### Lua and LuaJIT Core Plugin Files in `plugins.libs.lua/`
| File | Purpose |
|------|---------|
| `lua_bridge.py` | Lua 5.4+ integration bridge |
| `luajit_bridge.py` | LuaJIT (Lua 5.1) integration bridge |

Version: 2.0.5
Author: Acxel Orozco
Created: 2026-03-27
Last update: 2026-10-17
