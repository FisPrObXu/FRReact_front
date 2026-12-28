# FRReact_front v1.0

**FRReact_front** is the **A-side CT data preprocessing front-end** for the **FRReact** simulation platform (B-side, Fluid–Rock Reactive Transport Simulator): it prepares CT images, 3D structures and structure data packages for the FRReact platform. This release packages its Windows desktop interface, FRReact Native Bridge, and illustrated guides. FRReact_front 是 FRReact 仿真平台的 A 端 CT 数据前处理前端：为 FRReact 平台准备 CT 图像、三维结构与结构数据包，产出结构数据包供下游 FRReact 平台（B 端）使用。The installer and source ZIP no longer bundle example projects; the two examples are optional separate downloads. The workbench imports as `frreact_workbench`.

## December 28, 2026 platform-style banner and copy cleanup (same product version 1.0, new build ID)

- **README banner aligned with the FRReact platform style:** replaced the warm-paper banners with new light and dark banners (`docs/assets/brand/frreact-front-banner-light.png`, `frreact-front-banner-dark.png`, 1600 × 440 RGBA) in the same visual style as the FRReact platform repository: rounded cool blue/teal gradient panel, the FRReact rock-cube icon on the left, and the five-colour accent bar. The banner shows only the `FRReact_front` title and the subtitles "CT Data Preprocessing Front-end for the FRReact Platform" / "面向 FRReact 平台的 CT 数据前处理工作台"; the kicker label, version badge `v1.0`, pipeline strip and `（A 端）` suffix were removed. The standalone logo `frreact-front-logo.png` is unchanged.
- **README and PDF cover cleanup:** the README `<picture>` alt text and heading no longer carry `1.0` or `（A 端）`; the five PDF guide covers use the same English subtitle without the version label or A-side wording. The A-side CT data preprocessing / B-side FRReact platform positioning narrative remains in the README, release notes and quick start.
- **Rebuilt release assets:** the Windows installer and source ZIP were rebuilt from the updated `main`, and tag `v1.0` now points to the new build commit. Product version remains 1.0; source compatibility, data formats and quantitative exports are unchanged.

## December 28, 2026 A-side branding and positioning refresh (first rebuild, superseded by the platform-style banner)

- **FRReact_front-specific README banner:** replaced the shared FRReact-style banner with dedicated light and dark banners (`docs/assets/brand/frreact-front-banner-light.png`, `frreact-front-banner-dark.png`) and a standalone logo (`frreact-front-logo.png`). The banner title is `FRReact_front` with the A-side subtitles "CT Data Preprocessing Front-end for the FRReact Platform" / "面向 FRReact 平台的 CT 数据前处理工作台（A 端）", a warm paper/charcoal and amber layout, and a CT RAW → FRReact_front (A-side) → Structure package → FRReact platform (B-side) pipeline strip; the shared `frreact-banner-*.png` files and the Fluid–Rock Reactive Transport Simulator / 流体—岩石反应输运模拟平台 subtitle were removed.
- **Positioning in the guides:** the README, release notes and quick start now state that FRReact_front is the A-side CT data preprocessing front-end for the FRReact platform (B-side); the PDF cover no longer labels the guides with the platform simulator subtitle.
- **Rebuilt release assets:** the Windows installer and source ZIP were rebuilt from the updated `main`, and tag `v1.0` now points to the new build commit. Product version remains 1.0; source compatibility, data formats and quantitative exports are unchanged.

## December 23, 2026 rebuild (same product version 1.0, new build ID)

