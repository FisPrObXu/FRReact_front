"""Central path resolution for source runs and the frozen Windows application.

The installed application treats its installation directory as read-only
resources.  User projects stay in directories chosen by the user; settings,
recent-project records, caches, logs, temporary files and the Dragonfly bridge
exchange live under ``%LOCALAPPDATA%\\FRReact\\FRReact_front``.

Tests and portable diagnostics can redirect the app-data root with
``FRREACT_FRONT_APP_DATA`` and force installed-path semantics with
``FRREACT_FRONT_INSTALLED=1``.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import site
import stat
import sys
import tempfile
from typing import List, Optional, Tuple

ORG_NAME = "FRReact"
APP_NAME = "FRReact_front"
APP_DATA_ENV = "FRREACT_FRONT_APP_DATA"
INSTALLED_ENV = "FRREACT_FRONT_INSTALLED"
PROJECT_PARENT_ENV = "FRREACT_FRONT_DEFAULT_PROJECT_DIR"
EXAMPLES_DIR_ENV = "FRREACT_FRONT_EXAMPLES_DIR"
BRIDGE_ROOT_ENV = "FRREACT_FRONT_BRIDGE_ROOT"
OWNER_MARKER = "install_owner.json"
OWNER_SCHEMA = "frreact.install_owner/1"


def _flag(name: str) -> bool:
    return str(os.environ.get(name, "")).strip().lower() in (
        "1", "true", "yes", "on")


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def is_installed_layout() -> bool:
    return is_frozen() or _flag(INSTALLED_ENV)


def install_root() -> str:
    """Directory containing the executable (frozen) or repository root (source)."""
    if is_frozen():
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir,
                                        os.pardir))


def resource_root() -> str:
    """Read-only bundled resources.

    PyInstaller onedir exposes bundled data at ``sys._MEIPASS`` (normally the
    ``_internal`` directory); a source checkout uses the repository root.
    """
    if is_frozen():
        return os.path.abspath(getattr(sys, "_MEIPASS", install_root()))
    return install_root()


def resource_path(*parts: str) -> str:
    return os.path.join(resource_root(), *parts)


def _local_app_data() -> str:
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA")
        if not base:
            base = os.path.join(os.path.expanduser("~"), "AppData", "Local")
        return base
    if sys.platform == "darwin":
        return os.path.join(os.path.expanduser("~"), "Library", "Application Support")
    return os.environ.get("XDG_DATA_HOME") or os.path.join(
        os.path.expanduser("~"), ".local", "share")


def app_data_root() -> str:
    override = os.environ.get(APP_DATA_ENV)
    if override and override.strip():
        return os.path.abspath(override.strip())
    return os.path.join(_local_app_data(), ORG_NAME, APP_NAME)


def settings_dir() -> str:
    return os.path.join(app_data_root(), "settings")


def settings_file() -> str:
    return os.path.join(settings_dir(), "settings.json")


def cache_dir() -> str:
    return os.path.join(app_data_root(), "cache")


def logs_dir() -> str:
    return os.path.join(app_data_root(), "logs")


def log_file() -> str:
    return os.path.join(logs_dir(), "frreact_front.log")


def temp_root() -> str:
    return os.path.join(app_data_root(), "tmp")


def state_dir() -> str:
    return os.path.join(app_data_root(), "state")


def recent_dir() -> str:
    return os.path.join(app_data_root(), "recent")


def owner_marker_path() -> str:
    return os.path.join(state_dir(), OWNER_MARKER)


def bridge_exchange_root() -> str:
    override = os.environ.get(BRIDGE_ROOT_ENV)
    if override and override.strip():
        return os.path.abspath(override.strip())
    if is_installed_layout():
        return os.path.join(app_data_root(), "bridge", "dragonfly_bridge")
    return os.path.join(install_root(), "exports", "dragonfly_bridge")


def documents_dir() -> str:
    if os.name == "nt":
        try:
            import ctypes
            from ctypes import wintypes

            class GUID(ctypes.Structure):
                _fields_ = [("Data1", wintypes.DWORD),
                            ("Data2", wintypes.WORD),
                            ("Data3", wintypes.WORD),
                            ("Data4", ctypes.c_ubyte * 8)]

            folder_id = GUID(0xFDD39AD0, 0x238F, 0x46AF,
                             (ctypes.c_ubyte * 8)(0xAD, 0xB4, 0x6C, 0x85,
                                                 0x48, 0x03, 0x69, 0xC7))
            out = ctypes.c_wchar_p()
            result = ctypes.windll.shell32.SHGetKnownFolderPath(
                ctypes.byref(folder_id), 0, None, ctypes.byref(out))
            if result == 0 and out.value:
                value = out.value
                ctypes.windll.ole32.CoTaskMemFree(out)
                return os.path.abspath(value)
        except Exception:
            pass
        base = os.environ.get("USERPROFILE") or os.path.expanduser("~")
        return os.path.join(base, "Documents")
    return os.path.join(os.path.expanduser("~"), "Documents")


def default_project_parent() -> str:
    override = os.environ.get(PROJECT_PARENT_ENV)
    if override and override.strip():
        return os.path.abspath(override.strip())
    return os.path.join(documents_dir(), ORG_NAME, "projects")


def bundled_examples_root() -> str:
    """Read-only examples shipped with the source tree or frozen app."""
    return resource_path("examples")


def default_examples_root() -> str:
    """Writable user root for copies opened from the bundled examples."""
    override = os.environ.get(EXAMPLES_DIR_ENV)
    if override and override.strip():
        return os.path.abspath(override.strip())
    return os.path.join(documents_dir(), ORG_NAME, "examples")


def example_names() -> List[str]:
    root = bundled_examples_root()
    return [name for name in ("example1", "example2")
            if os.path.isfile(os.path.join(root, name, "project.json"))]


def example_source_dir(name: str) -> str:
    if name not in ("example1", "example2"):
        raise ValueError("Unknown bundled example: %s" % name)
    source = os.path.join(bundled_examples_root(), name)
    if not os.path.isfile(os.path.join(source, "project.json")):
        raise FileNotFoundError("Bundled example is missing: %s" % source)
    return source


def example_fingerprint(source_dir: str) -> str:
    """Stable fingerprint of the bundled example's identity/data files."""
    digest = hashlib.sha256()
    for rel in ("project.json", os.path.join("dataset", "dataset_manifest.json")):
        path = os.path.join(source_dir, rel)
        digest.update(rel.replace(os.sep, "/").encode("utf-8"))
        if os.path.isfile(path):
            with open(path, "rb") as handle:
                digest.update(handle.read())
        else:
            digest.update(b"<missing>")
    return digest.hexdigest()


