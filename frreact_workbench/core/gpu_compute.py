"""CUDA acceleration layer for FRReact_front A-side array computations.

Every operation in this module has a NumPy/SciPy reference path and an optional
CuPy path.  The GPU path must reproduce the CPU result exactly or within the
documented floating-point tolerance; tests compare both on synthetic data.
Any GPU failure falls back to the CPU path unless the user explicitly forced
``gpu`` (``FRREACT_FRONT_GPU_BACKEND=gpu``), in which case the failure is raised instead
of silently pretending the computation was accelerated.

Accelerated here:
  * histogram / per-class voxel counting (searchsorted + bincount);
  * 6/18/26-neighbourhood connected components;
  * Euclidean distance transform (local thickness);
  * rock-phase / flow-label lookup tables;
  * integer value bincount (label statistics).

The 3-D-ASE multiscale features (`frreact_workbench.ase.features`) use the same
CuPy loader and device policy.  The Random Forest classifier remains on the CPU
by design (deterministic scikit-learn model); Multi-Otsu/GMM operate on at most
256 histogram bins, where a GPU launch would cost more than the computation.
"""
from __future__ import annotations

import os
import threading
from datetime import datetime, timezone
from typing import Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from ..branding import GPU_BACKEND_ENVS, GPU_PREFERRED_NAME_ENVS

BACKEND_ENV = GPU_BACKEND_ENVS[0]
MIN_VOXELS_ENV = "FRREACT_FRONT_GPU_MIN_VOXELS"
VRAM_FRACTION_ENV = "FRREACT_FRONT_GPU_VRAM_FRACTION"
LEGACY_MIN_VOXELS_ENVS = ("CTPRO_GPU_MIN_VOXELS", "FRLBM_GPU_MIN_VOXELS")
LEGACY_VRAM_FRACTION_ENVS = ("CTPRO_GPU_VRAM_FRACTION", "FRLBM_GPU_VRAM_FRACTION")
DEFAULT_MIN_VOXELS = 8_000_000
DEFAULT_VRAM_FRACTION = 0.55

_LOCK = threading.RLock()
_LAST: Dict[str, Dict] = {}
_CALLS: Dict[str, Dict[str, int]] = {}
_CP = None
_CP_ERROR: Optional[str] = None


