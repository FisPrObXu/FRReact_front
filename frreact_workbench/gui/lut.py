"""Colour lookup tables for the 2-D slice views.

Dragonfly ships its LUT definitions as small Python modules under
``<Dragonfly>/python/orslut/LUTs``.  When a Dragonfly installation is found we
read those control points directly, so the selection names and colours in
FRReact_front match Dragonfly instead of duplicating (or guessing) them.

The parser is intentionally narrow: it only extracts the LUT title and the
``ColorControlPoint(position, Color(r, g, b))`` literals.  When no Dragonfly
installation is available a few procedural fallbacks keep the UI usable.
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np

DEFAULT_DRAGONFLY_LUT_DIR = r"C:\Program Files\Dragonfly\python\orslut\LUTs"

_TITLE_RE = re.compile(
    r"def\s+getLUTDefinitionTitle\s*\([^)]*\)\s*:\s*\n\s*return\s+"
    r"['\"]([^'\"]+)['\"]")
_POINT_RE = re.compile(
    r"ColorControlPoint\(\s*([-+0-9.eE]+)\s*,\s*"
    r"Color\(\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)\s*,\s*([-+0-9.eE]+)\s*\)")

# A compact fallback set.  Dragonfly's own definitions take precedence whenever
# they are available; these only prevent an empty picker on a clean machine.
_FALLBACK_POINTS: Dict[str, List[Tuple[float, float, float, float]]] = {
    "Grayscale": [(0.0, 0, 0, 0), (1.0, 1, 1, 1)],
    "Inverted": [(0.0, 1, 1, 1), (1.0, 0, 0, 0)],
    "Jet": [
        (0.0, 0, 0, 0.5), (0.125, 0, 0, 1), (0.375, 0, 1, 1),
        (0.625, 1, 1, 0), (0.875, 1, 0, 0), (1.0, 0.5, 0, 0),
    ],
    "Hot Metal": [
        (0.0, 0, 0, 0), (0.33, 0.55, 0, 0), (0.66, 1, 0.55, 0),
        (1.0, 1, 1, 1),
    ],
    "Fire": [
        (0.0, 0, 0, 0), (0.25, 0.6, 0, 0), (0.55, 1, 0.45, 0),
        (0.8, 1, 0.95, 0.25), (1.0, 1, 1, 1),
    ],
    "Ice": [
        (0.0, 0, 0, 0.15), (0.35, 0, 0.55, 0.9), (0.7, 0.4, 0.9, 1),
        (1.0, 1, 1, 1),
    ],
    "Rainbow": [
        (0.0, 0.5, 0, 1), (0.25, 0, 0.7, 1), (0.5, 0, 1, 0.3),
        (0.75, 1, 0.85, 0), (1.0, 1, 0, 0),
    ],
    "Spectrum": [
        (0.0, 0, 0, 0), (0.2, 0.35, 0, 0.65), (0.4, 0, 0.65, 0.65),
        (0.6, 0.2, 0.75, 0.1), (0.8, 0.9, 0.65, 0), (1.0, 1, 1, 1),
    ],
    "Cyan": [(0.0, 0, 0, 0), (1.0, 0, 1, 1)],
    "Red": [(0.0, 0, 0, 0), (1.0, 1, 0, 0)],
    "Green": [(0.0, 0, 0, 0), (1.0, 0, 1, 0)],
    "Blue": [(0.0, 0, 0, 0), (1.0, 0, 0, 1)],
    "Magenta": [(0.0, 0, 0, 0), (1.0, 1, 0, 1)],
    "Yellow": [(0.0, 0, 0, 0), (1.0, 1, 1, 0)],
    "Copper": [(0.0, 0, 0, 0), (1.0, 1, 0.64, 0.4)],
}


@dataclass(frozen=True)
class LutSpec:
    name: str
    points: Tuple[Tuple[float, float, float, float], ...]
    source: str


def _candidate_dirs() -> List[str]:
    dirs = []
    env_dir = os.environ.get("FRREACT_FRONT_DRAGONFLY_LUT_DIR")
    if env_dir:
        dirs.append(env_dir)
    orspath = os.environ.get("orspath")
    if orspath:
        dirs.append(os.path.join(orspath, "python", "orslut", "LUTs"))
    dirs.append(DEFAULT_DRAGONFLY_LUT_DIR)
    unique = []
    seen = set()
    for path in dirs:
        absolute = os.path.abspath(path)
        if absolute not in seen:
            seen.add(absolute)
            unique.append(absolute)
    return unique


def _parse_lut_file(path: str) -> Optional[LutSpec]:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError:
        return None
    title_match = _TITLE_RE.search(text)
    if not title_match:
        return None
    points = []
    for match in _POINT_RE.finditer(text):
        position, red, green, blue = (float(v) for v in match.groups())
        if not all(np.isfinite(v) for v in (position, red, green, blue)):
            continue
        points.append((position, red, green, blue))
    if len(points) < 2:
        return None
    points.sort(key=lambda item: item[0])
    # Remove duplicate positions; the later definition wins.
    cleaned = []
    for point in points:
        if cleaned and abs(point[0] - cleaned[-1][0]) < 1e-12:
            cleaned[-1] = point
        else:
            cleaned.append(point)
    return LutSpec(name=title_match.group(1).strip(), points=tuple(cleaned),
                   source=path)


@lru_cache(maxsize=8)
def _scan_luts(lut_dir: Optional[str]) -> Dict[str, LutSpec]:
    specs: Dict[str, LutSpec] = {}
    dirs = [os.path.abspath(lut_dir)] if lut_dir else _candidate_dirs()
    for directory in dirs:
        if not os.path.isdir(directory):
            continue
        for filename in sorted(os.listdir(directory)):
            if not filename.endswith(".py") or filename.startswith("__"):
                continue
            spec = _parse_lut_file(os.path.join(directory, filename))
            if spec is None:
                continue
            key = spec.name
            if key in specs:
                key = "%s [%s]" % (spec.name, os.path.splitext(filename)[0])
            specs[key] = spec
    for name, points in _FALLBACK_POINTS.items():
        specs.setdefault(name, LutSpec(name=name, points=tuple(points),
                                       source="builtin"))
    return dict(specs)


def available_lut_names(lut_dir: Optional[str] = None) -> List[str]:
    """LUT names, with Grayscale first and the rest alphabetically sorted."""
    names = sorted(_scan_luts(lut_dir), key=lambda name: name.lower())
    if "Grayscale" in names:
        names.remove("Grayscale")
        names.insert(0, "Grayscale")
    return names


def lut_spec(name: str, lut_dir: Optional[str] = None) -> LutSpec:
    specs = _scan_luts(lut_dir)
    if name in specs:
        return specs[name]
    return specs["Grayscale"]


def _interpolate(points: Sequence[Sequence[float]], size: int) -> np.ndarray:
    positions = np.asarray([point[0] for point in points], dtype=np.float64)
    colors = np.asarray([[point[1], point[2], point[3]] for point in points],
                        dtype=np.float64)
    positions = np.clip(positions, 0.0, 1.0)
    order = np.argsort(positions)
    positions = positions[order]
    colors = colors[order]
    # np.interp requires strictly increasing x; enforce it without changing the
    # visible ramp for well-formed definitions.
    for index in range(1, len(positions)):
        if positions[index] <= positions[index - 1]:
            positions[index] = positions[index - 1] + 1e-12
    x = np.linspace(0.0, 1.0, max(2, int(size)))
    channels = [np.interp(x, positions, colors[:, channel])
                for channel in range(3)]
    rgb = np.stack(channels, axis=1)
    return np.clip(np.round(rgb * 255.0), 0, 255).astype(np.uint8)


@lru_cache(maxsize=128)
def lut_rgb(name: str, size: int = 256,
            lut_dir: Optional[str] = None) -> np.ndarray:
    """Return an ``(size, 3)`` uint8 RGB table for ``name``."""
    spec = lut_spec(name, lut_dir)
    table = _interpolate(spec.points, size)
    table.flags.writeable = False
    return table


def resample_rgb(colors: Sequence[Sequence[float]], size: int = 256) -> np.ndarray:
    """Resample an arbitrary RGB sequence (e.g. Dragonfly samples) to ``size``."""
    arr = np.asarray(colors, dtype=np.float64)
    if arr.ndim != 2 or arr.shape[1] < 3 or arr.shape[0] < 2:
        raise ValueError("Expected at least two RGB rows")
    if np.nanmax(arr) <= 1.0:
        arr = arr * 255.0
    arr = np.clip(arr, 0, 255)
    x_old = np.linspace(0.0, 1.0, arr.shape[0])
    x_new = np.linspace(0.0, 1.0, max(2, int(size)))
    channels = [np.interp(x_new, x_old, arr[:, channel]) for channel in range(3)]
    rgb = np.stack(channels, axis=1)
    return np.clip(np.round(rgb), 0, 255).astype(np.uint8)


def clear_cache() -> None:
    _scan_luts.cache_clear()
    lut_rgb.cache_clear()
