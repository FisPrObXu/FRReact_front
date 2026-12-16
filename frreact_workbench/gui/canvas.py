"""Slice viewer with real mouse interaction: rectangle / ellipse / polygon ROI drawing."""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from PySide6.QtCore import QLineF, QPoint, QRect, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QPolygon
from PySide6.QtWidgets import QSizePolicy, QWidget

from .lut import lut_rgb

CAPTION_HEIGHT = 22

AXIS_LABELS = {
    "z": ("x", "y", "XY slice"),
    "y": ("x", "z", "XZ slice"),
    "x": ("y", "z", "YZ slice"),
}


def _as_qimage(gray: np.ndarray, window: Tuple[float, float],
               lut: Optional[np.ndarray] = None) -> QImage:
    lo, hi = float(window[0]), float(window[1])
    data = np.asarray(gray, dtype=np.float32)
    if hi <= lo:
        hi = lo + 1.0
    scaled = np.clip((data - lo) / (hi - lo), 0.0, 1.0)
    if lut is None:
        buf = (scaled * 255.0).astype(np.uint8)
        buf = np.ascontiguousarray(buf)
        h, w = buf.shape
        return QImage(buf.data, w, h, w, QImage.Format_Grayscale8).copy()
    table = np.asarray(lut, dtype=np.uint8)
    if table.ndim != 2 or table.shape[1] != 3 or table.shape[0] < 2:
        raise ValueError("Expected an N x 3 uint8 color array")
    indices = (scaled * (table.shape[0] - 1)).astype(np.intp)
    rgb = np.ascontiguousarray(table[indices])
    h, w = rgb.shape[:2]
    return QImage(rgb.data, w, h, 3 * w, QImage.Format_RGB888).copy()


def _mask_qimage(mask: np.ndarray, color: QColor, alpha: int = 90) -> QImage:
    mask = np.asarray(mask, dtype=bool)
    h, w = mask.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[mask] = (color.red(), color.green(), color.blue(), alpha)
    rgba = np.ascontiguousarray(rgba)
    return QImage(rgba.data, w, h, 4 * w, QImage.Format_RGBA8888).copy()


def _rotate_array(array: np.ndarray, quarter_turns: int) -> np.ndarray:
    """Rotate a 2-D slice clockwise by quarter turns (clockwise positive)."""
    turns = int(quarter_turns) % 4
    if turns == 0:
        return array
    return np.rot90(array, k=-turns)


def _mask_boundary_edges(mask: np.ndarray):
    """Return pixel-boundary segments of a boolean mask, preserving holes."""
    m = np.asarray(mask, dtype=bool)
    if m.ndim != 2 or not m.any():
        return []
    h, w = m.shape
    padded = np.pad(m, 1, mode="constant", constant_values=False)
    # Horizontal edges live on row boundaries v=0..h, u=0..w-1.
    horizontal = padded[1:, 1:-1] != padded[:-1, 1:-1]
    # Vertical edges live on column boundaries u=0..w, v=0..h-1.
    vertical = padded[1:-1, 1:] != padded[1:-1, :-1]
    edges = []
    for v, u in np.argwhere(horizontal):
        edges.append((float(u), float(v), float(u + 1), float(v)))
    for v, u in np.argwhere(vertical):
        edges.append((float(u), float(v), float(u), float(v + 1)))
    return edges


_U_ARROW = ("→", "↓", "←", "↑")
_V_ARROW = ("↓", "←", "↑", "→")