class GpuComputeError(RuntimeError):
    """Raised when the GPU path was explicitly requested and cannot run."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _record(op: str, backend: str, note: Optional[str] = None) -> None:
    _LAST[op] = {"backend": backend, "note": note, "at": _now()}
    counters = _CALLS.setdefault(op, {"gpu": 0, "cpu": 0})
    counters[backend] = int(counters.get(backend, 0)) + 1


def note_backend(op: str, backend: str, note: Optional[str] = None) -> None:
    """Record the backend used by a module that computes outside this module."""
    if backend in ("gpu", "cupy"):
        _record(op, "gpu", note)
    else:
        _record(op, "cpu", note)


def _first_env(names, default=None):
    for name in names:
        value = os.environ.get(name)
        if value not in (None, ""):
            return value
    return default


def _env_int(name: str, default: int) -> int:
    raw = _first_env((name,) + LEGACY_MIN_VOXELS_ENVS)
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return int(default)
    return max(0, value)


def _env_float(name: str, default: float) -> float:
    raw = _first_env((name,) + LEGACY_VRAM_FRACTION_ENVS)
    try:
        value = float(str(raw).strip())
    except (TypeError, ValueError):
        return float(default)
    return min(0.95, max(0.05, value))


def requested_backend(backend: Optional[str] = None) -> str:
    """Return ``auto`` / ``cpu`` / ``gpu`` from the argument or environment."""
    raw = backend if backend is not None else (_first_env(GPU_BACKEND_ENVS) or "auto")
    value = str(raw).strip().lower()
    if value in ("cuda", "gpu"):
        return "gpu"
    if value == "cpu":
        return "cpu"
    if value != "auto":
        raise GpuComputeError("Unknown backend %r. Choose auto, cpu or gpu." % (raw,))
    return "auto"


def min_voxels(default: int = DEFAULT_MIN_VOXELS) -> int:
    return _env_int(MIN_VOXELS_ENV, int(default))


def load_cupy():
    """Load CuPy with the workstation device policy; ``None`` when unavailable."""
    global _CP, _CP_ERROR
    if _CP is not None:
        return _CP
    if _CP_ERROR is not None:
        return None
    try:
        from ..ase.gpu import cupy_status, import_cupy
    except Exception as exc:  # noqa: BLE001
        _CP_ERROR = "%s: %s" % (type(exc).__name__, exc)
        return None
    cp = import_cupy()
    if cp is None:
        try:
            _CP_ERROR = str(cupy_status().get("error") or "CuPy unavailable")
        except Exception as exc:  # noqa: BLE001
            _CP_ERROR = "%s: %s" % (type(exc).__name__, exc)
        return None
    _CP = cp
    _CP_ERROR = None
    return _CP


def _ensure_device(cp) -> None:
    """Bind the calling thread to the policy-selected CUDA device."""
    try:
        from ..ase.gpu import selected_cuda_device
        device = selected_cuda_device()
        if device is not None:
            cp.cuda.Device(int(device)).use()
    except Exception:  # noqa: BLE001
        # The first import already bound this thread; another thread keeps the
        # CUDA default device, which is the same policy-selected GPU here.
        pass


def _vram_ok(cp, required_bytes: int) -> bool:
    try:
        free, _total = cp.cuda.runtime.memGetInfo()
    except Exception:  # noqa: BLE001
        return False
    budget = max(int(free * _env_float(VRAM_FRACTION_ENV, DEFAULT_VRAM_FRACTION)),
                 256 << 20)
    return int(required_bytes) <= budget


def resolve_backend(backend: Optional[str] = None, *,
                    work_voxels: Optional[int] = None,
                    min_voxels_default: int = DEFAULT_MIN_VOXELS,
                    bytes_per_voxel: float = 8.0,
                    op: str = "gpu", check_vram: bool = True) -> str:
    """Decide ``gpu`` or ``cpu`` without touching any data."""
    requested = requested_backend(backend)
    if requested == "cpu":
        _record(op, "cpu", "requested_cpu")
        return "cpu"
    cp = load_cupy()
    if cp is None:
        if requested == "gpu":
            raise GpuComputeError("CUDA/CuPy unavailable: %s" % (_CP_ERROR or "unknown"))
        _record(op, "cpu", "cupy_unavailable: %s" % (_CP_ERROR or "unknown"))
        return "cpu"
    if work_voxels is not None:
        voxels = int(work_voxels)
        if voxels <= 0:
            _record(op, "cpu", "empty_work")
            return "cpu"
        if requested == "auto" and voxels < min_voxels(min_voxels_default):
            _record(op, "cpu", "below_min_voxels")
            return "cpu"
        if check_vram:
            required = int(float(voxels) * max(1.0, float(bytes_per_voxel)))
            if not _vram_ok(cp, required):
                if requested == "gpu":
                    raise GpuComputeError(
                        "%s requires about %.2f GiB of GPU memory, above the available budget" %
                        (op, required / 2**30))
                _record(op, "cpu", "insufficient_vram")
                return "cpu"
    return "gpu"


def chunk_z_for_gpu(shape_zyx: Sequence[int], chunk_z: int, *,
                    work_voxels: Optional[int] = None,
                    backend: Optional[str] = None,
                    min_voxels_default: int = DEFAULT_MIN_VOXELS) -> int:
    """Grow a Z chunk so each GPU call amortises PCIe transfer cost.

    A 32-slice chunk of a large volume can be smaller than the GPU crossover
    point, which would keep an otherwise large job on the CPU.  Only the chunk
    size changes; the same voxels are processed with the same half-open bins.
    """
    nz, ny, nx = (max(1, int(v)) for v in shape_zyx)
    base = max(1, int(chunk_z))
    total = int(work_voxels) if work_voxels is not None else nz * ny * nx
    requested = requested_backend(backend)
    if requested == "cpu":
        return min(nz, base)
    cp = load_cupy()
    if cp is None:
        if requested == "gpu":
            raise GpuComputeError("CUDA/CuPy unavailable: %s" % (_CP_ERROR or "unknown"))
        return min(nz, base)
    # This decision only asks whether the job is GPU-sized; actual VRAM is
    # checked per chunk.  It must not record a call in the status counters.
    if requested == "auto" and total < min_voxels(min_voxels_default):
        return min(nz, base)
    per_slice = max(1, ny * nx)
    threshold = min_voxels(min_voxels_default)
    needed = (threshold + per_slice - 1) // per_slice
    return int(min(nz, max(base, needed)))


def _dispatch(op: str, backend: Optional[str],
              cpu_fn: Callable[[], object], gpu_fn: Callable[[object], object],
              *, work_voxels: Optional[int], min_voxels_default: int,
              bytes_per_voxel: float):
    resolved = resolve_backend(backend, work_voxels=work_voxels,
                               min_voxels_default=min_voxels_default,
                               bytes_per_voxel=bytes_per_voxel, op=op)
    if resolved == "cpu":
        return cpu_fn()
    cp = load_cupy()
    assert cp is not None
    with _LOCK:
        try:
            _ensure_device(cp)
            value = gpu_fn(cp)
            _record(op, "gpu")
            return value
        except Exception as exc:  # noqa: BLE001
            if requested_backend(backend) == "gpu":
                _record(op, "gpu", "error: %s: %s" % (type(exc).__name__, exc))
                raise GpuComputeError(
                    "%s failed on the GPU: %s: %s" % (op, type(exc).__name__, exc)) from exc
            _record(op, "cpu", "gpu_failed_fallback: %s: %s"
                    % (type(exc).__name__, exc))
            try:
                cp.get_default_memory_pool().free_all_blocks()
            except Exception:  # noqa: BLE001
                pass
            return cpu_fn()


# --------------------------------------------------------------- histogram
def histogram_counts(values: np.ndarray, edges: Sequence[float], *,
                     keep: Optional[np.ndarray] = None,
                     backend: Optional[str] = None) -> np.ndarray:
    """Count values into half-open bins ``edges`` (last edge inclusive).

    ``np.histogram`` and ``searchsorted(side="right") - 1`` define identical
    bins; the GPU path uses the latter so integer and float inputs keep the
    exact CPU semantics.
    """
    arr = np.asarray(values)
    bins_edges = np.asarray(edges, dtype=np.float64)
    if bins_edges.ndim != 1 or bins_edges.size < 2:
        raise ValueError("Expected a 1D array of at least two bin edges")
    if not np.all(np.diff(bins_edges) > 0):
        raise ValueError("Bin edges must increase strictly")
    n_bins = int(bins_edges.size - 1)
    mask = None if keep is None else np.asarray(keep, dtype=bool)
    if mask is not None and mask.shape != arr.shape:
        raise ValueError("Mask shape %s differs from data shape %s" % (mask.shape, arr.shape))

    def cpu():
        selected = arr if mask is None else arr[mask]
        if selected.size == 0:
            return np.zeros(n_bins, dtype=np.int64)
        return np.histogram(selected, bins=bins_edges)[0].astype(np.int64, copy=False)

    def gpu(cp):
        vals = cp.asarray(arr, dtype=cp.float64)
        if mask is not None:
            vals = vals[cp.asarray(mask)]
        if int(vals.size) == 0:
            return np.zeros(n_bins, dtype=np.int64)
        # ``np.histogram`` ignores values outside [first_edge, last_edge];
        # clipping them into the edge bins would inflate the first/last class.
        lower, upper = float(bins_edges[0]), float(bins_edges[-1])
        vals = vals[(vals >= lower) & (vals <= upper)]
        if int(vals.size) == 0:
            return np.zeros(n_bins, dtype=np.int64)
        idx = cp.searchsorted(cp.asarray(bins_edges, dtype=cp.float64), vals,
                              side="right").ravel() - 1
        idx = cp.clip(idx, 0, n_bins - 1).astype(cp.int64, copy=False)
        counts = cp.bincount(idx, minlength=n_bins).astype(cp.int64, copy=False)
        return cp.asnumpy(counts)

    return _dispatch("histogram", backend, cpu, gpu,
                     work_voxels=int(arr.size),
                     min_voxels_default=DEFAULT_MIN_VOXELS,
                     bytes_per_voxel=16.0)


def bincount(values: np.ndarray, minlength: int = 0, *,
             backend: Optional[str] = None) -> np.ndarray:
    """``np.bincount`` on non-negative integer labels."""
    arr = np.asarray(values)
    if arr.ndim != 1:
        arr = arr.reshape(-1)
    length = max(0, int(minlength))

    def cpu():
        return np.bincount(arr, minlength=length).astype(np.int64, copy=False)

    def gpu(cp):
        out = cp.bincount(cp.asarray(arr, dtype=cp.int64), minlength=length)
        return cp.asnumpy(out.astype(cp.int64, copy=False))

    return _dispatch("bincount", backend, cpu, gpu,
                     work_voxels=int(arr.size),
                     min_voxels_default=DEFAULT_MIN_VOXELS,
                     bytes_per_voxel=8.0)


# ------------------------------------------------------------ connectivity
def _structure(connectivity: int) -> np.ndarray:
    from scipy import ndimage as ndi
    if connectivity == 6:
        return ndi.generate_binary_structure(3, 1)
    if connectivity == 18:
        return ndi.generate_binary_structure(3, 2)
    if connectivity == 26:
        return np.ones((3, 3, 3), dtype=bool)
    raise ValueError("Expected connectivity 6, 18 or 26, got %s" % connectivity)


def label_components(mask: np.ndarray, connectivity: int = 6, *,
                     backend: Optional[str] = None) -> Tuple[np.ndarray, int]:
    """Connected components with SciPy-equivalent 6/18/26 semantics."""
    arr = np.asarray(mask, dtype=bool)
    if arr.ndim != 3:
        raise ValueError("Expected a 3D mask in ZYX order")
    structure = _structure(int(connectivity))

    def cpu():
        from scipy import ndimage as ndi
        labels, count = ndi.label(arr, structure=structure)
        return labels.astype(np.int32, copy=False), int(count)

    def gpu(cp):
        from cupyx.scipy import ndimage as cndi
        labels, count = cndi.label(cp.asarray(arr), structure=cp.asarray(structure))
        return cp.asnumpy(labels).astype(np.int32, copy=False), int(count)

    return _dispatch("label_components", backend, cpu, gpu,
                     work_voxels=int(arr.size),
                     min_voxels_default=8_000_000,
                     bytes_per_voxel=12.0)


def distance_transform(mask: np.ndarray, spacing_zyx: Sequence[float], *,
                       backend: Optional[str] = None) -> np.ndarray:
    """Euclidean distance to the nearest False voxel, in metres (float32)."""
    arr = np.asarray(mask, dtype=bool)
    sampling = tuple(float(v) for v in spacing_zyx)
    if len(sampling) != 3 or min(sampling) <= 0:
        raise ValueError("Expected three positive values for spacing_zyx")

    def cpu():
        from scipy import ndimage as ndi
        if not arr.any():
            return np.zeros(arr.shape, dtype=np.float32)
        return ndi.distance_transform_edt(
            arr, sampling=sampling).astype(np.float32)

    def gpu(cp):
        from cupyx.scipy import ndimage as cndi
        device_mask = cp.asarray(arr)
        if not bool(device_mask.any()):
            return np.zeros(arr.shape, dtype=np.float32)
        out = cndi.distance_transform_edt(device_mask, sampling=sampling)
        return cp.asnumpy(out).astype(np.float32)

    return _dispatch("distance_transform", backend, cpu, gpu,
                     work_voxels=int(arr.size),
                     min_voxels_default=1_000_000,
                     bytes_per_voxel=40.0)


# ---------------------------------------------------------------- labels
def _integer_thresholds_only(gray: np.ndarray,
                             gray_ranges: Sequence[Tuple[int, float, float]]) -> bool:
    if gray.dtype.kind not in "fc":
        return True
    for _pid, lo, hi in gray_ranges:
        if float(lo) != int(float(lo)) or float(hi) != int(float(hi)):
            return False
    return True


def rock_phase_labels(gray: np.ndarray, roi_mask: np.ndarray,
                      gray_ranges: Sequence[Tuple[int, float, float]],
                      spatial_masks: Optional[Sequence[Tuple[int, np.ndarray]]] = None,
                      *, backend: Optional[str] = None) -> np.ndarray:
    """uint8 rock labels: 0 outside ROI, phase ids from gray then spatial masks."""
    gray_arr = np.asarray(gray)
    roi = np.asarray(roi_mask, dtype=bool)
    if gray_arr.shape != roi.shape:
        raise ValueError("Gray volume and ROI shapes differ")
    ranges = [(int(pid), float(lo), float(hi)) for pid, lo, hi in gray_ranges]
    overlays: List[Tuple[int, np.ndarray]] = []
    for pid, mask in (spatial_masks or []):
        item = np.asarray(mask, dtype=bool)
        if item.shape != gray_arr.shape:
            raise ValueError("Spatial mask and label shapes differ")
        overlays.append((int(pid), item))
    if not _integer_thresholds_only(gray_arr, ranges):
        _record("rock_phase_labels", "cpu", "float_thresholds_non_integer")
        backend = "cpu"

    def cpu():
        labels = np.zeros(gray_arr.shape, dtype=np.uint8)
        for pid, lo, hi in ranges:
            sel = roi & (gray_arr >= lo) & (gray_arr < hi)
            labels[sel] = np.uint8(pid)
        for pid, mask in overlays:
            labels[mask & roi] = np.uint8(pid)
        return labels

    def gpu(cp):
        g = cp.asarray(gray_arr)
        r = cp.asarray(roi)
        labels = cp.zeros(gray_arr.shape, dtype=cp.uint8)
        for pid, lo, hi in ranges:
            sel = r & (g >= lo) & (g < hi)
            labels[sel] = cp.uint8(pid)
        for pid, mask in overlays:
            labels[cp.asarray(mask) & r] = cp.uint8(pid)
        return cp.asnumpy(labels)

    extra = sum(int(m.size) for _pid, m in overlays)
    return _dispatch("rock_phase_labels", backend, cpu, gpu,
                     work_voxels=int(gray_arr.size) + extra,
                     min_voxels_default=1_000_000,
                     bytes_per_voxel=8.0)


def flow_labels_from_rock(rock_labels: np.ndarray, lut: Sequence[int], *,
                          backend: Optional[str] = None) -> np.ndarray:
    """Look up flow ids from a 256-entry uint8 LUT."""
    rock = np.asarray(rock_labels)
    table = np.asarray(lut, dtype=np.uint8)
    if table.size != 256:
        raise ValueError("Expected 256 entries in the flow LUT")

    def cpu():
        out = table[rock]
        out[rock == 0] = 0
        return out.astype(np.uint8, copy=False)

    def gpu(cp):
        out = cp.asarray(table)[cp.asarray(rock)]
        return cp.asnumpy(out).astype(np.uint8, copy=False)

    return _dispatch("flow_labels", backend, cpu, gpu,
                     work_voxels=int(rock.size),
                     min_voxels_default=2_000_000,
                     bytes_per_voxel=6.0)


# ------------------------------------------------------------------ status
def status() -> Dict:
    """Describe CUDA availability, policy and per-operation backends."""
    cp = load_cupy()
    info: Dict
    if cp is None:
        info = {"available": False, "backend": "cpu", "error": _CP_ERROR,
                "cuda_dirs": []}
    else:
        try:
            from ..ase.gpu import cupy_status
            info = cupy_status()
        except Exception as exc:  # noqa: BLE001
            info = {"available": False, "error": "%s: %s" % (type(exc).__name__, exc)}
    def op_entry(name: str, implemented: bool, module: str, **extra) -> Dict:
        entry = {"implemented": implemented, "module": module,
                 "last": _LAST.get(name), "calls": dict(_CALLS.get(name, {}))}
        entry.update(extra)
        return entry

    ops = {
        "histogram": op_entry("histogram", True, "core/gpu_compute.py",
                              min_voxels=min_voxels()),
        "bincount": op_entry("bincount", True, "core/gpu_compute.py",
                             min_voxels=min_voxels()),
        "label_components": op_entry("label_components", True, "core/gpu_compute.py",
                                     min_voxels=min_voxels(8_000_000)),
        "distance_transform": op_entry("distance_transform", True,
                                       "core/gpu_compute.py",
                                       min_voxels=min_voxels(1_000_000)),
        "rock_phase_labels": op_entry("rock_phase_labels", True,
                                      "core/gpu_compute.py",
                                      min_voxels=min_voxels(1_000_000)),
        "flow_labels": op_entry("flow_labels", True, "core/gpu_compute.py",
                                min_voxels=min_voxels(2_000_000)),
        "multiscale_features": op_entry("multiscale_features", True,
                                        "ase/features.py"),
        "random_forest": {"implemented": False, "module": "ase/rf.py",
                          "reason": "Deterministic scikit-learn model on CPU"},
        "multi_otsu_gmm": {"implemented": False, "module": "core/histogram.py",
                           "reason": "At most 256 bins. GPU startup dominates."},
        "raw_io_sha256": {"implemented": False, "module": "core/dataset.py",
                          "reason": "Disk I/O and data verification"},
        "rle_export": {"implemented": False, "module": "core/structure_stream.py",
                       "reason": "Row encoding and file output"},
        "vtk_rendering": {"implemented": True, "module": "gui/viewer3d.py",
                          "reason": "VTK/OpenGL renders on the graphics device"},
    }
    return {
        "requested_backend": requested_backend(),
        "available": bool(info.get("available")),
        "gpu": info,
        "ops": ops,
        "env": {
            "FRREACT_FRONT_GPU_BACKEND": _first_env(GPU_BACKEND_ENVS),
            "FRREACT_FRONT_GPU_MIN_VOXELS": _first_env((MIN_VOXELS_ENV,)
                                                       + LEGACY_MIN_VOXELS_ENVS),
            "FRREACT_FRONT_GPU_VRAM_FRACTION": _first_env((VRAM_FRACTION_ENV,)
                                                          + LEGACY_VRAM_FRACTION_ENVS),
            "FRREACT_FRONT_GPU_PREFERRED_NAME": _first_env(GPU_PREFERRED_NAME_ENVS),
        },
    }


def release_memory() -> None:
    """Return cached device blocks to the driver (safe to call from any thread)."""
    cp = _CP
    if cp is None:
        return
    with _LOCK:
        try:
            cp.get_default_memory_pool().free_all_blocks()
            cp.get_default_pinned_memory_pool().free_all_blocks()
        except Exception:  # noqa: BLE001
            pass
