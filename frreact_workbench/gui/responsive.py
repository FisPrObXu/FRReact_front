"""Pure geometry helpers for responsive window and splitter layout.

All values are Qt logical device-independent pixels.  Keeping the arithmetic
here makes off-screen tests independent of the physical monitor attached to
the workstation.
"""
from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

Rect = Tuple[int, int, int, int]  # x, y, width, height


def _clamp(value: int, low: int, high: int) -> int:
    return max(low, min(high, int(value)))


def fit_window_geometry(available: Rect, desired: Sequence[int],
                        saved: Optional[Sequence[int]] = None,
                        min_size: Sequence[int] = (720, 480),
                        margin: int = 12) -> Rect:
    """Return a window geometry fully inside ``available`` work area.

    ``saved`` is an optional previously restored geometry.  It is clamped to
    the current screen and shrunk if it no longer fits; when missing or
    invalid, a centred ``desired`` size is used instead.
    """
    ax, ay, aw, ah = (int(v) for v in available)
    max_w = max(1, aw - 2 * margin)
    max_h = max(1, ah - 2 * margin)
    min_w = min(int(min_size[0]), max_w)
    min_h = min(int(min_size[1]), max_h)
    source: Optional[Tuple[int, int, int, int]] = None
    if saved is not None and len(saved) == 4:
        try:
            sw, sh = int(saved[2]), int(saved[3])
            if sw > 0 and sh > 0:
                source = (int(saved[0]), int(saved[1]),
                          max(min_w, min(max_w, sw)),
                          max(min_h, min(max_h, sh)))
        except (TypeError, ValueError):
            source = None
    if source is None:
        dw = _clamp(int(desired[0]), min_w, max_w)
        dh = _clamp(int(desired[1]), min_h, max_h)
        x = ax + (aw - dw) // 2
        y = ay + (ah - dh) // 2
        return (x, y, dw, dh)
    x, y, w, h = source
    x = _clamp(x, ax, ax + aw - w)
    y = _clamp(y, ay, ay + ah - h)
    return (x, y, w, h)


def fit_splitter_sizes(total_width: int, saved: Optional[Sequence[int]] = None,
                       min_center: int = 320, min_left: int = 220,
                       min_right: int = 240) -> List[int]:
    """Return [left, center, right] splitter sizes that fit ``total_width``.

    Valid saved sizes keep their proportions and are only compressed when the
    width is too small.  Invalid or missing sizes fall back to an adaptive
    default.  The centre view always receives at least ``min_center`` when the
    total width permits it.
    """
    total = max(1, int(total_width))
    mins = [max(0, int(min_left)), max(0, int(min_center)), max(0, int(min_right))]
    if sum(mins) > total:
        # Preserve the centre drawing area first, then split the remainder.
        center = max(1, min(int(min_center), total))
        rest = max(0, total - center)
        left = int(round(rest * (mins[0] / max(1, mins[0] + mins[2]))))
        right = rest - left
        return [max(0, left), center, max(0, right)]
    valid_saved = (saved is not None and len(saved) == 3 and
                   all(int(v) >= 0 for v in saved) and sum(int(v) for v in saved) > 0)
    if valid_saved:
        s = [float(int(v)) for v in saved]
        if s[1] > 0 and s[0] + s[2] > 0:
            scale = total / sum(s)
            out = [max(1, int(round(v * scale))) for v in s]
            out[1] = total - out[0] - out[2]
            # Enforce usable side panels/centre without dropping user ratios
            # unless the current width cannot satisfy them.
            if out[1] < mins[1]:
                need = mins[1] - out[1]
                side_total = max(1, out[0] + out[2])
                take_l = min(out[0], int(round(need * out[0] / side_total)))
                take_r = min(out[2], need - take_l)
                if take_l + take_r < need:
                    take_l = min(out[0], need - take_r)
                out[0] -= take_l
                out[2] -= take_r
                out[1] = total - out[0] - out[2]
            for idx, key in ((0, 0), (2, 2)):
                if out[idx] < mins[key]:
                    delta = mins[key] - out[idx]
                    if out[1] - delta >= mins[1]:
                        out[idx] += delta
                        out[1] -= delta
            return [int(out[0]), int(out[1]), int(out[2])]
    left = _clamp(int(round(total * 0.22)), mins[0], min(340, max(mins[0], total // 3)))
    right = _clamp(int(round(total * 0.29)), mins[2], min(420, max(mins[2], total // 3)))
    if left + right + mins[1] > total:
        side_total = left + right
        budget = max(0, total - mins[1])
        if side_total > 0:
            left = int(round(budget * left / side_total))
            right = max(0, budget - left)
        else:
            left, right = 0, 0
    center = total - left - right
    return [max(0, left), max(1, center), max(0, right)]


def viewport_size_for_window(window_width: int, window_height: int,
                             extra_height: int = 120) -> Tuple[int, int]:
    """Approximate visible panel height after menus/status/margins."""
    return (max(1, int(window_width) - 24),
            max(1, int(window_height) - int(extra_height)))


__all__ = ["Rect", "fit_window_geometry", "fit_splitter_sizes",
           "viewport_size_for_window"]