- **New application icon and README banner:** the Windows executable, shortcuts and installer now use the new FRReact rock-cube icon. The repository README opens with a light/dark hero banner and a standalone logo under `docs/assets/brand/`.
- **RAW import fix and import guide:** the **File → New Project (CT RAW)** file dialog now filters `RAW (*.raw)`, so local `.raw` volumes are listed directly. The quick start now documents every import field, the file size check `file_size_bytes = header_bytes + Z × Y × X × itemsize`, a 55R reconstruction example, and how to import the complete 55R `example2` RAW from its scan metadata. The installer and source ZIP were rebuilt from the updated `main`, and tag `v1.0` now points to the rebuild commit.
- **Example projects are no longer bundled:** removed the `examples/` folder from the application bundle, installer, source ZIP and repository `main`; removed **File → Open Example**, the example Start-menu shortcuts, `--example`, and the writable user-copy helpers. The built-in `--self-test` now runs on a small deterministic synthetic 64³ project and needs no example data.
- **Examples distributed separately:** download the three split release assets `FRReact_front-v1.0-examples-part1.zip`, `part2` and `part3` (< 2 GiB each), extract all three into the same folder so they merge into one `examples` folder, then run `examples\reassemble_examples.cmd` to join and SHA-256-verify `example2\dataset\volume.uint16.raw`. Open an example with **File → Open Project** or `--project`.
  - `example1` preserves the earlier 128³ CT crop with one full-volume rectangle ROI, attenuation-class phases and a legacy exchange export.
  - `example2` is the complete `55R-1W109-111` grayscale volume in its original RAW form (2200 × 2300 × 500 voxels, uint16, 5,060,000,000 bytes) with its scan metadata only: no ROI, rock model, flow assignment or derived exports. You can also import its RAW yourself with **File → New Project (CT RAW)** using the values in the quick start.
- **55R data authorization:** public distribution of the complete 55R grayscale volume and its scan metadata with FRReact_front v1.0 was authorized by the project owner on 2026-12-23. This supersedes the 2026-12-16 authorization, which covered only a 160³ crop and its derived files. No separate data license is included. See [DATA_NOTES.md](DATA_NOTES.md).
- Product version remains 1.0; source compatibility, data formats and quantitative exports are unchanged.

## Interactive and 3D Preview upgrade (included in product version 1.0)

- **3D Preview CT grayscale fix:** full-sample, selected-ROI masked, Structure partitions and Hydraulic Domains modes now render a visible CT grayscale volume. The masked ROI path uses a scalar sentinel/opacity transfer instead of the previous non-rendering RGBA path, preserving exact holes/notches while Structure/Hydraulic draw translucent surfaces over the visible grayscale base.
- **Annotation features removed:** removed the Annotation Brush UI (class/colour/brush size/2D-3D depth/eraser/provenance/training weight/undo-redo), annotation storage and overlays, **File → Open Annotations**, annotation-based Random Forest training/query actions, and the `ase-train` command. Hydraulic local refinement remains available as a compact brush in the Hydraulic Domains page.
- Responsive window/DPI behavior: scrollable side panels, wrapping tool rows, adaptive splitter sizing, and panel toggle/restore actions.
- Removed the old vertical "Axle Up" flip; added per-view **CW/CCW** 90° display-only rotation with orientation indicators and original-coordinate input mapping.
- Rock-phase/hydraulic overlays are off by default at startup and project open.
- Unified ROI selection: exact-mask yellow 2D outline, blank-click/Clear Selection (selection only, never deletion), new ROI auto-selected, selected ROI drives 3D target.
- 3D Preview redesign: full sample when nothing is selected; selected ROI masked to its exact mask and bbox; memory-safe automatic uniform sampling with actual step/shape shown; crop/camera reset on target switch while same-target refresh keeps camera; empty selected-ROI crop clears the scene instead of substituting full sample.
- Example project files and presets are supplied separately from the installer; see [DATA_NOTES.md](DATA_NOTES.md).
- B-side computation, data formats, ROI/export semantics, and quantitative arrays are unchanged.

## What changed

- Inspect voxel values, physical coordinates, phase membership and hydraulic domains with **Probe**. Apply a slice color map or read one from Dragonfly.
- Review CPU and GPU usage from **3D-ASE → GPU activity**. The optional CUDA backend can accelerate histograms, connected components and label operations.
- The desktop, CLI, saved projects, exports and installer share one component version. Existing project and structure formats remain readable.
- Run **Install_FRReact_Plugin.cmd** from the new folder, then restart Dragonfly. The installer records the new bridge path and version.

The source ZIP requires Python 3.10 and the dependencies listed in the quick start. Dragonfly is optional for local projects.
