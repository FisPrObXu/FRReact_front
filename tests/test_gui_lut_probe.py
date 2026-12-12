"""GUI checks for LUT selection / Dragonfly LUT library and the Probe tool."""
import os

import numpy as np
import pytest

from frreact_workbench.gui import lut
from frreact_workbench.gui.canvas import _as_qimage

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_lut_parser_reads_dragonfly_style_definition(tmp_path):
    definition = '''
from ORSModel import Color
from orslut.abstractcontinuouslutdefinition import AbstractContinuousLUTDefinition, ColorControlPoint


class ramp(AbstractContinuousLUTDefinition):
    @classmethod
    def getLUTDefinitionTitle(cls):
        return 'Test Ramp'

    @classmethod
    def getLUTDefinitionColorControlPoints(cls):
        return [
            ColorControlPoint(0.0, Color(0.0, 0.0, 0.0)),
            ColorControlPoint(0.5, Color(1.0, 0.0, 0.0)),
            ColorControlPoint(1.0, Color(1.0, 1.0, 1.0)),
        ]
'''
    (tmp_path / "test_ramp.py").write_text(definition, encoding="utf-8")
    lut.clear_cache()
    try:
        names = lut.available_lut_names(str(tmp_path))
        assert "Test Ramp" in names
        colors = lut.lut_rgb("Test Ramp", 5, str(tmp_path))
        assert colors.shape == (5, 3)
        assert colors[0].tolist() == [0, 0, 0]
        assert colors[2].tolist() == [255, 0, 0]
        assert colors[-1].tolist() == [255, 255, 255]
    finally:
        lut.clear_cache()


def test_as_qimage_uses_rgb_lut():
    from PySide6.QtGui import QImage

    gray = np.array([[0, 255]], dtype=np.uint16)
    image = _as_qimage(gray, (0.0, 255.0), lut.lut_rgb("Jet"))
    assert image.format() == QImage.Format_RGB888
    assert image.size().width() == 2 and image.size().height() == 1


@pytest.fixture()
def window(app, demo_project, monkeypatch):
    from frreact_workbench.gui import main_window as mw
    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(mw.QMessageBox, name, staticmethod(lambda *a, **k: None))
    win = mw.WorkbenchWindow(demo_project)
    win.resize(1200, 800)
    win.show()
    app.processEvents()
    yield win
    win.close()
    app.processEvents()


def test_lut_combo_applies_to_all_slice_views(window, app):
    names = [window.lut_combo.itemText(i)
             for i in range(window.lut_combo.count())]
    assert "Grayscale" in names
    assert "Jet" in names
    window.lut_combo.setCurrentText("Jet")
    app.processEvents()
    assert all(view.lut_name == "Jet" for view in window.views.values())


def test_probe_tool_can_be_closed_by_second_click(window, app):
    window.btn_probe.click()
    app.processEvents()
    assert window.current_tool == "probe"
    assert window.btn_probe.isChecked()
    window.views["z"].set_probe_point((2.0, 3.0))
    window.btn_probe.click()
    app.processEvents()
    assert window.current_tool == "navigate"
    assert window.btn_navigate.isChecked()
    assert not window.btn_probe.isChecked()
    assert window.views["z"]._probe_point is None
    assert "closed" in window.probe_label.text()


def test_probe_mode_exits_with_escape_key(window, app):
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtGui import QKeyEvent

    window.btn_probe.click()
    app.processEvents()
    assert window.current_tool == "probe"
    event = QKeyEvent(QEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier)
    window.views["z"].keyPressEvent(event)
    app.processEvents()
    assert window.current_tool == "navigate"
    assert not window.btn_probe.isChecked()
    assert window.btn_navigate.isChecked()


def test_switching_tool_clears_probe_marker(window, app):
    window.set_tool("probe")
    window.views["y"].set_probe_point((2.0, 3.0))
    window.set_tool("rectangle")
    assert window.current_tool == "rectangle"
    assert window.views["y"]._probe_point is None
    assert window.btn_rect.isChecked()


def test_probe_click_reports_voxel_value_and_rois(window, app):
    project = window.project
    volume = window.volume
    window.sliders["z"].setValue(4)
    app.processEvents()
    x, y, z = 6, 7, 4
    row = (volume.shape[1] - 1 - y) if window.axis_up.isChecked() else y
    window.on_probe_clicked("z", {"x": x, "y": row, "view_axis": "z",
                                  "slice_index": z})
    app.processEvents()
    value = int(volume.read(z, z + 1, y, y + 1, x, x + 1)[0, 0, 0])
    text = window.probe_label.text()
    assert "x=%d, y=%d, z=%d" % (x, y, z) in text
    assert "Intensity" in text and str(value) in text
    assert project.rois[0].name in text
