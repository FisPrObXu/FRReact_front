"""Install ownership, update preservation, and safe uninstall cleanup."""
from __future__ import annotations

import hashlib
import json
import os
import stat
import sys
import uuid
from datetime import datetime, timezone
from typing import Dict, List, Optional

from . import app_paths

OWNER_SCHEMA = app_paths.OWNER_SCHEMA
BRIDGE_INSTALL_SCHEMA = "frreact.bridge_install/1"
_REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _read_json(path: str) -> Optional[Dict]:
    try:
        with open(path, "r", encoding="utf-8-sig") as handle:
            value = json.load(handle)
        return value if isinstance(value, dict) else None
    except (OSError, ValueError):
        return None


def _write_json(path: str, payload: Dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = "%s.tmp.%s" % (path, uuid.uuid4().hex[:8])
    with open(tmp, "x", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def _same_path(left: str, right: str) -> bool:
    return os.path.normcase(os.path.abspath(left)) == os.path.normcase(
        os.path.abspath(right))


def _sha256(path: str) -> Optional[str]:
    try:
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


def _inside(path: str, root: str) -> bool:
    try:
        return os.path.commonpath([os.path.abspath(root), os.path.abspath(path)]) == os.path.abspath(root)
    except ValueError:
        return False


def _is_reparse(path: str) -> bool:
    try:
        info = os.lstat(path)
        attrs = getattr(info, "st_file_attributes", 0)
        return bool(attrs & _REPARSE) or stat.S_ISLNK(info.st_mode)
    except OSError:
        return False


def init_install(install_root: str, build_id: str = "", product_version: str = "") -> Dict:
    """Create/update the install-owner marker without touching user projects."""
    app_paths.ensure_app_dirs()
    install_root = os.path.abspath(install_root)
    marker_path = app_paths.owner_marker_path()
    existing = _read_json(marker_path) or {}
    instance_id = existing.get("install_instance_id") or ("inst_" + uuid.uuid4().hex)
    payload = {
        "schema": OWNER_SCHEMA,
        "install_instance_id": instance_id,
        "installed_root": install_root,
        "product": app_paths.APP_NAME,
        "product_version": product_version or "1.0",
        "build_id": build_id or "",
        "updated_at": _now(),
        "created_at": existing.get("created_at") or _now(),
        "owner": "frreact_front_windows_installer",
    }
    _write_json(marker_path, payload)
    return payload


def _safe_remove_tree(root: str, target: str, report: Dict) -> None:
    """Remove files/dirs under ``root`` without following symlinks/junctions."""
    if not _inside(target, root) or _same_path(target, root):
        report["skipped"].append({"path": target, "reason": "outside_app_data"})
        return
    if _is_reparse(target):
        report["remaining"].append({"path": target, "reason": "reparse_point"})
        return
    try:
        entries = list(os.scandir(target))
    except FileNotFoundError:
        return
    except OSError as exc:
        report["errors"].append({"path": target, "error": str(exc)})
        return
    for entry in entries:
        path = entry.path
        if _is_reparse(path):
            report["remaining"].append({"path": path, "reason": "reparse_point"})
            continue
        try:
            if entry.is_dir(follow_symlinks=False):
                _safe_remove_tree(root, path, report)
                try:
                    os.rmdir(path)
                except OSError:
                    pass
            else:
                os.remove(path)
        except OSError as exc:
            report["errors"].append({"path": path, "error": str(exc)})
    try:
        os.rmdir(target)
    except OSError:
        if os.path.isdir(target) and not _is_reparse(target):
            report["remaining"].append({"path": target, "reason": "not_empty"})


def _cleanup_bridge(report: Dict) -> None:
    bridge_dir = os.path.join(app_paths.app_data_root(), "bridge")
    manifest_path = os.path.join(bridge_dir, "bridge_install.json")
    manifest = _read_json(manifest_path)
    if not manifest or manifest.get("schema") != BRIDGE_INSTALL_SCHEMA:
        return
    instance_id = manifest.get("install_instance_id")
    for deployment in manifest.get("deployments") or []:
        plugin_dir = str(deployment.get("plugin_dir") or "")
        if not plugin_dir:
            continue
        # Only remove a plugin folder inside a Comet\Dragonfly* profile.
        normalized = os.path.normcase(os.path.abspath(plugin_dir))
        if "\\comet\\" not in normalized or "\\pythonuserextensions\\plugins\\frreactbridge" not in normalized:
            report["bridge_skipped"].append(plugin_dir)
            continue
        if _is_reparse(plugin_dir):
            report["bridge_remaining"].append({"path": plugin_dir, "reason": "reparse_point"})
            continue
        files = deployment.get("files") or {}
        for name, expected in files.items():
            if os.path.basename(name) != name:
                continue
            path = os.path.join(plugin_dir, name)
            if not _inside(path, plugin_dir) or _is_reparse(path):
                continue
            actual = _sha256(path)
            if actual is None:
                continue
            if actual.lower() == str(expected).lower():
                try:
                    os.remove(path)
                    report["bridge_removed"].append(path)
                except OSError as exc:
                    report["bridge_errors"].append({"path": path, "error": str(exc)})
            else:
                report["bridge_remaining"].append({"path": path, "reason": "hash_modified"})
        info_path = os.path.join(plugin_dir, "install_info.json")
        info = None if _is_reparse(info_path) else _read_json(info_path)
        if info and instance_id and info.get("install_instance_id") == instance_id:
            try:
                os.remove(info_path)
            except OSError as exc:
                report["bridge_errors"].append({"path": info_path, "error": str(exc)})
        elif os.path.isfile(info_path):
            report["bridge_remaining"].append({"path": info_path, "reason": "not_owned"})
        try:
            os.rmdir(plugin_dir)  # only removes the folder if now empty
        except OSError:
            if os.path.isdir(plugin_dir):
                report["bridge_remaining"].append({"path": plugin_dir, "reason": "not_empty"})


def _manifest_files(payload: Optional[Dict]) -> Dict[str, Optional[str]]:
    if not payload:
        return {}
    files = payload.get("files") if isinstance(payload, dict) else None
    out: Dict[str, Optional[str]] = {}
    if isinstance(files, list):
        for item in files:
            if isinstance(item, str) and item:
                out[item.replace("\\", "/")] = None
            elif isinstance(item, dict) and item.get("path"):
                out[str(item["path"]).replace("\\", "/")] = item.get("sha256")
    elif isinstance(files, dict):
        for path, info in files.items():
            out[str(path).replace("\\", "/")] = (
                info.get("sha256") if isinstance(info, dict) else info)
    return out


def prune_old_files(install_root: str, old_manifest_path: str,
                    new_manifest_path: str,
                    report_path: Optional[str] = None) -> Dict:
    """Delete only obsolete files recorded by the previous install manifest."""
    install_root = os.path.abspath(install_root)
    old_files = _manifest_files(_read_json(old_manifest_path))
    new_files = _manifest_files(_read_json(new_manifest_path))
    report: Dict = {
        "schema": "frreact.prune_old_files/1",
        "checked_at": _now(),
        "install_root": install_root,
        "removed": [],
        "retained": [],
        "errors": [],
        "status": "ok",
    }
    if not old_files or not new_files:
        report["status"] = "skipped"
        report["errors"].append({"error": "old or new install manifest missing/invalid"})
        _write_report(report_path, report)
        return report
    for rel, expected in sorted(old_files.items()):
        if rel in new_files:
            continue
        candidate = os.path.abspath(os.path.join(install_root, rel))
        if not _inside(candidate, install_root) or _same_path(candidate, install_root):
            report["retained"].append({"path": rel, "reason": "outside_install_root"})
            continue
        if _is_reparse(candidate):
            report["retained"].append({"path": rel, "reason": "reparse_point"})
            continue
        if not os.path.isfile(candidate):
            continue
        if expected and (_sha256(candidate) or "").lower() != str(expected).lower():
            report["retained"].append({"path": rel, "reason": "hash_modified"})
            continue
        try:
            os.remove(candidate)
            report["removed"].append(rel)
            parent = os.path.dirname(candidate)
            while _inside(parent, install_root) and not _same_path(parent, install_root):
                try:
                    os.rmdir(parent)
                except OSError:
                    break
                parent = os.path.dirname(parent)
        except OSError as exc:
            report["errors"].append({"path": rel, "error": str(exc)})
    if report["errors"]:
        report["status"] = "remaining"
    _write_report(report_path, report)
    return report


def uninstall_cleanup(install_root: str, report_path: Optional[str] = None) -> Dict:
    """Remove only application-owned runtime data and owned bridge files."""
    install_root = os.path.abspath(install_root)
    root = app_paths.app_data_root()
    report: Dict = {
        "schema": "frreact.uninstall_cleanup/1",
        "checked_at": _now(),
        "install_root": install_root,
        "app_data_root": root,
        "status": "ok",
        "removed": [],
        "remaining": [],
        "errors": [],
        "skipped": [],
        "bridge_removed": [],
        "bridge_remaining": [],
        "bridge_skipped": [],
        "bridge_errors": [],
    }
    marker = _read_json(app_paths.owner_marker_path())
    if not marker or marker.get("schema") != OWNER_SCHEMA:
        report["status"] = "not_owned"
        report["errors"].append({"error": "install_owner.json missing or invalid"})
        _write_report(report_path, report)
        return report
    if not _same_path(str(marker.get("installed_root") or ""), install_root):
        report["status"] = "root_mismatch"
        report["errors"].append({
            "error": "install_owner.json root does not match this installation",
            "owner_root": marker.get("installed_root"),
        })
        _write_report(report_path, report)
        return report

    _cleanup_bridge(report)
    # Only known application-owned child directories are cleaned.  Unknown
    # user files are left in place and reported.
    for name in ("settings", "cache", "logs", "tmp", "recent", "state"):
        path = os.path.join(root, name)
        if os.path.isdir(path):
            _safe_remove_tree(root, path, report)
    bridge = os.path.join(root, "bridge")
    if os.path.isdir(bridge):
        _safe_remove_tree(root, bridge, report)
    # Remove the app-data root only when it is empty (never a shared parent).
    try:
        os.rmdir(root)
        report["removed"].append(root)
    except OSError:
        if os.path.isdir(root):
            report["remaining"].append({"path": root, "reason": "not_empty"})
    if report["remaining"] or report["errors"] or report["bridge_remaining"] or report["bridge_errors"]:
        report["status"] = "remaining"
    _write_report(report_path, report)
    return report


def _write_report(report_path: Optional[str], report: Dict) -> None:
    if not report_path:
        return
    try:
        _write_json(os.path.abspath(report_path), report)
    except OSError:
        pass


__all__ = ["OWNER_SCHEMA", "BRIDGE_INSTALL_SCHEMA", "init_install",
           "prune_old_files", "uninstall_cleanup"]
