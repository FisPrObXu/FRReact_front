<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/brand/frreact-front-banner-dark.png">
    <img src="docs/assets/brand/frreact-front-banner-light.png" alt="FRReact_front — CT Data Preprocessing Front-end for the FRReact Platform (面向 FRReact 平台的 CT 数据前处理工作台)" width="100%">
  </picture>
</p>

<h1 align="center">FRReact_front</h1>

<p align="center"><b>CT Data Preprocessing Front-end for the FRReact Platform</b><br>面向 FRReact 平台的 CT 数据前处理工作台</p>

**FRReact_front** is the **A-side CT data preprocessing front-end** for the [FRReact](https://github.com/FisPrObXu/FRReact) simulation platform (B-side): it prepares CT images, 3D structures and **structure data packages** for the FRReact platform — inspect micro-CT volumes, define 3D regions of interest, segment attenuation classes, and export voxel-scale structure data for downstream modeling. The FRReact Native Bridge connects the interface to Dragonfly. FRReact_front 是 FRReact 仿真平台的 A 端 CT 数据前处理前端：为 FRReact 平台准备 CT 图像、三维结构与结构数据包，产出结构数据包供下游 FRReact 平台（B 端）使用。

## Download v1.0

**[Windows x64 installer](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-1.0-Windows-x64-Setup.exe)** · [Source and PDF guides](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-v1.0.zip) · [Example projects: part 1](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-v1.0-examples-part1.zip) · [part 2](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-v1.0-examples-part2.zip) · [part 3](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-v1.0-examples-part3.zip) · [Release notes](https://github.com/FisPrObXu/FRReact_front/releases/tag/v1.0)

The **December 28, 2026** rebuild keeps product version 1.0 and gives FRReact_front README banners in the same visual style as the [FRReact](https://github.com/FisPrObXu/FRReact) platform repository, with the `FRReact_front` title and the English/Chinese CT data preprocessing subtitles, while keeping the A-side CT data preprocessing positioning distinct from the platform repository. It retains the December 23 icon refresh, the **File → New Project (CT RAW)** file dialog fix, and the earlier 3D grayscale and region-of-interest preview improvements. The installer and source ZIP do not include example projects: the two examples are distributed separately as three split ZIP parts in the release.

### Windows

Run the installer, then choose **File → Open Project** and open an extracted example project or your own project, or import a local `.raw` volume with **File → New Project (CT RAW)**. Python is included. Windows may show an unknown publisher warning because the installer is unsigned. Press **F1** for the manual or follow the [illustrated quick start](docs/quick-start.md).

### Run from source

Use the source ZIP above or download the `main` branch. GitHub’s automatic **Source code (zip)** and **(tar.gz)** archives for the `v1.0` tag are generated from the same rebuild commit.

From the repository directory, create a Python 3.10 environment and install the dependencies.

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m frreact_workbench
```

Check the installed version with `python -m frreact_workbench --version` using the same environment.

### Example projects (optional download)

The installer, source ZIP and application bundle do not contain example data. There is no **Open Example** menu, no `--example` option and no example shortcut. Download all three example parts from the [v1.0 release](https://github.com/FisPrObXu/FRReact_front/releases/tag/v1.0), extract them into the same folder so they merge into one `examples` folder, then run `examples\reassemble_examples.cmd` to join and verify `example2\dataset\volume.uint16.raw`.

- **example1** preserves the earlier 128 × 128 × 128 CT crop with one full-volume rectangle ROI, attenuation-class phases and a legacy exchange export.
- **example2** is the complete `55R-1W109-111` grayscale volume in its original RAW form: after reassembly, `examples\example2\dataset\volume.uint16.raw` is the complete volume (2200 × 2300 × 500 voxels, uint16, 5,060,000,000 bytes) with its scan metadata in `dataset_manifest.json`. It starts without ROI, segmentation, flow assignment or derived exports. Besides **File → Open Project**, you can import the RAW yourself with **File → New Project (CT RAW)** using the values listed in the [quick start](docs/quick-start.md#download-and-open-an-example-project).

Open a project with **File → Open Project**, or from source with `python -m frreact_workbench --project examples\example1`. The example projects are never modified by the bundled application. See [DATA_NOTES.md](DATA_NOTES.md) for hashes, split-part details and the example data permissions.

Keep project paths and ROI names short on Windows. Long paths can prevent the structure ZIP from being written. Export to a new folder to generate a local verification report.

![Download and reassemble the example projects](docs/assets/steps/find-example.svg)

## Documentation

| I want to… | Start here |
| --- | --- |
| Install the workbench, download the example projects, or import a RAW volume | [Quick start](docs/quick-start.md) |
| Import a local RAW volume with **New Project (CT RAW)** | [Open your own volume](docs/quick-start.md#open-your-own-volume) |
| Work with regions of interest, segmentation, and phase labels | [User guide](docs/user-guide.md) |
| Look up defaults and limits or check a workflow manually | [Parameters](docs/parameters.md) · [Checklist](docs/checklist.md) |
| Install the plugin or use Dragonfly's native tools | [Dragonfly integration](docs/dragonfly.md) |
| Read a structure package or build a downstream importer | [Structure package format](docs/structure-package.md) |
| Download the example projects and review the export workflow | [Example walkthrough](docs/validation.md) |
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
