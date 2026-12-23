# Quick start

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

Example1 has a saved **Volume ROI**: select it in the ROI list and inspect the XY, XZ, and YZ views; the selected ROI gets a yellow 2D outline and becomes the 3D Preview target. Use **Clear Selection** (or click blank list area) to return the 3D target to the full sample without deleting the ROI. Example2 starts with no ROI; draw one with **Draw Cube** or **Draw Cuboid**. The status bar shows **FRReact_front v1.0**. To use the launcher, run `Start_FRReact.cmd` and choose the project from the **File** menu.

![Open an example project in FRReact](assets/steps/open-example.svg)

### 6. Check the project from the CLI

Review the volume dimensions, spacing, and ROI without editing the project.

```powershell
.\.venv\Scripts\python.exe -m frreact_workbench.cli inspect --project examples\example1
```

![Inspect the project on the command line](assets/steps/cli-inspect.svg)

## Open your own volume

### 1. Record the source geometry

Use **File → New Project** or generate a dataset manifest from the CLI. Enter the array dimensions in ZYX order, the actual data type and endianness, the header length, and the XYZ voxel spacing. Use the original acquisition information to record spacing, origin, and direction evidence. Substitute your file and measurements in the example.

```powershell
.\.venv\Scripts\python.exe -m frreact_workbench.cli init-dataset --raw 'D:\scans\volume.raw' --shape 64 128 128 --dtype uint16 --endian little --header 0 --spacing-mm 0.01 0.01 0.01 --spacing-evidence measured --out generated/dataset.json
```

![Describe a local RAW scan](assets/steps/raw-geometry.svg)

### 2. Create the project folder

For the CLI route, initialize the project from the manifest. The GUI creates the project folder as part of the new-project dialog.

```powershell
.\.venv\Scripts\python.exe -m frreact_workbench.cli init-project --manifest generated/dataset.json --out generated/my-project
```

![Link a manifest to a project](assets/steps/init-project.svg)

### 3. Open and verify the scan

Open the new folder with **File → Open Project** or the command below. Compare shape, spacing, and slice orientation with the acquisition record. Keep the source volume at the path recorded in the project.

```powershell
.\.venv\Scripts\python.exe -m frreact_workbench --project generated/my-project
```

![Review a scan or demo before analysis](assets/steps/source-identity.svg)

Continue with the [illustrated user guide](user-guide.md) or connect to [Dragonfly](dragonfly.md).
