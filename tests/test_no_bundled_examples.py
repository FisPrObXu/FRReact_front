"""Checks that no example projects or example UI remain bundled in the app."""
import json
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from frreact_workbench import __main__ as entry
from frreact_workbench.core import app_paths

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_no_bundled_examples_helpers_or_assets():
    assert not os.path.exists(os.path.join(ROOT, "examples"))
    for name in ("EXAMPLES_DIR_ENV", "bundled_examples_root", "default_examples_root",
                 "example_names", "example_source_dir", "example_fingerprint",
                 "prepare_example_copy"):
        assert not hasattr(app_paths, name), name


def test_cli_rejects_example_flag():
    with pytest.raises(SystemExit) as excinfo:
        entry.main(["--example", "example1", "--version"])
    assert excinfo.value.code == 2


def test_diagnostics_omit_example_fields(tmp_path):
    report_path = tmp_path / "diag.json"
    assert entry._diagnostics(str(report_path)) == 0
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert "examples" not in report
    assert "bundled_examples_root" not in report
    assert "examples_user_root" not in report


def test_gui_has_no_open_example_action(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication
    from frreact_workbench.gui import main_window as mw

    app = QApplication.instance() or QApplication([])
    monkeypatch.setenv("FRREACT_FRONT_APP_DATA", str(tmp_path / "appdata"))
    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(mw.QMessageBox, name, staticmethod(lambda *a, **k: None))
    window = mw.WorkbenchWindow()
    window.show()
    app.processEvents()
    assert not hasattr(window, "example_menu")
    assert not hasattr(window, "open_example")
    texts = []
    for menu_action in window.menuBar().actions():
        menu = menu_action.menu()
        if menu is not None:
            texts.extend(action.text() for action in menu.actions())
    assert not any("Example" in text for text in texts)
    window.close()
    app.processEvents()
