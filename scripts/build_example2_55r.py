"""Build the complete-volume ``example2`` project from the local 55R source.

The source project is opened read-only.  Its complete 55R-1W109-111 grayscale
volume (2200 x 2300 x 500 uint16, 5,060,000,000 bytes) is copied byte-for-byte
into the example project together with its scan metadata.  No ROI, rock model,
flow assignment or derived export is created.

Run from the repository root::

    .venv\\Scripts\\python.exe scripts\\build_example2_55r.py --out generated\\examples\\example2

Use ``--source-root`` when the local source project is elsewhere.  The example1
project and the source project are never modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from frreact_workbench.core.dataset import DatasetManifest  # noqa: E402
from frreact_workbench.core.project import Project, create_project  # noqa: E402

DEFAULT_SOURCE_ROOT = ROOT / "projects" / "55R-1W109-111_entire"
DEFAULT_OUT = ROOT / "generated" / "examples" / "example2"
EXPECTED_SHAPE = (2200, 2300, 500)
EXPECTED_RAW_BYTES = 5060000000
EXPECTED_SOURCE_RAW_SHA256 = (
    "fb91f27533d485e1352cceaa268c8fb67454378fbe9a7058473f398f97c2859d")
EXAMPLE2_NAME = "example2_55R-1W109-111_full"
EXAMPLE2_PROJECT_ID = "proj_55r_example2_full"
EXAMPLE2_DATASET_ID = "FdkRecon-ushort-500x2300x2200"
AUTH_DATE = "2026-12-23"
COPY_CHUNK_BYTES = 64 * 1024 * 1024

PUBLIC_DATA_MD = """# example2 data notes - complete 55R grayscale volume

`dataset/volume.uint16.raw` is the complete 55R-1W109-111 grayscale volume:

- shape ZYX: 2200 x 2300 x 500 voxels
- dtype: uint16 little-endian (`<`), header_bytes 0, order C
- size: 5,060,000,000 bytes
- SHA-256: `{sha256}`
- spacing (m): `{spacing}`
- origin (m): `{origin}`
- direction: identity, evidence `unknown`
- source title: `{title}`
- source channel GUID: `{guid}`

The raw file is a direct byte-for-byte copy of the complete scan volume.
`dataset/dataset_manifest.json` carries the scan metadata.  The project starts
with no ROI, no rock segmentation, no flow assignment and no derived exports.

