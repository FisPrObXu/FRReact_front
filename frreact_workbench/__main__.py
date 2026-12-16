"""Launch the FRReact workbench GUI: ``python -m frreact_workbench [--project DIR]``."""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import branding
from .branding import COMPONENT_VERSION


def _print(text: str) -> None:
    stream = getattr(sys, "stdout", None)
    if stream is not None:
        try:
            print(text)
        except Exception:  # noqa: BLE001
            pass


def _diagnostics(path: str) -> int:
    from . import branding
    from .core import app_paths

    report = {
        "product": branding.FRONT_NAME,
        "product_version": COMPONENT_VERSION,
        "platform": branding.PLATFORM_NAME,
        "platform_version": branding.PLATFORM_VERSION,
        "frozen": app_paths.is_frozen(),
        "installed_layout": app_paths.is_installed_layout(),
        "install_root": app_paths.install_root(),
        "resource_root": app_paths.resource_root(),
        "app_data_root": app_paths.app_data_root(),
        "settings_file": app_paths.settings_file(),
        "logs_dir": app_paths.logs_dir(),
        "cache_dir": app_paths.cache_dir(),
        "temp_root": app_paths.temp_root(),
        "bridge_exchange_root": app_paths.bridge_exchange_root(),
        "manual": app_paths.resource_path("docs", "user-guide.pdf"),
        "manual_exists": os.path.isfile(app_paths.resource_path("docs", "user-guide.pdf")),
        "examples": app_paths.example_names(),
        "bundled_examples_root": app_paths.bundled_examples_root(),
        "examples_user_root": app_paths.default_examples_root(),
        "modules": {},
        "build": branding.build_info(),
    }
    for name in ("numpy", "scipy", "skimage", "sklearn", "PySide6", "vtk",
                 "pyvista", "pyvistaqt"):
        try:
            module = __import__(name)
            report["modules"][name] = getattr(module, "__version__", "ok")
        except Exception as exc:  # noqa: BLE001
            report["modules"][name] = "ERROR %s: %s" % (type(exc).__name__, exc)
    try:
        from .ase import gpu as gpu_backend
        gpu_state = gpu_backend.cupy_status()
        report["modules"]["cupy"] = (
            "unavailable (CPU fallback): %s" % str(gpu_state.get("error") or "")[:160]
            if not gpu_state.get("available") else
            "%s (%s)" % (gpu_state.get("cupy_version"), gpu_state.get("name")))
        report["gpu_runtime"] = gpu_state
    except Exception as exc:  # noqa: BLE001
        report["modules"]["cupy"] = "ERROR %s: %s" % (type(exc).__name__, exc)
        report["gpu_runtime"] = {"available": False, "error": str(exc)}
    try:
        from .core import gpu_compute
        report["gpu"] = {"backend": gpu_compute.requested_backend(),
                         "status": gpu_compute.status()}
    except Exception as exc:  # noqa: BLE001
        report["gpu"] = {"error": "%s: %s" % (type(exc).__name__, exc)}
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    _print("diagnostics written: %s" % path)
    return 0


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(prog="frreact_workbench")
    parser.add_argument("--version", action="store_true",
                        help="Print the product version and exit")
    parser.add_argument("--project", help="Project folder containing project.json")
    parser.add_argument("--example", choices=["example1", "example2"],
                        help="Open a writable copy of a bundled example project")
    parser.add_argument("--self-test", metavar="OUT_DIR",
                        help="Run the frozen/core end-to-end acceptance test on a bundled example copy")
    parser.add_argument("--screenshot", help="Save window screenshot and exit after startup (self-check)")
    parser.add_argument("--diagnostics", help="Write a JSON runtime/path diagnostic and exit")
    parser.add_argument("--init-install", action="store_true",
                        help="Write the install-owner marker (used by the installer)")
    parser.add_argument("--uninstall-cleanup", action="store_true",
                        help="Clean application-owned runtime data and owned bridge files")
    parser.add_argument("--install-root", default="",
                        help="Installation root for lifecycle helper commands")
    parser.add_argument("--report", default="",
                        help="JSON report path for --uninstall-cleanup")
    parser.add_argument("--prune-old-files", nargs=2, metavar=("OLD_MANIFEST", "NEW_MANIFEST"),
                        help="Remove obsolete files recorded by a previous install manifest")
    parser.add_argument("--tab", choices=["first", "preview", "native"], default=None,
                        help="Switch to the specified tab page after startup (preview = 3D preview, native = Dragonfly Native)")
    parser.add_argument("--screenshot-delay", type=int, default=1500,
                        help="Delay before capturing the window in milliseconds")
    args = parser.parse_args(argv)
    if args.example and args.project:
        parser.error("--example and --project cannot be combined")

    from .core import app_paths
    from .core import app_logging
    app_paths.configure_process_environment()
    logger = app_logging.configure_logging()
    app_logging.install_excepthook(logger)
    logger.info("Starting FRReact_front %s (frozen=%s, root=%s, app_data=%s)",
                COMPONENT_VERSION, app_paths.is_frozen(),
                app_paths.install_root(), app_paths.app_data_root())
    if args.version:
        _print("frreact_workbench " + COMPONENT_VERSION)
        return 0
    if args.diagnostics:
        return _diagnostics(args.diagnostics)
    if args.init_install:
        from .core import lifecycle
        payload = lifecycle.init_install(
            args.install_root or app_paths.install_root(),
            build_id=str(branding.build_info().get("build_id") or ""),
            product_version=COMPONENT_VERSION)
        _print("install initialized: %s" % payload.get("install_instance_id"))
        return 0
    if args.uninstall_cleanup:
        from .core import lifecycle
        # Release the rotating log handle before deleting app-owned logs.
        app_logging.close_logging()
        report = lifecycle.uninstall_cleanup(
            args.install_root or app_paths.install_root(),
            args.report or None)
        _print("uninstall cleanup: %s" % report.get("status"))
        return 0 if report.get("status") == "ok" else 1
    if args.prune_old_files:
        from .core import lifecycle
        app_logging.close_logging()
        report = lifecycle.prune_old_files(
            args.install_root or app_paths.install_root(),
            args.prune_old_files[0], args.prune_old_files[1])
        _print("prune old files: %s" % report.get("status"))
        return 0 if report.get("status") in ("ok", "skipped") else 1
    if args.self_test:
        from .core.self_test import main as self_test_main
        return self_test_main(args.self_test)

    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtWidgets import QApplication

    from .branding import FRONT_NAME, PLATFORM_NAME
    from .core.project import Project
    from .gui.main_window import WorkbenchWindow

    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setOrganizationName(PLATFORM_NAME)
    app.setApplicationName(FRONT_NAME)
    app.setApplicationVersion(COMPONENT_VERSION)
    project = None
    if args.project:
        project = Project.load(args.project)
    elif args.example:
        try:
            example_dir, copied = app_paths.prepare_example_copy(args.example)
        except Exception as exc:  # noqa: BLE001
            _print("example open failed: %s: %s" % (type(exc).__name__, exc))
            return 2
        logger.info("Opened bundled example %s copy at %s (fresh=%s)",
                    args.example, example_dir, copied)
        project = Project.load(example_dir)
    window = WorkbenchWindow(project)
    window.show()
    if args.tab == "preview":
        window.show_3d_preview()
    elif args.tab == "native":
        window.right_tabs.setCurrentIndex(2)
    elif args.tab == "first":
        window.tabs.setCurrentIndex(0)
    if args.screenshot:
        def capture():
            window.grab().save(args.screenshot)
            app.quit()
        QTimer.singleShot(args.screenshot_delay, capture)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
