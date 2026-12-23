"""Regression tests for the 1.0 interaction upgrade.

Covers responsive geometry, 2-D rotation/outline, default-off overlays,
unified ROI selection, and 3-D preview target/sampling rules.
"""
import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from frreact_workbench.core.project import create_project
from frreact_workbench.core.roi import ROI
from frreact_workbench.core.dragonfly_import import roi_runs_relative
from frreact_workbench.gui import main_window as mw
from frreact_workbench.gui.canvas import (SliceView, _mask_boundary_edges,
                                          _rotate_array)
from frreact_workbench.gui.flow_layout import FlowLayout
from frreact_workbench.gui.responsive import (fit_splitter_sizes,
                                               fit_window_geometry)
from frreact_workbench.gui.viewer3d import (ThreeDViewModel,
                                             compute_preview_stride,
                                             sample_indices)


class FakeViewer:
    available = True
    last_error = ""

    def __init__(self):
        self.calls = []
        self.applied = []
        self.resets = 0
        self.clears = 0

    def clear_scene(self):
        self.clears += 1

    def show_gray(self, gray, model, opacity=0.35, **kwargs):
        self.calls.append(("gray", gray.shape, opacity, kwargs))
        return True

    def show_labels(self, labels, model, colors, *args, **kwargs):
        self.calls.append(("labels", labels.shape, colors, kwargs))
        return True

    def show_roi_surface(self, mask, model, color, **kwargs):
        self.calls.append(("roi_surface", mask.shape, kwargs))
        return True

    def current_camera(self):
        return {"position": (1.0, -1.0, 1.0), "focal_point": (0.0, 0.0, 0.0),
                "up": (0.0, 0.0, 1.0)}

    def apply_camera(self, camera):
        self.applied.append(camera)

    def reset_camera(self):
        self.resets += 1


def _make_window(app, project, monkeypatch, tmp_path, size=(1200, 800)):
    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(mw.QMessageBox, name,
                            staticmethod(lambda *a, **k: None))
    monkeypatch.setenv("FRREACT_FRONT_APP_DATA", str(tmp_path / "appdata"))
    window = mw.WorkbenchWindow(project)
    window.resize(*size)
    window.show()
    app.processEvents()
    return window


def _mouse(view, kind, pos, button=Qt.LeftButton, buttons=Qt.LeftButton):
    local = QPointF(pos)
    glob = QPointF(view.mapToGlobal(pos))
    return QMouseEvent(kind, local, glob, button, buttons, Qt.NoModifier)


def _drag(view, p0, p1):
    a = view.widget_pos_for_image_point(*p0)
    b = view.widget_pos_for_image_point(*p1)
    view.mousePressEvent(_mouse(view, QEvent.MouseButtonPress, a))
    view.mouseMoveEvent(_mouse(view, QEvent.MouseMove, b, Qt.NoButton, Qt.LeftButton))
    view.mouseReleaseEvent(_mouse(view, QEvent.MouseButtonRelease, b,
                                  Qt.LeftButton, Qt.NoButton))


# ------------------------------------------------------------ responsive
def test_responsive_geometry_fits_common_logical_work_areas():
    for available in ((1366, 728), (1920, 1040), (1280, 680), (1093, 542)):
        ax, ay, aw, ah = 0, 0, *available
        rect = fit_window_geometry((ax, ay, aw, ah), (1500, 940))
        x, y, w, h = rect
        assert 0 <= x and 0 <= y
        assert x + w <= aw and y + h <= ah
        assert w >= min(640, aw - 24) or w == aw - 24
        assert h >= min(420, ah - 24) or h == ah - 24
    saved_off_screen = fit_window_geometry(
        (0, 0, 1366, 728), (1500, 940), saved=(3000, 2000, 1500, 900))
    x, y, w, h = saved_off_screen
    assert x >= 0 and y >= 0 and x + w <= 1366 and y + h <= 728
    assert w <= 1366 - 24 and h <= 728 - 24


