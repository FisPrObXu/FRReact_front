# Parameter reference

## Data and selection

| Setting | Default or range | How it is used |
| --- | --- | --- |
| Local source | RAW, uint16, little-endian, header 0 B | Enter the actual ZYX shape and match the file's dtype and byte order. |
| Spacing | 1.0 mm in the GUI | Supply the spacing for the scan. Values are stored in meters. |
| Spacing evidence | `inferred` | Set to `measured`, `inferred`, `assumed`, or `unknown`. |
| Dragonfly scope | Centered cube, whole channel, or ROI bounds | Confirm the source GUID and the actual bounds returned by the bridge. |
| Center cube side | 256 voxels, range 32–512 | Each axis is clipped to the available source size. |
| Time index | 0 through `t_size - 1` | A multiframe selection imports one 3D time point. |
| Streaming chunk | AUTO or 1/4/8/16/32/64 Mvoxels | A transfer setting. The source resolution stays the same. |
| ROI plane | XY, XZ, or YZ | The start and exclusive end apply to the perpendicular axis. |
| ROI toolbar | Selection, cube, cuboid | A cube uses equal edge lengths. A cuboid permits independent axis lengths. |
| Analysis ROI | Up to 64 million voxels | This is separate from whole-channel import. |
| Slice LUT | Grayscale | Changes the displayed colors without changing voxel values. |
| Compute backend | `auto`, `cpu` or `gpu` | Auto uses the CPU when CUDA is unavailable. A forced GPU operation reports failure if it cannot run. |
| 2D view rotation | CW / CCW 90° per page | Display-only quarter turns; indicator shows axis directions. Coordinates remain original voxel indices. |
| ROI selection target | None = full sample; clicked/selected ROI = ROI target | Drives the 2D exact-mask outline and 3D Preview target. Selection clearing is not deletion. |
| Rock/hydraulic overlays | Off at startup and on every project open | Session-only display toggles; never persisted as on. |
| 3D display step | 1, range 1–64 | Minimum preview stride. The actual step is increased automatically when needed to fit the preview budget; the status line reports both. |
| 3D display opacity | 35%, range 5–100% | Affects CT grayscale volume rendering; structure/hydraulic modes keep a visible grey base. |
| 3D preview budget | Memory-derived, capped at 12 million displayed voxels | Automatic sampling preserves proportions and endpoints; preview-only. Quantitative analysis/export are unaffected. |

## Segmentation and export

| Setting | Default or range | How it is used |
| --- | --- | --- |
| Standalone phase model | `multi_otsu` or `gmm` | Review suggested boundaries against the source slices. |
| Standalone classes | 3, range 2–6 | One attenuation label is assigned where a phase applies. |
| Standalone histogram bins | 4,096 | Review interval and boundary inclusion for nonstandard data. |
| Native Local Otsu | Bounds 0–65,535, 256 bins (range 2–4,096) | Select the darker or brighter side within the requested intensity range. |
| Native connectivity | 6 or 26 | The supported Dragonfly method exposes diagonal inclusion as a Boolean. |
| Standalone connectivity | 6, 18, or 26 | Applies to connected-component selection inside the workbench. |
| MultiROI label list | Up to 512 labels by voxel count | Choose a label to import as a project ROI. |
| Hydraulic clear scope | Selection, one domain within an ROI, or all assignments within an ROI | Selection scope is available only while a selection exists. |
| Export ROI scope | Single, union, or separate packages | Visibility in the viewport does not change the selected export scope. |
| Geometry VTI | Off | When enabled, adds one binary VTI alongside the arrays. |
| Delivery | ZIP | You can also retain an unpacked directory. |

Native operations and optional features depend on the active Dragonfly connection. See the [integration guide](dragonfly.md) for capability status meanings.
