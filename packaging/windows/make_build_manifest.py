"""Create build_info.json and BUILD_MANIFEST.json for a Windows 1.0 build."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

SOURCE_BASE_COMMIT = "9777e49762ffb0c686b99d673664f33738a12c84"
PRODUCT_VERSION = "1.0"


def _hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def source_tree_hash(repo: Path) -> str:
    digest = hashlib.sha256()
    paths = []
    for name in ("frreact_workbench", "frreact_front", "ctpro_workbench",
                 "packaging", "tools", "scripts"):
        root = repo / name
        if root.is_dir():
            paths += [p for p in root.rglob("*") if p.is_file()]
    for name in ("README.md", "CHANGELOG.md", "RELEASE_NOTES.md", "DATA_NOTES.md",
                 "requirements.txt", "requirements.lock.txt", "requirements-dev.txt",
                 "run_workbench.cmd", "Start_FRReact.cmd", "Install_FRReact_Plugin.cmd",
                 "Install_FRReact_front_Plugin.cmd", "pytest.ini",
                 "frreact_workbench/build_info.json"):
        path = repo / name
        if path.is_file():
            paths.append(path)
    for path in sorted(paths, key=lambda p: p.relative_to(repo).as_posix()):
        rel = path.relative_to(repo).as_posix()
        if ("__pycache__" in path.parts or ".pytest_cache" in path.parts
                or rel == "frreact_workbench/build_info.json"
                or rel.endswith((".pyc", ".pyo", ".pdb"))):
            continue
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(_hash_file(path).encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--build-info", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--inno-version", default="unknown")
    parser.add_argument("--python-version", default=platform.python_version())
    parser.add_argument("--pyinstaller-version", default="unknown")
    parser.add_argument("--build-id", default="")
    parser.add_argument("--output-dir", default="")
    args = parser.parse_args()

    repo = Path(args.repo).resolve()
    tree_sha = source_tree_hash(repo)
    now = datetime.now(timezone.utc)
    build_id = args.build_id or ("frreact-front-1.0-win64-%s-%s" % (
        now.strftime("%Y%m%d"), tree_sha[:12]))
    built_at = now.isoformat()
    build_info = {
        "build_id": build_id,
        "built_at": built_at,
        "source": "working-tree",
        "source_base_commit": SOURCE_BASE_COMMIT,
        "source_tree_sha256": tree_sha,
        "product_version": PRODUCT_VERSION,
        "installer_version": PRODUCT_VERSION,
        "target_platform": "Windows x64",
    }
    build_info_path = Path(args.build_info).resolve()
    build_info_path.parent.mkdir(parents=True, exist_ok=True)
    build_info_path.write_text(json.dumps(build_info, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
    manifest = {
        "schema": "frreact.build_manifest/1",
        "product": "FRReact_front",
        "platform": "FRReact",
        "product_version": PRODUCT_VERSION,
        "installer_version": PRODUCT_VERSION,
        "build_id": build_id,
        "built_at": built_at,
        "source_base_commit": SOURCE_BASE_COMMIT,
        "source_tree_sha256": tree_sha,
        "source_base_note": ("Build produced from the local working tree on top of the "
                             "published v1.0 base; it is not a claim that the old tag contains "
                             "these installer/path changes."),
        "target_platform": "Windows x64",
        "python_version": args.python_version,
        "pyinstaller_version": args.pyinstaller_version,
        "inno_setup_version": args.inno_version,
        "bundling": "PyInstaller onedir + Inno Setup per-user installer",
        "enabled_capabilities": [
            "PySide6 desktop GUI",
            "VTK/PyVista 3D preview",
            "NumPy/SciPy/scikit-image/scikit-learn CPU pipeline",
            "optional CuPy CUDA backend with bundled CUDA runtime/NVRTC",
            "offline documentation and examples",
            "optional Dragonfly Native Bridge plugin deployment",
            "per-user install/update/uninstall lifecycle",
        ],
        "signing": "unsigned; code-signing certificate not available in this build",
        "runtime_contract": {
            "install_data_root": "%LOCALAPPDATA%\\FRReact\\FRReact_front",
            "bridge_exchange_root": "%LOCALAPPDATA%\\FRReact\\FRReact_front\\bridge\\dragonfly_bridge",
            "user_projects": "user-selected project directories (preserved on uninstall)",
            "uninstall_scope": "application-owned runtime data and owned bridge files only",
        },
        "artifact_names": {
            "installer": "FRReact_front-1.0-Windows-x64-Setup.exe",
            "checksums": "SHA256SUMS.txt",
        },
    }
    manifest_path = Path(args.manifest).resolve()
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")
    print(build_id)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
