"""Checks for the rebuilt 55R example2 and bundled-example opening policy."""
import json
import shutil
import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import pytest

from frreact_workbench.core import app_paths
from frreact_workbench.core.dataset import sha256_file
from frreact_workbench.core.project import Project
from frreact_workbench.core.structure_export import verify_structure_package

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE1 = ROOT / "examples" / "example1"
EXAMPLE2 = ROOT / "examples" / "example2"
EXAMPLE1_RAW_SHA256 = \
    "03ae2157b1a0ecd965c8c3c3e9034e269b22acc2805afad16dcde40767a4737a"
EXAMPLE2_RAW_SHA256 = \
    "c01190a401ac876d3216936eceafe74c0de53eedd9428028355e7a87cc6c9a87"


def test_example1_is_unchanged_and_example2_is_real_55r_crop():
    assert sha256_file(str(EXAMPLE1 / "dataset" / "volume.uint16.raw")) == \
        EXAMPLE1_RAW_SHA256
    project = Project.load(str(EXAMPLE2))
    manifest = project.dataset_manifest
    assert "55R" in project.name
    assert "55R" in manifest.dataset_id
    assert manifest.shape_zyx == (160, 160, 160)
    assert manifest.spacing_evidence == "measured"
    assert manifest.direction_evidence == "unknown"
    assert manifest.source_kind == "cropped_file"
    assert manifest.source_shape_zyx == (2200, 2300, 500)
    assert manifest.source_bbox_zyx_half_open == (800, 960, 800, 960, 170, 330)
    raw = Path(manifest.path)
    assert raw.name == "volume.uint16.raw"
    assert raw.stat().st_size == 160 ** 3 * 2
    assert sha256_file(str(raw)) == EXAMPLE2_RAW_SHA256
    assert manifest.sha256 == EXAMPLE2_RAW_SHA256
    assert EXAMPLE2_RAW_SHA256 != EXAMPLE1_RAW_SHA256
    assert manifest.spacing_m_xyz == pytest.approx((9.69913e-06,) * 3)
    assert manifest.origin_m_xyz == pytest.approx((
        -4.849565e-06 + 170 * 9.69913e-06,
        -4.849565e-06 + 800 * 9.69913e-06,
        -4.849565e-06 + 800 * 9.69913e-06,
    ))
    assert "Public distribution" in manifest.notes
    assert "FRReact_front v1.0" in manifest.notes


def test_example2_has_two_distinct_rois_and_non_rectangular_mask():
    project = Project.load(str(EXAMPLE2))
    shape = project.dataset_manifest.shape
    rois = project.rois.rois
    assert len(rois) == 2
    assert len({r.roi_id for r in rois}) == 2
    assert len({r.name for r in rois}) == 2
    assert {r.shape_kind for r in rois} == {"rectangle", "mask"}
    rect, ring = rois
    assert "55R" in rect.name and "55R" in ring.name
    assert rect.bbox_zyx(shape) != ring.bbox_zyx(shape)
    assert rect.voxel_count(shape) == 235200
    assert ring.voxel_count(shape) == 151466
    # The mask ROI is not its bbox: hole + notch reduce area.
    z0, z1, y0, y1, x0, x1 = ring.bbox_zyx(shape)
    bbox_volume = (z1 - z0) * (y1 - y0) * (x1 - x0)
    assert ring.voxel_count(shape) < bbox_volume
    plane = ring.mask_plane(shape)
    assert plane.shape == (160, 160)
    assert bool(plane[40 + 40, 84 + 10]) is False   # side notch
    assert bool(plane[40 + 46, 84 + 25]) is False   # off-centre hole
    assert bool(plane[40 + 20, 84 + 25]) is True    # solid ring
    assert np.array_equal(plane, ring.mask_view("z", 60, shape))