def test_splitter_geometry_preserves_center_and_side_minimums():
    for total in (640, 1093, 1280, 1366, 1920):
        sizes = fit_splitter_sizes(total, (330, 760, 420),
                                   min_center=320, min_left=220, min_right=240)
        assert sum(sizes) == total
        if total >= 220 + 320 + 240:
            assert sizes[0] >= 220 and sizes[1] >= 320 and sizes[2] >= 240
        else:
            assert sizes[1] >= min(320, total)
            assert sizes[0] + sizes[1] + sizes[2] == total
    small = fit_splitter_sizes(500, [100, 100, 100])
    assert sum(small) == 500
    assert small[1] >= 320


def test_window_uses_scrollable_wrapping_panels_and_resizes(app, demo_project,
                                                           monkeypatch, tmp_path):
    window = _make_window(app, demo_project, monkeypatch, tmp_path,
                          size=(1093, 620))
    assert isinstance(window.preview_controls_container.layout(), FlowLayout)
    assert isinstance(window.preview_clip_container.layout(), FlowLayout)
    assert window.left_scroll.widgetResizable()
    assert window.right_scroll.widgetResizable()
    sizes = window.main_splitter.sizes()
    # QSplitter sizes exclude the two drag handles.
    assert sum(sizes) <= window.main_splitter.width()
    assert sum(sizes) >= window.main_splitter.width() - 2 * window.main_splitter.handleWidth() - 2
    assert window.main_splitter.widget(1).width() >= 300
    window._toggle_left_panel(False)
    app.processEvents()
    assert not window._panel_visible(window.left_scroll)
    assert window.act_left_panel.isChecked() is False
    window.act_left_panel.setChecked(True)
    app.processEvents()
    assert window._panel_visible(window.left_scroll)
    window.close()
    app.processEvents()


# ---------------------------------------------------------- canvas rotation
def test_canvas_rotation_mapping_roundtrip_and_reset(app):
    view = SliceView("z")
    arr = (np.arange(5 * 7).reshape(5, 7) * 100).astype(np.uint16)
    view.resize(500, 400)
    view.set_slice(arr, 2, 10, (0, 6000))
    view.show()
    app.processEvents()
    w, h = 7, 5
    for turns in range(4):
        view.set_rotation(turns)
        assert view.rotation == turns
        assert view.displayed_shape() == ((w, h) if turns % 2 else (h, w))
        for x, y in ((1.25, 2.4), (5.6, 3.1), (2.0, 4.0)):
            dx, dy = view._data_to_display(x, y)
            back = view._display_to_data(dx, dy)
            assert back == pytest.approx((x, y), abs=1e-9)
        for x, y in ((1, 2), (6, 4), (2, 3)):
            pos = view.widget_pos_for_image_point(x, y)
            back = view.image_point_for_widget_pos(pos)
            assert back is not None
            assert abs(back[0] - x) <= 0.75
            assert abs(back[1] - y) <= 0.75
    view.set_rotation(0)
    for _ in range(4):
        assert view.rotate_cw() in (1, 2, 3, 0)
    assert view.rotation == 0
    assert view.rotate_ccw() == 3
    view.close()


def test_mask_outline_edges_preserve_holes_and_rotation():
    mask = np.zeros((6, 8), dtype=bool)
    mask[1:5, 1:7] = True
    mask[2:4, 3:5] = False
    edges = _mask_boundary_edges(mask)
    # Outer rectangle perimeter (2*(6+4)) + hole perimeter (2*(2+2)).
    assert len(edges) == 28
    for turns in (1, 2, 3):
        rotated = _rotate_array(mask, turns)
        assert len(_mask_boundary_edges(rotated)) == 28
    assert _mask_boundary_edges(np.zeros((4, 4), dtype=bool)) == []