Public distribution of the complete 55R grayscale volume and its scan metadata
with FRReact_front v1.0 was authorized by the project owner on {auth_date}.
This supersedes the earlier 2026-12-16 authorization, which covered only a
160^3 crop and its derived files.
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _hash_file(path: Path, chunk: int = COPY_CHUNK_BYTES) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            block = handle.read(chunk)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def _copy_and_hash(source: Path, target: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    total = 0
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(source, "rb") as src, open(target, "wb") as dst:
        while True:
            block = src.read(COPY_CHUNK_BYTES)
            if not block:
                break
            dst.write(block)
            digest.update(block)
            total += len(block)
    return total, digest.hexdigest()


def _locate_source_raw(source_root: Path, source_doc: Dict) -> Path:
    candidates = [source_root / "dataset" / "source_dragonfly.raw"]
    raw_field = source_doc.get("path")
    if raw_field:
        raw_path = Path(str(raw_field))
        candidates.append(raw_path if raw_path.is_absolute()
                          else source_root / raw_path)
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise SystemExit("55R source raw not found under %s" % source_root)


def _source_bbox(source_doc: Dict, shape: tuple[int, int, int]):
    bbox = source_doc.get("source_bbox_zyx_half_open")
    if bbox is not None:
        values = tuple(int(v) for v in bbox)
        if len(values) == 6 and (values[1] - values[0], values[3] - values[2],
                                 values[5] - values[4]) == shape:
            return values
    nz, ny, nx = shape
    return (0, nz, 0, ny, 0, nx)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source-root", default=str(DEFAULT_SOURCE_ROOT),
                        help="Local 55R source project directory (read-only)")
    parser.add_argument("--out", default=str(DEFAULT_OUT),
                        help="Output example2 project directory")
    parser.add_argument("--summary", default="",
                        help="Optional path for a JSON build summary")
    parser.add_argument("--force", action="store_true",
                        help="Replace an existing examples/example2 output directory")
    args = parser.parse_args(argv)

    started = time.time()
    source_root = Path(args.source_root).resolve()
    source_manifest = source_root / "dataset" / "dataset_manifest.json"
    if not source_manifest.is_file():
        raise SystemExit("55R source manifest not found: %s" % source_manifest)
    with open(source_manifest, "r", encoding="utf-8-sig") as handle:
        source_doc = json.load(handle)

    source_shape = tuple(int(v) for v in source_doc["shape_zyx"])
    if source_shape != EXPECTED_SHAPE:
        raise SystemExit("Unexpected 55R source shape: %s" % (source_shape,))
    pinned = str(source_doc.get("sha256") or "")
    if pinned and pinned.lower() != EXPECTED_SOURCE_RAW_SHA256:
        raise SystemExit("55R source manifest SHA-256 no longer matches the pinned value")
    spacing = [float(v) for v in source_doc["spacing_m_xyz"]]
    origin = [float(v) for v in source_doc["origin_m_xyz"]]
    if len(spacing) != 3 or len(origin) != 3:
        raise SystemExit("55R source manifest lacks 3-axis spacing/origin")
    source_raw = _locate_source_raw(source_root, source_doc)
    source_bytes = int(source_raw.stat().st_size)
    if source_bytes != EXPECTED_RAW_BYTES:
        raise SystemExit("Unexpected 55R raw byte size: %d (expected %d)"
                         % (source_bytes, EXPECTED_RAW_BYTES))

    out = Path(args.out).resolve()
    if out.exists():
        if not args.force:
            raise SystemExit("Output already exists (use --force to replace): %s" % out)
        if out.name != "example2" or out.parent.name != "examples":
            raise SystemExit("Refusing to remove unexpected path: %s" % out)
        shutil.rmtree(out)
    dataset_dir = out / "dataset"
    dataset_dir.mkdir(parents=True, exist_ok=False)
    raw_path = dataset_dir / "volume.uint16.raw"

    copied_bytes, raw_sha = _copy_and_hash(source_raw, raw_path)
    if copied_bytes != EXPECTED_RAW_BYTES or raw_sha != EXPECTED_SOURCE_RAW_SHA256:
        raise SystemExit("Copied 55R volume failed verification: %d bytes sha256=%s"
                         % (copied_bytes, raw_sha))
    print("full volume written: %d bytes sha256=%s" % (copied_bytes, raw_sha))

    source_title = str(source_doc.get("source_title") or source_doc.get("dataset_id") or "")
    source_guid = str(source_doc.get("source_guid") or "")
    source_bbox = _source_bbox(source_doc, source_shape)
    manifest = DatasetManifest(
        dataset_id=str(source_doc.get("dataset_id") or EXAMPLE2_DATASET_ID),
        path="dataset/volume.uint16.raw",
        format="raw",
        dtype="uint16",
        endianness="<",
        header_bytes=0,
        shape_zyx=source_shape,
        order="C",
        spacing_m_xyz=tuple(spacing),
        spacing_evidence=str(source_doc.get("spacing_evidence") or "measured"),
        origin_m_xyz=tuple(origin),
        origin_evidence=str(source_doc.get("origin_evidence") or "measured"),
        direction=((1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)),
        direction_evidence=str(source_doc.get("direction_evidence") or "unknown"),
        value_range=None,
        unit=str(source_doc.get("unit") or "Density"),
        notes=(
            "Complete 55R-1W109-111 grayscale volume; source title=%s; source GUID=%s; "
            "source shape ZYX=%s; source bbox ZYX=%s; source RAW bytes=%d sha256=%s; "
            "spacing and origin have measured evidence; direction has unknown evidence. "
            "Public distribution of the complete 55R grayscale volume and scan metadata "
            "with FRReact_front v1.0 was authorized by the project owner on %s. "
            "Supersedes the earlier 2026-12-16 authorization for a 160^3 crop and its "
            "derived files." % (source_title, source_guid, list(source_shape),
                                list(source_bbox), source_bytes,
                                EXPECTED_SOURCE_RAW_SHA256, AUTH_DATE)
        ),
        sha256=raw_sha,
        source_bytes=source_bytes,
        source_kind="file",
        source_guid=source_guid or None,
        source_title=source_title or None,
        source_bbox_zyx_half_open=source_bbox,
        source_shape_zyx=source_shape,
        source_dtype="uint16",
        source_byte_order="<",
        import_scope="full_sample",
        import_mode="file_copy",
        import_status="verified_full_copy",
        raw_file_size=source_bytes,
        metadata_evidence="measured",
    )
    manifest.validate()

    project = create_project(str(out), EXAMPLE2_NAME, manifest)
    project.project_id = EXAMPLE2_PROJECT_ID
    project.notes = (
        "Example 2: complete 55R-1W109-111 grayscale volume (2200 x 2300 x 500 "
        "voxels, uint16, 5,060,000,000 bytes) with scan metadata only. No ROI, "
        "segmentation, flow assignment or derived exports are pre-created. "
        "Public distribution of the complete 55R grayscale volume and its scan "
        "metadata with FRReact_front v1.0 was authorized by the project owner on %s."
        % AUTH_DATE
    )
    project.save()

    (out / "PUBLIC_DATA.md").write_text(PUBLIC_DATA_MD.format(
        sha256=raw_sha, spacing=spacing, origin=origin,
        title=source_title, guid=source_guid, auth_date=AUTH_DATE),
        encoding="utf-8", newline="\n")

    reopened = Project.load(str(out))
    if tuple(reopened.dataset_manifest.shape) != source_shape:
        raise SystemExit("Reloaded example2 shape mismatch")
    if reopened.dataset_manifest.sha256 != EXPECTED_SOURCE_RAW_SHA256:
        raise SystemExit("Reloaded example2 manifest SHA-256 mismatch")
    if Path(reopened.dataset_manifest.path).resolve() != raw_path.resolve():
        raise SystemExit("Reloaded example2 dataset path mismatch")
    if len(reopened.rois) != 0:
        raise SystemExit("Reloaded example2 unexpectedly has ROIs")
    if len(reopened.model.phases) != 0:
        raise SystemExit("Reloaded example2 unexpectedly has phases")
    if len(reopened.flow.regions) != 0:
        raise SystemExit("Reloaded example2 unexpectedly has flow regions")
    if len(reopened.export_records) != 0:
        raise SystemExit("Reloaded example2 unexpectedly has export records")

    summary = {
        "built_at": _now(),
        "elapsed_s": round(time.time() - started, 2),
        "project": "example2",
        "project_id": reopened.project_id,
        "name": reopened.name,
        "dataset_id": reopened.dataset_manifest.dataset_id,
        "shape_zyx": list(reopened.dataset_manifest.shape),
        "dtype": reopened.dataset_manifest.dtype,
        "unit": reopened.dataset_manifest.unit,
        "spacing_m_xyz": list(reopened.dataset_manifest.spacing_m_xyz),
        "spacing_evidence": reopened.dataset_manifest.spacing_evidence,
        "origin_m_xyz": list(reopened.dataset_manifest.origin_m_xyz),
        "origin_evidence": reopened.dataset_manifest.origin_evidence,
        "direction_evidence": reopened.dataset_manifest.direction_evidence,
        "source_guid": source_guid,
        "source_title": source_title,
        "source_bbox_zyx_half_open": list(source_bbox),
        "raw_bytes": copied_bytes,
        "raw_sha256": raw_sha,
        "rois": 0,
        "phases": 0,
        "export_records": 0,
        "authorization_date": AUTH_DATE,
    }
    if args.summary:
        summary_path = Path(args.summary)
        summary_path.parent.mkdir(parents=True, exist_ok=True)
        with open(summary_path, "w", encoding="utf-8", newline="\n") as handle:
            json.dump(summary, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