def test_example2_exports_verify_and_preserve_mask_holes(tmp_path):
    project = Project.load(str(EXAMPLE2))
    ring_id = "roi_55r_inclusion_ring"
    assert ring_id in {r.roi_id for r in project.rois.rois}
    # Recheck the sample in a private copy so the report stays local.
    local = tmp_path / "example2"
    shutil.copytree(EXAMPLE2 / "dataset", local / "dataset")
    package = shutil.copytree(EXAMPLE2 / "structure_export", local / "structure_export",
                              ignore=shutil.ignore_patterns("verification.json"))
    manifest = json.loads((package / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["shape_zyx"] == [90, 90, 130]
    mask_path = package / "arrays" / "roi_mask.uint8.raw"
    mask = np.fromfile(mask_path, dtype=np.uint8).reshape(90, 90, 130)
    expected = sum(int(r.voxel_count(project.dataset_manifest.shape))
                   for r in project.rois.rois)
    assert int(mask.sum()) == expected == 386666
    assert (package / "preview" / "xy_gray_045.png").is_file()
    assert (package / "preview" / "xy_zones_045.png").is_file()
    def array(stem, dtype="uint8"):
        path = package / "arrays" / f"{stem}.{dtype}.raw"
        return np.fromfile(path, dtype=dtype).reshape(mask.shape)

    mapping = json.loads((package / "hydraulic_domain_mapping.json").read_text(
        encoding="utf-8"))
    structure_verification = verify_structure_package(
        str(package), array("roi_gray", "uint16"), array("envelope"), mask,
        array("rock_phase_labels"), array("pore_candidate"),
        array("hydraulic_domain_labels"), array("hydraulic_domain_provenance"),
        mapping)
    assert structure_verification["source_gray_matches"] is True
    assert (package / "verification.json").is_file()
    assert structure_verification["all_ok"] is True
    assert structure_verification["errors"] == []
    assert structure_verification["counts_verified"]["roi_voxels"] == 386666
    legacy = EXAMPLE2 / "export"
    legacy_verification = json.loads(
        (legacy / "verification.json").read_text(encoding="utf-8"))
    assert legacy_verification["all_ok"] is True
    assert legacy_verification["errors"] == []
    counts = legacy_verification["counts_verified"]["pore_voxels"]
    assert counts == 327119
    assert counts == structure_verification["counts_verified"][
        "pore_candidate_voxels"]
    records = project.export_records
    assert len(records) == 2
    assert {r["package_kind"] for r in records} == {
        "openlb_exchange_package", "structure_data_package"}
    assert all(r["verified"] for r in records)
    assert all(r["pore_voxels"] == counts for r in records)


def test_prepare_example_copy_uses_writable_user_root_and_refreshes_on_change(
        tmp_path, monkeypatch):
    user_root = tmp_path / "user_examples"
    monkeypatch.setenv(app_paths.EXAMPLES_DIR_ENV, str(user_root))
    target, copied = app_paths.prepare_example_copy("example2")
    target_path = Path(target)
    assert copied is True
    assert target_path == user_root / "example2"
    assert target_path.resolve() != (EXAMPLE2).resolve()
    copied_project = Project.load(str(target_path))
    assert copied_project.name == "example2_55R-1W109-111"
    marker = json.loads((target_path / ".frreact_example_source.json").read_text(
        encoding="utf-8"))
    assert marker["name"] == "example2" and len(marker["fingerprint"]) == 64
    user_note = target_path / "user_note.txt"
    user_note.write_text("user edit", encoding="utf-8")
    same_target, copied_again = app_paths.prepare_example_copy("example2")
    assert same_target == target
    assert copied_again is False
    assert user_note.read_text(encoding="utf-8") == "user edit"
    # A bundled version change refreshes a stale copy.
    monkeypatch.setattr(app_paths, "example_fingerprint",
                        lambda source: "f" * 64)
    refreshed, was_copied = app_paths.prepare_example_copy("example2")
    assert was_copied is True
    assert refreshed == target
    assert not user_note.exists()
    assert Project.load(refreshed).name == "example2_55R-1W109-111"


def test_example_menu_and_diagnostics_expose_both_examples(tmp_path, monkeypatch):
    from frreact_workbench import __main__ as entry

    report_path = tmp_path / "diag.json"
    assert entry._diagnostics(str(report_path)) == 0
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert report["examples"] == ["example1", "example2"]
    assert "bundled_examples_root" in report
    assert "examples_user_root" in report

    # --example and --project are mutually exclusive.
    with pytest.raises(SystemExit) as excinfo:
        entry.main(["--example", "example1", "--project", "x", "--version"])
    assert excinfo.value.code == 2

    # Menu wiring opens the chosen example through the writable-copy helper.
    from PySide6.QtWidgets import QApplication
    from frreact_workbench.gui import main_window as mw

    app = QApplication.instance() or QApplication([])
    monkeypatch.setenv("FRREACT_FRONT_APP_DATA", str(tmp_path / "appdata"))
    monkeypatch.setenv(app_paths.EXAMPLES_DIR_ENV, str(tmp_path / "examples"))
    for name in ("information", "warning", "critical"):
        monkeypatch.setattr(mw.QMessageBox, name, staticmethod(lambda *a, **k: None))
    window = mw.WorkbenchWindow()
    window.show()
    app.processEvents()
    labels = [a.text() for a in window.example_menu.actions()]
    assert labels == ["Example 1", "Example 2 (55R)"]
    assert window.open_example("example2") is True
    app.processEvents()
    assert window.project is not None
    assert window.project.name == "example2_55R-1W109-111"
    assert Path(window.project.root_dir).parent == tmp_path / "examples"
    assert window.current_roi() is None
    assert window.show_rock.isChecked() is False
    assert window.show_hydraulic.isChecked() is False
    window.close()
    app.processEvents()