def test_rotation_buttons_per_tab_and_overlays_default_off(app, demo_project,
                                                        monkeypatch, tmp_path):
    window = _make_window(app, demo_project, monkeypatch, tmp_path)
    assert not hasattr(window, "axis_up")
    assert window.show_rock.isChecked() is False
    assert window.show_hydraulic.isChecked() is False
    for btn, tooltip in ((window.btn_cw, "Rotate 90° clockwise"),
                         (window.btn_ccw, "Rotate 90° counterclockwise")):
        assert btn.isCheckable() is False
        assert btn.toolTip() == tooltip
    window.tabs.setCurrentIndex(0)
    window.btn_cw.click()
    assert window._view_rotations["z"] == 1
    assert window.views["z"].rotation == 1
    window.tabs.setCurrentIndex(1)
    window.btn_ccw.click()
    assert window._view_rotations["y"] == 3
    assert window._view_rotations["z"] == 1
    window.tabs.setCurrentIndex(2)
    assert window._view_rotations["x"] == 0
    window.tabs.setCurrentIndex(window.preview_tab_index)
    app.processEvents()
    assert window.btn_cw.isEnabled() is False
    # Another project resets display-only rotation and overlay switches.
    window.show_rock.setChecked(True)
    window.show_hydraulic.setChecked(True)
    window.set_project(demo_project)
    app.processEvents()
    assert window._view_rotations == {"z": 0, "y": 0, "x": 0}
    assert all(v.rotation == 0 for v in window.views.values())
    assert window.show_rock.isChecked() is False
    assert window.show_hydraulic.isChecked() is False
    window.close()
    app.processEvents()


# ------------------------------------------------------------ ROI selection
def test_roi_selection_drives_outline_and_clear_is_selection_only(
        app, demo_project, monkeypatch, tmp_path):
    window = _make_window(app, demo_project, monkeypatch, tmp_path)
    window.tabs.setCurrentIndex(0)
    app.processEvents()
    assert window.current_roi() is None
    assert window.roi_list.selectedItems() == []
    assert window.roi_selection_label.text() == "Preview target: Full sample"
    assert window.views["z"]._roi_outline is None

    roi = demo_project.rois.rois[0]
    item = window.roi_list.item(0)
    item.setSelected(True)
    window.roi_list.setCurrentItem(item)
    app.processEvents()
    assert window.current_roi().roi_id == roi.roi_id
    assert roi.name in window.roi_selection_label.text()
    expected = roi.mask_view("z", window.sliders["z"].value(), window.volume.shape)
    outline = window.views["z"]._roi_outline
    assert outline is not None and np.array_equal(outline, expected)

    # Current row/focus alone is not a selection target.
    window.roi_list.clearSelection()
    app.processEvents()
    assert window.roi_list.currentItem() is item or window.roi_list.currentItem() is None
    assert window.current_roi() is None
    assert window.views["z"]._roi_outline is None
    assert window.roi_selection_label.text() == "Preview target: Full sample"

    # Select again and use the explicit clear action; ROIs must not be deleted.
    count_before = len(demo_project.rois)
    item.setSelected(True)
    window.roi_list.setCurrentItem(item)
    app.processEvents()
    assert window.current_roi() is not None
    window.clear_roi_selection()
    app.processEvents()
    assert window.current_roi() is None
    assert len(demo_project.rois) == count_before
    assert window.views["z"]._roi_outline is None
    window.close()
    app.processEvents()


def test_rotated_drawing_maps_back_to_original_coordinates(app, demo_project,
                                                          monkeypatch, tmp_path):
    window = _make_window(app, demo_project, monkeypatch, tmp_path)
    window.roi_plane_combo.setCurrentText("XY")
    window.z_start_spin.setValue(2)
    window.z_end_spin.setValue(8)
    view = window.views["z"]
    view.set_rotation(1)
    window.tabs.setCurrentIndex(0)
    app.processEvents()
    window.set_tool("rectangle_cuboid")
    before = len(demo_project.rois)
    _drag(view, (4, 5), (10, 11))
    app.processEvents()
    assert len(demo_project.rois) == before + 1
    roi = demo_project.rois[-1]
    x0, y0, x1, y1 = roi.bbox_xy(demo_project.dataset_manifest.shape)
    assert abs(x0 - 4) <= 1 and abs(y0 - 5) <= 1
    assert abs(x1 - 10) <= 1 and abs(y1 - 11) <= 1
    window.close()
    app.processEvents()


