# FRReact_front 1.0 Windows x64 — build notes

## Prerequisites (build machine only)

- Windows x64.
- Official Python 3.10.11 x64 installed independently of Dragonfly (for example `%LOCALAPPDATA%\Programs\Python\Python310`).
- Inno Setup 6.7.3 (`ISCC.exe`).
- Build tools installed in a dedicated virtual environment:

```powershell
python -m venv C:\FRReactBuild\venv310
C:\FRReactBuild\venv310\Scripts\python.exe -m pip install -r requirements-build.lock.txt
```

The frozen runtime is built from this independent Python environment and the
locked PyPI wheels.  It does not copy Dragonfly, its Python environment, the
user profile, or the development checkout's `.venv`.

## Build command

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools\build_windows_installer.ps1 `
  -PythonExe C:\FRReactBuild\venv310\Scripts\python.exe
```

Useful optional parameters:

- `-BuildId <id>`: assign a distinguishable build ID for a 1.0 update test.
- `-SkipSmoke`: skip frozen diagnostics/self-test during build.
- `-SkipInstaller`: stop after the PyInstaller onedir bundle.

Outputs are written under `dist\windows`:

- `FRReact_front-1.0-Windows-x64-Setup.exe`
- `BUILD_MANIFEST.json`
- `SHA256SUMS.txt`
- `frozen_diagnostics.json`
- `frozen_self_test.json` (when the build script's self-test step is enabled)
- `docs\FRReact_front_1.0_Install_Update_Uninstall.md`
- `docs\THIRD_PARTY_LICENSES.txt`

Intermediate PyInstaller output and the install manifest are under
`build\windows`; they are build artifacts and are not user research data.

## Current build boundaries

- The installer is unsigned unless a signing step is added externally; a
  certificate/identity is required for public Authenticode signing.
- The source baseline is the published v1.0 commit
  `9777e49762ffb0c686b99d673664f33738a12c84` plus the local working-tree
  installer/path changes.  The new build ID and `source_tree_sha256` are
  recorded honestly in `BUILD_MANIFEST.json`; this does not rewrite the old tag.
- A clean-VM installation and real-Dragonfly host verification must be
  recorded separately by the accepting operator; they are not implied by a
  successful PyInstaller compile.
