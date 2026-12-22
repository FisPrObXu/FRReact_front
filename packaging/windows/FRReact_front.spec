# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller onedir specification for FRReact_front 1.0 Windows x64."""
import os
import site
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all, collect_submodules

ROOT = Path(os.environ.get("FRREACT_SOURCE_ROOT") or
            Path(SPECPATH).resolve().parents[2]).resolve()
BUILD_INFO = Path(os.environ.get("FRREACT_BUILD_INFO_FILE") or
                  ROOT / "frreact_workbench" / "build_info.json").resolve()
ICON = Path(os.environ.get("FRREACT_APP_ICON") or
            ROOT / "packaging" / "windows" / "frreact_front.ico").resolve()
VERSION_FILE = ROOT / "packaging" / "windows" / "version_info.txt"
ENTRY = ROOT / "packaging" / "windows" / "frreact_front_entry.py"

datas = []
binaries = []


def add_data(src: Path, dest: str) -> None:
    if src.is_dir():
        datas.append((str(src), dest))
    elif src.is_file():
        datas.append((str(src), dest))


# Read-only bundled resources and first-party data.
add_data(ROOT / "docs", "docs")
add_data(ROOT / "examples", "examples")
add_data(ROOT / "frreact_workbench" / "schemas", "frreact_workbench/schemas")
add_data(ROOT / "frreact_workbench" / "_version.py", "frreact_workbench")
add_data(ROOT / "frreact_workbench" / "dragonfly" / "frreact_dragonfly_bridge.py",
         "frreact_workbench/dragonfly")
for name in ("FRReactBridge.py", "mainform_frreact_bridge.py", "__init__.py"):
    add_data(ROOT / "frreact_workbench" / "dragonfly" / "plugin" / name,
             "frreact_workbench/dragonfly/plugin")
for name in ("install_frreact_plugin.ps1", "product_version.ps1"):
    add_data(ROOT / "tools" / name, "tools")
for name in ("Install_FRReact_Plugin.cmd", "Install_FRReact_front_Plugin.cmd",
             "README.md", "CHANGELOG.md", "RELEASE_NOTES.md", "DATA_NOTES.md",
             "requirements.txt", "requirements.lock.txt", "requirements-dev.txt"):
    add_data(ROOT / name, ".")
add_data(ROOT / "exports" / "dragonfly_bridge" / "README.txt",
         "exports/dragonfly_bridge")
add_data(ROOT / "packaging" / "windows" / "THIRD_PARTY_LICENSES.txt", ".")
add_data(BUILD_INFO, "frreact_workbench")

hiddenimports = []
for package in ("frreact_workbench.core", "frreact_workbench.gui",
                "frreact_workbench.ase", "frreact_workbench.dragonfly"):
    try:
        hiddenimports += collect_submodules(
            package, filter=lambda name: ".dragonfly.plugin" not in name)
    except Exception:
        pass
for package in ("frreact_workbench", "frreact_front", "ctpro_workbench"):
    try:
        hiddenimports += collect_submodules(
            package, filter=lambda name: ".dragonfly.plugin" not in name)
    except Exception:
        pass

# PyVista/VTK and PySide6 hooks are supplied by pyinstaller-hooks-contrib.
# Explicitly collect the CuPy Python package and the nvidia CUDA runtime DLLs
# because CuPy loads them lazily at runtime.
try:
    cupy_data, cupy_bins, cupy_hidden = collect_all("cupy")
    datas += cupy_data
    binaries += cupy_bins
    hiddenimports += cupy_hidden
except Exception:
    pass
try:
    fast_data, fast_bins, fast_hidden = collect_all("fastrlock")
    datas += fast_data
    binaries += fast_bins
    hiddenimports += fast_hidden
except Exception:
    pass
hiddenimports += ["fastrlock", "fastrlock.rlock"]

for site_dir in site.getsitepackages():
    nvidia = Path(site_dir) / "nvidia"
    if not nvidia.is_dir():
        continue
    for path in nvidia.rglob("*.dll"):
        rel = path.parent.relative_to(Path(site_dir))
        binaries.append((str(path), str(rel)))
    for path in nvidia.rglob("*.pyd"):
        rel = path.parent.relative_to(Path(site_dir))
        binaries.append((str(path), str(rel)))
    # CuPy JIT-compiles kernels with NVRTC at runtime; the CUDA headers
    # (for example vector_types.h) must travel next to the bundled runtime
    # so CUDA_PATH/include resolves inside the installed application.
    for pattern in ("*.h", "*.hpp", "*.cuh"):
        for path in nvidia.rglob(pattern):
            rel = path.parent.relative_to(Path(site_dir))
            datas.append((str(path), str(rel)))
    # CuPy loads many compiled backend modules lazily through its own
    # soft-link/backend loader.  PyInstaller cannot discover those from
    # ordinary imports, so enumerate every extension module explicitly.
    for package in ("cupy", "cupy_backends", "cupyx"):
        package_dir = Path(site_dir) / package
        if not package_dir.is_dir():
            continue
        for path in package_dir.rglob("*.pyd"):
            parts = list(path.relative_to(Path(site_dir)).parts)
            parts[-1] = path.name.split(".", 1)[0]
            hiddenimports.append(".".join(parts))

# Do not drag development/test tools into the desktop runtime.
excludes = ["pytest", "_pytest", "IPython", "jupyter", "notebook",
            "tkinter", "PyQt5", "PyQt6", "PySide2"]

a = Analysis(
    [str(ENTRY)],
    pathex=[str(ROOT)],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="FRReact_front",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch="x86_64",
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ICON) if ICON.is_file() else None,
    version=str(VERSION_FILE) if VERSION_FILE.is_file() else None,
    contents_directory=".",
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="FRReact_front",
)
