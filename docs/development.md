# Development

Run commands from the repository root with the environment set up in the [quick start](quick-start.md).

### 1. Check the CLI help

```powershell
.\.venv\Scripts\python.exe -m frreact_workbench.cli --help
```

![Find the CLI entry points](assets/steps/cli-help.svg)

### 2. Run the regression suite

```powershell
.\.venv\Scripts\python.exe -m pytest
```

![Run the regression suite](assets/steps/pytest.svg)


The tests cover raw and linked volumes, region geometry, 2D/3D interaction, hydraulic mapping, bridge behavior, and package verification. The suite uses an offscreen Qt platform by default. Live Dragonfly validation requires a separate Dragonfly installation and the relevant data.

| Area | Location |
| --- | --- |
| Desktop window, dialogs, and viewers | [`frreact_workbench/gui/`](../frreact_workbench/gui) |
| Volume, ROI, hydraulic, and export logic | [`frreact_workbench/core/`](../frreact_workbench/core) |
| Feature extraction and prediction | [`frreact_workbench/ase/`](../frreact_workbench/ase) |
| Dragonfly plugin and host | [`frreact_workbench/dragonfly/`](../frreact_workbench/dragonfly) |
| Validation scripts | [`scripts/`](../scripts) |
| Regression tests | [`tests/`](../tests) |

Use `ase-predict`, `ase-query`, and `ase-status` with an existing active model to predict classes/uncertainty, export uncertain candidate locations, and inspect the model library. Generic API `frreact_workbench.ase.pipeline.train_from_samples` trains from explicit coordinate/label arrays. Use `export-structure` for the normal structure export and `export-structure-stream` for the resumable path. Each subcommand has its own `--help`.

## Build a release

Maintain the project on `main`. Keep the [Releases page](https://github.com/FisPrObXu/FRReact_front/releases) focused on the current Windows installer, matching source ZIP and the three split example-project assets. Verify downloads before retiring an older package. Keep older tags in Git for traceability.

The Windows installer requires additional packaging files from the build environment. The command below builds the source ZIP.

The component version comes from `frreact_workbench/_version.py`. From a clean checkout, run the following commands in PowerShell. The build includes the checked-in guides; the optional example projects are distributed separately as release assets (see [DATA_NOTES.md](../DATA_NOTES.md)). To refresh the PDF guides after editing the Markdown, use `python -B scripts/render_frreact_docs.py` with Microsoft Edge before committing the documentation.

    .\tools\build_portable_release.ps1 -SkipRuntime -SourceCommit (git rev-parse HEAD)

Use a fresh output folder for each build. The `frreact_front` command and import path use the same implementation as `frreact_workbench`.

## Compute backend

Choose **3D-ASE → GPU activity** to review recent operations. Set `FRREACT_FRONT_GPU_BACKEND` to select auto, cpu or gpu. Optional CUDA features use CuPy. Set `FRREACT_GPU_PREFERRED_NAME` to the exact name of a supported device if it differs from the reference RTX 4070 Ti. Use the application's backend diagnostics to confirm the selected device or CPU fallback. Windows graphics preferences can control which adapter Qt/VTK uses independently of CUDA.

![Check the selected compute backend](assets/steps/gpu-choice.svg)

Run regression tests after editing schemas, array serialization, or bridge messages. Preserve the on-disk fields and protocol values that existing projects and clients use.
