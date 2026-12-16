"""Frozen/installed end-to-end self-test used by acceptance runs.

This exercises the real core + Qt window code from a copy of the bundled
example project.  It is intentionally offscreen-friendly; visible 3D OpenGL
acceptance is a separate run with the normal Windows platform plugin.
"""
from __future__ import annotations

import json
import os
import shutil
import traceback
import zipfile
from datetime import datetime, timezone
from typing import Dict, List


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def main(output_dir: str) -> int:
    from . import app_paths

    out = os.path.abspath(output_dir)
    os.makedirs(out, exist_ok=True)
    project_source = app_paths.resource_path("examples", "example2")
    project_dir = os.path.join(out, "project")
    if os.path.exists(project_dir):
        shutil.rmtree(project_dir)
    shutil.copytree(project_source, project_dir)
    report: Dict = {
        "schema": "frreact.self_test/1",
        "started_at": _now(),
        "frozen": app_paths.is_frozen(),
        "installed_layout": app_paths.is_installed_layout(),
        "project_source": project_source,
        "project_copy": project_dir,
        "steps": [],
        "errors": [],
        "ok": False,
    }

    def step(name: str, **data):
        entry = {"name": name, "ok": True, **data}
        report["steps"].append(entry)
        return entry

    try:
        app_paths.configure_process_environment()
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

        from ..gui import main_window as mw
        from ..gui.dialogs import StructureExportDialog
        from .project import Project
        from . import handoff_structure_package as handoff_core
        from ..ase import gpu as gpu_backend

        messages: List[str] = []
        for name in ("information", "warning", "critical"):
            setattr(mw.QMessageBox, name,
                    staticmethod(lambda *a, _n=name, **k: messages.append("%s:%s" % (_n, a[1:] if len(a) > 1 else a)) or None))
            setattr(QMessageBox, name,
                    staticmethod(lambda *a, _n=name, **k: messages.append("%s:%s" % (_n, a[1:] if len(a) > 1 else a)) or None))

        app = QApplication.instance() or QApplication([])
        app.setOrganizationName("FRReact")
        app.setApplicationName("FRReact_front")
        project = Project.load(project_dir)
        window = mw.WorkbenchWindow(project)
        window.resize(1280, 820)
        window.show()
        app.processEvents()
        step("open_example",
             project=project_dir,
             shape=list(project.volume().shape),
             rois=len(project.rois),
             phases=len(project.model.phases),
             views=sorted(window.views.keys()))
        if sorted(window.views.keys()) != ["x", "y", "z"]:
            raise RuntimeError("Three orthogonal slice views were not created")
        window.show_3d_preview()
        app.processEvents()
        step("slice_and_3d_widget", preview_mode=window.preview_mode_combo.currentText(),
             headless_viewer=bool(getattr(window.viewer3d, "headless", False)),
             preview_available=bool(getattr(window.viewer3d, "available", False)))

        # Add a real ROI through the same handler used by the slice canvas.
        window.z_start_spin.setValue(20)
        window.z_end_spin.setValue(40)
        before_rois = len(project.rois)
        window.on_roi_drawn({"shape_kind": "rectangle",
                             "params": {"x0": 20, "y0": 20, "x1": 60, "y1": 60}})
        app.processEvents()
        if len(project.rois) <= before_rois:
            raise RuntimeError("ROI draw handler did not add a ROI")
        step("create_roi", roi_count=len(project.rois))

        # Threshold recommendation + apply to rock phases.
        window.classes_spin.setValue(3)
        window.algorithm_combo.setCurrentText("multi_otsu")
        window.run_recommendation()
        app.processEvents()
        window.apply_boundaries()
        app.processEvents()
        if len(project.model.phases) < 2:
            raise RuntimeError("Threshold recommendation did not create at least two phases")
        step("thresholds_and_phases", phase_count=len(project.model.phases),
             phase_ranges=[[p.candidate_name, int(p.gray_min), int(p.gray_max)]
                           for p in project.model.sorted_phases()])

        # Save/reopen through Project persistence.
        window.save_project()
        app.processEvents()
        reopened = Project.load(project_dir)
        if len(reopened.rois) != len(project.rois) or len(reopened.model.phases) != len(project.model.phases):
            raise RuntimeError("Project round-trip changed ROIs/phases")
        step("save_reopen", rois=len(reopened.rois), phases=len(reopened.model.phases))

        # Structure export + handoff ZIP + read-back.
        window.export_structure_and_package()
        app.processEvents()
        handoff = getattr(window, "last_handoff", None)
        if not handoff or not os.path.isfile(handoff["zip_path"]):
            raise RuntimeError("Structure export/handoff ZIP was not produced")
        with zipfile.ZipFile(handoff["zip_path"], "r") as archive:
            names = archive.namelist()
            bad = archive.testzip()
        if bad is not None:
            raise RuntimeError("ZIP CRC failed: %s" % bad)
        package_dir = handoff.get("package_dir") or os.path.join(handoff["run_dir"], "package")
        verification = handoff_core.reuse_verified_package(package_dir) if os.path.isdir(package_dir) else None
        step("structure_export_handoff",
             zip_path=handoff["zip_path"],
             zip_bytes=handoff["zip_bytes"],
             zip_entries=len(names),
             structure_verification_ok=bool(window.last_structure_export["verification"]["all_ok"]),
             readback_ok=bool(verification is None or not verification.get("errors")))

        # F1 user guide resolution (do not launch an external PDF viewer).
        opened = []
        original_open = QDesktopServices.openUrl
        QDesktopServices.openUrl = staticmethod(lambda url: opened.append(url.toLocalFile()) or True)
        try:
            window.open_manual()
            app.processEvents()
        finally:
            QDesktopServices.openUrl = original_open
        manual = opened[-1] if opened else ""
        if not manual or not os.path.isfile(manual):
            raise RuntimeError("F1 user guide was not resolved: %r" % manual)
        step("offline_manual_f1", path=manual, exists=True)

        # Window/settings persistence check.
        window.close()
        app.processEvents()
        settings_path = app_paths.settings_file()
        if not os.path.isfile(settings_path):
            raise RuntimeError("Settings file was not written on close")
        settings_doc = json.load(open(settings_path, encoding="utf-8-sig"))
        step("settings_persistence", settings_file=settings_path,
             has_geometry=bool(settings_doc.get("window_geometry")),
             recent_projects=len(settings_doc.get("recent_projects") or []))

        # Optional GPU real-operation check (CPU fallback is reported honestly).
        gpu_state = gpu_backend.cupy_status()
        gpu_exec = {"available": bool(gpu_state.get("available"))}
        if gpu_exec["available"]:
            try:
                cp = gpu_backend.import_cupy()
                values = cp.arange(1024, dtype=cp.float32) * 2.0
                gpu_exec["sum"] = float(cp.asnumpy(cp.sum(values)))
                gpu_exec["device"] = gpu_state.get("name")
                gpu_exec["op"] = "cupy elementwise + reduction + host copy"
                gpu_exec["ok"] = abs(gpu_exec["sum"] - 1047552.0) < 0.5
            except Exception as exc:  # noqa: BLE001
                gpu_exec["ok"] = False
                gpu_exec["error"] = "%s: %s" % (type(exc).__name__, exc)
        else:
            gpu_exec["ok"] = False
            gpu_exec["fallback"] = "CPU"
            gpu_exec["error"] = gpu_state.get("error")
        step("gpu_optional", **gpu_exec)

        report["ok"] = True
        report["finished_at"] = _now()
    except Exception as exc:  # noqa: BLE001
        report["errors"].append("%s: %s" % (type(exc).__name__, exc))
        report["traceback"] = traceback.format_exc()
        report["finished_at"] = _now()

    path = os.path.join(out, "self_test_report.json")
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    print("self-test %s: %s" % ("PASS" if report["ok"] else "FAIL", path))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    import sys
    raise SystemExit(main(sys.argv[1]))
