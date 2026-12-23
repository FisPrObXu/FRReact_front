# Download and review the example projects

## 1. Download and reassemble the example parts

The installer and source ZIP do not include example projects. Download all three split parts from the [v1.0 release](https://github.com/FisPrObXu/FRReact_front/releases/tag/v1.0):

- `FRReact_front-v1.0-examples-part1.zip`
- `FRReact_front-v1.0-examples-part2.zip`
- `FRReact_front-v1.0-examples-part3.zip`

Extract all three into the same writable folder so they merge into one `examples` folder, then run `examples\reassemble_examples.cmd`. The script joins `example2\dataset\volume.uint16.raw.part1`, `part2` and `part3` into `example2\dataset\volume.uint16.raw` and checks its SHA-256 against `fb91f27533d485e1352cceaa268c8fb67454378fbe9a7058473f398f97c2859d`. See [DATA_NOTES.md](../DATA_NOTES.md) for part details, hashes and the distribution permission.

## 2. Open example1

Open **File → Open Project** and choose `examples\example1` (or run `python -m frreact_workbench --project examples\example1`). Inspect the three orthogonal slices and select **Volume ROI** in the ROI list. The volume and the ROI are both 128 × 128 × 128 voxels.

![Open an example project in FRReact](assets/steps/open-example.svg)

The selected ROI is highlighted with a yellow outline in the 2D views and becomes the 3D preview target. Clearing the ROI selection (blank-area click or **Clear Selection**) does not delete the ROI and returns the 3D preview to the full sample.

## 3. Open example2 and review the complete 55R volume

Open **File → Open Project** and choose `examples\example2` (or `--project examples\example2`). This project is the complete `55R-1W109-111` grayscale volume (2200 × 2300 × 500 voxels, uint16, 5,060,000,000 bytes) with its scan metadata only:

- Shape ZYX `[2200, 2300, 500]`, measured spacing `9.69913e-06 m` per axis, measured origin `[-4.849565e-06] m`; direction evidence is `unknown`.
- It starts with no ROI, no rock segmentation, no flow assignment and no derived exports. Draw an ROI with **Draw Cube** or **Draw Cuboid**, then run the histogram/threshold workflow and export a structure package to a new folder to generate a local verification report.
- The 3D Preview auto-samples large targets within its memory budget and displays the actual sampling step and shown shape; nothing is subsampled in quantitative analysis or export.

![Review the exported files and their verification report](assets/steps/review-package.svg)

The [structure-package guide](structure-package.md) describes how to read the arrays and interpret their geometry.
