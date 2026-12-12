"""CUDA compute layer: GPU results must match the NumPy/SciPy reference.

GPU assertions are skipped when no CUDA device is visible; CPU fallback and
device-policy tests always run.
"""
import numpy as np
import pytest

from frreact_workbench.ase.features import FeatureConfig, extract_features
from frreact_workbench.ase.gpu import cupy_status
from frreact_workbench.core import gpu_compute
from frreact_workbench.core.labels import (RockModel, RockPhase, build_flow_labels,
                                         build_rock_labels, label_counts)
from frreact_workbench.core.resources import ResourceError, select_nvml_device


def _gpu_available() -> bool:
    return bool(cupy_status().get("available"))


GPU = pytest.mark.skipif(not _gpu_available(), reason="CUDA/CuPy unavailable")


def _label_sizes(labels: np.ndarray) -> np.ndarray:
    sizes = np.bincount(np.asarray(labels).reshape(-1))
    sizes[0] = 0
    return np.sort(sizes[sizes > 0])


def _mask(shape=(40, 50, 60)):
    rng = np.random.default_rng(7)
    mask = np.zeros(shape, dtype=bool)
    z0, z1 = max(1, shape[0] // 10), shape[0] - max(1, shape[0] // 5)
    y0, y1 = max(1, shape[1] // 10), shape[1] - max(1, shape[1] // 5)
    x0, x1 = max(1, shape[2] // 10), shape[2] - max(1, shape[2] // 8)
    mask[z0:z1, y0:y1, x0:x1] = rng.random((z1 - z0, y1 - y0, x1 - x0)) > 0.42
    mask[0, 0, 0] = True  # isolated component touching no face
    mask[1, 1, 1] = True
    return mask


def test_histogram_counts_match_numpy_for_uniform_edges():
    rng = np.random.default_rng(1)
    values = np.clip(rng.normal(2800, 950, size=(9, 11, 13)).astype(np.int32),
                     -50, 66000)
    edges = np.linspace(0.0, 65535.0, 1025)
    keep = rng.random(values.shape) > 0.3
    reference = np.histogram(values[keep], bins=edges)[0]
    assert np.array_equal(gpu_compute.histogram_counts(values, edges, keep=keep,
                                                       backend="cpu"), reference)
    if _gpu_available():
        assert np.array_equal(
            gpu_compute.histogram_counts(values, edges, keep=keep, backend="gpu"),
            reference)


def test_histogram_counts_match_numpy_for_integer_edges():
    rng = np.random.default_rng(2)
    values = rng.integers(0, 70000, size=(20, 30), dtype=np.int64)
    edges = np.asarray([0, 3000, 65536], dtype=np.int64)
    reference = np.histogram(values, bins=edges)[0]
    assert np.array_equal(
        gpu_compute.histogram_counts(values, edges, backend="cpu"), reference)
    if _gpu_available():
        assert np.array_equal(
            gpu_compute.histogram_counts(values, edges, backend="gpu"), reference)


def test_histogram_rejects_non_increasing_edges():
    with pytest.raises(ValueError):
        gpu_compute.histogram_counts(np.zeros(4), [0, 2, 1], backend="cpu")


@GPU
@pytest.mark.parametrize("connectivity", [6, 18, 26])
def test_label_components_matches_scipy_partition(connectivity):
    mask = _mask()
    cpu_labels, cpu_count = gpu_compute.label_components(
        mask, connectivity, backend="cpu")
    gpu_labels, gpu_count = gpu_compute.label_components(
        mask, connectivity, backend="gpu")
    assert gpu_count == cpu_count
    assert gpu_labels.shape == cpu_labels.shape
    assert np.array_equal(_label_sizes(gpu_labels), _label_sizes(cpu_labels))
    # The same voxels must share components; label numbering may differ.
    for z, y, x in ((0, 0, 0), (10, 20, 25), (39, 49, 59)):
        same_cpu = cpu_labels == cpu_labels[z, y, x]
        same_gpu = gpu_labels == gpu_labels[z, y, x]
        assert np.array_equal(same_cpu, same_gpu)


@GPU
def test_distance_transform_matches_scipy():
    from scipy import ndimage as ndi
    mask = _mask((24, 26, 28))
    sampling = (2.0, 1.5, 1.1)
    cpu = gpu_compute.distance_transform(mask, sampling, backend="cpu")
    gpu = gpu_compute.distance_transform(mask, sampling, backend="gpu")
    reference = ndi.distance_transform_edt(mask, sampling=sampling).astype(np.float32)
    assert np.array_equal(cpu, reference)
    assert np.allclose(gpu, reference, rtol=0, atol=1e-6)


def _model():
    return RockModel(phases=[
        RockPhase(phase_id=1, candidate_name="low", gray_min=0.0,
                  gray_max=1000.0, algorithm="manual"),
        RockPhase(phase_id=2, candidate_name="mid", gray_min=1000.0,
                  gray_max=3000.0, algorithm="manual"),
        RockPhase(phase_id=3, candidate_name="high", gray_min=3000.0,
                  gray_max=65536.0, algorithm="manual"),
    ], phase_to_flow={1: 10, 2: 20, 3: 40})


def _gray_block(shape=(20, 24, 22)):
    rng = np.random.default_rng(4)
    gray = rng.integers(0, 4000, size=shape, dtype=np.uint16)
    roi = np.zeros(shape, dtype=bool)
    roi[2:18, 3:21, 4:19] = True
    spatial = np.zeros(shape, dtype=bool)
    spatial[2:6, 3:8, 4:9] = True
    return gray, roi, spatial


def test_rock_and_flow_labels_match_reference():
    gray, roi, spatial = _gray_block()
    model = _model()
    reference = build_rock_labels(gray, roi, model,
                                  spatial_masks={3: spatial}, backend="cpu")
    assert np.array_equal(
        build_rock_labels(gray, roi, model, spatial_masks={3: spatial},
                          backend="cpu"), reference)
    if _gpu_available():
        assert np.array_equal(
            build_rock_labels(gray, roi, model, spatial_masks={3: spatial},
                              backend="gpu"), reference)
    assert set(np.unique(reference).tolist()) <= {0, 1, 2, 3}
    flow_cpu = build_flow_labels(reference, model, backend="cpu")
    if _gpu_available():
        assert np.array_equal(build_flow_labels(reference, model, backend="gpu"),
                              flow_cpu)
    assert int(flow_cpu[0, 0, 0]) == 0


def test_label_counts_matches_numpy():
    labels = np.asarray([[0, 1, 1, 2], [3, 3, 3, 0]], dtype=np.uint8)
    expected = {i: int(c) for i, c in enumerate(np.bincount(labels.reshape(-1),
                                                            minlength=256)) if c}
    assert label_counts(labels, backend="cpu") == expected
    if _gpu_available():
        assert label_counts(labels, backend="gpu") == expected


@GPU
def test_multiscale_entropy_matches_cpu_reference():
    rng = np.random.default_rng(5)
    arr = rng.normal(size=(24, 26, 28)).astype(np.float32)
    cfg = FeatureConfig(sigma_voxels=(1.0,), window_voxels=4,
                        include_entropy=True)
    cpu, names, info = extract_features(arr, (1, 1, 1), cfg, backend="cpu")
    assert info["backend"] == "cpu"
    gpu, gnames, ginfo = extract_features(arr, (1, 1, 1), cfg, backend="gpu")
    assert ginfo["backend"] == "cupy"
    assert gnames == names
    assert np.max(np.abs(gpu - cpu)) < 1e-4


def test_unknown_backend_is_rejected():
    with pytest.raises(gpu_compute.GpuComputeError):
        gpu_compute.histogram_counts(np.zeros(4), [0, 1], backend="tensorcore")


def test_select_nvml_device_follows_preferred_name():
    devices = [
        {"index": 0, "name": "Intel UHD Graphics 770", "total_bytes": 1 << 30},
        {"index": 1, "name": "NVIDIA GeForce RTX 4070 Ti", "total_bytes": 12 << 30},
    ]
    assert select_nvml_device(devices, "NVIDIA GeForce RTX 4070 Ti")["index"] == 1
    with pytest.raises(ResourceError):
        select_nvml_device(devices, "NVIDIA GeForce RTX 9999")
    assert select_nvml_device(devices, "")["index"] == 1


@GPU
def test_histogram_chunk_grows_to_reach_gpu_threshold():
    base = 32
    chunk = gpu_compute.chunk_z_for_gpu((300, 300, 300), base, backend="gpu")
    threshold = gpu_compute.min_voxels()
    expected = min(300, max(base, -(-threshold // (300 * 300))))
    assert chunk == expected
    assert chunk > base


def test_pipeline_histogram_and_class_counts_match_cpu(demo_project):
    from frreact_workbench.core.dataset import Volume
    from frreact_workbench.core.pipeline import roi_class_counts, roi_histogram

    volume = Volume(demo_project.dataset_manifest)
    cpu = roi_histogram(volume, demo_project.rois, bins=512, backend="cpu")
    cuts = [1500, 3000]
    cpu_counts = roi_class_counts(volume, demo_project.rois, cuts, backend="cpu")
    if _gpu_available():
        gpu = roi_histogram(volume, demo_project.rois, bins=512, backend="gpu")
        gpu_counts = roi_class_counts(volume, demo_project.rois, cuts, backend="gpu")
        assert np.array_equal(gpu.counts, cpu.counts)
        assert np.array_equal(gpu.edges, cpu.edges)
        assert gpu_counts["counts"] == cpu_counts["counts"]
        assert gpu_counts["total"] == cpu_counts["total"]


@GPU
def test_compute_region_gpu_matches_cpu(demo_project, monkeypatch):
    from frreact_workbench.core.dataset import Volume
    from frreact_workbench.core.flow import default_regions
    from frreact_workbench.core.pipeline import compute_region

    volume = Volume(demo_project.dataset_manifest)
    model = _model()
    flow = default_regions(model, source="manual")
    monkeypatch.setenv("CTPRO_GPU_BACKEND", "cpu")
    cpu = compute_region(volume, demo_project.rois, model, flow)
    monkeypatch.setenv("CTPRO_GPU_BACKEND", "gpu")
    gpu = compute_region(volume, demo_project.rois, model, flow)
    assert np.array_equal(gpu["rock_labels"], cpu["rock_labels"])
    assert np.array_equal(gpu["flow_labels"], cpu["flow_labels"])
    for key in ("porosity", "kxx", "kyy", "kzz"):
        np.testing.assert_allclose(gpu[key], cpu[key], rtol=0, atol=0,
                                   equal_nan=True)
    assert gpu["summary"] == cpu["summary"]
    assert gpu["pore_status"] == cpu["pore_status"]


def test_gpu_status_lists_implemented_and_cpu_by_design_ops():
    status = gpu_compute.status()
    assert status["requested_backend"] in ("auto", "cpu", "gpu")
    ops = status["ops"]
    for name in ("histogram", "bincount", "label_components",
                 "distance_transform", "rock_phase_labels", "flow_labels",
                 "multiscale_features"):
        assert ops[name]["implemented"] is True
    for name in ("random_forest", "multi_otsu_gmm", "raw_io_sha256", "rle_export"):
        assert ops[name]["implemented"] is False
        assert ops[name]["reason"]