def test_mask_ring_outline_keeps_hole_and_3d_targets_roi(
        app, synthetic_volume, monkeypatch, tmp_path):
    project = create_project(str(tmp_path / "ring_proj"), "synthetic_ring",
                             synthetic_volume["manifest"])
    ring_mask = np.zeros((13, 12), dtype=bool)  # bbox y=[3,16), x=[2,14)
    ring_mask[1:12, 1:11] = True
    ring_mask[5:8, 4:8] = False    # off-centre hole
    ring_mask[6:9, 1:3] = False    # side notch inside the bbox
    ring_roi = ROI(
        roi_id="roi_ring_mask", name="55R inclusion ring", shape_kind="mask",
        params={"x0": 2, "y0": 3, "x1": 14, "y1": 16,
                "runs": roi_runs_relative(ring_mask)},
        z_start=1, z_end=10, color="#48c9b0")
    project.rois.add(ring_roi)
    project.save()

    window = _make_window(app, project, monkeypatch, tmp_path)
    window.tabs.setCurrentIndex(0)
    app.processEvents()
    assert window.roi_list.count() == 1
    assert window.current_roi() is None
    assert window.view3d_model.shape == (12, 20, 16)
    assert window.view3d_target_id is None

    item = window.roi_list.item(0)
    item.setSelected(True)
    window.roi_list.setCurrentItem(item)
    window.sliders["z"].setValue(5)
    app.processEvents()
    assert window.current_roi().roi_id == "roi_ring_mask"
    assert window.view3d_target_id == "roi_ring_mask"
    assert window.view3d_model.shape == (9, 13, 12)  # ROI bbox, not full sample
    outline = window.views["z"]._roi_outline
    assert outline is not None
    expected = ring_roi.mask_view("z", 5, window.volume.shape)
    assert np.array_equal(outline, expected)
    # Hole and side notch are transparent in the selected outline mask.
    assert bool(outline[6, 5]) is True     # solid outer ring (y=3+3, x=2+3)
    assert bool(outline[9, 7]) is False    # off-centre hole (y=3+6, x=2+5)
    assert bool(outline[10, 3]) is False   # side notch inside the bbox

    window.show_3d_preview()
    app.processEvents()
    status = window.preview_status.text()
    assert "55R inclusion ring" in status
    assert "display masked to ROI" in status
    assert "actual sampling step=1" in status
    assert "shown shape=[9, 13, 12]" in status

    # Clear selection returns the 3D target to the full sample.
    window.clear_roi_selection()
    app.processEvents()
    assert window.current_roi() is None
    assert window.view3d_target_id is None
    assert window.view3d_model.shape == (12, 20, 16)
    assert "Full sample" in window.preview_status.text()
    window.close()
    app.processEvents()


# ------------------------------------------------------------ 3D sampling
def test_preview_stride_and_endpoint_sampling():
    assert compute_preview_stride((10, 10, 10), 1000) == 1
    stride = compute_preview_stride((100, 100, 100), 1000)
    shown = tuple(len(sample_indices(n, stride)) for n in (100, 100, 100))
    assert shown[0] * shown[1] * shown[2] <= 1000
    for length in (1, 2, 7, 100, 161):
        for step in (1, 2, 3, 10, 500):
            idx = sample_indices(length, step)
            assert idx[0] == 0
            assert idx[-1] == length - 1
            assert len(np.unique(idx)) == len(idx)
            assert np.all(np.diff(idx) > 0)
    assert sample_indices(1, 50).tolist() == [0]
    model = ThreeDViewModel((12, 20, 16), (1e-5,) * 3)
    model.set_stride(3)
    assert model.displayed_shape() == (4, 7, 6)


def test_preview_geometry_preserves_complete_clipped_extent():
    model = ThreeDViewModel((90, 90, 130), (1e-5, 2e-5, 3e-5),
                            (0.001, 0.002, 0.003))
    clipped = model.sliced_shape()
    counts = tuple(len(sample_indices(n, 2)) for n in clipped)
    origin, spacing = mw.WorkbenchWindow._preview_grid_geometry(
        model, clipped, counts)
    assert origin == model.origin_m()
    full_z, full_y, full_x = clipped
    shown_z, shown_y, shown_x = counts
    # spacing/origin are physical X,Y,Z; array counts are Z,Y,X.
    for idx, full_n, shown_n in ((0, full_x, shown_x),
                                 (1, full_y, shown_y),
                                 (2, full_z, shown_z)):
        full_span = (full_n - 1) * model.spacing[idx]
        grid_span = (shown_n - 1) * spacing[idx]
        assert grid_span == pytest.approx(full_span)
    # One-voxel axes stay finite.
    tiny = ThreeDViewModel((1, 1, 1), (1e-5, 2e-5, 3e-5))
    origin_t, spacing_t = mw.WorkbenchWindow._preview_grid_geometry(
        tiny, tiny.sliced_shape(), (1, 1, 1))
    assert origin_t == tiny.origin_m()
    assert spacing_t == pytest.approx((1e-5, 2e-5, 3e-5))


