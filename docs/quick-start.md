# Quick start

**FRReact_front** is the **A-side CT data preprocessing front-end** for the **FRReact** simulation platform (B-side): it prepares CT images, 3D structures and structure data packages for the FRReact platform. FRReact_front 是 FRReact 仿真平台的 A 端 CT 数据前处理前端：为 FRReact 平台准备 CT 图像、三维结构与结构数据包，产出结构数据包供下游 FRReact 平台（B 端）使用。

Open a CT project first, then apply the workflow to your own scan. The optional example projects work independently of Dragonfly.

## Install on Windows

[Download the Windows x64 installer](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-1.0-Windows-x64-Setup.exe) and run it under your Windows account. It includes Python and the required libraries. Open **FRReact_front** from the Start menu and [download an example project](#download-and-open-an-example-project) if you want sample data. Press **F1** to open the offline manual.

## Set up the source ZIP

### 1. Download and extract FRReact_front

Download [FRReact_front-v1.0.zip](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-v1.0.zip) from the [v1.0 release](https://github.com/FisPrObXu/FRReact_front/releases/tag/v1.0). Extract it to a writable folder and open PowerShell where `README.md` and `requirements.txt` are located. The source ZIP contains the application, tests, tools and PDF guides; example projects are not included.

![Open the release asset](assets/steps/download.svg)

### 2. Create a Python environment

Use 64-bit Python 3.10 with the Windows Python launcher.

```powershell
py -3.10 -m venv .venv
```

![Create a private Python environment](assets/steps/environment.svg)

### 3. Install dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The CUDA wheels enable optional GPU feature extraction. For a CPU-only installation that omits those wheels, remove the `cupy-cuda12x`, `nvidia-cuda-runtime-cu12`, and `nvidia-cuda-nvrtc-cu12` entries from a local copy of the requirements file and install from that copy. See [Development](development.md) for GPU selection.

![Install the pinned dependencies](assets/steps/dependencies.svg)

## Download and open an example project

The installer, source ZIP and application bundle do not include example projects. There is no **Open Example** menu, no `--example` option and no example shortcut.

### 4. Download, extract and reassemble the example parts

Download all three parts from the [v1.0 release](https://github.com/FisPrObXu/FRReact_front/releases/tag/v1.0):

- [FRReact_front-v1.0-examples-part1.zip](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-v1.0-examples-part1.zip)
- [FRReact_front-v1.0-examples-part2.zip](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-v1.0-examples-part2.zip)
- [FRReact_front-v1.0-examples-part3.zip](https://github.com/FisPrObXu/FRReact_front/releases/download/v1.0/FRReact_front-v1.0-examples-part3.zip)

Extract all three into the same writable folder so they merge into one `examples` folder, then run `examples\reassemble_examples.cmd`. The script joins `example2\dataset\volume.uint16.raw.part1`, `part2` and `part3` into `example2\dataset\volume.uint16.raw` and checks its SHA-256. Example2 is the complete `55R-1W109-111` grayscale volume (2200 × 2300 × 500 voxels, uint16, 5,060,000,000 bytes) with scan metadata only and no ROI, segmentation, flow assignment or derived exports. Example1 preserves the earlier 128³ CT crop with a saved ROI, attenuation-class phases and a legacy export. See [DATA_NOTES.md](../DATA_NOTES.md) for hashes and permissions.

![Download and reassemble the example projects](assets/steps/find-example.svg)

### 5. Open a project

In the installed app, use **File → Open Project** and choose `examples\example1` or `examples\example2`. Or from source, open the folder directly:

```powershell
.\.venv\Scripts\python.exe -m frreact_workbench --project examples\example1
```

Example2 is the complete 55R volume in its original RAW form plus its scan metadata: the reassembled array `examples\example2\dataset\volume.uint16.raw` (5,060,000,000 bytes) and `examples\example2\dataset\dataset_manifest.json`. Besides opening `examples\example2` directly, you can import that RAW yourself with **File → New Project (CT RAW)**. Fill the dialog from the example's metadata:

| Field | Enter | Source in `dataset_manifest.json` |
| --- | --- | --- |
| **RAW File** | `examples\example2\dataset\volume.uint16.raw` | `path` (`dataset/volume.uint16.raw`) |
| **shape ZYX** | `2200 2300 500` | `shape_zyx` |
| **dtype** | `uint16` | `dtype` |
| **Byte Order** | `little` | `endianness: "<"` |
| **Document header bytes** | `0` | `header_bytes` |
| **Pixmap Space** | `0.00969913` | `spacing_m_xyz: [9.69913e-06, 9.69913e-06, 9.69913e-06]` m |
| **Spacing Unit** | `mm` | spacing converted from metres |
| **Spacing Evidence Level** | `measured` | `spacing_evidence` |

Pick any unused **Project name** and an existing **Parent Directory**; the new project folder must not exist yet, so do not reuse `examples\example2`. Size check: `0 + 2200 × 2300 × 500 × 2 = 5,060,000,000` bytes, matching the reassembled RAW. See [Open your own volume](#open-your-own-volume) for what each field means.

Example1 has a saved **Volume ROI**: select it in the ROI list and inspect the XY, XZ, and YZ views; the selected ROI gets a yellow 2D outline and becomes the 3D Preview target. Use **Clear Selection** (or click blank list area) to return the 3D target to the full sample without deleting the ROI. Example2 starts with no ROI; draw one with **Draw Cube** or **Draw Cuboid**. The status bar shows **FRReact_front v1.0**. To use the launcher, run `Start_FRReact.cmd` and choose the project from the **File** menu.

![Open an example project in FRReact](assets/steps/open-example.svg)

### 6. Check the project from the CLI

Review the volume dimensions, spacing, and ROI without editing the project.

```powershell
.\.venv\Scripts\python.exe -m frreact_workbench.cli inspect --project examples\example1
```

![Inspect the project on the command line](assets/steps/cli-inspect.svg)

## Open your own volume

A local `.raw` volume is registered read-only: FRReact stores the file path and the geometry you enter, and never modifies the source file. Use **File → New Project** in the desktop app, or record the same information from the command line in a source checkout.

### 1. Fill in the New Project (CT RAW) dialog

Press **Ctrl+N** or choose **File → New Project** to open the **New Project (CT RAW)** dialog. Fill every field from the dataset's own metadata (for example the reconstruction `Reconstruct.txt` or a companion `dataset_manifest.json`); never keep the dialog defaults as a substitute for missing metadata.

| Field | What it is | Where the value comes from |
| --- | --- | --- |
| **Project name** | Name of the project folder created under **Parent Directory**. | Your choice; unsupported filename characters are removed and the folder must not already exist. |
| **RAW File** | Existing scan file, opened read-only. | Click **Browse...** to pick the file. The dialog lists `RAW (*.raw)`; switch the filter to `all files (*)` for other extensions. |
| **shape ZYX (space separated)** | Voxel counts `Z Y X` in that order: Z is the slowest axis and X the fastest, matching C-order storage `[Z][Y][X]`. | Acquisition or reconstruction metadata. |
| **dtype** | Voxel element type: `uint16`, `uint8`, `int16`, `uint32` or `float32`. | Acquisition or reconstruction metadata (for example a flag stating the output is unsigned 16-bit). |
| **Byte Order** | `little` or `big` endianness of each stored sample. | Reconstruction or converter metadata. |
| **Document header bytes** | Bytes at the start of the file before voxel `(0, 0, 0)`; use `0` for a headerless raw array. | Reconstruction metadata, confirmed by the file-size check below. |
| **Pixmap Space** | Voxel spacing in the selected unit. One value is applied to X, Y and Z. | Acquisition or reconstruction metadata (for example `VoxelDis`). |
| **Spacing Unit** | `mm` or `m`. FRReact converts millimetres to metres internally. | Unit of the spacing value. |
| **Spacing Evidence Level** | `measured`, `inferred`, `assumed` or `unknown`. | Use `measured` when the spacing is read from calibrated reconstruction metadata, `inferred` when derived indirectly, `assumed` when unsupported, and `unknown` when not recorded. The dialog default is `inferred`. |
| **Parent Directory** | Existing folder that will receive the new project folder `Parent Directory\Project name`. | Click **Browse...** and select a writable folder. Do not pre-create the project folder. |

The last row, **Directory of items to be created**, is read-only: it previews the target path and marks it **(New)** or **Exists**. Click **OK** to create the project folder and open it.

**File-size check.** Before creating the project, confirm that the geometry matches the actual file size:

```
file_size_bytes = header_bytes + Z × Y × X × itemsize
```

Here `itemsize` is 1 for `uint8`, 2 for `uint16` and `int16`, 4 for `uint32` and `float32`. When the project opens, FRReact compares the file size with this expected value and stops with `RAW size does not match: file ... bytes, manifest expects ... bytes` if they differ. A mismatch means at least one of header bytes, shape, dtype or byte order is wrong.

**Example: a 55R-1W109-111 reconstruction folder.** `Reconstruct.txt` records `VoxelX=500`, `VoxelY=2200`, `VoxelZ=2200`, `VoxelDis=0.00969913` (mm) and `needSaveAsUshort=1`. The reconstructed file is `FdkRecon-ushort-500x2200x2200.raw` (4,840,000,000 bytes). Enter:

| Field | Value | Reason |
| --- | --- | --- |
| **Project name** | `55R-1W109-111_500x2200x2200` (or another unused name) | Free choice. |
| **RAW File** | `FdkRecon-ushort-500x2200x2200.raw` | The reconstructed 16-bit volume. |
| **shape ZYX** | `2200 2200 500` | `VoxelZ VoxelY VoxelX`. The file name lists X × Y × Z (`500x2200x2200`) and must not be copied as ZYX. |
| **dtype** | `uint16` | `needSaveAsUshort=1`. |
| **Byte Order** | `little` | Little-endian reconstruction output; the complete 55R example manifest records `endianness: "<"`. |
| **Document header bytes** | `0` | The reconstructed RAW is headerless. `CTFileHeadSize=9494` in `Reconstruct.txt` is the projection input header, not this volume. |
| **Pixmap Space** | `0.00969913` | `VoxelDis`. |
| **Spacing Unit** | `mm` | `VoxelDis` is in millimetres. |
| **Spacing Evidence Level** | `measured` | Taken from the reconstruction geometry. |
| **Parent Directory** | a folder you choose | The project folder is created inside it. |

Size check: `0 + 2200 × 2200 × 500 × 2 = 4,840,000,000` bytes, exactly the file size. The complete 55R example project (`example2`, shape `2200 2300 500`) is imported the same way from its own metadata; see [Download and open an example project](#download-and-open-an-example-project).

### 2. Record the manifest from the CLI (source checkout)

The same fields can be written from a source checkout. Enter the array dimensions in ZYX order, the actual data type and endianness, the header length, and the XYZ voxel spacing. Use the original acquisition information to record spacing, origin, and direction evidence. Substitute your file and measurements in the example.

```powershell
.\.venv\Scripts\python.exe -m frreact_workbench.cli init-dataset --raw 'D:\scans\volume.raw' --shape 64 128 128 --dtype uint16 --endian little --header 0 --spacing-mm 0.01 0.01 0.01 --spacing-evidence measured --out generated/dataset.json
```

![Describe a local RAW scan](assets/steps/raw-geometry.svg)

Initialize the project from the manifest:

```powershell
.\.venv\Scripts\python.exe -m frreact_workbench.cli init-project --manifest generated/dataset.json --out generated/my-project
```

![Link a manifest to a project](assets/steps/init-project.svg)

### 3. Open and verify the scan

The GUI dialog opens the new project as soon as it is created. For a CLI-created project, open the folder with **File → Open Project** or the command below. Compare shape, spacing, and slice orientation with the acquisition record. Keep the source volume at the path recorded in the project.

```powershell
.\.venv\Scripts\python.exe -m frreact_workbench --project generated/my-project
```

![Review a scan or demo before analysis](assets/steps/source-identity.svg)

Continue with the [illustrated user guide](user-guide.md) or connect to [Dragonfly](dragonfly.md).
