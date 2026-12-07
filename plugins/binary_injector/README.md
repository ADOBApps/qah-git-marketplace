# Binary Injector

Some QAH plugins need a large executable or shared library that is better
shipped after installation (xTB, ADOBMD, a compiled kernel). This plugin finds
those requirements, verifies what is already there, and **downloads or injects**
the files — with the safety rules below.

**It does not compile anything.** A manifest entry with
`"source_type": "build"` is reported as *unsupported* with that explanation.

## How it works

1. Each plugin declares its binaries in a `binary_manifest.json` next to its
   `manifest.json`.
2. **Scan Plugins** reads every manifest and reports, per binary:
   `missing`, `checksum` (file present but the wrong hash), `unsupported`
   (declared for another platform) or `invalid` (path escapes the plugin).
3. Select a binary and use:
   * **Download** — fetches it over HTTPS, verifies SHA-256, injects it;
   * or **Inject from Folder / File** for a binary you already have.

## Manifest format

```json
{
  "plugin_name": "xTB GUI",
  "binaries": [
    {
      "name": "xtb",
      "version": "6.7.1",
      "required": true,
      "source_type": "download",
      "source_url": "https://github.com/…/xtb",
      "sha256": "…64 hex characters…",
      "target_path": "executables/linux",
      "platforms": ["linux"]
    }
  ]
}
```

`source_type` is `download` or `copy` (a `build` entry is reported as
unsupported: compiling is out of scope). `source_url` may be a list of
candidate URLs (tried in order). `target_path` and `name` are resolved inside
the plugin folder and **may not climb out of it**.

## Safety rules

| rule | reason |
|---|---|
| HTTPS only (plain HTTP needs an explicit opt-in) | the URL comes from another plugin's manifest |
| size cap (Settings, default 512 MB) | a bad URL must not fill the disk |
| SHA-256 verified when provided; a mismatch deletes the file | a truncated/forged binary never runs |
| download to a temp file, then atomic `os.replace` | no half-written binaries |
| `target_path`/name containment check | a manifest cannot write outside its plugin |
| no compilation step | the injector ships binaries, it does not run a toolchain |
| a binary for another platform is *unsupported*, not *missing* | no false alarms |

## Settings

Saved to `~/.qha/binary_injector.json`: auto-scan on start, maximum cache size
(the cache is pruned when you save), maximum download size and an optional
plugins-directory override. The plugins directory is normally
auto-detected from this plugin's own location; `QAH_PLUGINS_DIR` overrides it.

## Tests

```
python3 -m unittest discover -s tests -v
```

Covered: path containment, platform filtering, checksum status, injection,
cache pruning, URL rules, size cap, checksum mismatch, cancellation, GitHub
asset lookup, cancellation, widget construction and settings round-trip.

Author: Acxel Orozco. License: see `LICENSE.md`.
