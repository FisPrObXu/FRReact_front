# User guide

Start with an open project. The [quick start](quick-start.md) covers installation and the included examples.

## Window and interaction basics

- Resize the window freely, including on smaller or high-DPI logical work areas. The left and right panels scroll vertically, control rows wrap automatically, and the central slice/3D area keeps usable drawing space. Use **View → Left Panel / Right Panel** (or **Ctrl+[** / **Ctrl+]**) to hide or restore side panels.
- Each 2D page has its own **CW** and **CCW** 90° display-only rotation buttons. The slice orientation indicator and caption show the current rotation and axis directions. Rotation changes only what you see: click/draw coordinates, probe values, ROI geometry, and exports stay in original voxel coordinates. Open a project to reset rotations to 0°.
- **Rock phases**, **Hydraulic domains**, and their 2D overlays always start **off** when the program starts and whenever a project or example is opened. Turn them on only when you want to inspect them; the choice is not persisted.
- **ROI selection is unified with the 2D outline and 3D preview.** Click an ROI row to select it (Ctrl/Shift-click for multiple rows). The active selected ROI gets a yellow 2D boundary outline drawn from its exact mask, including holes and concavities. Blank-area click or **Clear Selection** clears the selection only and never deletes an ROI. **Delete** removes the selected ROI(s).
- A **newly drawn ROI becomes the selected target**. With no ROI selected, the 2D outline is absent and **3D Preview targets the complete sample**. With a selected ROI, the 2D outline and 3D Preview both target that ROI; the 3D scene is masked to the exact ROI mask and never silently substituted with the full sample.

## Inspect and define an ROI

### 1. Inspect orthogonal slices

Browse the XY, XZ, and YZ views before creating a region. Compare structures across planes and confirm orientation against the source geometry. Use **Slice LUT** to adjust the display. **Sync from Dragonfly** reads the active channel color map when connected. Select **Probe** and click a voxel for its position, intensity, phase and ROI. Right-click to clear the marker or press Esc to exit.

![Inspect the source in three planes](assets/steps/views.svg)

### 2. Draw the region

Use **Draw Cube** or **Draw Cuboid** in the active plane. Set the start and exclusive end on the perpendicular axis. Use a custom 3D ROI when its section changes across slices. Imported 3D masks store run-length encoded voxel spans. Older projects can also contain other saved shapes. Drawing works with rotated 2D views; the resulting bounds are still expressed in original voxel indices.

![Draw and save a volumetric region](assets/steps/roi.svg)

### 3. Set the 3D preview

Open **3D Preview**. The status line names the current target (full sample or selected ROI), the actual displayed shape, the actual sampling step, and the physical extent.

- **No selected ROI:** the preview covers the full sample. For large volumes an automatic uniform stride keeps the displayed voxel count within the memory-derived preview budget while preserving physical proportions and both endpoints of each axis. The visible **Sampling Step** is the minimum manual step; the actual step is the larger of the manual and automatic values.
- **Selected ROI:** the preview uses that ROI's bounding box only and masks the volume/labels to the exact ROI mask (holes and notches remain transparent). The selected ROI surface is drawn over the masked volume. Cropping the view so it no longer intersects the selected ROI clears the scene and reports the empty intersection instead of falling back to the full sample.
- **CT grayscale stays visible in every 3D mode.** Greyscale mode renders the sampled CT volume; with a selected ROI it renders only the exact ROI mask (holes and notches remain transparent). Structure partitions and Hydraulic Domains draw their translucent surfaces over a visible CT grayscale base instead of hiding it.
- Switching the ROI target resets the display crop and camera to frame the new target. Changing mode, opacity, slice/tab, overlays, or refreshing the same target preserves your current camera unless you press **Reset Camera**. **Apply Crop** and **Clear Crop** affect display sampling only and never modify saved geometry or quantitative/export arrays.
- In **Structure partitions** or **Hydraulic Domains** mode, if the target has no phases or no assigned hydraulic domains, the preview shows a masked grey fallback with an explanatory note; it never invents labels. Sampling is for display only; quantitative analysis and export still use full-resolution data.

![Set the 3D preview](assets/steps/crop.svg)

### 4. Save and reopen

Save the project, reopen it, and confirm the ROI and its bounds in all three views. Opening a project resets selection, overlay switches, and view rotation, and restores 3D mode/stride preferences without restoring an old display crop or stale camera.

![Test project persistence](assets/steps/save-reopen.svg)

## Define phases

### 1. Inspect the histogram

Open the ROI histogram and choose the number of bins and classes. Start from the Otsu or Multi-Otsu suggestions and compare them with the source slices.

![Review the intensity distribution](assets/steps/histogram.svg)

### 2. Apply thresholds and save their evidence

Adjust and record the boundaries, method, evidence, and confidence. Standalone integer intervals are half-open. The terminal boundary includes the largest representable value. Use attenuation-based phase names when mineral identity is unresolved.

![Apply and review phase boundaries](assets/steps/thresholds.svg)

### 3. Add a spatial class when needed

Use a 3D mask to distinguish structures that share an intensity range. Check overlaps and final counts.

![Review overlapping phase labels](assets/steps/spatial.svg)

## Map hydraulic domains

### 1. Select and map voxels

Select an attenuation class, pick a 3D connected component with the 6-, 18-, or 26-neighbor rule, or refine a selection with a brush. Assign a [hydraulic domain](structure-package.md#hydraulic-domains). Voxels in one attenuation class can map to different domains. Confirm resolved void manually, and record evidence and scale for high- and low-permeability candidates.

![Map a selected structure to a domain](assets/steps/domains.svg)

### 2. Clear or revise a mapping

Choose the scope before clearing assignments. Deleting an ROI recomputes dependent mappings and removes derived products that have lost their source. Inspect the preview for overlapping ROIs and legacy assignments with limited provenance. Reopen the project to confirm surviving mappings, phase counts, and package revision.

![Clear assignments and check survivors](assets/steps/clear-domains.svg)

## Export and review

### 1. Export the selected structure

Use **Export Structure Package**. Select a single ROI, the union of multiple ROIs, or separate packages. Check source identity, ROI bounds, classification method, and the orthogonal overlays before delivery.

![Produce a verified structure package](assets/steps/export.svg)

### 2. Verify the package before transfer

Open the ZIP and review the verification report, file list, and geometry. Use the [structure-package specification](structure-package.md) to interpret arrays, coordinates, and hydraulic provenance.

![Check that package files arrived intact](assets/steps/review-package.svg)
