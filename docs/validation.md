# Review the included examples

## 1. Open a project

Open **File → Open Example → Example 1** (or run `python -m frreact_workbench --example example1`). Inspect the three orthogonal slices and select **Volume ROI** in the ROI list. The volume and the ROI are both 128 × 128 × 128 voxels. The app opens a writable copy under `Documents/FRReact/examples/example1` (or `FRREACT_FRONT_EXAMPLES_DIR`), not the installed/bundled folder.

![Open the included project and select the saved ROI](assets/steps/open-example.svg)

The selected ROI is highlighted with a yellow outline in the 2D views and becomes the 3D preview target. Clearing the ROI selection (blank-area click or **Clear Selection**) does not delete the ROI and returns the 3D preview to the full sample.

## 2. Open the 55R example and review its structure package

Open **File → Open Example → Example 2 (55R)** (or `--example example2`). This project was rebuilt from a real 160 × 160 × 160 crop of the `55R-1W109-111` CT volume (`Z=[800,960)`, `Y=[800,960)`, `X=[170,330)`). It contains two clearly different ROIs:

- `roi_55r_crack_rect`: a rectangular crack-band candidate (235,200 voxels).
- `roi_55r_inclusion_ring`: a mask ROI extruded between z=56 and z=118 with an off-centre hole and a side notch (151,466 voxels). Its selected outline and 3D preview keep the hole/notch instead of showing only its bounding box.

Open the [example2 structure export](../examples/example2/structure_export/). Compare the [CT slice](../examples/example2/structure_export/preview/xy_gray_045.png) with the [phase labels](../examples/example2/structure_export/preview/xy_zones_045.png). The export uses the union ROI bounding box (`90 × 90 × 130` voxels), contains 386,666 ROI voxels and 327,119 pore-candidate voxels, and verifies with no errors. The legacy `export/` package reports the same pore-candidate voxel count. See [DATA_NOTES.md](../DATA_NOTES.md) for source hashes and the distribution scope. The public sample omits the build machine’s report. Export a new structure package to generate a local verification report.

![Review the exported files and their verification report](assets/steps/review-package.svg)

The [structure-package guide](structure-package.md) describes how to read the arrays and interpret their geometry.
