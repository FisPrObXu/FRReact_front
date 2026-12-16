# FRReact_front v1.0

**FRReact** is the **Fluid–Rock Reactive Transport Simulator** (流体—岩石反应输运模拟平台). This release packages its Windows desktop interface, FRReact Native Bridge, illustrated guides, and two ready-to-open example projects.

- Open [example1](examples/example1/) to browse the preserved 128³ CT crop, inspect the ROI, and review the legacy exchange export.
- Open [example2](examples/example2/) (real 55R-1W109-111 160³ crop) to review two distinct ROIs—including a non-rectangular mask ROI with a hole/notch—and its verified structure-package plus legacy export.

Open examples from **File → Open Example**, the Start menu shortcuts **Open Example 1 / Open Example 2 (55R)**, or `--example example1|example2`; the app opens a writable user copy and never modifies bundled resources. The workbench imports as `frreact_workbench`.

## Interactive upgrade (same product version 1.0, new build ID)

- **3D Preview CT grayscale fix:** full-sample, selected-ROI masked, Structure partitions and Hydraulic Domains modes now render a visible CT grayscale volume. The masked ROI path uses a scalar sentinel/opacity transfer instead of the previous non-rendering RGBA path, preserving exact holes/notches while Structure/Hydraulic draw translucent surfaces over the visible grayscale base.
- **Annotation features removed:** removed the Annotation Brush UI (class/colour/brush size/2D-3D depth/eraser/provenance/training weight/undo-redo), annotation storage and overlays, **File → Open Annotations**, annotation-based Random Forest training/query actions, and the `ase-train` command. Hydraulic local refinement remains available as a compact brush in the Hydraulic Domains page.
- Responsive window/DPI behavior: scrollable side panels, wrapping tool rows, adaptive splitter sizing, and panel toggle/restore actions.
- Removed the old vertical "Axle Up" flip; added per-view **CW/CCW** 90° display-only rotation with orientation indicators and original-coordinate input mapping.
- Rock-phase/hydraulic overlays are off by default at startup and project/example open.
- Unified ROI selection: exact-mask yellow 2D outline, blank-click/Clear Selection (selection only, never deletion), new ROI auto-selected, selected ROI drives 3D target.
- 3D Preview redesign: full sample when nothing is selected; selected ROI masked to its exact mask and bbox; memory-safe automatic uniform sampling with actual step/shape shown; crop/camera reset on target switch while same-target refresh keeps camera; empty selected-ROI crop clears the scene instead of substituting full sample.
- Example2 rebuilt from the real 55R crop; example1 unchanged. See [DATA_NOTES.md](DATA_NOTES.md). Public distribution of this crop and its derived files with FRReact_front v1.0 was authorized by the project owner on 2026-12-16. No separate data license is included.
- B-side computation, data formats, ROI/export semantics, and quantitative arrays are unchanged.

## What changed

- Inspect voxel values, physical coordinates, phase membership and hydraulic domains with **Probe**. Apply a slice color map or read one from Dragonfly.
- Review CPU and GPU usage from **3D-ASE → GPU activity**. The optional CUDA backend can accelerate histograms, connected components and label operations.
- The desktop, CLI, saved projects, exports and installer share one component version. Existing project and structure formats remain readable.
- Run **Install_FRReact_Plugin.cmd** from the new folder, then restart Dragonfly. The installer records the new bridge path and version.

The source ZIP requires Python 3.10 and the dependencies listed in the quick start. Dragonfly is optional for local projects.
