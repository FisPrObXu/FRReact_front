# FRReact_front v1.0

**FRReact** is the **Fluid–Rock Reactive Transport Simulator** (流体—岩石反应输运模拟平台). This release packages its Windows desktop interface, FRReact Native Bridge, illustrated guides, and two ready-to-open example projects.

- Open [example1](examples/example1/) to browse the CT crop, inspect the ROI, and review the legacy exchange export.
- Open [example2](examples/example2/) to review the same crop with its structure-package export.

Download [FRReact_front-v1.0.zip](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-v1.0.zip) from the [GitHub release](https://github.com/FisPrObXu/FRReact_front/releases/tag/v1.0) and follow the [quick start](docs/quick-start.md). The workbench imports as `frreact_workbench`.

## What changed

- Inspect voxel values, physical coordinates, phase membership and hydraulic domains with **Probe**. Apply a slice color map or read one from Dragonfly.
- Review CPU and GPU usage from **3D-ASE → GPU activity**. The optional CUDA backend can accelerate histograms, connected components and label operations.
- The desktop, CLI, saved projects, exports and installer share one component version. Existing project and structure formats remain readable.
- Run **Install_FRReact_Plugin.cmd** from the new folder, then restart Dragonfly. The installer records the new bridge path and version.

The source ZIP requires Python 3.10 and the dependencies listed in the quick start. Dragonfly is optional for local projects.
