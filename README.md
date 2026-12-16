# FRReact_front 1.0

**FRReact**  
**Fluid–Rock Reactive Transport Simulator**  
**流体—岩石反应输运模拟平台**

This repository contains the Windows desktop interface for FRReact. Use it to inspect micro-CT volumes, define 3D regions of interest, segment attenuation classes, and export voxel-scale structure data for downstream modeling. The FRReact Native Bridge connects the interface to Dragonfly.

## Download v1.0

**[Windows x64 installer](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-1.0-Windows-x64-Setup.exe)** · [Source, examples and PDF guides](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-v1.0.zip) · [Release notes](https://github.com/FisPrObXu/FRReact_front/releases/tag/v1.0)

The **December 16, 2026** update improves grayscale rendering in 3D previews and adds an example with an irregular region of interest. Both downloads include the two sample projects.

### Windows

Run the installer, then choose **File → Open Example → Example 1**. Python is included. Windows may show an unknown publisher warning because the installer is unsigned. Press **F1** for the manual or follow the [illustrated quick start](docs/quick-start.md).

### Run from source

Use the source ZIP above or download the `main` branch. GitHub’s automatic archives for the original `v1.0` tag contain the December 12 build.

From the repository directory, create a Python 3.10 environment and install the dependencies.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m frreact_workbench --example example1
```

Check the installed version with `python -m frreact_workbench --version` using the same environment. The two included projects are different samples:

- **example1** preserves the earlier 128 × 128 × 128 CT crop.
- **example2** is rebuilt from a real 160 × 160 × 160 crop of the `55R-1W109-111` CT volume, with a rectangle ROI and a non-rectangular mask ROI (hole + side notch), plus structure and legacy exports.

Open them from **File → Open Example** (or the Windows Start menu shortcuts), or run `python -m frreact_workbench --example example1` / `--example example2`. The app opens a writable copy under `Documents/FRReact/examples` (override with `FRREACT_FRONT_EXAMPLES_DIR`) and never writes into the bundled/installed resources. See [DATA_NOTES.md](DATA_NOTES.md) for hashes and the example data permissions.

Keep project paths and ROI names short on Windows. Long paths can prevent the structure ZIP from being written. Export to a new folder to generate a local verification report for [example2](examples/example2/PUBLIC_DATA.md).

![Find the included example projects](docs/assets/steps/find-example.svg)

## Documentation

| I want to… | Start here |
| --- | --- |
| Install the workbench, open an included example, or import a RAW volume | [Quick start](docs/quick-start.md) |
| Work with regions of interest, segmentation, and phase labels | [User guide](docs/user-guide.md) |
| Look up defaults and limits or check a workflow manually | [Parameters](docs/parameters.md) · [Checklist](docs/checklist.md) |
| Install the plugin or use Dragonfly's native tools | [Dragonfly integration](docs/dragonfly.md) |
| Read a structure package or build a downstream importer | [Structure package format](docs/structure-package.md) |
| Open the included examples and review the exported arrays | [Example walkthrough](docs/validation.md) |
| Run tests or work on the source | [Development](docs/development.md) |

The [PDF user guide](docs/user-guide.pdf) also opens with **F1**. For offline setup, keep the [PDF quick start](docs/quick-start.pdf) beside the extracted files.

## Interpreting results

The workbench records attenuation and structure at the voxel scale. Mineral identification requires independent evidence such as SEM–EDS. A pore candidate or a mapped hydraulic domain also requires review before it can support a physical interpretation. Solver materials, constitutive parameters, and boundary conditions belong to the downstream model.

## Desktop interaction highlights

- Responsive resizable window with scrollable side panels, wrapping control rows, and **View → Left Panel / Right Panel** (or **Ctrl+[** / **Ctrl+]**) to restore hidden panels.
- Per-view **CW** / **CCW** 90° display-only rotation with an on-slice orientation indicator; voxel coordinates, probes, ROI bounds, and exports stay in original indices.
- Rock-phase and hydraulic overlays start **off** at startup and on every project open.
- Unified ROI selection drives both the exact-mask 2D yellow outline (holes preserved) and the 3D Preview target. Clearing selection or blank-clicking the list changes only the target.
- 3D Preview targets the selected ROI with a masked volume/scene, or the full sample when no ROI is selected. CT grayscale remains visible in every mode, including the exact masked ROI; Structure partitions and Hydraulic Domains draw translucent surfaces over a visible grayscale base. The viewer auto-samples large targets within a memory-derived budget, shows the actual sampling step/displayed shape, and never falls back to the full sample when a selected ROI crop is empty. Preview sampling/cropping never alters quantitative analysis or export data.
- The annotation brush, annotation storage/overlays, annotation menu and annotation-based Random Forest training/query controls were removed from this build. Hydraulic local refinement remains available in the Hydraulic Domains page.

See the [release notes](RELEASE_NOTES.md) and [data notes](DATA_NOTES.md) for the version history and input-data requirements.
