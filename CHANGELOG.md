# Changelog

## FRReact_front 1.0

- Platform-style banner and copy cleanup (2026-12-28, same product version 1.0, rebuilt with a new build ID): replaced the README hero banners with light/dark banners in the same visual style as the FRReact platform repository (rounded cool blue/teal gradient panel, rock-cube icon, five-colour accent bar) showing only the `FRReact_front` title and the subtitles "CT Data Preprocessing Front-end for the FRReact Platform" / "面向 FRReact 平台的 CT 数据前处理工作台" (removed the kicker label, `v1.0` badge, pipeline strip and `（A 端）` suffix); removed `1.0` and `（A 端）` from the README `<picture>` alt text and heading; kept the standalone `frreact-front-logo.png`; updated the five PDF guide covers to remove the version label and A-side wording; rebuilt Release v1.0 installer and source ZIP from the updated `main` and moved tag `v1.0` to the rebuild commit.
- A-side branding and positioning refresh (2026-12-28, same product version 1.0, rebuilt with a new build ID): replaced the README hero banners with FRReact_front-specific light/dark banners (`docs/assets/brand/frreact-front-banner-light.png`, `frreact-front-banner-dark.png`, warm paper/charcoal + amber layout, title `FRReact_front`, A-side subtitles "CT Data Preprocessing Front-end for the FRReact Platform" / "面向 FRReact 平台的 CT 数据前处理工作台（A 端）", pipeline strip CT RAW → FRReact_front (A-side) → Structure package → FRReact platform (B-side)) and renamed the logo to `frreact-front-logo.png`; removed the shared `frreact-banner-*.png` files and the platform subtitle "Fluid–Rock Reactive Transport Simulator / 流体—岩石反应输运模拟平台" from the README banner; stated the A-side CT data preprocessing positioning in README, `RELEASE_NOTES.md` and `docs/quick-start.md`, refreshed the PDF guide covers (`scripts/render_manual_pdf.py`) and rebuilt the PDF guides; rebuilt the Release v1.0 installer and source ZIP from the updated `main` and moved tag `v1.0` to the rebuild commit.
- Icon and README refresh (2026-12-23, same product version 1.0, rebuilt with a new build ID): replaced the application icon (`packaging/windows/frreact_front.ico`, used by the Windows executable, shortcuts and installer) with the FRReact rock-cube artwork; added a README hero banner with light and dark variants and a standalone logo under `docs/assets/brand/`; rebuilt the Release v1.0 installer and source ZIP from the updated `main` and moved tag `v1.0` to the rebuild commit.
- RAW import update (2026-12-23, same product version 1.0, rebuilt with a new build ID): fixed the **File → New Project (CT RAW)** file dialog filter (`RAW (*.raw)`) so `.raw` files are listed; documented every import field, the file-size check `file_size_bytes = header_bytes + Z × Y × X × itemsize`, a 55R reconstruction example, and how to import the complete 55R `example2` RAW from its scan metadata in the quick start; rebuilt the Release v1.0 installer and source ZIP from the updated `main` and moved tag `v1.0` to the rebuild commit.
- Example distribution update (2026-12, same product version 1.0, rebuilt with a new build ID): removed all bundled example projects from the application, installer, source ZIP and `main` (no `examples/` folder, **File → Open Example**, `--example`, writable-copy helpers or installer example shortcuts); `--self-test` now uses a generated deterministic synthetic 64³ project. Example projects are released separately as three split ZIP assets with `reassemble_examples.cmd`, and example2 is now the complete 55R-1W109-111 grayscale volume (2200 × 2300 × 500, uint16, 5,060,000,000 bytes) with scan metadata only and no ROI, segmentation, flow assignment or derived exports. Public distribution of the complete 55R grayscale volume and scan metadata with FRReact_front v1.0 was authorized by the project owner on 2026-12-23, superseding the 2026-12-16 crop-only authorization. See `DATA_NOTES.md`.
- 3D Preview update (2026-12, same product/display version 1.0, rebuilt with a new build ID): fixed CT grayscale visibility for full samples, exact masked ROIs, Structure partitions and Hydraulic Domains; removed annotation brush/storage/overlay/menu and annotation-based Random Forest training/query controls; kept hydraulic local brush refinement in the Hydraulic Domains page; refreshed docs, PDF guides and GitHub release package.
- Interactive upgrade (2026-12, same product/display version and AppId; rebuilt Windows x64 installer with a new build ID): responsive window/DPI layout with scrollable side panels and wrapping tool rows; removed vertical flip and added per-view CW/CCW 90° display-only rotation with orientation indicators; rock/hydraulic overlays default off at startup and project open; unified ROI selection with exact-mask 2D outline and selection-only clear; redesigned 3D Preview targeting full sample or selected ROI mask with automatic memory-safe sampling, explicit actual step/shape and crop/camera rules.
- Rebuilt example2 from a real 55R-1W109-111 160³ crop with a rectangle ROI and a non-rectangular mask ROI (hole + side notch), verified structure and legacy exports; preserved example1 unchanged. Added **File → Open Example**, `--example`, writable user copies, and installer example shortcuts. No external release was published; see `DATA_NOTES.md` for provenance and permission notes.
- Unified the desktop, CLI, exports, installer, documentation and release version.
- Integrated slice color maps, voxel probes, linked threshold edits and optional GPU computation.
- Corrected the plugin installer path and preserved the previous Python entry points.

## Historical releases

## FRReact_front 1.0.2

- Adopted **FRReact** as the product name in the desktop interface, launcher, Dragonfly plugin, and documentation.
- Renamed the repository and distribution to **FRReact_front**.
- Added the current Python command names and kept support for existing project, export, and bridge formats.

## Distribution 1.0.1

- Added two standalone example projects using the included CT crop.
- Simplified downloads and structure export to a single ZIP.
- Updated the illustrated guides to use the included examples.

## Distribution 1.0.0

- First tagged distribution of the desktop interface.
- Added step-by-step illustrations for installation, project setup, Dragonfly, segmentation, export, and verification.
- Packaged the workbench, bridge, synthetic demo generator, and archived pilot exports in a named source ZIP.

## Workbench 1.5.0

- Added native capability detection, ROI and MultiROI read-back, and spatial phase overlays. Native interactive workflows retain their own operator steps.
- Deferred 3D preview, hydraulic analysis, and native capability queries until their tabs are opened. Optimized orthogonal slice queries on run-length encoded ROIs.

## 1.4.0

- Added 4D channel time-point selection, configurable stream chunk sizes, progress and cancellation, and support for volumes exceeding the signed 32-bit byte range.

## 1.3.2

- Added multi-ROI deletion with cleanup and replay of hydraulic mappings, annotation sources, and dependent exports. Legacy assignments without attributable sources retain their provenance status.

## 1.3.1

- Unified the downstream export action, added hydraulic assignment clearing, and corrected handling of the maximum uint16 intensity.

## 1.3.0

- Added attenuation-class and connected-component selection, brush refinement, and voxel-level hydraulic domain mapping and provenance.

## 1.2.1

- Extended ROI drawing to XY, XZ, and YZ; added sparse annotation strokes and strict integer-threshold histograms.

## 1.2.0

- Added streamed and linked Dragonfly channels, custom 3D ROIs, chunked segmentation and structure export, and resumable jobs.

## 1.1.x

- Established standalone volume inspection, project persistence, Dragonfly channel and ROI exchange, and structure delivery.