class SliceView(QWidget):
    """One orthogonal slice with overlay support and ROI drawing."""

    roiDrawn = Signal(dict)
    roiPreview = Signal(dict)
    brushPainted = Signal(dict)
    brushFinished = Signal(dict)
    sliceClicked = Signal(dict)
    probeRequested = Signal(dict)
    probeCancelled = Signal()
    hoverInfo = Signal(str)
    sliceRequested = Signal(int)

    def __init__(self, axis: str = "z", parent=None):
        super().__init__(parent)
        self.axis = axis
        self._gray: Optional[np.ndarray] = None
        self._window = (0.0, 1.0)
        self._overlays: List[Tuple[np.ndarray, QColor, int]] = []
        self._tool = "navigate"
        self._lut_name = "Grayscale"
        self._lut_rgb: Optional[np.ndarray] = None
        self._probe_point: Optional[Tuple[float, float]] = None
        self._rotation = 0
        self._source_size = (1, 1)
        self._roi_outline: Optional[np.ndarray] = None
        self._drag_start: Optional[Tuple[float, float]] = None
        self._drag_now: Optional[Tuple[float, float]] = None
        self._polygon: List[Tuple[float, float]] = []
        self._brush_radius = 2
        self._brush_down = False
        self._brush_pos: Optional[Tuple[float, float]] = None
        self._brush_erase = False
        self._brush_color = QColor(255, 214, 102)
        self._freehand_points: List[Tuple[float, float]] = []
        self._zoom = 1.0
        self._pan = (0.0, 0.0)
        self._pan_start = None
        self._pan_origin = (0.0, 0.0)
        self._img_rect = QRect(0, 0, 1, 1)
        self._image_size = (1, 1)
        self._slice_index = 0
        self._slice_count = 1
        self.setMinimumSize(240, 160)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)

    # -- data ------------------------------------------------------------
    def set_slice(self, gray: np.ndarray, index: int, count: int,
                  window: Optional[Tuple[float, float]] = None) -> None:
        self._gray = np.asarray(gray)
        if self._gray.ndim == 2:
            h, w = self._gray.shape
            self._source_size = (int(w), int(h))
        self._slice_index = int(index)
        self._slice_count = int(count)
        if window is not None:
            self._window = (float(window[0]), float(window[1]))
        self.update()

    def set_window(self, window: Tuple[float, float]) -> None:
        self._window = (float(window[0]), float(window[1]))
        self.update()

    def set_lut(self, name: str) -> None:
        self._lut_name = str(name)
        self._lut_rgb = None if self._lut_name.lower() in ("grayscale", "gray") \
            else lut_rgb(self._lut_name)
        self.update()

    def set_lut_colors(self, name: str, colors: np.ndarray) -> None:
        table = np.asarray(colors, dtype=np.uint8)
        if table.ndim != 2 or table.shape[1] != 3 or table.shape[0] < 2:
            raise ValueError("Expected at least two RGB rows")
        self._lut_name = str(name)
        self._lut_rgb = table
        self.update()

    @property
    def lut_name(self) -> str:
        return self._lut_name

    def set_probe_point(self, point: Optional[Tuple[float, float]]) -> None:
        self._probe_point = (float(point[0]), float(point[1])) if point else None
        self.update()

    def clear_probe_point(self) -> None:
        self._probe_point = None
        self.update()

    def set_overlays(self, overlays: Sequence[Tuple[np.ndarray, QColor, int]]) -> None:
        self._overlays = list(overlays)
        self.update()

    def set_roi_outline(self, mask: Optional[np.ndarray]) -> None:
        """Set the selected ROI's true 2-D mask for the current slice.

        The array uses the same native orientation as ``set_slice``.  Pass
        ``None`` when no selected ROI intersects the current slice.
        """
        if mask is None:
            self._roi_outline = None
        else:
            arr = np.asarray(mask, dtype=bool)
            self._roi_outline = arr if arr.any() else None
        self.update()

    # -- rotation (clockwise quarter turns, display only) ---------------
    def set_rotation(self, quarter_turns: int) -> None:
        self._rotation = int(quarter_turns) % 4
        self.update()

    def rotate_cw(self) -> int:
        self._rotation = (self._rotation + 1) % 4
        self.update()
        return self._rotation

    def rotate_ccw(self) -> int:
        self._rotation = (self._rotation - 1) % 4
        self.update()
        return self._rotation

    @property
    def rotation(self) -> int:
        return int(self._rotation)

    def set_tool(self, tool: str) -> None:
        if tool not in ("navigate", "rectangle", "ellipse", "polygon",
                        "quadrilateral", "freehand", "brush",
                        "component_select", "probe"):
            raise ValueError("Unknown tool: %s" % tool)
        self._tool = tool
        self._polygon.clear()
        self._freehand_points = []
        self._drag_start = None
        self._drag_now = None
        self._brush_down = False
        self._brush_pos = None
        self.update()

    def set_brush_radius(self, radius: float) -> None:
        self._brush_radius = max(0.5, float(radius))
        self.update()

    def set_brush_color(self, color: QColor) -> None:
        self._brush_color = QColor(color)
        self.update()

    def displayed_shape(self) -> Tuple[int, int]:
        """(height, width) of the rotated display array."""
        if self._gray is None:
            return (0, 0)
        h, w = self._gray.shape
        return (w, h) if self._rotation % 2 else (h, w)

    def _display_dims(self) -> Tuple[int, int]:
        """(width, height) of the displayed slice."""
        if self._gray is None:
            return (1, 1)
        h, w = self._gray.shape
        return (h, w) if self._rotation % 2 else (w, h)

    def _data_to_display(self, x: float, y: float) -> Tuple[float, float]:
        """Forward transform: original slice pixel coordinates -> display coordinates."""
        w, h = self._source_size
        turns = self._rotation % 4
        if turns == 0:
            return float(x), float(y)
        if turns == 1:  # 90° clockwise: top goes to right
            return float(h) - float(y), float(x)
        if turns == 2:
            return float(w) - float(x), float(h) - float(y)
        return float(y), float(w) - float(x)

    def _display_to_data(self, dx: float, dy: float) -> Tuple[float, float]:
        """Inverse transform: display coordinates -> original slice pixel coordinates."""
        w, h = self._source_size
        turns = self._rotation % 4
        if turns == 0:
            return float(dx), float(dy)
        if turns == 1:
            return float(dy), float(h) - float(dx)
        if turns == 2:
            return float(w) - float(dx), float(h) - float(dy)
        return float(w) - float(dy), float(dx)

    def _compute_image_rect(self) -> QRect:
        if self._gray is None:
            return QRect(0, 0, 1, 1)
        dw, dh = self._display_dims()
        avail_w = max(1, self.width())
        avail_h = max(1, self.height() - CAPTION_HEIGHT)
        scale = min(avail_w / float(dw), avail_h / float(dh)) * self._zoom
        tw = max(1, int(dw * scale))
        th = max(1, int(dh * scale))
        left = (avail_w - tw) // 2 + int(self._pan[0])
        top = (avail_h - th) // 2 + int(self._pan[1])
        return QRect(left, top, tw, th)

    def _widget_float_from_display(self, dx: float, dy: float) -> Tuple[float, float]:
        rect = self._compute_image_rect()
        dw, dh = self._display_dims()
        px = rect.left() + dx * rect.width() / float(max(1, dw))
        py = rect.top() + dy * rect.height() / float(max(1, dh))
        return float(px), float(py)

    def widget_pos_for_image_point(self, x: float, y: float) -> QPoint:
        """Forward map from original slice coordinates to widget pixels."""
        if self._gray is None:
            return QPoint(0, 0)
        dx, dy = self._data_to_display(x, y)
        px, py = self._widget_float_from_display(dx, dy)
        return QPoint(int(round(px)), int(round(py)))

    def image_point_for_widget_pos(self, pos) -> Optional[Tuple[float, float]]:
        """Inverse map from widget pixels to original slice voxel coordinates."""
        if self._gray is None:
            return None
        rect = self._compute_image_rect()
        if not rect.contains(pos):
            return None
        dw, dh = self._display_dims()
        dx = (pos.x() - rect.left()) * dw / float(max(1, rect.width()))
        dy = (pos.y() - rect.top()) * dh / float(max(1, rect.height()))
        dx = min(max(dx, 0.0), float(dw))
        dy = min(max(dy, 0.0), float(dh))
        x, y = self._display_to_data(dx, dy)
        w, h = self._source_size
        # Snap only when the integer-click QPoint round-trip error is within
        # one screen pixel; this keeps voxel-edge drags from expanding by a
        # whole voxel through floor/ceil while preserving free positioning.
        if self._rotation % 2:
            tol_x = max(1e-6, dh / float(max(1, rect.height())))
            tol_y = max(1e-6, dw / float(max(1, rect.width())))
        else:
            tol_x = max(1e-6, dw / float(max(1, rect.width())))
            tol_y = max(1e-6, dh / float(max(1, rect.height())))
        if abs(x - round(x)) <= tol_x:
            x = float(round(x))
        if abs(y - round(y)) <= tol_y:
            y = float(round(y))
        return (min(max(x, 0.0), float(w)),
                min(max(y, 0.0), float(h)))

    # -- painting --------------------------------------------------------
    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(24, 24, 26))
        if self._gray is None:
            painter.setPen(QPen(QColor(180, 180, 180)))
            painter.drawText(self.rect(), Qt.AlignCenter, "Data not loaded")
            return
        h, w = self._gray.shape
        self._source_size = (w, h)
        dw, dh = self._display_dims()
        self._image_size = (dw, dh)
        self._img_rect = self._compute_image_rect()
        painter.drawImage(
            self._img_rect,
            _as_qimage(_rotate_array(self._gray, self._rotation),
                       self._window, self._lut_rgb))
        for mask, color, alpha in self._overlays:
            if mask.shape != self._gray.shape:
                continue
            rotated = _rotate_array(mask, self._rotation)
            painter.drawImage(self._img_rect,
                              _mask_qimage(rotated, QColor(color), alpha))
        painter.setRenderHint(QPainter.Antialiasing, True)
        # Selected ROI outline: exact mask boundary, holes and concavities kept.
        if self._roi_outline is not None and self._roi_outline.shape == self._gray.shape:
            edges = _mask_boundary_edges(self._roi_outline)
            if edges:
                lines = []
                for x0, y0, x1, y1 in edges:
                    d0 = self._data_to_display(x0, y0)
                    d1 = self._data_to_display(x1, y1)
                    p0 = self._widget_float_from_display(*d0)
                    p1 = self._widget_float_from_display(*d1)
                    lines.append(QLineF(p0[0], p0[1], p1[0], p1[1]))
                painter.setPen(QPen(QColor(8, 8, 10, 235), 3.2,
                                    Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                painter.drawLines(lines)
                painter.setPen(QPen(QColor(255, 233, 77), 1.6,
                                    Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                painter.drawLines(lines)
        if self._probe_point is not None:
            center = self.widget_pos_for_image_point(*self._probe_point)
            painter.setPen(QPen(QColor(255, 214, 102), 1, Qt.DashLine))
            painter.drawLine(QPoint(center.x(), self._img_rect.top()),
                             QPoint(center.x(), self._img_rect.bottom()))
            painter.drawLine(QPoint(self._img_rect.left(), center.y()),
                             QPoint(self._img_rect.right(), center.y()))
            painter.setPen(QPen(QColor(255, 214, 102), 2))
            painter.drawEllipse(center, 5, 5)
        # in-progress shape (stored in original coordinates, drawn forward)
        pen = QPen(QColor(255, 214, 102), 2, Qt.DashLine)
        painter.setPen(pen)
        if self._drag_start and self._drag_now:
            p0 = self.widget_pos_for_image_point(*self._drag_start)
            p1 = self.widget_pos_for_image_point(*self._drag_now)
            if self._tool == "rectangle":
                painter.drawRect(QRect(p0, p1).normalized())
            elif self._tool == "ellipse":
                painter.drawEllipse(QRect(p0, p1).normalized())
        if self._polygon:
            poly = QPolygon([self.widget_pos_for_image_point(x, y) for x, y in self._polygon])
            painter.drawPolyline(poly)
            painter.setBrush(QColor(255, 214, 102, 120))
            for x, y in self._polygon:
                p = self.widget_pos_for_image_point(x, y)
                painter.drawEllipse(p, 3, 3)
        if self._freehand_points:
            poly = QPolygon([self.widget_pos_for_image_point(x, y)
                             for x, y in self._freehand_points])
            painter.drawPolyline(poly)
        if self._tool == "brush" and self._brush_pos is not None:
            p = self.widget_pos_for_image_point(*self._brush_pos)
            radius_px = max(2, int(round(self._brush_radius *
                                          self._img_rect.width() /
                                          float(max(1, dw)))))
            brush = QColor(236, 112, 99) if self._brush_erase else QColor(self._brush_color)
            painter.setPen(QPen(brush, 2))
            painter.setBrush(QColor(brush.red(), brush.green(), brush.blue(), 55))
            painter.drawEllipse(p, radius_px, radius_px)
        # orientation indicator (rotates with the slice)
        turns = self._rotation % 4
        xlab, ylab, name = AXIS_LABELS[self.axis]
        indicator = "+%s %s   +%s %s   Rotation %d°" % (
            xlab, _U_ARROW[turns], ylab, _V_ARROW[turns], turns * 90)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(0, 0, 0, 145))
        painter.drawRoundedRect(QRect(8, 8, 196, 22), 4, 4)
        painter.setPen(QPen(QColor(255, 233, 77)))
        painter.drawText(QRect(14, 8, 186, 22), Qt.AlignLeft | Qt.AlignVCenter,
                         indicator)
        # caption
        painter.setPen(QPen(QColor(220, 220, 220)))
        painter.drawText(6, self.height() - 6,
                         "%s %d / %d  Rot %d°  +%s %s  +%s %s  Tools = %s  Scale = %.1f x"
                         % (name, self._slice_index + 1, self._slice_count,
                            turns * 90, xlab, _U_ARROW[turns],
                            ylab, _V_ARROW[turns], self._tool, self._zoom))
        painter.end()

    # -- interaction -----------------------------------------------------
    def mousePressEvent(self, event) -> None:  # noqa: N802
        if self._gray is None:
            return
        pt = self.image_point_for_widget_pos(event.position().toPoint())
        if event.button() == Qt.MiddleButton:
            self._pan_start = event.position().toPoint()
            self._pan_origin = self._pan
            return
        if pt is None:
            return
        if self._tool == "probe":
            if event.button() == Qt.LeftButton:
                self._probe_point = pt
                self.update()
                self.probeRequested.emit({"x": float(pt[0]), "y": float(pt[1]),
                                          "view_axis": self.axis,
                                          "slice_index": self._slice_index})
            elif event.button() == Qt.RightButton:
                self.clear_probe_point()
            return
        if self._tool == "component_select":
            if event.button() == Qt.LeftButton:
                self.sliceClicked.emit({"x": float(pt[0]), "y": float(pt[1]),
                                        "view_axis": self.axis,
                                        "slice_index": self._slice_index})
            return
        if event.button() == Qt.RightButton and self._tool == "polygon":
            self._finish_polygon()
            return
        if event.button() == Qt.RightButton and self._tool == "brush":
            self._brush_down = True
            self._brush_erase = True
            self._brush_pos = pt
            self.brushPainted.emit({"x": float(pt[0]), "y": float(pt[1]),
                                    "erase": True,
                                    "view_axis": self.axis,
                                    "slice_index": self._slice_index})
            self.update()
            return
        if event.button() != Qt.LeftButton:
            return
        if self._tool == "brush":
            self._brush_down = True
            self._brush_erase = False
            self._brush_pos = pt
            self.brushPainted.emit({"x": float(pt[0]), "y": float(pt[1]),
                                    "erase": False,
                                    "view_axis": self.axis,
                                    "slice_index": self._slice_index})
            self.update()
        elif self._tool in ("rectangle", "ellipse"):
            self._drag_start = pt
            self._drag_now = pt
            self.update()
        elif self._tool in ("polygon", "quadrilateral"):
            self._polygon.append(pt)
            if self._tool == "quadrilateral" and len(self._polygon) == 4:
                self._finish_polygon()
            self.update()
        elif self._tool == "freehand":
            self._freehand_points = [pt]
            self.update()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        pt = self.image_point_for_widget_pos(event.position().toPoint())
        if pt is not None and self._gray is not None:
            h, w = self._gray.shape
            col = min(max(int(pt[0]), 0), w - 1)
            row = min(max(int(pt[1]), 0), h - 1)
            value = int(self._gray[row, col])
            xlab, ylab, _ = AXIS_LABELS[self.axis]
            self.hoverInfo.emit("Index %s = %d  %s = %d  Greyscale = %d"
                                % (xlab, col, ylab, row, value))
        if self._pan_start is not None:
            delta = event.position().toPoint() - self._pan_start
            self._pan = (self._pan_origin[0] + delta.x(),
                         self._pan_origin[1] + delta.y())
            self.update()
            return
        if self._tool == "brush":
            self._brush_pos = pt
            if self._brush_down and pt is not None:
                self.brushPainted.emit({"x": float(pt[0]), "y": float(pt[1]),
                                        "erase": self._brush_erase,
                                        "view_axis": self.axis,
                                        "slice_index": self._slice_index})
            self.update()
        elif self._tool == "freehand" and pt is not None and self._freehand_points:
            if (abs(pt[0] - self._freehand_points[-1][0]) +
                    abs(pt[1] - self._freehand_points[-1][1])) >= 1.0:
                self._freehand_points.append(pt)
            self.roiPreview.emit({"shape_kind": "freehand",
                                  "params": {"points": [[float(x), float(y)]
                                                        for x, y in self._freehand_points]},
                                  "view_axis": self.axis})
            self.update()
        if self._drag_start is not None and pt is not None:
            self._drag_now = pt
            self.roiPreview.emit({"shape_kind": self._tool,
                                  "params": {"x0": float(min(self._drag_start[0], pt[0])),
                                             "y0": float(min(self._drag_start[1], pt[1])),
                                             "x1": float(max(self._drag_start[0], pt[0])),
                                             "y1": float(max(self._drag_start[1], pt[1]))},
                                  "view_axis": self.axis})
            self.update()
        elif self._tool in ("polygon", "quadrilateral") and pt is not None and self._polygon:
            self.roiPreview.emit({"shape_kind": "polygon",
                                  "params": {"points": [[float(x), float(y)]
                                                        for x, y in self._polygon]},
                                  "view_axis": self.axis})

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if self._tool in ("polygon", "quadrilateral") and len(self._polygon) >= 3:
            self._finish_polygon()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MiddleButton:
            self._pan_start = None
            return
        if self._tool == "brush":
            was_erase = bool(self._brush_erase)
            self._brush_down = False
            self._brush_erase = False
            self.update()
            self.brushFinished.emit({"axis": self.axis,
                                     "slice_index": self._slice_index,
                                     "erase": was_erase})
            return
        if self._tool == "freehand":
            points = [[float(x), float(y)] for x, y in self._freehand_points]
            self._freehand_points = []
            self.update()
            if len(points) >= 3:
                self.roiDrawn.emit({"shape_kind": "freehand",
                                    "params": {"points": points},
                                    "view_axis": self.axis})
            return
        if self._tool not in ("rectangle", "ellipse"):
            return
        if self._drag_start is None or self._drag_now is None:
            return
        (x0, y0), (x1, y1) = self._drag_start, self._drag_now
        self._drag_start = None
        self._drag_now = None
        self.update()
        if self._gray is None:
            return
        h, w = self._gray.shape
        x0, x1 = sorted((max(0.0, min(x0, float(w))), max(0.0, min(x1, float(w)))))
        y0, y1 = sorted((max(0.0, min(y0, float(h))), max(0.0, min(y1, float(h)))))
        if x1 - x0 < 2 or y1 - y0 < 2:
            return
        if self._tool == "rectangle":
            self.roiDrawn.emit({
                "shape_kind": "rectangle",
                "params": {"x0": float(x0), "y0": float(y0),
                           "x1": float(x1), "y1": float(y1)},
                "view_axis": self.axis,
            })
        else:
            self.roiDrawn.emit({
                "shape_kind": "ellipse",
                "params": {"cx": 0.5 * (x0 + x1), "cy": 0.5 * (y0 + y1),
                           "rx": 0.5 * (x1 - x0), "ry": 0.5 * (y1 - y0)},
                "view_axis": self.axis,
            })

    def _finish_polygon(self) -> None:
        if len(self._polygon) < 3:
            self._polygon.clear()
            self.update()
            return
        points = [[float(x), float(y)] for x, y in self._polygon]
        self._polygon.clear()
        self.update()
        kind = "quadrilateral" if self._tool == "quadrilateral" else "polygon"
        self.roiDrawn.emit({"shape_kind": kind, "params": {"points": points},
                            "view_axis": self.axis})

    def cancel_drawing(self) -> None:
        self._drag_start = None
        self._drag_now = None
        self._polygon.clear()
        self._freehand_points = []
        self._brush_down = False
        self._brush_pos = None
        self._brush_erase = False
        self.update()

    def wheelEvent(self, event) -> None:  # noqa: N802
        if self._gray is None:
            return
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self._zoom = min(max(self._zoom * factor, 0.25), 20.0)
        self.update()
        event.accept()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        if event.key() == Qt.Key_Escape:
            if self._tool == "probe":
                self.clear_probe_point()
                self.probeCancelled.emit()
                return
            self.cancel_drawing()
            return
        if event.key() in (Qt.Key_Return, Qt.Key_Enter) and self._tool == "polygon":
            self._finish_polygon()
            return
        super().keyPressEvent(event)
