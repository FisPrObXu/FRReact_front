"""A small wrapping layout for toolbars and button rows.

The layout keeps controls on one line when there is room and wraps them onto
additional lines as the available width shrinks.  It is intentionally
independent of platform styles so the same behaviour can be tested headless.
"""
from __future__ import annotations

from typing import List, Optional

from PySide6.QtCore import QPoint, QRect, QSize, Qt
from PySide6.QtWidgets import QLayout, QLayoutItem, QSizePolicy, QWidget


class FlowLayout(QLayout):
    def __init__(self, parent: Optional[QWidget] = None, margin: int = 0,
                 h_spacing: int = 6, v_spacing: int = 6):
        super().__init__(parent)
        self._items: List[QLayoutItem] = []
        self._h_spacing = int(h_spacing)
        self._v_spacing = int(v_spacing)
        self.setContentsMargins(int(margin), int(margin), int(margin), int(margin))

    def addItem(self, item: QLayoutItem) -> None:  # noqa: N802
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> Optional[QLayoutItem]:  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int) -> Optional[QLayoutItem]:  # noqa: N802
        if 0 <= index < len(self._items):
            return self._items.pop(index)
        return None

    def expandingDirections(self):  # noqa: N802
        return Qt.Orientations(Qt.Orientation(0))

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        return self._do_layout(QRect(0, 0, max(1, int(width)), 0), test_only=True)

    def setGeometry(self, rect: QRect) -> None:  # noqa: N802
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802
        size = QSize()
        for item in self._items:
            item_size = item.minimumSize()
            size = size.expandedTo(item_size)
        margins = self.contentsMargins()
        size += QSize(margins.left() + margins.right(),
                      margins.top() + margins.bottom())
        return size

    def _do_layout(self, rect: QRect, *, test_only: bool) -> int:
        margins = self.contentsMargins()
        effective = rect.adjusted(margins.left(), margins.top(),
                                  -margins.right(), -margins.bottom())
        x = effective.x()
        y = effective.y()
        line_height = 0
        width = max(1, effective.width())
        for item in self._items:
            if item.isEmpty():
                continue
            hint = item.sizeHint()
            item_width = min(max(1, hint.width()), width)
            item_height = hint.height()
            if item_width < hint.width() and item.hasHeightForWidth():
                try:
                    item_height = max(item_height,
                                      int(item.heightForWidth(item_width)))
                except Exception:  # noqa: BLE001
                    pass
            next_x = x + item_width + self._h_spacing
            if next_x - self._h_spacing > effective.x() + width and line_height > 0:
                x = effective.x()
                y += line_height + self._v_spacing
                next_x = x + item_width + self._h_spacing
                line_height = 0
            if not test_only:
                item.setGeometry(QRect(x, y, item_width, item_height))
            x = next_x
            line_height = max(line_height, item_height)
        return y + line_height - rect.y() + margins.bottom()

    @staticmethod
    def _policy_ok(widget: QWidget) -> bool:
        return widget.sizePolicy().horizontalPolicy() != QSizePolicy.Ignored
