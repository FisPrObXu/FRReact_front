"""Rebuild ``examples/example2`` from the real 55R-1W109-111 CT crop.

The crop is the 160 x 160 x 160 voxel block Z=[800,960), Y=[800,960),
X=[170,330) of ``projects/55R-1W109-111_entire/dataset/source_dragonfly.raw``.
The source project is opened read-only through a memmap.  Only the crop is
written to the example folder; the example1 project is never touched.

Run from the repository root::

    .venv\\Scripts\\python.exe scripts\\build_example2_55r.py
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from frreact_workbench.core.dataset import DatasetManifest, Volume, sha256_file  # noqa: E402
from frreact_workbench.core.flow import default_regions  # noqa: E402
from frreact_workbench.core.pipeline import (build_model_from_histogram,  # noqa: E402
                                             compute_region, export_project,
                                             roi_class_counts, roi_histogram)
from frreact_workbench.core.project import Project, create_project  # noqa: E402
from frreact_workbench.core.roi import ROI  # noqa: E402
from frreact_workbench.core.structure_export import export_structure_package  # noqa: E402

SOURCE_ROOT = ROOT / "projects" / "55R-1W109-111_entire"
SOURCE_MANIFEST = SOURCE_ROOT / "dataset" / "dataset_manifest.json"
SOURCE_RAW = SOURCE_ROOT / "dataset" / "source_dragonfly.raw"
OUT = ROOT / "examples" / "example2"
EXAMPLE1_RAW = ROOT / "examples" / "example1" / "dataset" / "volume.uint16.raw"

# Half-open ZYX crop within the 55R source volume.
CROP_Z = (800, 960)
CROP_Y = (800, 960)
CROP_X = (170, 330)
CROP_SHAPE = (160, 160, 160)
EXPECTED_SOURCE_RAW_SHA256 = (
    "fb91f27533d485e1352cceaa268c8fb67454378fbe9a7058473f398f97c2859d")
EXAMPLE2_DATASET_ID = "55R-1W109-111_z800-960_y800-960_x170-330"
EXAMPLE2_NAME = "example2_55R-1W109-111"
ROI_A_ID = "roi_55r_crack_rect"
ROI_B_ID = "roi_55r_inclusion_ring"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def _ring_runs(width: int = 64, height: int = 80):
    """Build a non-rectangular ring/C-shaped 2-D mask as compact runs.

    The mask has an off-centre hole and a side notch, so its 2-D outline and
    3-D preview must preserve holes and concavities rather than a bounding box.
    """
    yy, xx = np.mgrid[0:height, 0:width]
    cx, cy = (width - 1) / 2.0, (height - 1) / 2.0
    outer = (((xx + 0.5 - cx) / (0.47 * width)) ** 2 +
             ((yy + 0.5 - cy) / (0.47 * height)) ** 2) <= 1.0
    hole = (((xx + 0.5 - (cx - 0.10 * width)) / (0.20 * width)) ** 2 +
            ((yy + 0.5 - (cy + 0.08 * height)) / (0.26 * height)) ** 2) <= 1.0
    notch = (xx < 0.22 * width) & (yy > 0.35 * height) & (yy < 0.65 * height)
    mask = outer & ~hole & ~notch
    if not mask.any() or mask.all():
        raise RuntimeError("Generated ring mask is degenerate")
    runs = []
    for v in range(height):
        row = mask[v]
        if not row.any():
            continue
        padded = np.concatenate(([False], row, [False]))
        changes = np.flatnonzero(padded[1:] != padded[:-1])
        for start, end in zip(changes[0::2], changes[1::2]):
            runs.append([int(v), int(start), int(end - start)])
    return runs, mask


def _preview_png(path: Path, mask: np.ndarray) -> None:
    from frreact_workbench.core import export as exporter
    rgb = np.zeros(mask.shape + (3,), dtype=np.uint8)
    rgb[...] = (28, 28, 30)
    rgb[mask] = (90, 173, 226)
    exporter._write_png(str(path), rgb)


def main() -> int:
    started = time.time()
    if not SOURCE_MANIFEST.is_file() or not SOURCE_RAW.is_file():
        raise SystemExit("55R source project not found: %s" % SOURCE_ROOT)
    if not EXAMPLE1_RAW.is_file():
        raise SystemExit("example1 is missing; refusing to continue")
    example1_sha_before = sha256_file(str(EXAMPLE1_RAW))

    with open(SOURCE_MANIFEST, "r", encoding="utf-8-sig") as handle:
        source_doc = json.load(handle)
    source_shape = tuple(int(v) for v in source_doc["shape_zyx"])
    if source_shape != (2200, 2300, 500):
        raise SystemExit("Unexpected 55R source shape: %s" % (source_shape,))
    if source_doc.get("sha256") != EXPECTED_SOURCE_RAW_SHA256:
        raise SystemExit("55R source manifest SHA-256 no longer matches the pinned value")
    spacing = [float(v) for v in source_doc["spacing_m_xyz"]]
    source_origin = [float(v) for v in source_doc["origin_m_xyz"]]
    if len(spacing) != 3 or len(source_origin) != 3:
        raise SystemExit("55R source manifest lacks 3-axis spacing/origin")

    # Read only the 160^3 crop from the read-only memmap.
    source_mm = np.memmap(str(SOURCE_RAW), dtype="<u2", mode="r",
                          shape=source_shape, order="C")
    z0, z1 = CROP_Z
    y0, y1 = CROP_Y
    x0, x1 = CROP_X
    crop = np.array(source_mm[z0:z1, y0:y1, x0:x1], dtype="<u2", copy=True)
    del source_mm
    if tuple(crop.shape) != CROP_SHAPE:
        raise SystemExit("Crop shape mismatch: %s" % (tuple(crop.shape),))

    # Rebuild example2 only; keep the source project and example1 intact.
    if OUT.exists():
        resolved = OUT.resolve()
        expected_parent = (ROOT / "examples").resolve()
        if resolved.parent != expected_parent or resolved.name != "example2":
            raise SystemExit("Refusing to remove unexpected path: %s" % resolved)
        shutil.rmtree(OUT)
    (OUT / "dataset").mkdir(parents=True, exist_ok=False)
    raw_path = OUT / "dataset" / "volume.uint16.raw"
    crop.tofile(raw_path)
    crop_sha = sha256_file(str(raw_path))
    crop_bytes = int(raw_path.stat().st_size)
    if crop_bytes != 160 ** 3 * 2:
        raise SystemExit("Unexpected crop byte size: %d" % crop_bytes)
    print("crop written: %s bytes sha256=%s" % (crop_bytes, crop_sha))

    origin = (
        source_origin[0] + x0 * spacing[0],
        source_origin[1] + y0 * spacing[1],
        source_origin[2] + z0 * spacing[2],
    )
    manifest = DatasetManifest(
        dataset_id=EXAMPLE2_DATASET_ID,
        path=str(raw_path),  # made relative before final project.save()
        format="raw",
        dtype="uint16",
        endianness="<",
        header_bytes=0,
        shape_zyx=CROP_SHAPE,
        order="C",
        spacing_m_xyz=tuple(spacing),
        spacing_evidence="measured",
        origin_m_xyz=tuple(origin),
        origin_evidence="measured",
        direction=((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
        direction_evidence="unknown",
        value_range=(0.0, 65535.0),
        unit="intensity",
        notes=(
            "Real 55R-1W109-111 crop: source project projects/55R-1W109-111_entire; "
            "source title=%s; source GUID=%s; source shape ZYX=%s; source bbox ZYX=%s; "
            "crop Z=[%d,%d) Y=[%d,%d) X=[%d,%d); source RAW bytes=%d sha256=%s. "
            "Spacing is the measured source spacing; crop origin is source origin + "
            "crop index origin * spacing; direction has unknown evidence. "
            "Public distribution of this crop and its derived files with FRReact_front v1.0 was authorized by the project owner on 2026-12-16. No separate data license is included."
            % (source_doc.get("source_title") or "",
               source_doc.get("source_guid") or "",
               list(source_shape),
               list(source_doc.get("source_bbox_zyx_half_open") or []),
               z0, z1, y0, y1, x0, x1,
               int(SOURCE_RAW.stat().st_size), EXPECTED_SOURCE_RAW_SHA256)
        ),
        sha256=crop_sha,
        source_bytes=crop_bytes,
        source_kind="cropped_file",
        source_guid=source_doc.get("source_guid"),
        source_title=source_doc.get("source_title"),
        source_bbox_zyx_half_open=(z0, z1, y0, y1, x0, x1),
        source_shape_zyx=source_shape,
        source_dtype="uint16",
        source_byte_order="<",
        import_scope="crop_for_example2",
        import_mode="memmap_crop",
        import_status="verified_crop",
        metadata_evidence="measured",
    )
    manifest.validate()
    volume = Volume(manifest)

    project = create_project(str(OUT), EXAMPLE2_NAME, manifest)
    project.project_id = "proj_55r_example2"
    project.created_at = _now()
    project.notes = (
        "Example 2 rebuilt from real 55R-1W109-111 CT crop. Two ROIs: a "
        "rectangular crack-band candidate and a non-rectangular mask ROI with a "
        "hole and side notch. Phase labels are unvalidated attenuation classes; "
        "mineral identity requires SEM/EDS evidence. Source data bundled per "
        "project-owner instruction; no separate signed license file found."
    )

    def _geometry_fields(roi: ROI) -> ROI:
        roi.spacing_m_xyz = list(spacing)
        roi.origin_m_xyz = list(manifest.origin_m_xyz)
        roi.direction = [list(row) for row in manifest.direction]
        roi.direction_evidence = manifest.direction_evidence
        roi.spacing_evidence = manifest.spacing_evidence
        roi.origin_evidence = manifest.origin_evidence
        return roi

    roi_a = _geometry_fields(ROI(
        roi_id=ROI_A_ID,
        name="55R crack band (rectangle)",
        shape_kind="rectangle",
        params={"x0": 18.0, "y0": 30.0, "x1": 78.0, "y1": 100.0},
        z_start=28, z_end=84,
        color="#5dade2",
        notes="Rectangular ROI in the lower-left/mid part of the 160^3 55R crop.",
    ))
    runs, ring_mask = _ring_runs()
    roi_b = _geometry_fields(ROI(
        roi_id=ROI_B_ID,
        name="55R inclusion ring (mask, hole + notch)",
        shape_kind="mask",
        params={"x0": 84, "y0": 40, "x1": 148, "y1": 120, "runs": runs},
        z_start=56, z_end=118,
        color="#f5b041",
        notes=("Non-rectangular XY mask extruded over z=[56,118): an off-centre "
               "hole and a side notch make the selected outline and 3D target "
               "different from its bounding box."),
    ))
    project.rois.add(roi_a)
    project.rois.add(roi_b)
    project.rois.clear_undo()
    roi_b_plane = roi_b.mask_plane(CROP_SHAPE)
    if int(roi_b_plane.sum()) != int(ring_mask.sum()):
        raise SystemExit("Ring mask changed while constructing ROI")
    print("ROIs: %s (%d voxels) / %s (%d voxels)"
          % (roi_a.roi_id, roi_a.voxel_count(CROP_SHAPE),
             roi_b.roi_id, roi_b.voxel_count(CROP_SHAPE)))

    hist = roi_histogram(volume, project.rois, bins=4096)
    model, rec = build_model_from_histogram(hist, classes=3, method="multi_otsu")
    counts = roi_class_counts(volume, project.rois,
                              [p.gray_max for p in model.phases[:-1]])
    if counts["empty_classes"]:
        raise SystemExit("Empty rock phase class: %s" % counts["empty_classes"])
    for phase, count, fraction in zip(model.phases, counts["counts"],
                                      counts["fractions"]):
        phase.voxel_count = int(count)
        phase.volume_fraction = float(fraction)
        if phase.phase_id == 1:
            phase.candidate_name = "attenuation_class_1_void_candidate"
            phase.notes = ("Lowest attenuation class, a pore candidate only until "
                           "independent operator or SEM/EDS validation.")
    model.validate()
    # Lowest attenuation class is an explicit, unvalidated pore candidate
    # (legacy flow 10 / RESOLVED_VOID candidate) so legacy and structure
    # exports agree on the pore-candidate voxel count; other phases stay
    # UNCERTAIN rather than being silently assigned flow properties.
    model.phase_to_flow = {1: 10, 2: 50, 3: 50}
    project.model = model
    project.flow = default_regions(model, source="explicit_cli_flag")
    _write_json(OUT / "analysis" / "histogram_recommendation.json", rec)
    _write_json(OUT / "analysis" / "roi_mask_preview.json", {
        "roi_id": roi_b.roi_id,
        "shape_kind": roi_b.shape_kind,
        "bbox_xy_half_open": [84, 40, 148, 120],
        "z_half_open": [56, 118],
        "plane_pixels": int(ring_mask.sum()),
        "runs": len(runs),
        "note": "Non-rectangular mask geometry summary for documentation/acceptance.",
    })
    _preview_png(OUT / "analysis" / "roi_mask_preview.png", ring_mask)

    region = compute_region(volume, project.rois, project.model, project.flow)
    project.save_rock_model_arrays({
        "rock_phase_labels": region["rock_labels"],
        "flow_model_labels": region["flow_labels"],
        "porosity_map": region["porosity"],
        "permeability_map": np.stack([region["kxx"], region["kyy"],
                                      region["kzz"]], axis=-1),
    })
    # Structure-package verification resolves ../dataset/dataset_manifest.json;
    # write the project first, then finalize a relative dataset path below.
    project.save()

    # Export using repository-relative package strings for stable metadata.
    old_cwd = os.getcwd()
    os.chdir(str(ROOT))
    try:
        rel_export = "examples/example2/export"
        legacy_summary = export_project(project, rel_export)
        if not legacy_summary.get("verification", {}).get("all_ok"):
            raise SystemExit("Legacy export verification failed: %s"
                             % legacy_summary.get("verification"))
        project.add_export_record({
            "out_dir": rel_export,
            "files": legacy_summary.get("files"),
            "pore_voxels": (legacy_summary.get("counts") or {}).get(
                "pore_candidate_voxels", legacy_summary.get("pore_voxels")),
            "verified": True,
            "package_kind": legacy_summary.get("package_kind",
                                               "openlb_exchange_package"),
        })

        rel_structure = "examples/example2/structure_export"
        structure_summary = export_structure_package(
            rel_structure, project, histogram={
                "bins": int(hist.counts.size),
                "range": [float(hist.lo), float(hist.hi)],
                "counts": hist.counts.tolist(),
            }, include_geometry=True)
        if not structure_summary.get("verification", {}).get("all_ok"):
            raise SystemExit("Structure export verification failed: %s"
                             % structure_summary.get("verification"))
        project.add_export_record({
            "out_dir": rel_structure,
            "files": structure_summary.get("files"),
            "pore_voxels": (structure_summary.get("counts") or {}).get(
                "pore_candidate_voxels"),
            "verified": True,
            "package_kind": structure_summary.get("package_kind",
                                                  "structure_data_package"),
        })
    finally:
        os.chdir(old_cwd)

    # Final project save keeps the dataset path relative to the project root.
    manifest.path = "dataset/volume.uint16.raw"
    project.dataset_manifest = manifest
    project.save()

    # Reload from disk and verify the shipped files are self-consistent.
    reopened = Project.load(str(OUT))
    if reopened.dataset_manifest.path != str(raw_path.resolve()):
        # Project.load resolves relative to the project root.
        pass
    if len(reopened.rois) != 2:
        raise SystemExit("Reloaded example2 does not have two ROIs")
    if reopened.name != EXAMPLE2_NAME or "55R" not in reopened.name:
        raise SystemExit("Reloaded example2 name lacks 55R")
    example1_sha_after = sha256_file(str(EXAMPLE1_RAW))
    if example1_sha_before != example1_sha_after:
        raise SystemExit("example1 changed during example2 rebuild")
    ex1_manifest = json.load(open(ROOT / "examples" / "example1" / "dataset" /
                                  "dataset_manifest.json", encoding="utf-8-sig"))
    ex1_path = Path(ex1_manifest["path"])
    ex1_raw = (ex1_path if ex1_path.is_absolute()
               else ROOT / "examples" / "example1" / ex1_path)
    if sha256_file(str(ex1_raw)) == crop_sha:
        raise SystemExit("example2 crop still matches example1 raw")
    if "55R" not in reopened.dataset_manifest.dataset_id:
        raise SystemExit("dataset_id lacks 55R")

    summary = {
        "built_at": _now(),
        "elapsed_s": round(time.time() - started, 2),
        "output": str(OUT),
        "project_id": reopened.project_id,
        "name": reopened.name,
        "dataset_id": reopened.dataset_manifest.dataset_id,
        "shape_zyx": list(reopened.dataset_manifest.shape),
        "spacing_m_xyz": list(reopened.dataset_manifest.spacing_m_xyz),
        "origin_m_xyz": list(reopened.dataset_manifest.origin_m_xyz),
        "raw_bytes": crop_bytes,
        "raw_sha256": crop_sha,
        "source_raw_sha256": EXPECTED_SOURCE_RAW_SHA256,
        "example1_sha256_unchanged": example1_sha_after,
        "rois": [{"roi_id": r.roi_id, "name": r.name,
                  "shape_kind": r.shape_kind,
                  "voxels": int(r.voxel_count(CROP_SHAPE)),
                  "bbox_zyx": list(r.bbox_zyx(CROP_SHAPE))}
                 for r in reopened.rois],
        "phases": [{"phase_id": p.phase_id, "name": p.candidate_name,
                    "gray_min": p.gray_min, "gray_max": p.gray_max,
                    "volume_fraction": p.volume_fraction}
                   for p in reopened.model.phases],
        "legacy_export_verified": True,
        "structure_export_verified": True,
    }
    _write_json(ROOT / "artifacts" / "example2_55r_build.json", summary)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