def test_sampled_volume_and_roi_mask_reads_match_full_array(
        app, demo_project, synthetic_volume, monkeypatch, tmp_path):
    window = _make_window(app, demo_project, monkeypatch, tmp_path)
    arr = synthetic_volume["array"]
    zs = np.array([0, 5, 11])
    ys = np.array([1, 10, 19])
    xs = np.array([0, 8, 15])
    sampled = window._sample_volume_at_indices(zs, ys, xs)
    assert np.array_equal(sampled, arr[np.ix_(zs, ys, xs)])
    contiguous = window._sample_volume_at_indices(
        np.array([1, 2, 3]), np.array([2, 3]), np.array([4, 5]))
    assert np.array_equal(contiguous, arr[1:4, 2:4, 4:6])
    roi = demo_project.rois.rois[0]
    mask = window._sample_roi_mask_at_indices(roi, zs, ys, xs)
    expected = np.zeros_like(mask)
    for i, z in enumerate(zs):
        plane = roi.mask_view("z", int(z), arr.shape)
        expected[i] = plane[np.ix_(ys, xs)]
    assert np.array_equal(mask, expected)
    window.close()
    app.processEvents()


def test_selected_roi_preview_is_masked_and_empty_crop_never_falls_back(
        app, synthetic_volume, monkeypatch, tmp_path):
    project = create_project(str(tmp_path / "custom_proj"), "custom_preview",
                             synthetic_volume["manifest"])
    project.rois.add(ROI(
        roi_id="roi_custom_preview", name="Custom sparse preview ROI",
        shape_kind="custom",
        params={"x0": 2, "y0": 2, "x1": 8, "y1": 8,
                "runs": [[0, 2, 0, 4]]},
        z_start=1, z_end=5, color="#58d68d",
        notes="Only exists on the first z slice for empty-crop testing."))
    project.save()
    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(mw.QMessageBox, name,
                            staticmethod(lambda *a, **k: None))
    monkeypatch.setenv("FRREACT_FRONT_APP_DATA", str(tmp_path / "appdata2"))
    window = mw.WorkbenchWindow(project)
    window.resize(1100, 760)
    window.show()
    app.processEvents()
    item = window.roi_list.item(0)
    item.setSelected(True)
    window.roi_list.setCurrentItem(item)
    app.processEvents()
    assert window.view3d_target_id == "roi_custom_preview"
    assert window.view3d_model.shape == (4, 6, 6)

    fake = FakeViewer()
    window.viewer3d = fake
    window.show_3d_preview()
    app.processEvents()
    gray_calls = [c for c in fake.calls if c[0] == "gray"]
    assert len(gray_calls) == 1
    _, shape, _opacity, kwargs = gray_calls[0]
    assert shape == (4, 6, 6)
    assert kwargs["sampled"] is True
    assert kwargs["mask_zyx"] is not None and kwargs["mask_zyx"].shape == shape
    assert kwargs["mask_zyx"].any()
    assert kwargs["grid_origin_m"] is not None
    assert kwargs["grid_spacing_m"] is not None
    assert any(c[0] == "roi_surface" for c in fake.calls)

    # Crop to z indices that do not intersect the sparse custom ROI at all.
    window.preview_clip_axis.setCurrentIndex(0)
    window.preview_clip_lo.setValue(0.5)
    window.preview_clip_hi.setValue(1.0)
    window.apply_clip_3d()
    app.processEvents()
    assert len([c for c in fake.calls if c[0] == "gray"]) == 1
    assert "no voxels inside the current 3D crop" in window.preview_status.text()
    assert "full sample is not substituted" in window.preview_status.text()
    assert window.view3d_target_id == "roi_custom_preview"
    assert fake.clears >= 1
    window.close()
    app.processEvents()
