"""Tests for installed-app paths, settings, ownership and cleanup boundaries."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

from frreact_workbench.core import app_paths, lifecycle, settings


def test_installed_paths_use_app_data_and_project_delivery(tmp_path, monkeypatch):
    appdata = tmp_path / "appdata"
    monkeypatch.setenv(app_paths.APP_DATA_ENV, str(appdata))
    monkeypatch.setenv(app_paths.INSTALLED_ENV, "1")
    monkeypatch.delenv(app_paths.BRIDGE_ROOT_ENV, raising=False)
    assert Path(app_paths.app_data_root()) == appdata.resolve()
    assert Path(app_paths.settings_file()).parent == (appdata / "settings").resolve()
    assert Path(app_paths.bridge_exchange_root()) == (
        appdata / "bridge" / "dragonfly_bridge").resolve()
    project = tmp_path / "project"
    assert Path(app_paths.default_handoff_root(str(project))) == (
        project / "handoff_exports").resolve()
    assert Path(app_paths.log_file()).parent == (appdata / "logs").resolve()


def test_settings_atomic_save_and_backup(tmp_path):
    path = tmp_path / "settings" / "settings.json"
    store = settings.SettingsStore(str(path))
    store.add_recent_project(str(tmp_path / "p1"))
    store.set("native_backend", "local")
    store.save()
    store.add_recent_project(str(tmp_path / "p2"))
    store.save()
    assert path.is_file() and Path(str(path) + ".bak").is_file()
    reloaded = settings.SettingsStore(str(path))
    assert reloaded.recent_projects()[0].endswith("p2")
    assert reloaded.get("native_backend") == "local"
    # A damaged primary file falls back to the last valid backup.
    path.write_text("{broken", encoding="utf-8")
    recovered = settings.SettingsStore(str(path))
    assert recovered.recent_projects()


def test_lifecycle_uninstall_preserves_projects_and_modified_bridge(tmp_path, monkeypatch):
    appdata = tmp_path / "appdata"
    monkeypatch.setenv(app_paths.APP_DATA_ENV, str(appdata))
    monkeypatch.setenv(app_paths.INSTALLED_ENV, "1")
    install_root = tmp_path / "Programs" / "FRReact_front"
    install_root.mkdir(parents=True)
    owner = lifecycle.init_install(str(install_root), "build-1", "1.0")
    assert owner["schema"] == app_paths.OWNER_SCHEMA

    # Runtime-owned data and an external user project.
    (appdata / "settings").mkdir(parents=True, exist_ok=True)
    (appdata / "settings" / "settings.json").write_text("{}", encoding="utf-8")
    (appdata / "logs").mkdir(parents=True, exist_ok=True)
    (appdata / "logs" / "app.log").write_text("log", encoding="utf-8")
    project = tmp_path / "user_project"
    project.mkdir()
    (project / "project.json").write_text("{}", encoding="utf-8")

    # A fake profile path that still has the Comet/.../Plugins/FRReactBridge shape.
    plugin = tmp_path / "Comet" / "Dragonfly2025.1" / "pythonUserExtensions" / "Plugins" / "FRReactBridge"
    plugin.mkdir(parents=True)
    owned = plugin / "FRReactBridge.py"
    owned.write_text("owned", encoding="utf-8")
    modified = plugin / "mainform_frreact_bridge.py"
    modified.write_text("later-modified", encoding="utf-8")
    import hashlib
    owned_hash = hashlib.sha256(b"owned").hexdigest()
    (plugin / "install_info.json").write_text(json.dumps({
        "install_instance_id": owner["install_instance_id"]}), encoding="utf-8")
    (appdata / "bridge").mkdir(parents=True, exist_ok=True)
    (appdata / "bridge" / "bridge_install.json").write_text(json.dumps({
        "schema": lifecycle.BRIDGE_INSTALL_SCHEMA,
        "install_instance_id": owner["install_instance_id"],
        "deployments": [{
            "plugin_dir": str(plugin),
            "files": {
                "FRReactBridge.py": owned_hash,
                "mainform_frreact_bridge.py": "0" * 64,
            },
        }],
    }), encoding="utf-8")

    report_path = tmp_path / "uninstall_report.json"
    report = lifecycle.uninstall_cleanup(str(install_root), str(report_path))
    assert report["status"] == "remaining"
    assert not owned.exists()
    assert modified.exists()  # modified/unknown plugin content is never deleted
    assert not (appdata / "settings").exists()
    assert project.joinpath("project.json").is_file()  # user project preserved
    assert report_path.is_file()
    assert not (appdata / "bridge" / "bridge_install.json").exists()


def test_prune_old_files_only_removes_obsolete_unchanged(tmp_path):
    root = tmp_path / "app"
    root.mkdir()
    old_a = root / "old.dll"
    old_a.write_text("old", encoding="utf-8")
    changed = root / "changed.dll"
    changed.write_text("new", encoding="utf-8")
    unknown = root / "user-extra.txt"
    unknown.write_text("keep", encoding="utf-8")
    old_manifest = tmp_path / "old.json"
    new_manifest = tmp_path / "new.json"
    import hashlib
    old_manifest.write_text(json.dumps({"files": [
        {"path": "old.dll", "sha256": hashlib.sha256(b"old").hexdigest()},
        {"path": "changed.dll", "sha256": "1" * 64},
    ]}), encoding="utf-8")
    new_manifest.write_text(json.dumps({"files": [
        {"path": "changed.dll", "sha256": hashlib.sha256(b"new").hexdigest()},
    ]}), encoding="utf-8")
    report = lifecycle.prune_old_files(str(root), str(old_manifest), str(new_manifest))
    assert report["status"] == "ok"
    assert not old_a.exists()
    assert changed.exists() and unknown.exists()


def test_handoff_builder_is_importable_and_script_wrapper_works():
    module = importlib.import_module("frreact_workbench.core.handoff_structure_package")
    assert callable(module.build_handoff)
    wrapper_path = Path(__file__).resolve().parents[1] / "scripts" / "handoff_structure_package.py"
    spec = importlib.util.spec_from_file_location("frreact_handoff_wrapper_test", wrapper_path)
    wrapper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(wrapper)
    assert callable(wrapper.build_handoff)