def _ensure_writable_tree(root: str) -> None:
    for current, dirs, files in os.walk(root):
        for name in dirs + files:
            path = os.path.join(current, name)
            try:
                os.chmod(path, os.stat(path).st_mode | stat.S_IWRITE)
            except OSError:
                pass


def prepare_example_copy(name: str, target_root: Optional[str] = None) -> Tuple[str, bool]:
    """Copy a bundled example into a writable user folder and return its path.

    The bundled resource is never opened directly.  If the user already has a
    copy of the same bundled version it is reused (including any user edits);
    when the bundled example content changes on upgrade, the stale copy is
    refreshed so the installed release always opens the shipped example.
    Returns ``(project_dir, freshly_copied)``.
    """
    source = example_source_dir(name)
    fingerprint = example_fingerprint(source)
    root = os.path.abspath(target_root or default_examples_root())
    os.makedirs(root, exist_ok=True)
    target = os.path.join(root, name)
    marker = os.path.join(target, ".frreact_example_source.json")
    if os.path.isdir(target) and os.path.isfile(os.path.join(target, "project.json")):
        try:
            with open(marker, "r", encoding="utf-8-sig") as handle:
                doc = json.load(handle)
            if doc.get("fingerprint") == fingerprint:
                _ensure_writable_tree(target)
                return target, False
        except Exception:  # noqa: BLE001
            pass
        shutil.rmtree(target)
    shutil.copytree(source, target)
    _ensure_writable_tree(target)
    payload = {
        "name": name,
        "fingerprint": fingerprint,
        "source": source,
        "schema": "frreact.example_copy/1",
    }
    with open(marker, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return target, True


def default_handoff_root(project_root: Optional[str] = None) -> str:
    """User-visible delivery root; never an uninstall-cleaned app-data folder."""
    if is_installed_layout():
        if project_root:
            return os.path.join(os.path.abspath(project_root), "handoff_exports")
        return os.path.join(documents_dir(), ORG_NAME, "handoff")
    return os.path.join(install_root(), "exports", "handoff")


def _site_roots() -> List[str]:
    roots: List[str] = []
    candidates = [sys.prefix, getattr(sys, "base_prefix", "")] + list(
        site.getsitepackages() if hasattr(site, "getsitepackages") else [])
    for path in candidates:
        if path and path not in roots:
            roots.append(path)
    return roots


def cuda_dll_dirs() -> List[str]:
    """Directories containing bundled or environment CUDA runtime DLLs."""
    roots: List[str] = []
    for base in (resource_root(), install_root()):
        for sub in (os.path.join("runtime", "cuda", "bin"), "nvidia"):
            candidate = os.path.join(base, sub)
            if os.path.isdir(candidate) and candidate not in roots:
                roots.append(candidate)
    for base in _site_roots():
        for sub in ("nvidia", os.path.join("Lib", "site-packages", "nvidia")):
            candidate = os.path.join(base, sub)
            if os.path.isdir(candidate) and candidate not in roots:
                roots.append(candidate)
    dirs: List[str] = []
    seen = set()
    for root in roots:
        if os.path.basename(root) == "bin":
            candidates = [root]
        else:
            candidates = []
            for current, _dirs, files in os.walk(root):
                if any(name.lower().endswith(".dll") for name in files):
                    candidates.append(current)
        for path in candidates:
            absolute = os.path.abspath(path)
            if absolute not in seen:
                seen.add(absolute)
                dirs.append(absolute)
    return sorted(dirs)


def ensure_app_dirs() -> str:
    root = app_data_root()
    for path in (root, settings_dir(), cache_dir(), logs_dir(), temp_root(),
                 state_dir(), recent_dir(), bridge_exchange_root()):
        os.makedirs(path, exist_ok=True)
    return root


def configure_process_environment() -> str:
    """Redirect process-local caches/temp to the application-owned directories."""
    root = ensure_app_dirs()
    temp = temp_root()
    cache = cache_dir()
    os.environ[APP_DATA_ENV] = root
    os.environ["TEMP"] = temp
    os.environ["TMP"] = temp
    os.environ["TMPDIR"] = temp
    os.environ["MPLCONFIGDIR"] = os.path.join(cache, "matplotlib")
    os.environ["JOBLIB_TEMP_FOLDER"] = os.path.join(temp, "joblib")
    os.environ["CUDA_CACHE_PATH"] = os.path.join(cache, "cuda")
    os.environ["PYVISTA_USERDATA_PATH"] = os.path.join(cache, "pyvista")
    os.environ["XDG_CACHE_HOME"] = cache
    for path in (os.environ["MPLCONFIGDIR"], os.environ["JOBLIB_TEMP_FOLDER"],
                 os.environ["CUDA_CACHE_PATH"], os.environ["PYVISTA_USERDATA_PATH"]):
        os.makedirs(path, exist_ok=True)
    tempfile.tempdir = temp
    return root


__all__ = [
    "ORG_NAME", "APP_NAME", "APP_DATA_ENV", "INSTALLED_ENV",
    "PROJECT_PARENT_ENV", "EXAMPLES_DIR_ENV", "BRIDGE_ROOT_ENV",
    "OWNER_MARKER", "OWNER_SCHEMA",
    "is_frozen", "is_installed_layout", "install_root", "resource_root",
    "resource_path", "app_data_root", "settings_dir", "settings_file",
    "cache_dir", "logs_dir", "log_file", "temp_root", "state_dir", "recent_dir",
    "owner_marker_path", "bridge_exchange_root", "documents_dir",
    "default_project_parent", "default_examples_root", "bundled_examples_root",
    "example_names", "example_source_dir", "example_fingerprint",
    "prepare_example_copy", "default_handoff_root", "cuda_dll_dirs",
    "ensure_app_dirs", "configure_process_environment",
]
